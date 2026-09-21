# Log — F110

## Phase 1, step 1 — baseline (done)

Run on `feat/F110-bridge-and-core-client`, cut from `3e81883`, before the
first edit. Worktree:
`{keepclone}/keepclone/.claude/worktrees/agent-a89dfd3e135f14cbf`.

```yaml
cd core && cargo fmt --check:                       clean
cd core && cargo clippy --all-targets -- -D warnings: clean, 26.91 s
cd core && cargo test:                              green, 0 failed
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings:
                                                    clean, 27.23 s
```

The `doc/toolbox.md` row for the last line spells the NDK path as
`$ANDROID_HOME/ndk/28.2.13676358`. A worktree-isolated agent's Bash guard
refuses a command that computes a cargo argument from a runtime variable,
so the literal path was used. Filed as friction.

## Phase 1, step 2 — the two frb questions (done)

**The answer is: the vocabulary and the secret both cross exactly as the
plan wants, and the third-party scan still cannot be used, because
`flutter_rust_bridge` 2.13 deduplicates every struct and enum by its
bare name across all scanned crates and namespaces.** The generated Rust
does not compile: 92 errors, all of them name collisions.

### What the generator was given

```yaml
mobile/packages/keepclone_core/flutter_rust_bridge.yaml:
  rust_input: crate::api, keepclone-core::application::messages
core/bindings/flutter/src/api.rs:
  + use keepclone_core::SecretString;
  + use keepclone_core::application::messages::{Command, Phase, Reply};
  + pub fn dispatch(command_id: u32, command: Command) -> Reply   (stub)
  + pub fn secret_from_text(text: String) -> SecretString
  + pub fn reveal_secret(secret: &SecretString) -> String
core/bindings/flutter/src/third_party/keepclone_core/application/messages.rs:
  + #[frb(non_opaque)] on 23 empty stub enums, one per enum the
    vocabulary declares (see "The plan is wrong about rust_input" below)
core/bindings/flutter/src/lib.rs:  + mod third_party;
mobile/packages/keepclone_core/pubspec.yaml:
  + freezed_annotation 3.1.0; dev: freezed, build_runner
```

### The plan is wrong about `rust_input`, twice

**First: the crate is named with dashes, not underscores.**
`rust_input: keepclone_core::application::messages` makes the generator
run `cargo expand --lib -p keepclone_core`, which fails:

```text
error: package ID specification `keepclone_core` did not match any packages
help: a package with a similar name exists: `keepclone-core`
Error: cargo expand returned empty output
```

`rust_path_parser.rs` hands the first path segment **verbatim** to
`cargo -p` and separately replaces `-` with `_` to build the namespace
prefix, so the working spelling is
`rust_input: crate::api, keepclone-core::application::messages`.

**Second: a third-party enum with data is forced opaque, and no attribute
on the core's side is what fixes it.** With `rust_input` correct, the
first generation produced:

```dart
// mobile/packages/keepclone_core/lib/src/rust/third_party/
//   keepclone_core/application/messages.dart  — first attempt
abstract class Command implements RustOpaqueInterface {}
abstract class Reply implements RustOpaqueInterface {}
abstract class ViewSort implements RustOpaqueInterface {}
```

`ViewSort` carries no `SecretString` and only `bool` fields, so the cause
is not the secret. It is
`parser/mir/parser/ty/structure.rs::structure_compute_default_opaque`:

```rust
(s.fields.iter()).any(|f| {
    matches!(f.ty, MirType::RustAutoOpaqueImplicit(_))
        || ((!crate_name.is_self_crate()) && !f.is_rust_public.unwrap())
})
```

and `enumeration.rs` sets `is_rust_public: Some(matches!(field.vis,
Visibility::Public(_)))` for enum-variant fields. **A Rust enum variant's
fields never carry a visibility qualifier** — it is a syntax error to
write one — so `is_rust_public` is `false` for every variant field of
every enum, and any enum with at least one data-carrying variant that
comes from a non-self crate is unconditionally opaque.

The fix is frb's own third-party override folder, which the plan does not
name: a module at `crate::third_party::<crate>::<path>` whose
**attributes** are merged onto the real expanded items
(`naive_flat/transformer/move_third_party_override_transformer.rs`,
`merge_duplicate_transformer/third_party_override_merger.rs`). An empty
stub enum carrying `#[frb(non_opaque)]` is enough, and it touches nothing
in `keepclone-core`.

### With the override in place, both questions answer YES

`Command` and `Reply` are freezed sealed classes with typed variants,
carrying the Rust doc comments verbatim:

```dart
sealed class Command with _$Command {
  const factory Command.enrol({
    required String baseUrl,
    required SecretString apiKey,
    SecretString? secret,
  }) = Command_Enrol;
  const factory Command.setPassphrase({
    SecretString? current,
    required SecretString passphrase,
  }) = Command_SetPassphrase;
}

sealed class Reply with _$Reply {
  const factory Reply.recoveryKit({
    required String serverUrl,
    required SecretString apiKey,
    required SecretString recoveryCode,
  }) = Reply_RecoveryKit;
  const factory Reply.accountCreated({
    required String accountId,
    required SecretString apiKey,
  }) = Reply_AccountCreated;
}
```

and `SecretString` is an opaque handle with no fields and nothing to
print, reached by the two named crossings and no other:

```dart
// lib/src/rust/third_party/keepclone_core.dart
abstract class SecretString implements RustOpaqueInterface {}
// lib/src/rust/api.dart
Future<SecretString> secretFromText({required String text});
Future<String> revealSecret({required SecretString secret});
```

freezed's `toString()` for the secret-bearing variant is

```dart
// messages.freezed.dart:2373
return 'Command.enrol(baseUrl: $baseUrl, apiKey: $apiKey, secret: $secret)';
```

— it does interpolate the field, and what it interpolates is a
`SecretStringImpl extends RustOpaque`, whose `toString()` is Dart's
default for an object with no `toString()` override. **No plaintext is
reachable from it.** The plan's Open-to-veto #3 holds as written.

### Why it stops anyway: frb dedups types by bare name, globally

`cd core && cargo build -p keepclone-flutter` on the generated output:

```text
error: could not compile `keepclone-flutter` (lib) due to 92 previous errors
  44 x error[E0659]   `Storage` is ambiguous / `PassOutcome` is ambiguous
  21 x error[E0308]   mismatched types
  15 x error[E0277]   `api::Storage: SseEncode` is not satisfied;
                      RefCell<InnerConnection> cannot be shared between
                      threads safely
  12 x error[E0599]   no method `into_into_dart` for
                      `keepclone_core::HoldReason` / `RowKind`;
                      the method exists for
                      `Vec<keepclone_core::application::HeldRow>` but its
                      trait bounds were not satisfied
```

Two independent mechanisms, both structural:

```yaml
1. the generated Rust glob-imports every namespace it touched:
     // core/bindings/flutter/src/frb_generated.rs, lines 30-39
     use crate::api::*;
     use keepclone_core::application::messages::*;
     use keepclone_core::*;
   generate_imports() derives one `use <namespace>::*;` per namespace
   holding a used type; there is no config in 2.13 that suppresses it.
   Any name present in two of those three is E0659 at every use site.

2. merge_duplicate_transformer keys structs and enums on
   `x.name.name` — the BARE name, with no namespace — and when a key
   still has two items after merging it logs
     "There are still multiple objects with same key after merging, thus
      randomly pick one"
   and takes items_of_key[0]. It is an INFO line, not a warning.
```

