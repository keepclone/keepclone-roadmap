# Plan

Nothing has shipped: no users, no production data, no compatibility to
keep. Records already carrying accumulated peers need no upgrade path.
Where breaking a signature is simpler than preserving one, break it.

# Analysis

## What the code does today

`LoroDoc::new()` draws a random peer id. Neither document type ever sets
one in production, so **every load that writes is a new peer**:

```
core/crates/keepclone-document/src/loro/map_record.rs:46   impl Default for MapRecord
core/crates/keepclone-document/src/loro/map_record.rs:56   MapRecord::new()      random peer
core/crates/keepclone-document/src/loro/map_record.rs:68   MapRecord::set_peer   test affordance
core/crates/keepclone-document/src/loro/document.rs:49     LoroDocument::new(at) random peer
core/crates/keepclone-document/src/loro/document.rs:65     LoroDocument::blank() random peer
core/crates/keepclone-document/src/loro/document.rs:82     set_peer              test affordance
```

`set_peer` has two in-crate callers and both carry an **existing** peer
across a reopen — `map_record.rs:138` (`cut`) and `map_record.rs:153`
(`rebuild`); `document.rs:126` (`reopened_as_self`) does the same through
`doc.set_peer_id` directly. None of them chooses a peer.

The load path that matters is not `new()` but `from_local`, which is a
trait method with no receiver:

```
core/crates/keepclone-document/src/document.rs:252  Document::from_checkpoint(bytes)
core/crates/keepclone-document/src/document.rs:279  Document::from_local(bytes)
core/crates/keepclone-document/src/document.rs:318  SyncSurface::from_checkpoint(bytes)
core/crates/keepclone-document/src/document.rs:338  SyncSurface::from_local(bytes)
```

`from_local` opens a **blank** document and imports — on a fresh random
peer. Every production read goes through it:
`keepclone-sync/src/records.rs:43` (`RecordDocument::from_local`),
`compact.rs:37`, `account_records.rs:128,136,227`, `fork.rs:70`. So the
version vector grows once per open-and-write, exactly as measured.

Production sites that construct rather than load:

```
keepclone-sync/src/records.rs:37-38   RecordDocument::blank(record_type)
keepclone-sync/src/records.rs:216     empty_version(record_type)
keepclone-sync/src/fork.rs:36         LoroDocument::blank()
keepclone-core/src/account/notes.rs:192   LoroDocument::new(now)
keepclone-core/src/account/labels.rs:208  Labels::over(MapRecord::new())
keepclone-core/src/account.rs:146,210     read_map(..).unwrap_or_default()
keepclone-core/src/account/labels.rs:252  read_map(..).unwrap_or_default()
playground/src/lib.rs:126,127,144         seed() and Pane::new
```

`unwrap_or_default()` is a construction site: `Default for MapRecord` is
`MapRecord::new()`.

## What material already exists

| Input | Where it lives | Scope | Stability |
| --- | --- | --- | --- |
| `id_key` | the keyring (`doc/encryption.md`, "The keyring") | per account | generated once, **never rotates** |
| `device_id` | `frontend/lib/main.dart:138` `_loadOrCreateDeviceId`, a v4 UUID in the key-value table | per installation | in `deviceScopedKeys`, so `clearAccountData` keeps it across sign-out and account switch |

Nothing else per-device exists that is durable: a device token is
revocable, and the device name is user-editable and deliberately removable
(B037).

`keepclone-crypto` already has the machinery — `hkdf_sha256(ikm, salt,
info, length)` at `crates/keepclone-crypto/src/kdf.rs:68`, and
`record_ids.rs` is the precedent for a value derived from `id_key` and
never stored.

## Loro's accepted peer-id range, confirmed

Confirmed by reading the pinned source, not by assumption:

- `core/crates/keepclone-document/Cargo.toml:17` pins `loro = "=1.16.0"`;
  `core/Cargo.lock` resolves `loro`, `loro-common` and `loro-internal` all
  at `1.16.0`.
