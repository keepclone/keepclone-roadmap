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

## Nothing that already exists may be derived from

The peer id sits inside the ciphertext, so the reader it has to be
measured against is the one who holds **both the account's keys and the
data**. Against that reader, every candidate input fails:

| Candidate | Why it fails |
| --- | --- |
| `id_key` | That reader has the keyring, so anything keyed on `id_key` alone is computable by them. |
| `device_id` | It is an entry key in the **devices record**, which maps it to the device's name. Deriving from it lets that reader compute each device's peer and attribute every operation in every note to a *named* device. |
| the device token | Known to the server. Nothing inside content may derive from it. |
| the keyring, any other field | Identical on every device, so it separates nothing. |

So the rule: **the peer id must not be derivable from anything that
travels.** No existing material qualifies, and the value has to be new,
random and device-local.

The exposure the maintainer accepted is a durable pseudonym — how many
devices an account has ever written from, and which records each touched.
A derivable id would have handed that same reader the *names* too, which
is strictly more, and more than the `doc/security.md` paragraph below
claims.

## Where device-local state already lives

`keepclone-storage` creates a `meta` key/value table in migration 0001
(`crates/keepclone-storage/src/migrations.rs:13`) and exposes
`Storage::get(key)` / `Storage::set(key, value)`
(`crates/keepclone-storage/src/lib.rs:70,83`), which the facade re-exports
as `meta_get`/`meta_set`. **No migration is needed**: a `meta` row that has
never been written reads as `None`, and that is the mint signal. Nothing
has shipped, so there is no database in the world holding records without
the row except a developer's, and on the next open it gets one.

`keepclone-sync/src/change_id.rs` is the precedent for a random value the
engine draws through `keepclone_crypto::random`.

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

## The value

**One random `u64` per device per account, minted on the first open and
kept only on that device.**

```
peer = u64::from_be_bytes(random::bytes(8)) & (u64::MAX >> 1)
```

- **Random, not derived.** Nothing computes it from `id_key`, the device
  id, the token or the keyring, so the reader holding the keys and the
  data cannot compute it, cannot link it to a device name, and learns only
  what the accepted cost already says they learn.
- **Per account per device.** It lives in that account's local database,
  so a device enrolled in two accounts holds two unrelated values and the
  two accounts stay uncorrelated.
- **`& (u64::MAX >> 1)`** makes `u64::MAX` — the one value loro refuses —
  unrepresentable rather than handled by a branch no test can reach. The
  masking is a pure function over eight bytes, so a test can see it
  without depending on a draw.

## Where the value lives, and what mints it

`core/crates/keepclone-sync/src/peer.rs`, beside `change_id.rs`:

```rust
/// This device's peer id for this account: the `meta` row, or a fresh
/// random one written there on the first open.
pub(crate) fn read_or_mint(storage: &mut Storage) -> Result<u64, SyncError>
```

- **The `meta` row** `"peer_id"`, in the account's own local database, as
  decimal text. Never synced: the sync tables are a different set and no
  code path puts a `meta` row on the wire. Never written into a record,
  and never sent anywhere.
- **Minted once**, on the first `Account::open` after the account exists
  on this device — which is the enrolment, since that is when the database
  is created. There is no pre-existing database to handle.
- **Its lifetime is the local database's**, which is the account's
  presence on this device: removing the account from the device takes the
  database and the row with it, so a removed-and-re-added device is a new
  peer. That is the same lifecycle the keyring has on the device, in the
  one store `Account::open` can reach on its own.

It is **not** in the platform keychain, and that is forced: the keychain
is the shell's, the shell hands the keyring across as `keyring_json`, and
a peer id coming across the same way would be a shell-supplied peer — the
one thing the boundaries below forbid. The local database is the store
with the same lifecycle that `Account::open` can read and write itself.

Rejected: deriving from anything (above). Rejected: a peer per document or
per record — it multiplies the pseudonyms without bounding anything.
Rejected: minting in the shell and passing it in — a shell could then
invent one, and the mint would have to be reimplemented per shell.

## What this narrows, deliberately

With a device-local secret **a device can identify only itself**. It knows
its own peer id and no other, so a UI can say "this device" or "another
device" and cannot name the other one.

