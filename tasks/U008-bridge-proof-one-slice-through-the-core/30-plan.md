# Plan

## Analysis

### What crosses the bridge today

`core/bindings/flutter/src/api.rs` (335 lines) is eleven free functions
— `version`, `unlock`, `stretch_passphrase`, the four `aead-1`
primitives, the two key-pair helpers, `settings_id` — and one
`#[frb(opaque)] struct Storage(Mutex<Option<…>>)`. **No `Account`, no
note, no operation, no stream.** Every generated call is asynchronous;
`#[frb(sync)]` appears nowhere in the workspace.

The Dart half is `frontend/packages/keepclone_core/lib/src/rust/`, four
committed files behind the barrel `lib/keepclone_core.dart`, which
re-exports `ExternalLibrary` so one import is enough. The package is a
plain Flutter package, not a plugin: no `linux/`, no CMake, no native
asset hook. Nothing bundles the `.so`; `test/crypto_vectors_test.dart`
opens it by path through `ExternalLibrary.open`, `KEEPCLONE_CORE_LIB`
overriding the default `../../../core/target/debug/libkeepclone_flutter.so`,
and fails rather than skips when it is absent.

### What the facade already gives a shell

`core/crates/keepclone-core/src/`:

```yaml
Account<H: Http = NativeHttp, C: Clock = SystemClock>:
  open(storage, keyring_json, server)                # the real ports
  open_with(storage, keyring_json, server, http, clock)
  synchronous:  create_note, notes, note, open_note, close_note,
                edit_note(id, NoteOperation) -> Edit, note_anchor,
                note_resolve, labels + 10 more, settings_*, status
  asynchronous: bootstrap, sync_pass, flush_on_exit    # and only these
```

`Account::notes()` answers **every** note, trashed and archived
included, in id order — "what a list shows and how it sorts is the
shell's" (`account/notes.rs:204`). There is no window, no card, no
projection. A remote edit reaches an open note through the private
`refresh_open_notes()`, which each pass calls and which **returns
nothing**: a sweep for watch channels, broadcast, `StreamSink`,
callbacks and observers across `core/crates`, `core/bindings` and
`core/playground` found **no change-notification mechanism of any
kind**. The model is strictly pull.

Three shapes in the facade's types refuse to cross frb as they are, and
each is the reason the spike writes its own DTOs rather than re-exporting:

```yaml
NoteOperation:  27 variants, six carrying std::ops::Range<usize>
Note:           BTreeMap<MetaKey, MetaValue>, BTreeSet<String>
RichText:       spans is a private field; only `spans()` reads it
```

`Line { text: RichText, heading, checked, key: Option<u64>,
parent: Option<u64>, rank: Option<String> }`, `Span { text, marks }`,
`Marks { bold, italic, underline }` — that is the styled-span surface
the write-up has to show reaching Dart as fields.

### The second device, without a server

`core/crates/keepclone-core/tests/account_sync.rs` already does exactly
what this slice needs, and reaches the engine's fakes by path rather
than by copying:

```rust
#[path = "../../keepclone-sync/tests/support/mod.rs"]
mod support;
type Shell = Account<FakeServer, ManualClock>;
// one FakeServer + one ManualClock + one Keyring, cloned into N shells,
// each over its own `:memory:` database; support::block_on drives the
// passes with a noop waker — no tokio, no network, no enrolment.
```

`FakeServer` is `Rc<RefCell<State>>` and therefore `!Send`. That single
fact decides the Rust shape of the spike (below). `Keyring::generate()`
is `keepclone-crypto`'s, so the spike crate carries path deps on
crypto, document, storage and sync as well as the facade — throwaway,
and the reason it is not a change to the shipped binding crate.

### The traps that bind this work

From `cairn context core/bindings/flutter/src/api.rs` and
`core/doc/architecture/{bindings,sync}.md`:

```yaml
opaque_must_be_Sync:  an #[frb(opaque)] type is shared behind a lock
                      that needs Sync; rusqlite's Connection is not
enum_with_fields:     frb turns it into freezed classes and refuses to
                      generate without freezed in the package's dev deps
loader_path:          RustLib.kDefaultExternalLibraryLoaderConfig points
                      at a crate-local target dir a workspace never
                      writes; open the .so by path instead
three_sided_pin:      flutter_rust_bridge = 2.13.0 exactly on the
                      generator, the crate and the pub package; the
                      library refuses to start when the halves differ
tokio_runtime:        awaiting Account::sync_pass outside a tokio
                      runtime panics "there is no reactor running";
                      the engine itself needs none
guard:                cairn guard bash denies flutter/dart without fvm,
                      and fvm outside frontend/
```