- `loro-common-1.16.0/src/lib.rs:30` — `pub type PeerID = u64;`
- `loro-internal-1.16.0/src/loro.rs:209-212` — `set_peer_id` rejects
  exactly one value: `if peer == PeerID::MAX { return
  Err(LoroError::InvalidPeerID); }`. A grep for `InvalidPeerID` across
  `loro`, `loro-common` and `loro-internal` at 1.16.0 finds that one
  construction site and no other.
- `loro-internal-1.16.0/src/loro.rs:247-253` — `renew_peer_id` draws
  `DefaultRandom.next_u64()` and re-draws only on `PeerID::MAX`, so Loro's
  own random peers already span the whole range below it.
- Loro's own doctests set `0`, `1`, `42`, `100` (`loro-1.16.0/src/lib.rs`
  lines 802, 1131-1132, 1569, 1589), so there is no low reserved band.

**Accepted range: `0 ..= u64::MAX - 1`.** The executor re-pins this with a
test, so a crate bump that narrows the range fails here rather than in the
field.

# Implementation Strategy

## The derivation

```
device_peer_id(id_key, device_id) =
    u64::from_be_bytes(HKDF-SHA256(
        ikm  = id_key,
        salt = None,
        info = b"peer-id:" || device_id.as_bytes(),
        len  = 8)[0..8])
    & (u64::MAX >> 1)
```

Why each part:

- **`id_key` as the IKM** makes it per account. Two accounts on one
  installation share `device_id` but not `id_key`, and HKDF's outputs
  under independent keys are uncorrelated, so nothing links the two peers.
  It is the same input record ids derive from, and it never rotates, so
  the peer is stable for the life of the account on this device.
- **`device_id` in `info`** makes it per device. It is the textbook HKDF
  position for a non-secret context label, and it matches `record_ids.rs`,
  which passes `None` for the salt because there is nowhere a later device
  could read one back from.
- **`"peer-id:"` prefix** domain-separates it from `settings_id`'s
  `"settings"`, so the two derivations can never collide as the info
  vocabulary grows.
- **`& (u64::MAX >> 1)`** makes `u64::MAX` — the one value loro refuses —
  unrepresentable rather than handled by a branch no test can reach. It
  spends one bit of sixty-four, which costs nothing: only a holder of both
  the keys and the data ever sees a peer id, and that reader already knows
  which app wrote it.

**Nothing is stored.** The value is recomputed at every `Account::open`
from two inputs the device already holds. No new table, no migration, and
a second client in another language can reproduce it from this paragraph.

Rejected: a random 8-byte peer stored per account in the core's SQLite. It
needs a schema migration, invents material beside material that already
exists, and cannot be recomputed by anything that reads the keyring.

Rejected: deriving from the device token or the device name. A token is
revoked and reissued; a name is user-editable and B037 made it removable.
Neither is stable for the life of the enrolment.

## Where the derivation lives

`core/crates/keepclone-crypto/src/peer_ids.rs`, beside `record_ids.rs`:

```rust
pub fn device_peer_id(id_key: &[u8], device_id: &str)
    -> Result<u64, KdfFailure>
```

It gets **no conformance vector**, and that is the one place this crate
departs from "function for function the Dart `CryptoSuite`". The vectors
hold the two implementations equal for what both implement; a peer id
exists only where Loro does, which is the Rust core alone, so a vector
would oblige a Dart implementation with no caller. `crypto.md` says so in
the exact words given below, and the slice title says it too.

## How the peer reaches every construction site

One value, derived once, threaded down. Nothing derives it twice and no
type derives it for itself.

```
Account::open(storage, keyring_json, device_id, server)
  └─ decode keyring
  └─ peer = device_peer_id(&keyring.id_key, device_id)
  └─ SyncEngine::new(storage, keyring, peer, config, http, clock)
       └─ pub(crate) peer: u64
            └─ RecordDocument::blank(peer, record_type)
            └─ RecordDocument::from_local(peer, record_type, bytes)
            └─ merge_edit(.., peer, ..)      (free fn: peer as a parameter)
            └─ fork.rs, compact.rs, account_records.rs
  └─ Account { peer, .. }
       └─ LoroDocument::new(peer, at)          notes.rs
       └─ MapRecord::new(peer)                 labels.rs, the three
                                               unwrap_or_default sites
```