Naming another device would mean publishing the peer-to-device link in the
devices record — which hands back the trivial, computable attribution this
shape exists to remove, to anyone holding the account's keys. That is a
product decision for a later task, weighed on its own; this task must not
enable it by accident.

What the device-local secret buys is that cost and no more. It does not
make a peer unattributable: evidence from outside the account still does
that, which `doc/security.md` says plainly in the wording below.

The other reasons for a stable peer id are untouched: it bounds the growth
for notes as well as account records, it is the smallest fix, and it
restores the semantics the word "peer" claims.

## How the peer reaches every construction site

One value, read once at open, threaded down. Nothing mints it twice and no
type invents one for itself.

```
Account::open(storage, keyring_json, server)        ← signature unchanged
  └─ SyncEngine::new(storage, keyring, config, http, clock)
       └─ storage.migrate()
       └─ peer = peer::read_or_mint(&mut storage)
       └─ pub(crate) peer: u64   +  pub fn peer(&self) -> u64
            └─ RecordDocument::blank(peer, record_type)
            └─ RecordDocument::from_local(peer, record_type, bytes)
            └─ merge_edit(.., peer, ..)      (free fn: peer as a parameter)
            └─ fork.rs, compact.rs, account_records.rs
  └─ Account reads self.engine.peer() for
       └─ LoroDocument::new(peer, at)          notes.rs
       └─ MapRecord::new(peer)                 labels.rs, the three
                                               unwrap_or_default sites
```

`SyncEngine::new` is where the mint belongs because it already owns the
migration, and the row cannot be read before the table exists. The facade
signature does not change at all: `Account::open` takes no peer and no
device id, so **no shell can supply one**.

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
not a follow-up: the harness drives a real engine, so it takes that
engine's peer, and the proof runs through it.

What has to be proven, in `core/crates/keepclone-sync/tests/`:

- **A device that opens, writes and closes a record five times leaves its
  version vector holding exactly one peer entry** — for a map record and
  for a note, each driven through the engine rather than through the
  document primitive, with the engine rebuilt over the same database
  between rounds so each round is a real edit session.
- **Two devices, each on its own database, leave exactly two entries** —
  so the first claim can fail rather than being true for the wrong reason.
- **A `B037` cut and a note's horizon compaction each carry that one entry
  through unchanged.** This is the honest limit stated as a test: the
  device's trace survives both, which is why `security.md` says deleting a
  device cannot take it back.
- **The peer is minted once and read back after that** — a second engine
  over the same database gets the same value, a fresh database gets a
  different one, and the `meta` row is what makes the difference.
- **The masking never yields `u64::MAX`** — driven from the all-`0xff`
  input, so the assertion does not depend on a draw.

And in `core/crates/keepclone-document/tests/`:

- **loro 1.16.0 refuses `u64::MAX` as a peer and accepts every value the
  mint can produce** — the range pin, so a crate bump that narrows the
  range fails here.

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
`core/doc/architecture/sync.md` records the row the engine keeps. The
crypto crate and its slice are untouched: no key derivation is added, so
nothing there moves.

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
| `core/crates/keepclone-sync/src/peer.rs` | `read_or_mint(storage) -> Result<u64, SyncError>`, the `meta` key, and the masking as a pure function |
| `core/crates/keepclone-sync/tests/peer.rs` | mint-once/read-back, two databases differ, the mask |
| `core/crates/keepclone-document/tests/peer_id_range.rs` | the loro 1.16.0 range pin |

## Core — the parameter

| File | Change |
| --- | --- |
| `core/crates/keepclone-document/src/loro/map_record.rs` | `new(peer)`; `Default` gone; `set_peer` gone; `cut`/`rebuild` construct on `self.doc.peer_id()` |
| `core/crates/keepclone-document/src/loro/document.rs` | `new(peer, at)`, `blank(peer)`; `set_peer` gone; `around` unchanged; `reopened_as_self` uses `blank(self.doc.peer_id())` |
| `core/crates/keepclone-document/src/document.rs` | `peer: u64` as the first parameter of `from_checkpoint`/`from_local` on both `Document` and `SyncSurface`, and in the blanket impl |
| `core/crates/keepclone-document/tests/**`, `examples/state_size.rs` | pass a peer; `support/mod.rs`'s builders take one where a test needs to fix a tie order |