`keepclone-core` declares seven names twice, because `src/lib.rs`
re-exports the account-era API out of the private `account` module while
`application::messages` declares its own:

```text
AccountState  HeldRow  HoldReason  PassOutcome  QuarantinedRow
RecordKind    RowKind
```

and the binding's own `api.rs` collides with the facade on seven more —
`Storage`, `Sealed`, `IdentityKeyPair`, `CryptoError`, `StretchError`,
`UnlockError`, `StorageError`.

The silent half is worse than the loud half. `Reply::HeldRows { held:
Vec<HeldRow> }` was bound to **`account::HeldRow`**, five fields, and not
to `messages::HeldRow`, six fields:

```dart
// lib/src/rust/third_party/keepclone_core.dart — the WRONG HeldRow,
// picked with no warning; `canRetry` is simply absent
class HeldRow {
  final String recordId;
  final RecordKind? recordKind;
  final RowKind rowKind;
  final HoldReason reason;
  final String? errorType;
}
```

Here it fails the Rust build, so it is caught. A pair that happened to be
structurally identical would compile and be wrong.

### The decision this needs, and why the executor did not take it

The plan's named fallback — re-declare `Command`/`Reply`/`Failure`/
`CoreEvent` in the binding crate with `From` impls — is bigger than the
plan's "~900 lines" and it is not the only option. Both paths are real:

```yaml
A. drop keepclone-core from rust_input; re-declare the vocabulary in the
   binding crate
   for:  touches nothing in keepclone-core; SecretString still arrives
         opaque, because an unresolvable third-party path falls through
         to RustAutoOpaqueImplicit, which is how it behaves today
   cost: not Command/Reply/Failure/CoreEvent alone. With no third-party
         crate scanned, EVERY struct they carry is unresolvable too —
         Card, CardPreview, PreviewLine, PreviewRun, CardAttachment,
         Note, Line, Span, Status, Schedule, Settings, AccountSettings,
         DeviceSettings, Label, Device, Notice, Transfer, HeldRow,
         QuarantinedRow, ApiKey, ServerDescription and the ~20 plain
         enums. messages.rs is 1332 lines; re-declared with conversions
         in both directions it is ~2500-3000 hand-maintained lines
   cost: it deletes Open-to-veto #2's central claim. "A new message is
         zero lines in api.rs" becomes "a new message is a variant, a
         mirror variant and two match arms in api.rs" — which is a
         decision the maintainer took, not one to reverse quietly

B. keep the third-party scan and break the collisions
   what:  (i) core/bindings/flutter/src/api.rs renames its seven own
             wrappers so they do not collide with the facade's names
             (the binding's own file; it renames the Dart classes the
             package's crypto_vectors_test.dart uses)
        (ii) core/crates/keepclone-core/src/lib.rs stops re-exporting the
             seven account-era names the Session vocabulary also
             declares
       (iii) the third_party override module stays, as this log records
   for:  the vocabulary crosses as sum types, generated from one source;
         a new message stays zero lines in api.rs
   cost: (ii) is a change to keepclone-core's public surface made to suit
         the bridge, which the plan's Boundaries forbid — "the plan names
         the only core edits it allows". `account` is a private module,
         so dropping a `pub use` removes the type from the public API
         outright; crates/keepclone-core/tests/live_sync.rs imports
         `keepclone_core::{Account, PassOutcome, SettingValue}` and would
         have to be repointed
   cost: the binding stays one rename in keepclone-core away from silently
         binding a vocabulary type to the wrong definition, forever. The
         guard against that is a trap on bindings.md and a gate line
         grepping the generator's "randomly pick one" INFO lines
```

**Recommendation: B, with the maintainer widening the plan's boundary for
(ii).** A pays ~2 500 lines and a worse API to avoid one `pub use` line;
B pays one line in `lib.rs` and buys back the whole premise of
Open-to-veto #2. Neither is the executor's to choose.

### State of the branch

One WIP commit carries the probe exactly as it was run, generated halves
included, so the next executor can read the generated Dart without paying
another 60 s generation. **`cd core && cargo build -p keepclone-flutter`
fails on that commit by construction — the failure is the finding.**
Whichever path is taken, the first act is

```sh
git checkout 3e81883 -- core/bindings/flutter/src/frb_generated.rs \
  mobile/packages/keepclone_core/lib/src/rust
git rm -r --cached mobile/packages/keepclone_core/lib/src/rust/third_party
```

Nothing of `actor.rs`, `secrets.rs`, the six `api.rs` functions or
`ServerConfig.token` exists yet; Phase 1 resumes at step 3 once the shape
is settled.

### Smaller findings, for whoever writes bindings.md's traps

- `flutter_rust_bridge_codegen generate` **strips the trailing newline
  from `mobile/.fvmrc`** on every run (it shells out to `fvm install`).
  Restored by hand here; it will come back on the next generation and it
  will make the "regenerating moves nothing" gate line fail once.
- The generator emits its Dart for a scanned third-party crate under
  `lib/src/rust/third_party/<crate>/…`, a directory neither the plan nor
  `bindings.md` names. `messages.dart` is 57 KB and
  `messages.freezed.dart` is **401 KB** — the committed generated half
  roughly quadruples.
- `keepclone_core::SystemClock` is skipped with "struct with unit fields
  are not supported yet"; harmless, but it is one more INFO line that
  looks like a failure.
- `CoreEvent` and `Origin` were dropped as "neither used by any `pub`
  functions nor marked `#[frb(unignore)]"` — expected, since the probe's
  `start()` does not exist yet; the real `StreamSink<CoreEvent>` pulls
  them in.

## Follow-ups (see also the tail of this file)

- `frb`'s name-keyed dedup is an upstream limitation worth a line to
  `flutter_rust_bridge`: `merge_duplicate_transformer` keys on the bare
  name and logs the collision at INFO.
- `mobile/packages/keepclone_core` now carries `freezed`, `build_runner`
  and 34 transitive packages; `bindings.md`'s "a package whose point is
  that it needs no generator to test" is no longer true and the trap
  needs rewording whichever path is taken.

---

## Phase 1, step 2b — path B, taken on the lead's instruction (done, green)

The lead read the report above and took path B: **a type's bare name is
unique across `keepclone-core`'s public surface and across everything the
binding scans**, with the plan's boundary widened for the one edit in
`keepclone-core` it needs. The vocabulary in `application/messages.rs` is
untouched — not renamed, not reshaped, not reordered. What moved is the
older side.