`Account` keeps `peer: u64` of its own because `SyncEngine::keyring` is
`pub(crate)` to `keepclone-sync` and the facade cannot read `id_key` back
out of the engine. Deriving once in `open_with` and storing the `u64` in
both places is simpler than adding an accessor, and it keeps one
derivation call in the tree.

`Account::open` takes `device_id: &str` rather than a ready-made `peer:
u64`, so a shell cannot invent one and the derivation stays inside the
core with the trap on it.

`set_keyring` does **not** touch the peer: it repairs an account with that
same account's keyring, so `id_key` is unchanged by construction.

## The constructor parameter, and what it removes

```rust
MapRecord::new(peer: u64) -> Self
LoroDocument::new(peer: u64, at: Timestamp) -> Self
LoroDocument::blank(peer: u64) -> Self
Document::from_checkpoint(peer: u64, bytes: &[u8]) -> Result<Self, _>
Document::from_local(peer: u64, bytes: &[u8]) -> Result<Self, _>
SyncSurface::from_checkpoint(peer: u64, bytes: &[u8]) -> Result<Self, _>
SyncSurface::from_local(peer: u64, bytes: &[u8]) -> Result<Self, _>
```

Gone with it:

- `MapRecord::set_peer` and `LoroDocument::set_peer`. Their two in-crate
  callers (`cut`, `rebuild`) construct on `self.doc.peer_id()` instead,
  which is the same device and now provably unchanged.
- `impl Default for MapRecord`. There is no default peer, so the three
  `unwrap_or_default()` sites become `unwrap_or_else(|| MapRecord::new(peer))`.
- The explicit `set_peer_id` + `undo_manager` rebuild inside
  `reopened_as_self` (`document.rs:126-128`): `Self::blank(self.doc.peer_id())`
  already builds the manager and the peer never moves afterwards.
  `undo_manager` is then called from `around()` alone, which is what makes
  the `add_exclude_origin_prefix` registration a one-time thing.

**A test passes the peer it wants, like every other caller.** The test
affordance stops being special, which is the shape the maintainer asked
for.

## The limit the tests could not see, and the proof

The growth is invisible to the suite today because every test builds its
documents directly and `keepclone-sync/tests/support/mod.rs:232`'s
`Device` harness never fixes a peer, so each document it makes gets a
random one and no assertion could ever fail. That is a bug in the harness,
not a follow-up: the harness takes a peer, and the proof runs through the
engine.

What has to be proven, in `core/crates/keepclone-sync/tests/`:

- **A device that opens, writes and closes a record five times leaves its
  version vector holding exactly one peer entry** — for a map record and
  for a note, each driven through the engine rather than through the
  document primitive, with the engine rebuilt between rounds so each round
  is a real edit session.
- **Two devices on different peers doing the same leave exactly two
  entries** — so the first claim can fail rather than being true for the
  wrong reason.
- **A `B037` cut and a note's horizon compaction each carry that one entry
  through unchanged.** This is the honest limit stated as a test: the
  device's trace survives both, which is why `security.md` says deleting a
  device cannot take it back.

And in `core/crates/keepclone-document/tests/`:

- **loro 1.16.0 refuses `u64::MAX` as a peer and accepts every value the
  derivation can produce** — the range pin, so a crate bump that narrows
  the range fails here.

And in `core/crates/keepclone-crypto/tests/`:

- **Two accounts on one device derive different peer ids**, and the same
  account and device derive the same one every time.
- **The derivation never produces `u64::MAX`** — the mask is load-bearing,
  and this is the assertion that says so.

## The playground

`Pane::new(seed, peer)` already takes an explicit peer, so the two panes
are already two devices. Only `seed()` (`playground/src/lib.rs:126-127`)
builds on a random peer; it takes an explicit one so that the seeded
history both panes start from is attributable, and `Pane::new` passes its
`peer` to `LoroDocument::blank` instead of calling `set_peer` after.