## Core — the mint and the threading

| File | Change |
| --- | --- |
| `core/crates/keepclone-sync/src/lib.rs` | `mod peer;` |
| `core/crates/keepclone-sync/src/engine.rs` | `pub(crate) peer: u64`, read in `new` right after `storage.migrate()`; `pub fn peer(&self) -> u64` for the facade; `set_keyring` leaves it alone |
| `core/crates/keepclone-sync/src/records.rs` | `blank(peer, ..)`, `from_local(peer, ..)`, `empty_version(peer, ..)`; `rebuild_on_cut` unchanged (it reopens on the record's own peer) |
| `core/crates/keepclone-sync/src/{apply,compact,fork,account_records,pass,push,rebuild}.rs` | pass `self.peer` where a record is built; `merge_edit` takes `peer: u64` |
| `core/crates/keepclone-sync/tests/support/mod.rs` | `Device` uses its engine's peer; a second `Device` gets its own database and so its own peer |
| `core/crates/keepclone-core/src/account.rs` | `self.engine.peer()` for the two `unwrap_or_default()` sites; **`open`/`open_with` signatures unchanged** |
| `core/crates/keepclone-core/src/account/notes.rs`, `.../labels.rs` | `LoroDocument::new(self.engine.peer(), now)`, `MapRecord::new(..)`, the third `unwrap_or_default()` site |
| `core/playground/src/lib.rs` | `seed()` on an explicit peer; `Pane::new` passes its peer to `blank` |

Not touched: `core/crates/keepclone-crypto/` beyond calling
`random::bytes`; `core/doc/architecture/crypto.md` and
`core/doc/slices/crypto/meta.yml`; `core/bindings/**` — neither binding
bridges `Account`, so no `flutter_rust_bridge_codegen generate` and no
`wasm-pack` regeneration is owed. `frontend/**` is not touched at all.

## Docs — exact wording

### `doc/security.md`, "Known residuals"

Insert as a new paragraph after the one beginning "**Deleting a label for
good removes its name.**" and before "**Registration is open by
default**":

> **A device writes under one peer id, and it is a durable pseudonym.**
> Every CRDT operation carries the peer id of the device that made it. That
> id is a random value the device mints once, when the account first opens
> on it, and keeps only in its own local database: it is never synced,
> never written into a record, and cannot be computed from anything that
> leaves the device — not from the keyring, not from the device id the
> devices record names, not from the token. The server never sees it
> either: it is inside the ciphertext
> ([ADR-0001](adr/0001-server-never-reads-note-content.md)), so a server
> breach does not expose it, and a device enrolled in two accounts mints
> two unrelated values, so nothing correlates them. It bites in one place:
> an attacker holding both the account's keys and the data reads how many
> devices the account has ever written from and which records each of them
> touched. Read the missing link as a **cost, not a defence**: it removes
> the trivial, computable attribution and nothing more. Any evidence from
> outside the account still attributes a peer — by elimination, where an
> attacker holding some of the user's devices reads a link off each one and
> the peer left without one is named by that absence, a device whose app
> data the user deleted most of all; by pattern, where a peer that only
> ever edits one kind of note or writes only in working hours identifies
> its writer with no identifier at all; and equally by a backup, another
> service, or knowing the person. That class is not addressed here and is
> not meant to be: it is already inside the risk a user takes on by keeping
> and syncing notes digitally at all. **Removing a device does not take
> that back.** Its entries stay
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

> ### A peer id is minted once per device and never leaves it
>
> ```yaml
> trap:
>   binds:
>     - core/crates/keepclone-document/src/loro/document.rs
>     - core/crates/keepclone-document/src/loro/map_record.rs
>     - core/crates/keepclone-sync/src/peer.rs
>     - core/crates/keepclone-sync/src/engine.rs
> ```
>
> Loro draws a random peer per `LoroDoc`, and a device that took it would
> appear as a new peer on every load that writes: the version vector grows
> by an entry per edit session, and nothing reclaims one — a cut and a
> note's horizon compaction both carry the whole peer set through. So the
> peer is a random `u64` minted once per account per device, kept in that
> account's local `meta` row (`crates/keepclone-sync/src/peer.rs`) and read
> by the engine at open.
>
> Three ways to "tidy" this are wrong, and all three look like fixes.
> **Restoring a random peer per document** — dropping the parameter, or
> defaulting it — reinstates unbounded growth on every record on the wire
> and on the server. **Deriving it instead**, from the account's `id_key`,
> from the device id or from the token, looks tidier and is the worst of
> the three: the reader this is measured against holds the account's keys
> and its data, and the devices record maps a device id to a device *name*,
> so a derivable peer lets them attribute every operation in every note to
> a named device. **Publishing the peer-to-device link** in the devices
> record, to let the UI name which device won a tie, hands over the same
> thing by another route. A device knows its own peer and no other, and
> that is the point: the accepted cost is a pseudonym, not a name. It is a
> cost raised rather than a defence — evidence from outside the account
> attributes a peer anyway — and
> [`doc/security.md`](../../../doc/security.md), "Known residuals", is
> where that is written down; do not restate it more strongly here or
> anywhere else.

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
prose and correct it to the same claim: a peer id is minted once per
device and passed in at construction.

### `core/doc/architecture/sync.md`, "The tables"

**(a)** Add to the YAML block, as its last entry after `sync_notices:`:

> ```
> meta:            the key/value table migration 0001 creates. One row is
>                  the engine's: peer_id, this device's CRDT peer id for
>                  this account
> ```

**(b)** Insert between that block and the paragraph beginning "What lives
only in memory":

> The `peer_id` row is a random `u64` the engine mints on the first open
> and reads on every one after (`src/peer.rs`). It is device-local by
> construction — never synced, never inside a record, never derived from
> anything that travels — and every document the engine builds is
> constructed on it, which is what keeps a record's version vector growing
> with the devices that touched it rather than with the times they were
> opened ([`document.md`](document.md#a-peer-id-is-minted-once-per-device-and-never-leaves-it)).

# Task Checklist

Three phases. Each is one fresh agent's work and ends by appending a
handoff entry to `40-log.md` naming what is done, what the next phase
needs, and the state of the done-gate commands for the stacks it touched.

## Phase 1 — "No document without a peer"

1. Make the peer a required constructor parameter on `MapRecord` and
   `LoroDocument`, and the first parameter of `from_checkpoint` and
   `from_local` on `Document` and `SyncSurface`. Delete both `set_peer`s
   and `impl Default for MapRecord`. Rework `cut`, `rebuild` and
   `reopened_as_self` as the strategy describes.
2. `crates/keepclone-document/tests/peer_id_range.rs`: the range pin
   against loro 1.16.0.
3. Update every test and `examples/state_size.rs` in
   `crates/keepclone-document`, and the fixtures in `tests/support/mod.rs`.
4. Gate for this phase — the narrowed form `doc/toolbox.md` ships for
   `cargo test`:

   ```sh
   cd core && cargo fmt --check
   cd core && cargo test -p keepclone-document
   ```

   `cargo clippy --all-targets` and the whole-workspace `cargo test` are
   **expected to fail** at this point, because `keepclone-sync` has not
   been threaded yet and no narrower clippy form is shipped. The handoff
   says that explicitly, so phase 2 does not read it as a regression.

## Phase 2 — "One peer for the account, end to end"

1. Write `crates/keepclone-sync/src/peer.rs`: the `meta` key, the masking
   as a pure function, and `read_or_mint`.
2. `SyncEngine` gains `peer: u64`, read in `new` after `storage.migrate()`,
   and `pub fn peer(&self)`; thread it to every record built in
   `keepclone-sync`, `merge_edit` included.
3. `keepclone-core`: `notes.rs`, `labels.rs` and the three
   `unwrap_or_default()` sites take the engine's peer. No facade signature
   changes.
4. `playground`: `seed()` on an explicit peer, `Pane::new` passing its
   peer to `blank`.
5. `keepclone-sync/tests/support/mod.rs`: `Device` uses its engine's peer,
   and a second device gets its own database.
6. Write the proofs named in the strategy: `tests/peer.rs` for mint-once,
   read-back, two databases and the mask; and the engine-level version
   vector claims — one entry after five sessions for a map record and a
   note, two entries for two devices, one entry surviving a cut and a
   compaction.
7. Update the tests in `keepclone-sync` and `keepclone-core`.
8. Gate for this phase: the full `cd core` gate below, minus the doc
   checks.

## Phase 3 — "What the pseudonym reveals"

1. `doc/security.md` — the residual, in the wording above.
2. `core/doc/architecture/document.md` — (a) through (e) above, the
   `trap:` included.
3. `core/doc/architecture/sync.md` — (a) and (b) above.
4. Confirm `devices_screen.dart:117-119` is unchanged and record the
   verdict in `40-log.md`; do not edit the copy.
5. Run the whole Definition of done, doc checks included, and write
   `50-result.md`.

# Boundaries

- **The peer id must never become derivable from anything that travels.**
  Not from `id_key`, not from the device id the devices record names, not
  from the device token, not from a record's contents. This is the
  constraint the whole shape exists for; an executor who finds a "simpler"
  derivation has found the bug this task removes.
- **The peer id must never be written into a record, a payload or a
  request.** It appears only inside Loro's own operation metadata, which
  is already inside the ciphertext, and in the local `meta` row.
- **Do not publish a peer-to-device mapping anywhere**, in the devices
  record or elsewhere, and do not add a UI that names which device won a
  tie. A device can identify only itself; naming another is a later
  product decision, weighed on its own.
- **Do not take a peer, or a device id, as a parameter of `Account::open`
  or any facade function.** The engine reads or mints it. A shell that can
  supply one can invent one.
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
- **Do not add a schema migration.** The `meta` table exists from migration
  0001 and an unwritten key reads as `None`, which is the mint signal.
- **Do not add a default, a constant or a `Default` impl for a peer id.**
  Every construction site names one that came from the engine, or from a
  test that chose it. That is what the `trap:` is about, and a convenience
  default would quietly reinstate the bug for the one path that used it.
- **`set_keyring` must not re-read or change the peer.** It repairs an
  account with the same account's keyring, on the same database.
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

# the peer is minted in exactly one place
grep -rn "read_or_mint" core/crates/ | grep -v "/tests/"

# nothing derives a peer from key material
grep -rni "peer" core/crates/keepclone-crypto/src/

# the trap is registered and reaches the code it is about
cairn context core/crates/keepclone-document/src/loro/map_record.rs
cairn arch check
```

- The three `cargo` lines are clean.
- The first two greps return **nothing**.
- The third returns lines in `keepclone-sync/src/peer.rs` only, plus
  **exactly one** line outside it: the call in
  `keepclone-sync/src/engine.rs`. A second call site means the value is
  being minted twice instead of read.
- The fourth returns **nothing**: no peer id is derived in the crypto
  crate, which is the mechanical form of the first boundary.
- `cairn context` lists the trap "A peer id is minted once per device and
  never leaves it".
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
| The trait change to `from_local`/`from_checkpoint` ripples wider than expected through `keepclone-sync` | Phase 1 stops at its own crate and phase 2 stops at the compile error, naming the file in the handoff; the trait is the seam and the parameter is always the engine's peer. |
| The mint runs before the migration, so the `meta` table does not exist yet | `SyncEngine::new` already calls `storage.migrate()` first and the mint goes after it; `tests/peer.rs` opens an engine over an empty database, which fails loudly if the order is wrong. |
| `undo_manager` registration is dropped along with `set_peer`, and a session write lands in the undo stack | The undo tests in `keepclone-document/tests/undo.rs` cover the exclusion; they must stay green through phase 1 with no edit beyond passing a peer. |
| Two devices of one account draw the same `u64` | Two devices writing under one peer id would issue operations under the same `(peer, counter)` pair, which is the one thing a CRDT cannot repair. The odds are 2^-63 per pair of devices, and detecting it would need a registry of peers agreed before the first write, which cannot exist offline. Accepted, not defended against — the same risk Loro's own random peers already carry, which is why they are 64 bits wide too. |