**Step 2 of the lead's order is what made the generation clean.** Step 1
was necessary but not sufficient; step 3 (renaming the facade's seven)
was not needed and was not done.

### Step 1 — the binding's own seven wrappers

`core/bindings/flutter/src/api.rs`, and the ten names it defines that the
facade also defines, take a `Core` prefix:

```text
Storage          -> CoreStorage
Sealed           -> CoreSealed
IdentityKeyPair  -> CoreIdentityKeyPair
UnlockError      -> CoreUnlockError       UnlockErrorKind  -> CoreUnlockErrorKind
StretchError     -> CoreStretchError
CryptoError      -> CoreCryptoError       CryptoErrorKind  -> CoreCryptoErrorKind
StorageError     -> CoreStorageError      StorageErrorKind -> CoreStorageErrorKind
```

The three `*Kind` enums do not collide with anything; they are renamed so
one concept keeps one name. `Core` rather than `Bridge` or `Api` because
these are the core's own types as the binding restates them, and
`CoreStorage.open(...)` reads at a Dart call site the way
`package:keepclone_core` already reads.

One Dart file changed, identifiers only, no claim touched:
`mobile/packages/keepclone_core/test/crypto_vectors_test.dart`.

Generating after step 1 left **exactly the seven `keepclone-core`-internal
collisions** and no others — so the `crate::api` half was fully fixed by
this step and the rest was demonstrably inside the core.

### Step 2 — the seven account-era names leave the crate root

`core/crates/keepclone-core/src/lib.rs` stops re-exporting
`AccountState HeldRow HoldReason PassOutcome QuarantinedRow RecordKind
RowKind` at the root, and offers them through one new public module:

```rust
pub mod account_api {
    pub use crate::account::{
        AccountState, HeldRow, HoldReason, PassOutcome, QuarantinedRow,
        RecordKind, RowKind,
    };
}
```

**Why a module and not a `pub use` under another name, and why it works.**
frb's `filter_transformer` keeps only namespaces that are an interest
module — a prefix of, or prefixed by, a `rust_input` entry. The private
`account` module was never one, which is why the collisions were reported
as `keepclone_core/HeldRow` (the root copy the `pub use` created) and
never as `keepclone_core::account/HeldRow`. `keepclone_core::account_api`
is not an interest module either, so the seven are out of the generator's
sight entirely while staying reachable from Rust. Making `account` itself
`pub` would *not* have worked: the name would still be in the crate's
public surface under a different path, and the dedup does not read paths.

`account_api` also documents the rule at the one place the next person
will hit it, and `cairn context core/crates/keepclone-core/src/lib.rs`
now names the trap.

**Every file touched for step 2** — one library file, one library call
site, seven test files. Identifiers only; no assertion, no fixture and no
behaviour changed:

```yaml
core/crates/keepclone-core/src/lib.rs:        the re-export, the new module
core/crates/keepclone-core/src/enrolment.rs:  crate::PassOutcome ->
                                              crate::account_api::PassOutcome
                                              (OpenedAccount.bootstrap)
core/crates/keepclone-core/tests/account.rs:            AccountState
core/crates/keepclone-core/tests/account_sync.rs:       PassOutcome
core/crates/keepclone-core/tests/enrolment.rs:          PassOutcome
core/crates/keepclone-core/tests/live_account.rs:       PassOutcome
core/crates/keepclone-core/tests/live_attachments.rs:   PassOutcome
core/crates/keepclone-core/tests/live_convergence.rs:   PassOutcome
core/crates/keepclone-core/tests/live_sync.rs:          PassOutcome
core/crates/keepclone-core/tests/support/two_devices.rs: PassOutcome
```

### The success test, line by line

```yaml
no collision binding two different types:  yes — the gate line prints
    nothing. Four names are still reported (Account, Enrolment, Storage,
    SecureStore): each is ONE item reached by two `pub use` paths, both
    objects carrying the same namespaced name, so either choice is the
    same choice. The gate asks about differing names, not about zero
    lines, and doc/toolbox.md says why
Reply.heldRows carries the six-field HeldRow:  yes — `final bool canRetry`
    is on the generated class, and it is generated into
    third_party/keepclone_core/application/messages.dart rather than into
    third_party/keepclone_core.dart, which is where the wrong one was
cargo build -p keepclone-flutter:              compiles, no warnings
```

### The whole host gate, after step 2

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && cargo clippy --target wasm32-unknown-unknown \
             -p keepclone-wasm -- -D warnings:           clean
cd core && ANDROID_NDK_HOME=… cargo ndk -t x86_64 \
             clippy -p keepclone-flutter -- -D warnings: clean
cd core && cargo test:                       68 suites ok, 0 failed
cd core && cargo build -p keepclone-flutter: clean
regenerating moves nothing:                  0 paths
cd mobile/packages/keepclone_core && fvm flutter analyze:  no issues
cd mobile/packages/keepclone_core && fvm flutter test:     16 passed
cd mobile && fvm flutter analyze:                          no issues
cd mobile && fvm flutter test:                             2 passed
```

### One pre-existing failure, repaired

`cd mobile/packages/keepclone_core && fvm flutter test` was **already red
at `3e81883`**, before any edit of this task: `_schemaVersion` in
`crypto_vectors_test.dart` pinned 2 while `keepclone-storage`'s
`MIGRATIONS` has held five entries since the F107-F109 tables landed. The
pin is now 5. Nothing else in that file changed, and no claim moved —
the constant's own comment already says "a migration step moves both".

`core/bindings/wasm/check/check.mjs` pins the same number for the browser
check (`migratedTo: 2`, per `bindings.md`) and is presumably stale the
same way. Not touched: the browser check is not in this task's gate.

### Deviations from the plan and from F100's gate, recorded

```yaml
freezed in mobile/packages/keepclone_core:
  F100's gate says "freezed in the shell package only; the trap on
  bindings.md stands for keepclone_core". The generated sum types live in
  that package, so freezed_annotation is its dependency and freezed and
  build_runner are dev-dependencies. The lead accepted this and is
  telling the maintainer. The trap is REWORDED rather than deleted: the
  package still needs no generator to be TESTED — every generated file,
  messages.freezed.dart included, is committed — and needs the codegen
  plus build_runner only to be REGENERATED
rust_input spelled with a dash:
  forced; the plan's spelling cannot run
core/bindings/flutter/src/third_party/:
  a new module of attribute stubs, sanctioned by the lead. ~70 lines, no
  keepclone-core change, and the only thing that stops a foreign enum
  with data becoming an opaque handle
keepclone_core::account_api:
  the widened boundary. A public-surface change in keepclone-core, made
  because a name that is not unique is a defect on the web side too
mobile/.fvmrc committed without a trailing newline:
  the generator strips it on every run. Committing it stripped is what
  makes "regenerating moves nothing" a no-op
```

### Where the next phase starts, and what to read first

Phase 1 steps 3-8 are untouched: `actor.rs`, `secrets.rs`, the six
`api.rs` functions, `ServerConfig.token -> SecretString`, the actor's
Rust tests, and the regeneration that follows them. `api.rs` still holds
the **proof stub** `dispatch(command_id, command) -> Reply`, which
answers `Reply::Phase { NoAccount }` and must be replaced by the actor's
own; `secret_from_text` and `reveal_secret` are the real thing and stay.

Read first, in this order:

```yaml
core/doc/architecture/bindings.md:  five new traps, three of them this
    task's. "A type's bare name has to be unique" is the one that governs
    every later change to api.rs or to keepclone-core's public surface
doc/toolbox.md:                     the collision gate line, and what the
    codegen row now says about third_party/ and .fvmrc
core/bindings/flutter/src/third_party/…/messages.rs:  the override stubs.
    A new enum in the vocabulary needs a line here or it crosses as a
    handle, and nothing fails
30-plan.md "Implementation Strategy":  the actor's shape is unchanged by
    any of this — the crossing was the only thing in doubt
```


## Phase 1, step 6 — `ServerConfig.token` is a `SecretString` (done, green)

`F103`'s named follow-up, and one of the plan's two enumerated exceptions
inside `keepclone-core`. The field was a `String` behind a hand-written
`Debug` that printed `"redacted"`: it never leaked into a log line, and
it was never wiped either. It is now `SecretString`, so the redaction
comes from the type and the bytes are zeroized on drop.

The hand-written `Debug` stays, but every field now prints itself — the
placeholder is `SecretString`'s own — so the impl is a formality rather
than the thing keeping the token out of a log.

```yaml
core/crates/keepclone-core/src/account.rs:      the field, the Debug,
                                                and SyncConfig's token
                                                takes .reveal()
core/crates/keepclone-core/src/account/keys.rs: the authorized call
                                                takes .reveal()
core/crates/keepclone-core/src/enrolment.rs:    the store's string
                                                becomes one on the way in
tests, construction only, no assertion touched:
  account.rs  attachments.rs  account_keys.rs  account_sync.rs
  support/two_devices.rs  live_support/mod.rs
```

`keepclone-sync`'s `SyncConfig.token` is deliberately left a `String`:
the sync crate is behind the facade, the plan's exceptions do not reach
it, and the engine's own follow-up can take it.

Gate after this step: `cargo fmt --check` clean, `cargo clippy
--all-targets -- -D warnings` clean, the wasm32 and `cargo ndk` lint
lines clean, `cargo test` 68 suites ok / 0 failed, and regenerating moves
nothing (`ServerConfig` crosses no `pub` function, so the generated
halves are untouched by it).

## Where this executor stopped

Phase 1 steps 1, 2, 2b and 6 are done and the tree is green. **Steps 3,
4, 5 and 7-8 remain**: `actor.rs`, `secrets.rs`, the six `api.rs`
functions, the actor's Rust tests, and the regeneration that follows
them. `api.rs` still carries the proof stub

```rust
/// PROOF STUB — Phase 1 step 2. Replaced by the actor's dispatch.
pub fn dispatch(command_id: u32, command: Command) -> Reply
```

which answers `Reply::Phase { NoAccount }` and is the next thing to
delete. `secret_from_text` and `reveal_secret` beside it are the real
thing and stay as they are.

Stopped here rather than starting `actor.rs`, because the context left
was not enough to finish it and a half-written actor is a red tree at a
handover. Nothing about the actor's shape is in doubt any more: the
crossing was the only open question and it is answered.

---

## Phase 1, steps 3-5 and 7-8 — the actor, the store, the six functions (done, green)

Worktree:
`{keepclone}/keepclone/.claude/worktrees/agent-afd6314ffba0f7ae6`.
Commit `f8e22a0` on `feat/F110-bridge-and-core-client`.

Baseline before the first edit, at `74c5c52`:

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && cargo test:                                   green, 68 suites
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
```

### What exists now

```yaml
core/bindings/flutter/src/actor.rs (new, 236 lines + 300 of tests):
  EventSink        a trait, not the generated StreamSink, so the actor
                   is drivable with no Dart in the process
  Envelope         Dispatch{command_id, Box<Command>, answer} |
                   Resubscribe{sink, store, answer}
  Actor            the mailbox's Sender; Clone, so `dispatch` lets go of
                   the process-wide lock before it waits
  ACTOR            OnceLock<Mutex<Option<Actor>>> — an Option, not a bare
                   OnceLock, so a start that could not open the database
                   leaves the slot empty and the next one tries again
  run/serve        the thread: the runtime, the session, then per command
                   `runtime.block_on(session.dispatch(..))`, the events on
                   the sink in order, then the reply
core/bindings/flutter/src/secrets.rs (new, 170 lines):
  ShellStore       the three calls as a trait (the seam the tests fill)
  ShellSecrets     impl SecureStore over Arc<Mutex<Box<dyn ShellStore>>>,
                   so a second start swaps the closures without changing S
  DartStore        impl ShellStore over the three boxed Dart closures
core/bindings/flutter/src/api.rs:
  start(sink, database_path, read, write, remove) -> Result<(), CoreUnavailable>
  dispatch(command_id, command) -> Result<Reply, CoreUnavailable>
  secret_from_text / reveal_secret   (unchanged, the real thing)
  StoreEntry, StoreWrite, ShellStoreError, CoreUnavailable{kind, message},
  CoreUnavailableKind{NotStarted, CannotOpen, Stopped}
  the proof stub `dispatch` is gone
core/bindings/flutter/tests/vocabulary_stubs.rs (new):
  the guard below
core/bindings/flutter/Cargo.toml:
  tokio (workspace, + net + time), anyhow 1.0
```

### The plan is wrong about the fallible callback, and this is the shape that works

**`DartFnFuture<Result<T, ShellStoreError>>` generates Dart that does not
compile.** The generator's Dart template writes the callback's catch arm
as

```dart
Box<ShellStoreError>? rawError;
try   { rawOutput = Box(await raw(arg0)); }
catch (e, s) { rawError = Box(AnyhowException("$e\n\n$s")); }
```

— `AnyhowException` hard-coded whatever the declared error type is
(`generator/wire/dart/spec_generator/misc/ty/dart_fn.rs:58`). What the
analyzer says, three times:

```text
error • The argument type 'AnyhowException' can't be assigned to the
        parameter type 'ShellStoreError'.
      • lib/src/rust/frb_generated.dart:1217:24 • argument_type_not_assignable
```

`parser/mir/parser/ty/result.rs::parse_type_result` takes the error side
as `AnyhowException` when the `Result` has **one** type argument, or when
an argument is an unresolvable path whose last segment is `Error`. So the
only fallible callback form whose Dart half compiles is
`anyhow::Result<T>`, and a **typed** refusal cannot be the `Err`.

The shape taken — two layers, each with a job of its own:

```yaml
the Err:   the shell's adapter threw where it promised to answer. That is
           a defect in the adapter, not a state; it maps to
           SecureStoreError::Unavailable, since no store refused anything
the value: what the store said.
           StoreEntry::Value { value: Option<String> } | Failed { failure }
           StoreWrite::Done                            | Failed { failure }
           ShellStoreError { unavailable: bool, message: String }
```

The port's two variants survive, which is what the criterion needs:
`unavailable` → `SecureStoreUnavailable`, otherwise `SecureStoreRefused`.
**No infallible callback form is used anywhere**, so the panic ADR-0042
r3 names cannot fire.

`anyhow` is therefore a dependency of the binding crate. It buys the one
admissible fallible form and nothing else — the crate's own errors stay
types — and it costs nothing in the graph: `flutter_rust_bridge` already
depends on it, so `Cargo.lock` gains no package.

### `start` is a `Stream` on the Dart side, and there is no awaitable Ok

A `StreamSink` parameter turns the Dart signature inside out:

```dart
Stream<CoreEvent> start({
  required String databasePath,
  required FutureOr<StoreEntry> Function(String) read,
  required FutureOr<StoreWrite> Function(String, String) write,
  required FutureOr<StoreWrite> Function(String) remove,
});
Future<Reply> dispatch({required int commandId, required Command command});
```

`Result<(), CoreUnavailable>`'s `Err` reaches Dart as an **error on the
stream**, not as a thrown future — the call itself answers a `Stream`
immediately. Phase 2's `BridgeCoreClient` has to treat the first thing
that arrives on that stream as the verdict on `start`, and a screen that
awaited `start()` would wait for ever. `CoreUnavailable` is generated as
`class CoreUnavailable implements FrbException` with `kind` and
`message`, so `dispatch`'s refusal is an ordinary Dart throw.

### The actor's claims, as tests

`cd core && cargo test -p keepclone-flutter` — seven in `actor.rs`, two
in `tests/vocabulary_stubs.rs`, all green. They need no Dart: a
`FakeStore` fills `ShellStore` and a `Recorder` fills `EventSink`, and
the database is a temp file with `account_settings_id` set, so a `Start`
over a store holding both entries settles `Enrolled` and raises one
`PhaseChanged`.

```text
a_command_puts_its_events_on_the_sink_before_it_answers
a_second_start_re_subscribes_and_re_installs_the_store
a_sink_whose_isolate_went_away_does_not_stop_the_next_start
a_store_that_cannot_be_reached_is_unavailable_and_not_internal
an_adapter_that_threw_is_a_refusal_and_not_a_panic
a_panic_on_the_actor_thread_answers_rather_than_hanging
a_command_before_the_first_start_is_core_unavailable
```

The ordering claim is exactly that the recorder already holds the event
when `dispatch` has returned: two channels cannot be ordered against each
other, and this is the one that needs no counting of commands in flight.

### The guard the previous executor identified

`core/bindings/flutter/tests/vocabulary_stubs.rs` reads
`application/messages.rs` and the stub file with `include_str!` and
compares the `pub enum` names both ways. Proved able to fail by deleting
one stub:

```text
thread 'every_enum_the_vocabulary_declares_has_a_stub_beside_the_binding'
panicked at bindings/flutter/tests/vocabulary_stubs.rs:29:5:
these enums cross as opaque handles with nothing in them, because
src/third_party/keepclone_core/application/messages.rs does not name
them: ["NoticeCause"]
```

The second test is the other direction — a stub for an item the
vocabulary does not declare — because the override merges attributes onto
an item that has to exist.

### Decisions beyond the plan

```yaml
a dead actor is reported, not respawned:
  start() on a thread that will not answer clears the slot and returns
  Stopped; the NEXT start() spawns a fresh one. Respawning inside the
  failing call would hide a defect behind a silently new session
the sink is Box<dyn EventSink>, not StreamSink:
  the whole actor is testable on the host because of it, and the frb
  type is named in exactly one impl in api.rs
the store failure is a value and the throw is the Err:
  forced, see above
no `stop()`:
  nothing in the plan or the criteria asks for one, and a process that
  is going away says so with Command::Lifecycle { GoingAway }
```

### The gate after phase 1

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && cargo clippy --target wasm32-unknown-unknown \
             -p keepclone-wasm -- -D warnings:           clean
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
cd core && cargo test:                       69 suites ok, 0 failed
cd core && cargo build -p keepclone-flutter: clean
the collision gate (doc/toolbox.md's perl line):  prints nothing
regenerating moves nothing:                       0 paths
cd mobile/packages/keepclone_core && fvm flutter analyze:  no issues
cd mobile/packages/keepclone_core && fvm flutter test:     16 passed
cd mobile && fvm flutter analyze:                          no issues
env -u KEEPCLONE_CORE_LIB … cd mobile && fvm flutter test: 2 passed
```

`mobile/.fvmrc` was not moved by any of the three generations.

### Where phase 2 starts

Nothing of `mobile/lib/core/` exists. The Dart surface to write against
is the one above: `start` answers a `Stream<CoreEvent>` whose first event
may be an error, `dispatch` is a `Future<Reply>` that throws
`CoreUnavailable`, and the store adapter fills three callbacks that must
**answer** `StoreEntry`/`StoreWrite` rather than throw.

---

## Phase 2 — the Dart seam (done, green)

Commit `4adf3d5`. The whole phase is in, including step 14; step 13's
`mobile/doc/architecture.md` is the one page of it not brought true.

### The surface, as written

```dart
// mobile/lib/core/core_client.dart
abstract interface class CoreClient {
  Stream<CoreEvent> get events;
  Sent send(Command command);
}

final class Sent { final int commandId; final Future<Reply> reply; }
final class CoreRefused implements Exception { final Failure failure; }
final class CoreAnsweredOtherwise implements Exception { ... }

extension CoreCall on CoreClient {          // what every extension is built on
  Future<Reply> answerTo(Command command);  // Reply_Refused -> throw CoreRefused
  Future<T> reading<T>(Command, T? Function(Reply));  // null -> the defect
  Future<void> doing(Command command);      // only Reply_Done will do
}
```

`CoreAnsweredOtherwise` is beyond the plan: `reading` needs a name for
"this command cannot have answered that", which is a defect in `api.rs`
or in the extension, never a state a screen recovers from. Without it the
alternative was a nullable answer on every typed method.

```yaml
mobile/lib/core/core_bindings.dart:  the ONE file naming the package.
    Re-exports everything generated but RustLib and ExternalLibrary, and
    declares `CoreBindings` — the generated free functions as an
    interface, so BridgeCoreClient is testable with no library present —
    plus `loadCoreLibrary(soname)`
mobile/lib/core/bridge_core_client.dart:  mints the id (u32, wrapping),
    `BridgeCoreClient.starting(bindings, databasePath, store)`
mobile/lib/core/core_account.dart:   startSession, phase, serverInfo,
    createAccount, enrol, restoreKeysAndEnrol, openAccount, signOut,
    passphraseIsSet, setPassphrase, removePassphrase, restoreKeys,
    recoveryKit, apiKeys, mintApiKey, revokeApiKey
mobile/lib/core/core_views.dart:     openView, closeView, viewCount,
                                     viewWindow
mobile/lib/core/core_notes.dart:     the list's commands, the labels and
                                     the devices
mobile/lib/core/core_editor.dart:    openNote..attachmentBytes
mobile/lib/core/core_sync.dart:      the passes, the status, the
    schedule, the lifecycle, the held rows, the notices, the settings
mobile/lib/core/core_secrets.dart:   secretOf / plaintextOf, and nothing
                                     else in mobile/lib names either
mobile/lib/core/secure_store_adapter.dart:
    `ShellSecureStore` (the port, an interface) and `SecureStoreAdapter`
    over flutter_secure_storage
mobile/test/support/fake_core_client.dart:
    `commands`, `commandIds`, `raisesNext` (events a send raises before
    it answers), `raise(event)`, `lastCommand`, `close()`
mobile/test/support/core_harness.dart:
    `CoreHarness.pump(tester, build)` — a MaterialApp over the fake
```

### What is not written, and is a later unit's

`Operation` has no sugar of its own: every editor operation reaches the
core through `edit(noteId:, operation:)`, and which operations a keystroke
maps to is `F113`'s. `AttachPicture` likewise is `F116`'s. Nothing in
`api.rs` or the fake has to change for either — that is the point of the
one dispatch.

### The secrets claim, pinned twice, and proved able to fail

```yaml
mobile/test/core/core_secrets_test.dart:
    every Command and every Reply variant that carries a SecretString,
    rendered through toString/hashCode/runtimeType, holds no plaintext.
    The handle is a stub that DOES hold the plaintext, so the assertion
    has something to find
mobile/packages/keepclone_core/test/secrets_test.dart:
    the same, against the real library and a real `secretFromText`, plus
    that `revealSecret` is what gives it back
```

Proved by making the stub's `toString()` answer the plaintext:

```text
Expected: a String that:
Actual: 'Command.enrol(baseUrl: https://notes.test,
         apiKey: correct horse battery staple,
         secret: correct horse battery staple) 78427548 Command_Enrol'
```

### The dependencies, and what each buys

```yaml
flutter_secure_storage ^11.2.0:
  buys:  the keystore behind the core's one port (ADR-0008), already
         written, already the component a Rust-side JNI adapter would
         have had to be, and fillable with a Dart fake on the host
  costs: a platform channel on every store call — two per launch and one
         per rung of the enrolment ladder — and 31 transitive packages,
         of which the desktop ones (win32, xdg_directories) are dead
         weight on an Android-only tree
path_provider ^2.1.6:
  buys:  the directory the account's database file goes in. Android's
         own is not something Dart can name otherwise
  costs: nothing measurable; the client already depends on it
```

Both are carets, which is what `fvm flutter pub add` writes and what the
tree already uses for `flutter_lints` and `checks`; `pubspec.lock` is
committed and is the pin.

### Decisions beyond the plan

```yaml
CoreBindings as an interface:
  the plan has BridgeCoreClient calling the generated functions directly.
  An interface makes the id-minting and the refusal mapping testable with
  no core library, which is the criterion the whole Dart half is held to
the store port is an interface too (ShellSecureStore):
  so `BridgeCoreClient.starting` takes a fake store in a test and the
  keystore on a device
test/support/ belongs to the `core` slice, not to `app`:
  it is the fake of this seam and nothing else
tool/measure/core_version_test.dart imports the seam, not the package:
  the gate line asks for zero package imports under mobile/test and
  mobile/tool, and that file had the only one
```

### The gate after phase 2

```yaml
cd mobile && fvm flutter analyze:                        no issues
cd mobile && fvm dart format --output=none --set-exit-if-changed .:  clean
env -u KEEPCLONE_CORE_LIB sh -c 'cd mobile && fvm flutter test':
                                                         16 passed
cd mobile && fvm flutter test tool/measure:              1 passed
cd mobile/packages/keepclone_core && fvm flutter analyze: no issues
cd mobile/packages/keepclone_core && fvm flutter test:   19 passed
cairn arch check:  no mobile finding; the 10 notices are the core
                   registry's and predate this branch
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l        # 1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool   # 0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l          # 1
grep -rn "frb(sync)" core/bindings/flutter/src | wc -l               # 0
```

`du -sh core/target mobile/build` → 17G, 48M.

### Where phase 3 starts

```yaml
untouched by this executor:
  core/crates/keepclone-core/fixtures/golden-path.json and its replay
  FakeCoreClient reading that fixture (it answers from a closure today)
  mobile/tool/measure beyond the version check: no enrol, no window, no
    keystroke, no second device, no release measurement
  the emulator, the APK, the stale-jniLibs check
  the hot-restart claim on a device
  core/doc/architecture/bindings.md's remaining traps: the actor thread
    owning the runtime, start() being idempotent, this file as a serial
    merge point. The frb traps this task found are already on the page
  mobile/doc/architecture.md: still describes the one-screen shell
  core/doc/slices/bindings-flutter/: actor.rs and secrets.rs are not in
    its file map
  "a field renamed in Rust is a Dart analyzer error naming every call
    site": done once and written into bindings.md — not done
```

---

## Phase 3 — the fixture, the real core, the phone (done, green)

Worktree:
`{keepclone}/keepclone/.claude/worktrees/agent-ac2717f9abc2f9447`.
Continued on `feat/F110-bridge-and-core-client` from `4adf3d5`.

Baseline before the first edit, on a worktree with no `core/target` at
all:

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && cargo test:                                   green, exit 0
cd core && cargo build -p keepclone-flutter:             clean
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
```

The baseline `cargo test` was piped through `tail -80`, so its suite
counts were lost and only the exit code survived. The gate's own run is
below and is the number that counts.

### The fixture is the open account, and enrolment is deliberately not in it

`core/crates/keepclone-core/fixtures/golden-path.json` holds ten steps
over an **already open** account: a view opened, the count, a note made,
the editor taking it, a title and a line typed, the note read back, the
list windowed, and both handles given back.

**Two things kept enrolment out of it.** A `Command::Enrol` carries a
`SecretString`, which arrives in Dart as an opaque handle a shell can
only make by calling `secret_from_text` **into the core library** — and
`fvm flutter test` runs with no library present, so a fake could neither
build one to answer with nor compare one it was sent. And a fixture
carrying an API key is a plaintext secret in a tracked file. So the Rust
replay enrols in its own preamble, against the engine's `FakeServer`,
and the file starts where a screen starts. `tests/enrolment.rs` and
`tests/session.rs` already own the ladder.

A value the core mints is written `$name`. The replay binds one to
whatever the real core answered the first time it meets it and
substitutes it into every later command; the Dart reader uses the name
itself, because on that side nothing but consistency matters. Two holes:
`$view` and `$note`. A third test asserts that the declared holes and
the used holes are the same set, so a typo is a failure rather than a
literal that matches nothing.

**What the replay found, which is the point of having written it:** five
of the ten steps were wrong as first written, and all five were wrong
about events, not about replies.

```yaml
createNote:   raises ViewChanged{0..1, Local} and StatusChanged — and no
              NoteChanged, because the note is new rather than changed
edit (x2):    raises ViewChanged and NoteChanged, and NOT StatusChanged.
              An edit does not move the status; making a note does
edit #2:      answers caret: 4 where the first answers caret: null —
              insertText puts the caret after what it inserted, and
              titleInsert leaves it where the editor had it
```

The matcher does not short-circuit: a step that fails still binds what
it can, so one run reports every wrong step instead of stopping at the
first hole nothing had filled. That was worth the ten extra lines — the
first version stopped at step 3 and cost a whole cycle.

### The fake reads the file, and the harness pumps a probe over it

`mobile/test/support/golden_path.dart` decodes the file into the
generated Dart values. It is hand-written and covers only the variants
the file uses; anything else is an `UnimplementedError` naming the tag,
so growing the fixture fails loudly rather than silently answering
nothing. The generated classes carry no `fromJson` — frb's freezed
output is not `@JsonSerializable` — so there was no decoder to generate.

`FakeCoreClient.replaying()` walks the steps in order, checks that the
command it was sent equals the step's, raises that step's events before
answering, and fails with both commands named when a shell leaves the
path. `mobile/test/core/golden_path_test.dart` pumps a probe widget over
it that drives the whole path and draws the card; the probe lives in the
test file, because `mobile/lib` gets no screen (Boundaries).

### `mobile/tool/measure` against the running stack

`core_bridge_test.dart` drives the slice `U008` drove, over the release
library and the machine-wide stack on `:8080`: `Start`, `Phase`,
`ServerInfo`, `CreateAccount`, `Enrol`, `Open`, a view, a note, a title,
a window, two hundred keystrokes, a pass, device B, a second pass.

Device B is `core/bindings/flutter/examples/second_device.rs` — a
process of its own, because `start()` is a process-global `OnceLock` and
the Dart side cannot be two devices. It speaks the same `Session` and
the same commands, and takes everything from the environment rather than
from arguments, since all of it but the note id is a secret and an
argument list is world-readable.

**The no-reopen claim is `Command::Note`.** A note no session holds is
refused with `NoteNotOpen`, so an answer after device B's edit landed is
the session that was opened before device B existed, still holding it —
and its first span starts with device B's text. Beside it, exactly one
`NoteChanged { Remote }` for that note.

### The keystroke costs eleven milliseconds, and the bridge is not why

`Command::Phase` is timed beside the keystroke because it is the
cheapest command there is — it re-reads nothing — so what it costs is
the round trip alone, and the difference is the core's own work.

```yaml
release library, 200 samples each, over the shared stack:
  Command.phase:   median 133 us, mean 156 us, slowest 880 us
  one keystroke:   median 11291 us, mean 11236 us, slowest 20546 us
```

The bridge is **1.2 %** of a keystroke, and U008's ~130 µs is confirmed
to the microsecond. The other 11 ms is the core: one
`Operation::InsertText` through the document and into the database. Two
earlier runs on the same machine gave medians of 17.7 ms and 15.0 ms, so
the number moves with what else the disk is doing — but never into the
same order as the crossing.

**This is a finding and not a defect this task may fix.** It is inside
`application/**` and the storage crate, both out of bounds here, and it
is listed as a follow-up. What it means for `F113` is that a text field
cannot await the core between keystrokes.

### A second `start()`, on the host

The second test in that file re-starts the core twice more in the same
process and asserts the subscription rather than the phase: events
arrive again, the stream nobody is on any more is closed, and nothing
throws. **It says nothing about the phase on purpose** — one process
holds one session, so `databasePath` is read by the first `start()` of
the process and by no later one. The first draft asserted
`Phase.noAccount` and failed against the session the test above had
already opened; the assertion was wrong, not the code.

### The emulator, and the keystore

AVD `S23_API_36` on `emulator-5554`, the machine-wide stack, the release
library in `jniLibs/` for both shipped ABIs, a release APK of 58.4 MB,
`dev.keepclone.keepclone`. The probe in `main.dart` grew two buttons —
"ask the server" and "enrol here" — which is the minimum that makes the
keystore reachable on a phone; it stays a probe.

Each step, and what it proved:

```yaml
1. install, am start:        draws "no account on this device" — Start and
                             Phase answered from the PACKED RELEASE
                             library. logcat: `rustls verifier init=0`,
                             no exception
2. tap "ask the server":     "api 1, minimum 1" — ServerInfo answered over
                             http://10.0.2.2:8080
3. tap "enrol here":         "enrolled as device 359cc737-…" — an account
                             created and adopted, the ladder writing both
                             secrets through SecureStoreAdapter
4. force-stop, am start:     "enrolled, not open" — A COLD RELAUNCH READ
                             BOTH ENTRIES BACK OUT OF THE REAL KEYSTORE.
                             This is the claim: the phase could not settle
                             there if either read had failed
5. tap "open the account":   "opened, and the first pass said
                             PassOutcome.completed()" — the account open,
                             and a real pass done against the backend
```

What the store holds, names only. `run-as` refuses a release build, so
this needed `adb root`, and `adb unroot` after it:

```text
/data/data/dev.keepclone.keepclone/shared_prefs/FlutterSecureStorage.xml
  <string name="…_keyring">       350 bytes decoded, 38 % printable
  <string name="…_device_token">   71 bytes decoded, 39 % printable
```

Two entries, named exactly `keyring` and `device_token` under
flutter_secure_storage's own prefix — the core's `KEYRING_ENTRY` and
`DEVICE_TOKEN_ENTRY`. Both values are ciphertext: the keyring is a JSON
document and its first decoded bytes are `a9670d7f…`, and no marker of
either plaintext appears in the file. **No value is recorded anywhere.**

Evidence is in this executor's scratchpad, under `f110-emulator/`:
`01-launch-noaccount.png`, `02-serverinfo.png`, `03-enrolled.png`,
`04-cold-relaunch.png`, `05-open.png`, `06-securestore.xml`,
`07-stale-jnilibs.{png,logcat.txt}`, `15-before-restart.png`,
`16-after-restart.{png,logcat.txt}`.

### A stale `jniLibs/` stops the app, verbatim

Made honestly rather than simulated: `git checkout 3e81883 --
core/bindings/flutter/src`, cross-build x86_64 into `jniLibs/`, restore
the sources, rebuild the APK on the library that is now a branch behind.
The hash in `frb_generated.rs` is `788770488` at the base and
`2102784770` on the branch.

```text
E/flutter: Unhandled Exception: Bad state: Content hash on Dart side
(2102784770) is different from Rust side (788770488), indicating
out-of-sync code. This may happen when, for example, the Dart code is
hot-restarted/hot-reloaded without recompiling Rust code.
E/flutter: #2 RustLib.init (package:keepclone_core/…/frb_generated.dart:30)
E/flutter: #3 loadCoreLibrary (package:keepclone/core/core_bindings.dart:70)
E/flutter: #4 main (package:keepclone/main.dart:33)
```

It stops in `main`, before `runApp`, so the app draws nothing rather
than answering on the wrong library. `jniLibs/` was rebuilt correctly
afterwards.

### The hot restart, and the run that lied about it

`flutter run --pid-file=<file>` and `kill -USR2 <pid>` is hot restart
with no terminal to type `R` into, which is how this was driven.

**The first attempt reported a pass that was not one.** The tool printed
"Restarted application in 3,963ms" and then "Lost connection to device",
and the screen still carried the probe's `said` line — state a restart
resets. A restart whose new isolate never draws leaves the engine
showing the last frame, which looks exactly like a restart that worked.
The clean run is the evidence:

```text
Performing hot restart...
Restarted application in 1,200ms.
```

before: "the account is open", and "opened, and the first pass said
PassOutcome.completed()"
after:  "enrolled, not open", with **no** `said` line

The `said` line disappearing is what says the tree was rebuilt, and
"enrolled, not open" is live state read after the restart: a second
`RustLib.init`, a second `start()`, `Command::Start` reading the real
keystore again and `Command::Phase` answering. `adb logcat` over the
whole window: zero `Unhandled Exception`, zero `FATAL`, and no "Should
not initialize flutter_rust_bridge twice" — a hot restart gives Dart a
fresh isolate, so `RustLib`'s static state is fresh with it.

The phase moving `Open` → `Enrolled` is correct and not a regression: a
restarted shell has not opened the account, and `Command::Start` settles
the phase from what the secret store holds.

**`flutter run` failed to attach three times in a row** in between, each
with `Error connecting to the service protocol … Connection refused`
after `Width is zero. 0,0`, while a manual `am start` in the same minute
launched and fully drew the same APK. It came back after `adb shell pm
clear`. Nothing points at this branch — the app is healthy in every
direct launch — and the machine is shared with other Flutter tooling, so
it is recorded here rather than chased.

### A field renamed in Rust is a Dart analyzer error, measured

`Reply::ViewOpened { view_id }` → `opened_view_id` in
`application/messages.rs`, plus the one call site in `application.rs`
that the generator's `cargo expand` needs in order to compile, then
regenerate, then `cd mobile && fvm flutter analyze`: **five errors, and
every call site is among them** — the reader in
`lib/core/core_views.dart`, the value `test/core/core_client_test.dart`
builds, and the fixture decoder. Both directions are named: the getter a
reply is read through, and the named parameter one is constructed with.
The output is on `core/doc/architecture/bindings.md` under the claim it
proves.

Reverted immediately; `git status --porcelain` before and after are
identical, so nothing of it landed and `application/**` is unchanged.
Worth noting what the rename does **not** reach:
`fixtures/golden-path.json` spells the field in JSON, and the Rust
replay is what catches that.

### Decisions beyond the plan

```yaml
device B is an example in the BINDING crate, not in keepclone-core:
  the plan says only "a Rust helper". Putting it under
  core/bindings/flutter/examples/ keeps it inside the crate this task
  owns, rather than adding a third exception to the two the Boundaries
  enumerate inside keepclone-core
Command.phase is timed beside the keystroke:
  the plan asks only for the keystroke. A number with no floor beside it
  cannot answer "is the bridge the cost", which is the question anybody
  reading it will have
the fixture starts at an open account:
  forced, and argued above
the probe gets two buttons:
  the lead asked for the keystore proven on a phone, and an enrolment is
  the only thing that writes to it. Two buttons and one line of text; no
  field, no navigation, no state management
```

### The gate after phase 3

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && cargo clippy --target wasm32-unknown-unknown \
             -p keepclone-wasm -- -D warnings:           clean
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
cd core && cargo test:  70 suites, 777 passed, 0 failed, 34 ignored
cd core && cargo build -p keepclone-flutter: clean
the collision gate (doc/toolbox.md's perl line):  prints nothing
regenerating moves nothing:                       0 paths
cd mobile/packages/keepclone_core && fvm flutter analyze:  no issues
cd mobile/packages/keepclone_core && fvm flutter test:     19 passed
cd mobile && fvm flutter analyze:                          no issues
cd mobile && fvm dart format --output=none --set-exit-if-changed .: clean
cd mobile && fvm flutter test (no KEEPCLONE_CORE_LIB):     20 passed
cd mobile && KEEPCLONE_CORE_LIB=…/release/… fvm flutter test tool/measure:
                                                           3 passed
cairn arch check:  no mobile finding; the same 10 notices the core
                   registry has carried since before this branch
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l        # 1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool   # 0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l          # 1
grep -rn "frb(sync)" core/bindings/flutter/src | wc -l               # 0
history narration in the diff:                                        none
```

The 34 ignored are the live suites, which need a backend of their own
and are not in this gate.

`du -sh core/target mobile/build` → 20G, 1.6G.

Pre-squash tip: 2658156532617cfa6af9d789b82c9ec1ae362eaf (`wip(core): phase 3 of F110`), on top of 4adf3d5.

---

## After the review (done, green)

Accept-with-follow-ups. Five items folded into the same commit, because
each is F110's own claim or a shape five screen units will copy. Tip
before them: `afb5c5158990f11017172057164297c9f3769551`.

### 1. The ordering test could not fail, and now can

`a_command_puts_its_events_on_the_sink_before_it_answers` asserted the
end state, and **both orders leave the same end state**: the recorder is
filled on the actor thread before the test thread wakes, so moving
`answer.send(reply)` above the `for event in events` loop left it green.
The reviewer saw 20/20.

The assertion has to be made **while the event is still in the sink**.
`HeldSink` records the event, says it was entered, and blocks inside
`push` until the test releases it; the command is dispatched from a
thread of its own; and the test asserts that no reply arrives in that
window. While the actor thread is parked in `push` it has not reached
`answer.send`, so a reply there can only mean the reply went first.

Proved by repeating exactly the reviewer's mutation — `answer.send`
moved above the loop — **10 runs, 10 red**:

```text
thread 'actor::tests::a_command_puts_its_events_on_the_sink_before_it_answers'
panicked at bindings/flutter/src/actor.rs:305:13:
the reply arrived while the sink still held the event: Ok(Started)
test result: FAILED. 0 passed; 1 failed; 0 ignored; 6 filtered out
```

Restored, and 10 runs 10 green. `serve()` is byte-identical to what it
was; the diff is the test module only. `push` waits with
`recv_timeout`, not `recv`, so a command that one day raises more events
than the test releases fails visibly instead of wedging the suite.

### 2. The second-start measurement stands on its own

Run alone it failed on "events arrive again", and the assertion under it
— that the old stream is closed — never ran at all. The cause is not the
seam: **`Command::Start` raises a `PhaseChanged` only where the phase
moved**, and a second start over a device that is already where it was
raises nothing. In the file it passed on a phase the test above had
left behind.

So the test arranges the event it waits for: it enrols, which leaves the
phase `Enrolled` and both secrets in its own store, and then starts
again over an **empty** store. The next `Command::Start` finds no
secrets, the phase moves back to `NoAccount`, and that is the event —
on the new stream, exactly one, and nothing more on the old one, which
is closed. It costs one account on the stack per run, which is what the
test above costs too.

**The first fix passed alone and then failed in the file**, the other
way round, with `CoreRefused(Failure.accountAlreadyOpen())`: after the
test above, the process's one session is open, and a `Command::Start`
over an empty store does not put it back to `NoAccount` — so the enrol
the arrangement needs was refused. `Command::SignOut` is the one command
`out_of_phase` lets through in every phase, so the arrangement now signs
out first where the phase is not already `NoAccount`. That is what makes
it independent rather than differently dependent.

```text
alone:       1 passed   (fvm flutter test tool/measure --plain-name '…')
in the file: 3 passed
both run twice, in both orders
```

### 3. A start() that fails no longer leaves an error nobody handles

`start()` has a `Stream` where its `Result` would be, so a core that
could not open its database reports that **as an error on the event
stream**. `BridgeCoreClient` handed that stream on unchanged, and
`PhaseRoute` listens with no `onError` — so a shell drew the refusal
correctly *and* raised an unhandled async error beside it.

Fixed at the seam rather than in the screen, because the alternative is
a rule every one of `F111`–`F116` has to remember:
`BridgeCoreClient` puts a `handleError` in front of the broadcast
stream. Nothing is swallowed — the same verdict is what every command
then throws, carrying the same `kind` and `message` — and
`CoreClient.events` now says in as many words that it carries events,
never an error, and can only close.

Pinned by `a core that will not start leaves no error on the stream` in
`mobile/test/core/core_client_test.dart`, which listens with no
`onError`, as a screen does. Red before the fix:

```text
00:00 +5 -1: a core that will not start leaves no error on the stream [E]
  Instance of 'CoreUnavailable'
  dart:async                             new Stream.error
  test/core/core_client_test.dart 86:17  main.<fn>
```

`core_bindings.dart` and `bindings.md` now both say the same thing about
where the verdict arrives and where it stops.

### 4 and 5. Two claims written down

`mobile/doc/slices/core/core.md` gains a trap beside "A secret is a
handle": **the secrets claim covers `Command` and `Reply` and reaches no
further.** The `SecureStore` port carries its entries as plain `String`,
so `StoreEntry` and `StoreWrite` are freezed classes holding the
plaintext and `StoreEntry.value(value: keyring).toString()` prints the
document that opens every note. Nothing logs, prints or `toString()`s
one.

`bindings.md`'s `start()` trap gains the two edges that are true today
and untested by design: recovering from a dead actor takes **two**
`start()` calls, the first answering `Stopped` and emptying the slot;
and a `send()` racing the very first `start()` answers
`CoreUnavailable { NotStarted }` rather than waiting. No code changed
for either — they are the lead's backlog task.

### The gate after the review

```yaml
cd core && cargo fmt --check:                            clean
cd core && cargo clippy --all-targets -- -D warnings:    clean
cd core && ANDROID_NDK_HOME=… cargo ndk -t x86_64 \
             clippy -p keepclone-flutter -- -D warnings: clean
cd core && cargo test:  70 suites, 777 passed, 0 failed, 34 ignored
cd mobile && fvm flutter analyze:                        no issues
cd mobile && fvm dart format --output=none --set-exit-if-changed .: clean
cd mobile && fvm flutter test:                           21 passed
tool/measure over the release .so, the second-start test alone: 1 passed
tool/measure over the release .so, the whole root:              3 passed
```

The keystroke on that run: `Command.phase` median 204 us, one keystroke
median 17670 us. Both inside the spread the three earlier runs already
showed (11.3-17.7 ms), and the finding is unchanged: the bridge is
about one per cent of a keystroke and the rest is the core's own work.

`du -sh core/target` → 21G.