## What the docs owe

Exact wording is in **Files to Modify**. The shape: `doc/security.md`
gains the residual, `core/doc/architecture/document.md` gains the section
that says what a peer id now is and carries the `trap:`, and
`core/doc/architecture/crypto.md` records the one function with no vector.

The UI claim was checked in preparation and needs no change:
`frontend/lib/auth/presentation/devices_screen.dart:117-119` says "It
stops syncing straight away. Notes already on that device stay there —
removing it here cannot reach it." That scopes its claim to the device's
own copy and promises nothing about the account's records, so it does not
suggest what the limit forbids. The executor confirms the string is
unchanged and records the verdict in `40-log.md`; it does not edit the
copy, and it does not add CRDT vocabulary to a removal dialog.

# Files to Modify

## New

| File | Why |
| --- | --- |
| `core/crates/keepclone-crypto/src/peer_ids.rs` | `device_peer_id(id_key, device_id) -> Result<u64, KdfFailure>`; the doc comment carries why there is no vector |
| `core/crates/keepclone-crypto/tests/peer_ids.rs` | per-account separation, determinism, the mask |
| `core/crates/keepclone-document/tests/peer_id_range.rs` | the loro 1.16.0 range pin |

## Core — the derivation and the parameter

| File | Change |
| --- | --- |
| `core/crates/keepclone-crypto/src/lib.rs` | `pub mod peer_ids;` beside `record_ids` |
| `core/crates/keepclone-document/src/loro/map_record.rs` | `new(peer)`; `Default` gone; `set_peer` gone; `cut`/`rebuild` construct on `self.doc.peer_id()` |
| `core/crates/keepclone-document/src/loro/document.rs` | `new(peer, at)`, `blank(peer)`; `set_peer` gone; `around` unchanged; `reopened_as_self` uses `blank(self.doc.peer_id())` |
| `core/crates/keepclone-document/src/document.rs` | `peer: u64` as the first parameter of `from_checkpoint`/`from_local` on both `Document` and `SyncSurface`, and in the blanket impl |
| `core/crates/keepclone-document/tests/**`, `examples/state_size.rs` | pass a peer; `support/mod.rs`'s builders take one where a test needs to fix a tie order |

## Core — threading it