### Where code may sit without moving a registry

`doc/architecture/slices/schema.yml` fixes the scanned roots:
`frontend/lib`, `frontend/test`, `backend/src/{main,test}`,
`core/crates`, `core/bindings`, `core/playground`,
`frontend/packages/keepclone_core/{lib,test}`. Anything else is
invisible to `cairn arch check`. `core/Cargo.toml` members are
`["crates/*", "bindings/*", "playground"]`, so a crate under
`core/bindings/` becomes a member automatically **and** lands inside a
scanned root; a crate under `core/spike/` needs one `members` line and
lands outside every root. The Flutter side is the same story:
`frontend/` and `frontend/packages/keepclone_core/` are separate pub
roots with no melos and no pub workspace, so a third pub root under
`frontend/` is reached by neither `cd frontend && fvm flutter analyze`
nor `fvm flutter test`.

---

## Choices taken here, each open to veto

The maintainer was away during preparation, so every fork below was
settled with the sensible default rather than asked. Each is a line the
executor follows unless the maintainer says otherwise; none is a design
the write-up may quietly redraw.

| # | Taken | Why, and what it costs |
|---|---|---|
| 1 | **The second device is two `Account`s over one `FakeServer`.** No backend, no enrolment, no network. | It is the shape `account_sync.rs` already proves, and it keeps the spike to one process. Cost: the reqwest path is not exercised by default — choice 5 covers that. |
| 2 | **The Rust half is a new throwaway crate `core/spike/bridge/`**, one line added to `core/Cargo.toml` `members`, with path deps on the facade *and* on crypto/document/storage/sync, reaching the fakes with `#[path = "../../crates/keepclone-sync/tests/support/mod.rs"]`. | `core/bindings/*` is a scanned slice root and an auto-member; `core/spike/` is neither, so no registry entry is written for something that will be deleted. The shipped `keepclone-flutter` crate is not touched at all. |
| 3 | **Nothing opaque crosses. State lives on one actor thread.** `api.rs` in the spike crate is free functions over ids and plain data plus one `StreamSink<CoreEvent>`; a `static OnceLock<Sender<Command>>` fronts a dedicated `std::thread` that owns both `Account<FakeServer, ManualClock>`s, with replies over a oneshot channel. | `FakeServer` is `!Send`, so it cannot live behind an `#[frb(opaque)]` handle; and the message-shaped rule (ADR-0038 r5, design note fork 2) wants ids rather than a handle per object anyway. That the `Sync` trap never fires is itself a finding for the write-up. |
| 4 | **The actor thread owns a current-thread tokio runtime** and every pass is `runtime.block_on(account.sync_pass())`. | It is the shape `NativeHttp` needs, proven on the thread that will hold it. |
| 5 | **The reqwest proof is one optional step**: one `sync_pass` over `NativeHttp` against a backend of your own, to show the runtime really satisfies the reactor. If no stack can be brought up, the answer is recorded as argued, not proven, and handed to the gate. | Enrolment does not exist in the facade; borrowing `tests/live_support/` for it is real work for one assertion. |
| 6 | **The Flutter app is `frontend/spike_bridge/`** — its own pub root, generated Dart into `lib/src/rust/`, its own `linux/` runner from `fvm flutter create --platforms=linux`. | Under `frontend/` so `cairn guard bash` lets `fvm` run; outside `frontend/lib` and outside every slice root, so neither the analyzer nor the registry sees it. |
| 7 | **The freezed question is decided by writing the event enum twice**, in two commits on the branch — once as a Rust enum with fields (freezed in the spike app's dev deps), once as a struct with a `kind` and nullable fields — and comparing the cubit's `switch` at the call site. | It is the only evidence that settles "judged on what the Dart reads like". The shipped package's pubspec is not touched either way; the decision is the gate's. |
| 8 | **The write-up is one design note**, `doc/design-notes/<YYYY-MM-DD>-working-over-the-bridge.md`, dated the day it is written, indexed in `doc/design-notes/00-RULES.md`, carrying all five deliverables. | The "how you work here" page's real subject is the shell tree, and `mobile/` does not exist; a design note is what thinking that has not settled is for, it ends in an Outcome naming decisions and tasks, and design notes are excluded from trap scanning so nothing is declared a trap before the gate decides it. When unit 4 lands, that section becomes `mobile/`'s own architecture page. |
| 9 | **One exception to 8:** a fact about `flutter_rust_bridge` that is true of the *shipped* binding today may be written as a trap on `core/doc/architecture/bindings.md`, binding paths that exist. A fact about the spike crate may not. | The documentation rule says a surprise goes where its subject already has a page; a trap bound to `core/spike/**` would bind a glob matching nothing after the branch dies. |
| 10 | **The list is windowed in the spike crate, not in the facade.** `notes()` is sorted and sliced behind the actor thread and answered as a window of cards. | The facade is not edited (Boundaries); what unit 2 should build instead is the write-up's proposal. |

---

## Implementation Strategy

### The shape, drawn

```text
CD  the spike, one process                    (║ = thread boundary)

 frontend/spike_bridge/ (Flutter, Linux)      core/spike/bridge/
 ┌────────────────────────────────┐           ┌──────────────────────────┐
 │ widget  ── StreamBuilder       │           │ api.rs                   │
 │   │                            │           │  free fns over ids +     │
 │ cubit (view state only:        │           │  plain data; one         │
 │   selection, scroll, the       │   frb     │  StreamSink<CoreEvent>   │
 │   TextEditingController)       │ ┄┄┄┄┄┄┄▶  │            │             │
 │   │                            │  2.13.0   │  OnceLock<Sender<Cmd>>   │
 │ CoreClient  (hand-written      │           │            ║             │
 │   Dart interface)              │           │  actor thread:           │
 │   ├── BridgeCoreClient ────────┼──────────▶│   tokio current_thread   │
 │   └── FakeCoreClient  ◀── the  │           │   Account A ─┐           │
 │         widget test's only     │           │   Account B ─┴ FakeServer│
 │         dependency             │           │   (Rc, !Send: hence the  │
 └────────────────────────────────┘           │    thread)               │
                                              └──────────────────────────┘
```

The vertical slice is: **B types → A's open editor shows it**, with no
reopen, through one `CoreEvent` on the sink.

### The messages

`api.rs` in the spike crate exposes nothing but these, all plain data:

```yaml
start(database_dir: String, sink: StreamSink<CoreEvent>)
open_view(sort: SortDto, filter: FilterDto) -> String        # a view id
view_count(view_id: String) -> u32
view_window(view_id: String, offset: u32, count: u32) -> Vec<CardDto>
open_note(note_id: String)
close_note(note_id: String)
note(note_id: String) -> NoteDto                              # lines, spans, marks
edit(note_id: String, operation: OperationDto) -> EditDto
sync_pass(device: DeviceDto) -> PassOutcomeDto
type_on_second_device(note_id: String, at: u32, text: String) # the spike's device B
```

`CoreEvent` — the one enum, and the thing choice 7 writes twice:

```yaml
ViewChanged  { view_id, from, to }     # a range of a projection moved
NoteChanged  { note_id }               # an open note's content moved
StatusChanged{ }                       # the two-axis status moved
```

`CardDto`, `NoteDto`, `LineDto`, `SpanDto`, `MarksDto`, `OperationDto`,
`EditDto` are the spike's own mirrors of the facade's types, because
`Range`, `BTreeMap`, `BTreeSet` and `RichText`'s private field do not
cross. Positions stay Unicode scalar values, as `NoteOperation` names
them; whether the text field needs UTF-16 is U009's, not this task's.

### What is measured, and how the claims are stated

Each measurement is a claim the write-up has to answer with a number,
not a recipe to follow:

```yaml
keystroke:
  claim: the per-operation round trip is small enough that a text field
         can be driven from the core, or it is not
  readings: the generator's default asynchronous call; the same call
            #[frb(sync)]; and the same operation timed inside Rust, so
            bridge overhead is told apart from edit_note's whole-document
            write to storage
  conditions: debug and release .so, both reported, on the Linux host
iteration:
  claim: a Rust change costs a rebuild and a restart, and here is what
         each of the three kinds costs
  readings: a Dart-only change (hot reload); a Rust change that does not
            move api.rs (cargo build + restart); a change to api.rs
            (regenerate + build + restart)
runner:
  claim: a linux/ runner in the shell's tree earns its keep, or does not
  readings: what `fvm flutter run -d linux` costs on this app against
            what the same change would cost through cargo-ndk on a
            device (U007's number where it has one, named as borrowed)
```

### Rejected on the way

```yaml
an #[frb(opaque)] Account handle:
  the FakeServer inside it is !Send, the Sync trap refuses it, and a
  handle per object is the thing the message-shaped rule forbids
adding the spike to core/bindings/flutter:
  a cfg'd second surface inside the one file the generator reads, in a
  crate whose generated halves are committed and gated as a no-op
copying fake_server.rs into the spike:
  account_sync.rs already reaches it by #[path]; a copy drifts
changing the facade to re-export Http or to window notes():
  the facade is the gate's to reshape, on this spike's proposal
frontend/linux as the window:
  frontend/ is a read-only reference and its ephemeral CMake config is
  stale at Flutter 3.32.0 while .fvmrc pins 3.41.9; a fresh runner in
  the spike's own pub root answers the same question without touching it
```

---

## Files to Modify

Everything here lives on the throwaway branch unless the last two rows
say otherwise.

| Path | Why it changes |
|---|---|
| `core/Cargo.toml` | one `members` line for `spike/bridge` |
| `core/spike/bridge/Cargo.toml` | new: frb `=2.13.0`, the five core path deps, its own `[lints]` table as the Flutter binding crate carries one |
| `core/spike/bridge/src/lib.rs` | new: `mod api`, the one `allow` on the generated module |
| `core/spike/bridge/src/api.rs` | new: the messages above, the DTOs, `CoreEvent` |
| `core/spike/bridge/src/actor.rs` | new: the thread, the runtime, the two accounts, the fakes by `#[path]`, the projection |
| `core/spike/bridge/src/frb_generated.rs` | generated |
| `frontend/spike_bridge/pubspec.yaml` | new app: `flutter_rust_bridge: 2.13.0` (no caret), `flutter_bloc`, `checks`; `freezed` + `build_runner` only in the enum-with-fields reading |
| `frontend/spike_bridge/flutter_rust_bridge.yaml` | new: `rust_root` at the spike crate, `dart_output: lib/src/rust` |
| `frontend/spike_bridge/lib/src/rust/*.dart` | generated |
| `frontend/spike_bridge/lib/core_client.dart` | new: the hand-written interface — the one file naming the generated bindings |
| `frontend/spike_bridge/lib/bridge_core_client.dart` | new: the adapter over `RustLib` + `ExternalLibrary.open` |
| `frontend/spike_bridge/lib/notes_list_cubit.dart`, `note_editor_cubit.dart` | new: view state only |
| `frontend/spike_bridge/lib/main.dart`, `notes_list.dart`, `note_editor.dart` | new: the window, the list, the editor |
| `frontend/spike_bridge/linux/**` | generated by `fvm flutter create --platforms=linux` |
| `frontend/spike_bridge/test/note_editor_test.dart` | new: the one widget test, over `FakeCoreClient` declared in the same file |
| `frontend/spike_bridge/tool/measure.dart` (or a `bin/`) | new: the keystroke timing harness |
| **`doc/design-notes/<date>-working-over-the-bridge.md`** | **returns to `main`**: the whole write-up |
| **`doc/design-notes/00-RULES.md`** | **returns to `main`**: one index entry for it |
| `core/doc/architecture/bindings.md` | **returns to `main`, only if** choice 9's condition is met |

---

## Task Checklist

1. Establish the baseline: run the done gate's mechanical lines on a
   clean tree and record what each answers today, before the first edit.
2. Cut the throwaway branch and the worktree; confirm `roady roadmap
   status` shows it and that nothing here touches `main`.
3. Stand up `core/spike/bridge/` with the actor thread, the two accounts
   over one `FakeServer`, and a Rust test proving B's edit reaches A's
   open session after a pass — the slice's claim, before any Dart.
4. Write `api.rs`: the messages, the DTOs including `LineDto`/`SpanDto`/
   `MarksDto`, and `CoreEvent` in its struct-with-`kind` reading first.
5. Build the host `.so` and generate the Dart half into
   `frontend/spike_bridge/lib/src/rust/`; confirm the shipped binding's
   five committed files did not move.
6. Create the Flutter app with its Linux runner; wire
   `ExternalLibrary.open` by path with `KEEPCLONE_CORE_LIB` as the
   override, never the generated default loader config.
7. Write `CoreClient`, `BridgeCoreClient` and the two cubits; nothing
   above `CoreClient` may name a generated type.
8. Draw the list from `view_window` and the editor from `note`, and make
   B's edit land in A's open editor through the sink with no reopen.
9. Write the one widget test over a hand-written `FakeCoreClient` in the
   test file, and prove it reaches no generated binding.
10. Measure the keystroke round trip in the three readings, debug and
    release, and record the numbers.
11. Measure the three kinds of iteration — Dart-only, Rust-not-`api.rs`,
    `api.rs` — median of three each, and form the `linux/` verdict.
12. Write `CoreEvent` the second way, as a Rust enum with fields with
    `freezed` in the spike app's dev deps, and keep both call sites side
    by side long enough to compare the cubit's `switch`.
13. Optional (choice 5): one `sync_pass` over `NativeHttp` against a
    backend of your own, to show the runtime satisfies the reactor; if
    no stack, record the answer as argued and say so.
14. Draft the proposed application API as messages — the view, the
    window, the card, the commands, the one event enum — as what unit 2
    builds, and say what it costs the browser.
15. Write the design note: the "how you work here" walk-through with
    real excerpts, the measurements, the five answers, the API proposal,
    the proposed wording of F100's acceptance criteria, and the verdict
    on ADR-0038 r4. Add its index entry.
16. Decide whether choice 9's condition is met; if so, add the trap to
    `core/doc/architecture/bindings.md` and nowhere else.
17. Run the done gate on the branch, then on the write-up-only commit
    prepared for `main`.
18. Write `50-result.md`: the numbers, what is ready to keep, what the
    gate still has to decide, and the two proposed commit messages.

---

## Boundaries

- **`core/bindings/flutter/src/api.rs` and the five committed generated
  files do not change.** The shipped binding stays byte-identical; the
  regeneration no-op line in the gate is what proves it.
- **`frontend/packages/keepclone_core/pubspec.yaml` gains no `freezed`
  and no `build_runner`**, whatever the spike concludes. The trap on
  `bindings.md` stands until the gate revises it; the spike proposes.
- **Nothing under `core/crates/**` is edited.** Not `Account`, not the
  facade's re-exports, not `notes()`. Everything the spike needs it
  takes by `#[path]` include and its own path dependencies. A facade
  change the spike wants is a line in the proposal, not a diff.
- **No Dart under `frontend/lib/**` or `frontend/test/**`**, and no edit
  to `frontend/pubspec.yaml`, `frontend/linux/**`, `frontend/build.yaml`
  or `frontend/doc/slices/**`. `frontend/doc/slices/README.md` records
  that the client's registry was turned on over a clean tree with no
  baseline; spike code there would be the first finding.
- **`mobile/` is not created.** That tree is unit 1's and after the gate.
- **No ADR is written or revised, and F100's description is not edited.**
  The wording of F100's criteria, the TLS route, ADR-0039 r12 and any
  revision of ADR-0038 r4 are the gate's; this task hands it a proposal.
- **No trap binds a path under `core/spike/**` or
  `frontend/spike_bridge/**`.** A glob matching nothing tracked is a
  finding, and after the branch dies both match nothing.
- **The root `docker compose up --build` is not run.** It is machine-wide
  and rebuilding it replaces every worktree's; step 13 uses a project of
  its own (`backend/README.md`, "A stack of your own").
- **No `git push`, and no commit on `main`.** The write-up commit is
  prepared and proposed, as `CLAUDE.md` requires.
- **`fvm` is how Flutter runs, and only from inside `frontend/`.**
  `cairn guard bash` refuses otherwise, and doubt is a refusal.
- **`flutter_rust_bridge` stays at `2.13.0` exactly on all three sides**
  of the spike's own pair, as on the shipped one. A caret anywhere is a
  run-time failure the analyzer cannot see.

---

## Definition of done

Run on the throwaway branch, from the repository root:

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test                                         # green, the
                                                              # spike crate's
                                                              # slice test among them
cd core && cargo build -p keepclone-bridge-spike              # the host .so
cd frontend/spike_bridge && fvm flutter analyze               # no issues
cd frontend/spike_bridge && fvm flutter test                  # green
```

Narrow lines, each about this change and nothing else:

```sh
# the one widget test reaches no generated binding and no core
grep -rln "src/rust/\|RustLib\|ExternalLibrary" frontend/spike_bridge/test/ \
  | wc -l                                                     # 0

# exactly one hand-written Dart file names the generated bindings
grep -rln "src/rust/" frontend/spike_bridge/lib/ \
  --exclude-dir=rust | wc -l                                  # 1

# the shipped binding did not move
cd frontend/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       frontend/packages/keepclone_core | grep -v '^??' | wc -l   # 0

# the spike's own generated pair is committed and regenerates to itself
cd frontend/spike_bridge && flutter_rust_bridge_codegen generate \
  && git -C ../.. status --porcelain core/spike frontend/spike_bridge \
       | grep -v '^??' | wc -l                                # 0

# the pin holds on all three sides of the spike's pair
grep -n 'flutter_rust_bridge = "=2.13.0"' core/spike/bridge/Cargo.toml
grep -n 'flutter_rust_bridge: 2.13.0'  frontend/spike_bridge/pubspec.yaml
flutter_rust_bridge_codegen --version                         # 2.13.0

# no facade or shipped-binding edit slipped in
git diff --name-only main...HEAD -- core/crates core/bindings \
  frontend/lib frontend/test frontend/packages | wc -l        # 0
```

Run on the commit prepared for `main`, which carries the write-up and
nothing else:

```sh
cairn adr check                                               # clean
cairn arch check 2>&1 | grep -o "^[0-9]* findings"            # 10 findings,
                                                              # the same notices
                                                              # the baseline had
grep -c "working-over-the-bridge" doc/design-notes/00-RULES.md      # 1
grep -c "^trap:" doc/design-notes/*-working-over-the-bridge.md      # 0
git diff --name-only main...HEAD | grep -v '^doc/design-notes/' \
  | grep -v '^core/doc/architecture/bindings.md$' | wc -l     # 0
```

Not mechanical, and read rather than run: that the write-up answers all
five questions with evidence, that its "how you work here" walk-through
quotes real files from the slice, that the API proposal is plain data
with ids and one event enum, and that the `freezed` recommendation shows
both readings of the same call site.

---

## Risks

| What could go wrong | What would show it |
|---|---|
| The generator refuses a `StreamSink` in a crate outside `core/bindings/`, or writes a loader stem the app cannot find. | `flutter_rust_bridge_codegen generate` fails, or the app starts and the first call hangs. Fall back to a crate under `core/bindings/` **plus** a slice entry on the branch — the registry cost is two files, and the branch is thrown away. |
| `#[frb(sync)]` cannot reach state that lives on the actor thread without blocking the UI thread on a channel round trip, so the "sync" reading measures the channel rather than the bridge. | The three readings in the keystroke measurement disagree by more than the bridge could explain. The write-up must then say the message-shaped design is what makes `#[frb(sync)]` unattractive, which is an answer, not a failure. |
| `edit_note` writes the whole document to storage on every operation (`account/notes.rs:252`), so the keystroke number is storage, not bridge. | The in-Rust reading is close to the bridge reading. That is the point of taking three readings; report it as the core's number and name it for unit 2. |
| The stale local Flutter state bites: `frontend/.fvm/` still holds the fvm 3 layout at 3.32.0 while `.fvmrc` pins 3.41.9, and `frontend/build/` and `frontend/linux/flutter/ephemeral/` were produced with 3.32.0. | The first Linux build fails or re-resolves for minutes. The spike's own pub root gets its own ephemeral config; do not repair `frontend/`'s (Boundaries). |
| The debug `.so` is around 150 MB; startup and the measurements are dominated by it. | Debug and release numbers differ by an order of magnitude. Both are reported, which is why the plan asks for both. |
| The two readings of `CoreEvent` (choice 7) drag `build_runner` into the spike app and make the iteration measurements incomparable between them. | The measured rebuild times move between step 11 and step 12. Take the iteration numbers in step 11, before `freezed` enters, and note what `build_runner` adds separately. |
| The workspace lints deny `unwrap_used` and `expect_used`, and the sync crate's test support the spike includes by `#[path]` uses both freely, so `clippy --all-targets -- -D warnings` fails on borrowed code. | The first clippy run names `support/mod.rs`. The spike crate carries its own `[lints]` table rather than `workspace = true`, as `keepclone-flutter` already does for the generated module, and allows both on the included module alone — never on the hand-written lines. |
| Choice 5's optional step turns into an afternoon of enrolment code. | It is optional by construction; time-box it and record the answer as argued. |
| The write-up grows into the shell's architecture page and starts describing a tree that does not exist. | It says "when unit 4 lands" more than twice. It is a design note: it argues and proposes, and unit 4 writes `mobile/`'s page. |