| File | Change |
| --- | --- |
| `core/crates/keepclone-sync/src/engine.rs` | `pub(crate) peer: u64` field; `new(storage, keyring, peer, config, http, clock)`; `set_keyring` leaves it alone |
| `core/crates/keepclone-sync/src/records.rs` | `blank(peer, ..)`, `from_local(peer, ..)`, `empty_version(peer, ..)`; `rebuild_on_cut` unchanged (it reopens on the record's own peer) |
| `core/crates/keepclone-sync/src/{apply,compact,fork,account_records,pass,push,rebuild}.rs` | pass `self.peer` where a record is built; `merge_edit` takes `peer: u64` |
| `core/crates/keepclone-sync/tests/support/mod.rs` | `Device` fixes a peer; a second device gets a different one |
| `core/crates/keepclone-core/src/account.rs` | `open`/`open_with` take `device_id: &str`; derive; `peer: u64` field; the two `unwrap_or_default()` sites |
| `core/crates/keepclone-core/src/account/notes.rs`, `.../labels.rs` | `LoroDocument::new(self.peer, now)`, `MapRecord::new(self.peer)`, the third `unwrap_or_default()` site |
| `core/playground/src/lib.rs` | `seed()` on an explicit peer; `Pane::new` passes its peer to `blank` |

Not touched: `core/bindings/flutter/**` and `core/bindings/wasm/**`.
Neither bridges `Account` today — their exported `open` is the AEAD
primitive, not `Account::open` — so no `flutter_rust_bridge_codegen
generate` and no `wasm-pack` regeneration is owed. `frontend/**` is not
touched at all.

## Docs — exact wording

### `doc/security.md`, "Known residuals"

Insert as a new paragraph after the one beginning "**Deleting a label for
good removes its name.**" and before "**Registration is open by
default**":

> **A device writes under one peer id, and it is a durable pseudonym.**
> Every CRDT operation carries the peer id of the device that made it, and
> that id is derived once per account from the account's `id_key` and the
> installation's device id — the same for every record, and for as long as
> the installation lasts. The server never sees it: it is inside the
> ciphertext ([ADR-0001](adr/0001-server-never-reads-note-content.md)), so
> a server breach does not expose it, and two accounts on one device derive
> different ids, so nothing correlates them. It bites in one place: an
> attacker holding both the account's keys and the data reads how many
> devices the account has ever written from and which records each of them
> touched. **Removing a device does not take that back.** Its entries stay
> in every record's version vector, and neither an account record's cut nor
> a note's horizon compaction drops a peer
> ([`architecture/history.md`](architecture/history.md)) — so there is no
> sync round and no waiting period after which the traces are gone, and no
> screen may imply one. The only complete escape is manual: export the
> notes, delete the account, wipe the devices, and re-import into a fresh
> account. The trade is deliberate: the alternative is a fresh peer on
> every edit session, which grows every record without bound and is never
> reclaimed.

### `core/doc/architecture/document.md`

**(a)** In "How a note sits in Loro", replace the sentence

> `set_peer(u64)` fixes the peer id for tests that must run both orders of
> a tie, and restarts the undo stack, which is bound to the peer.

with

> The peer id is a required constructor parameter on both document types,
> so no operation can be stamped before the identity exists; a test that
> has to run both orders of a tie passes the ids it wants, like every
> other caller.

**(b)** Add, at the end of that section, the heading, the block and the
prose:

> ### A peer id is derived per account and passed in, never drawn at random
>
> ```yaml
> trap:
>   binds:
>     - core/crates/keepclone-document/src/loro/document.rs
>     - core/crates/keepclone-document/src/loro/map_record.rs
>     - core/crates/keepclone-crypto/src/peer_ids.rs
>     - core/crates/keepclone-sync/src/engine.rs
> ```
>
> Loro draws a random peer per `LoroDoc`, and a device that took it would
> appear as a new peer on every load that writes: the version vector grows
> by an entry per edit session, and nothing reclaims one — a cut and a
> note's horizon compaction both carry the whole peer set through. So the
> peer is `device_peer_id(id_key, device_id)`
> (`crates/keepclone-crypto/src/peer_ids.rs`), derived once at
> `Account::open` and threaded down as a constructor parameter.
>
> Two ways to "tidy" this are wrong, and both look like fixes. **Restoring
> a random peer** — dropping the parameter, or defaulting it — reinstates
> unbounded growth on every record on the wire and on the server.
> **Deriving it from something global**, such as a bare device id or a
> hardware identifier, makes one installation's two accounts correlatable
> to anyone holding both accounts' data; the account's `id_key` in the
> derivation is what keeps them independent, and it is load-bearing rather
> than decorative. The cost of the stable id is accepted and written down
> in [`doc/security.md`](../../../doc/security.md), "Known residuals".

**(c)** In "The sync surface", `rebuild(&cut)`: replace "a blank MapRecord
on this device's peer with" by "a blank MapRecord on the record's own
peer, with"; and `from_checkpoint(bytes)`: replace "a blank document on a
fresh peer, the bytes" by "a blank document on the peer the caller passes,
the bytes".

**(d)** In the undo section, replace

> The exclusion is registered on the manager, so a new manager
> (`set_peer`) has to register it again; `undo_manager` in
> `loro/document.rs` is the one place both go through.

with

> The exclusion is registered on the manager, and `undo_manager` in
> `loro/document.rs` is the one place a manager is ever built, so nothing
> can hold one that has not registered it.

**(e)** Grep the page for any remaining "fresh random peer" or `set_peer`
prose and correct it to the same claim: a peer id is derived per account
and passed in at construction.

### `core/doc/architecture/crypto.md`

**(a)** In "The surface mirrors the Dart suite", add to the YAML block,
after the `record_ids:` line:

> ```
> peer_ids:    device_peer_id(id_key, device_id) -> u64   (no vector)
> ```

**(b)** Replace the sentence under that block

> Function for function the Dart `CryptoSuite`, so a vector maps one to
> one and the facade needs no adapter.

with

> Function for function the Dart `CryptoSuite`, so a vector maps one to
> one and the facade needs no adapter — with one deliberate exception.
> `device_peer_id` derives a device's CRDT peer id from the account's
> `id_key` and has **no vector**, because a peer id exists only where Loro
> does, which is the Rust core alone: a vector would oblige a Dart
> implementation with no caller. The vectors hold the two implementations
> equal for what both implement, and this is not one of those.

### `core/doc/slices/crypto/meta.yml`

Replace the `title:` value with

> `aead-1 in Rust — the primitives, the keyring and its wraps, record ids, the peer id a device writes under, and the vectors that hold the rest equal to the Dart client`

# Task Checklist

Three phases. Each is one fresh agent's work and ends by appending a
handoff entry to `40-log.md` naming what is done, what the next phase
needs, and the state of the done-gate commands for the stacks it touched.

## Phase 1 — "A peer id, and no document without one"

1. Write `crates/keepclone-crypto/src/peer_ids.rs` and export it from
   `lib.rs`. The doc comment carries why there is no vector.
2. `crates/keepclone-crypto/tests/peer_ids.rs`: per-account separation,
   determinism across calls, and that the mask puts `u64::MAX` out of
   reach.
3. `crates/keepclone-document/tests/peer_id_range.rs`: the range pin
   against loro 1.16.0.
4. Make the peer a required constructor parameter on `MapRecord` and
   `LoroDocument`, and the first parameter of `from_checkpoint` and
   `from_local` on `Document` and `SyncSurface`. Delete both `set_peer`s
   and `impl Default for MapRecord`. Rework `cut`, `rebuild` and
   `reopened_as_self` as the strategy describes.
5. Update every test and `examples/state_size.rs` in
   `crates/keepclone-document`, and the fixtures in `tests/support/mod.rs`.
6. Gate for this phase — the narrowed form `doc/toolbox.md` ships for
   `cargo test`:

   ```sh
   cd core && cargo fmt --check
   cd core && cargo test -p keepclone-crypto
   cd core && cargo test -p keepclone-document
   ```

   `cargo clippy --all-targets` and the whole-workspace `cargo test` are
   **expected to fail** at this point, because `keepclone-sync` has not
   been threaded yet and no narrower clippy form is shipped. The handoff
   says that explicitly, so phase 2 does not read it as a regression.

## Phase 2 — "One peer for the account, end to end"

1. `SyncEngine` gains `peer: u64` and takes it in `new`; thread it to
   every record built in `keepclone-sync`, `merge_edit` included.
2. `Account::open`/`open_with` take `device_id: &str`, derive the peer
   once, keep it, and hand it to the engine; `notes.rs`, `labels.rs` and
   the three `unwrap_or_default()` sites use it.
3. `playground`: `seed()` on an explicit peer, `Pane::new` passing its
   peer to `blank`.
4. `keepclone-sync/tests/support/mod.rs`: `Device` fixes a peer, and a
   second device gets a different one.
5. Write the engine-level proofs named in the strategy: one entry after
   five sessions for a map record and a note, two entries for two
   devices, and one entry surviving a cut and a compaction.
6. Update the tests in `keepclone-sync` and `keepclone-core`.
7. Gate for this phase: the full `cd core` gate below, minus the doc
   checks.

## Phase 3 — "What the pseudonym reveals"

1. `doc/security.md` — the residual, in the wording above.
2. `core/doc/architecture/document.md` — (a) through (e) above, the
   `trap:` included.
3. `core/doc/architecture/crypto.md` — (a) and (b) above.
4. `core/doc/slices/crypto/meta.yml` — the title above.
5. Confirm `devices_screen.dart:117-119` is unchanged and record the
   verdict in `40-log.md`; do not edit the copy.
6. Run the whole Definition of done, doc checks included, and write
   `50-result.md`.

# Boundaries

- **Do not touch `frontend/`.** No Dart file changes: the Flutter app does
  not use the Rust core yet (nothing under `frontend/lib` imports
  `keepclone_core`), so nothing there can observe this change. The
  devices-screen copy is read, never edited.
- **Do not touch `core/bindings/`.** Neither binding bridges `Account`, so
  no binding signature moves and neither generator runs. If a binding
  stops compiling, that is a signal the change reached further than it
  should have — stop and say so rather than regenerating.
- **Do not touch `backend/`.** The peer id is inside the ciphertext; the
  server cannot see it and has nothing to change (ADR-0001).
- **Do not add a migration, a stored peer column, or a fallback for a
  record already carrying accumulated peers.** Nothing has shipped. A
  record with a thousand dead peers is a record from a developer's machine.
- **Do not add a default, a constant or a `Default` impl for a peer id.**
  Every construction site names one that came from `device_peer_id`, or
  from a test that chose it. That is what the `trap:` is about, and a
  convenience default would quietly reinstate the bug for the one path
  that used it.
- **Do not change the derivation's inputs, order or masking.** They are
  what `security.md` and the trap describe; a change makes both wrong.
- **`set_keyring` must not recompute or change the peer.** It repairs an
  account with the same account's keyring.
- **Do not change `Timestamp` handling, the undo stack's behaviour, the
  cut, the horizon or the merge rules.** The only behavioural change this
  task makes is which peer a document writes under.
- **Do not reopen the decision or re-propose replay-built checkpoints**
  (`10-description.md`, "Not in this task").
- **No ADR.** The design note settled this as a trade paid by the task,
  not as a new decision; the records it owes are the `security.md`
  paragraph and the `trap:`.

# Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test

# the mutator is gone from both document types
grep -rn "fn set_peer" core/crates/keepclone-document/src/

# no default peer anywhere
grep -rn "impl Default for MapRecord" core/crates/

# the derivation exists, and has exactly one caller in the tree
grep -rn "device_peer_id" core/crates/ | grep -v "/tests/"

# the trap is registered and reaches the code it is about
cairn context core/crates/keepclone-document/src/loro/map_record.rs
cairn arch check
```

- The three `cargo` lines are clean.
- The first two greps return **nothing**.
- The third returns lines in `keepclone-crypto/src/peer_ids.rs` only, plus
  **exactly one** line outside it: the call in
  `keepclone-core/src/account.rs`. A second call site outside the crypto
  crate means the value is being derived twice somewhere instead of
  threaded.
- `cairn context` lists the trap "A peer id is derived per account and
  passed in, never drawn at random".
- `cairn arch check` reports the **same ten** `unused` notices it reports
  today — that is the baseline, not a clean run, and the executor takes it
  before the first edit. Eleven means the new trap's `binds` names a path
  the repository does not track.

Not in this gate, and deliberately: `fvm flutter analyze`/`test`,
`./gradlew test`, the binding regenerations and the wasm builds. Nothing
this task changes can move them.

# Risks

| Risk | What would show it |
| --- | --- |
| A construction site is missed and keeps a random peer, so one record still grows | The engine-level proof asserts exactly one entry after five sessions; a missed site on that path shows up as more. A site off that path shows up as a compile error, because no constructor takes zero peers any more. |
| The trait change to `from_local`/`from_checkpoint` ripples wider than expected through `keepclone-sync` | Phase 2 stops at the compile error and the handoff names the file; the trait is the seam and the parameter is always `self.peer`. |
| `undo_manager` registration is dropped along with `set_peer`, and a session write lands in the undo stack | The undo tests in `keepclone-document/tests/undo.rs` cover the exclusion; they must stay green through phase 1 with no edit beyond passing a peer. |
| The 8-byte HKDF output collides between two devices on one account | Two devices writing under one peer id would issue operations under the same `(peer, counter)` pair, which is the one thing a CRDT cannot repair. The odds are 2^-64 per pair of devices and there is no cheap detection, so it is accepted rather than defended against — the same risk Loro's own random peers already carry, which is why they are 64 bits wide too. Nothing is built for it; the alternative is a registry of peers per account, which would have to be consistent before the first write and cannot be. |
