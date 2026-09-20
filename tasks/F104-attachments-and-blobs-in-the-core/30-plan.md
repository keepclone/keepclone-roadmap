# Plan

Nothing has shipped: no users, no data, no compatibility to keep. Where
breaking a signature is simpler than preserving one, break it, and write
no sentence anywhere about what the code used to do.

Four phases, each ending in a handoff entry in `40-log.md`. One
executing agent per phase; a later phase starts by reading that entry
and the plan, and nothing else from the one before.

**Everything below marked "open to veto" was settled by the preparing
agent because the maintainer was away.** Each names the reasoning. An
executor does not re-open one; it builds what is written and records a
finding in `40-log.md` if the code argues back.

---

# Analysis

## What the core has today

```yaml
document:  AttachmentRef {hash, mime, width?, height?} on the note; the
           attachments set is add-wins in the document's metadata, keyed
           "<hash>/<tag>" (ADR-0040's cut of ADR-0034). editor::
           add_attachment / remove_attachment and Session:: the same,
           core/crates/keepclone-document/src/editor/text.rs:386,401
           and src/session.rs:393,402
facade:    no attach, no open, no NoteOperation reaching either
           (core/crates/keepclone-core/src/account/notes.rs:22, the
           enum). Account<H: Http, C: Clock>, opened over a Storage, a
           keyring JSON and a ServerConfig
storage:   four migration steps, none of them a blob table
           (core/crates/keepclone-storage/src/migrations.rs)
sync:      Method is Get | Post | Delete; SyncEngine::request stamps
           Content-Type: application/json on every non-empty body;
           Exchange classifies 2xx, 426, 401, 429/5xx and the four
           REFUSED statuses [400, 409, 413, 422] and turns everything
           else into SyncError::UnexpectedStatus — so 404, 410 and 507
           are errors today
           (core/crates/keepclone-sync/src/ports.rs, src/http.rs:33)
wire:      PUSH/PULL/STORAGE/RECORDS/FETCH paths and ACCOUNT_FULL; no
           blob path, none of the blob error codes
           (core/crates/keepclone-sync/src/wire.rs)
ports:     Http and Clock only. SecureStore (F103), Lifecycle and Image
           do not exist (ADR-0038's five)
```

## The fork's copy is wrong the moment blobs exist

`fork::keep_as_copy` (`core/crates/keepclone-sync/src/fork.rs:66`)
builds the copy with `LoroDocument::from_local(peer, &note.document)`,
so the copy carries **every** address the local note carries — the ones
the account's version names included. ADR-0014 §4 requires the opposite:

```text
a picture the note that stays names   sealed again for the copy; both
                                      notes keep a picture of their own
a picture only this device's edit     the copy takes the address; the
named                                 reset note never had it
```

Sharing an address means removing the picture from either note deletes
it for both (§5: a write that drops an entry queues the blob's delete).
That is a picture lost, so it is fixed in this task's Phase D.

The four paths of §4's table map onto the core like this, and only the
first two exist here:

```yaml
fork:         fork::keep_as_copy — the horizon copy. Built.
held_release: no held version under ADR-0040; the outbox gate holds
              rows, not versions. Nothing to do.
restore:      no rejoin pass in the core yet. Not this task's.
keep_mine:    conflict review has no core command yet; it takes the
              copy's addresses as they are and seals nothing (§4), so
              whoever builds it owes nothing to this task.
```

## What the Dart reference settles, and what is its own invention

`frontend/lib/sync/domain/blob_service.dart` and
`frontend/doc/architecture/attachments.md` are read as the specification
of ADR-0014's behaviour, **not** as a shape to transcribe. What carries
over is what ADR-0014 decided; what does not is named under Boundaries.

---

# Implementation Strategy

## Where each piece lands: no new crate

```text
CD  the pieces, against the slice registry as it stands

 keepclone-crypto   blob_envelope.rs   the 101-byte header, seal, open,
                                       the address. Beside record_envelope
 keepclone-storage  migrations.rs      one appended step: the three blob
                                       tables. Nothing else in the crate
 keepclone-sync     blobs.rs           the tables' accessors and the rules
                                       over them
                    transfer.rs        the pass: free, upload, download
                    fork.rs            the copy's re-seal
                    pass.rs            blob deletes, first, in sync_pass
 keepclone-core     image.rs           the Image port and its answer
                    account/           attach, open, remove, transfer_pass
                      attachments.rs
```

A `keepclone-blobs` crate was weighed and rejected: the envelope belongs
where `record_envelope` is (`doc/encryption.md` specifies the two
together), the tables belong in the one migration list that orders every
step, and the transfer needs the engine's `Http`, its clock, its
account state and its transaction — a crate around it would re-export
all four. No slice `meta.yml` changes, which is also what keeps this
task off F103's registry edits.

## The blob envelope (`doc/encryption.md`, "The blob envelope")

Fixed offsets, no padding, no additional authenticated data, exactly as
specified:

```text
0   1    format version (1)
1   4    epoch number, uint32 big-endian
5   24   wrapped-key nonce
29  48   wrapped content key (32 + 16)
77  24   content nonce
101 …    ciphertext + tag

address = sha256(the whole byte string), lowercase hex
```

`seal(keyring, plaintext) -> (address, bytes)` draws a content key
through `random::key`, wraps it under `keyring.active_epoch()`, and
seals the plaintext under it; `open(keyring, bytes) -> Vec<u8>` reads
the epoch number out of the header and asks `keyring.epoch(n)`. A
version byte that is not 1 is refused rather than guessed at. `sha2` is
already a dependency of the crate (`kdf.rs` uses it).

**Proof is a deterministic vector inside the crate's tests**, sealed
through `aead::seal_with_nonce` at fixed nonces, asserting each field's
offset and the address. Not a file under `vectors/`: that directory is
written by the Dart suite and `core/doc/architecture/crypto.md` states
the envelopes have no vector there.

## The blob tables (open to veto: rows, not files)

**Taken: the bytes live in SQLite on both targets.**

```yaml
for: >-
  one code path native and in the worker, and one already-proven way to
  reach it (Storage::transaction). The row and its bytes are written in
  one transaction, which removes the whole "bytes before the row"
  ordering the Dart side needs. No sixth port, where ADR-0038 names
  five, and no filesystem the browser has not got
against: >-
  the database carries the account's pictures, so it grows to hundreds
  of megabytes; secure_delete=ON pays a write when a blob is freed; a
  read allocates the whole blob (the Dart client does too, both ways)
rejected — files beside the database, OPFS in the worker: >-
  two backends, a port ADR-0038 does not name, and a native path no
  test can drive without a filesystem. The one thing it buys —
  streaming — is not reachable through the Http port either way
```

The shape, with the column names the executor's to finalise as long as
each claim below holds:

```yaml
blobs:           one row per address: state (pending | confirmed |
                 deleted_on_account), size_bytes, sealed_at, too_large
blob_contents:   address -> bytes. No row for an address whose state is
                 deleted_on_account
blob_deletes:    the addresses this device owes the server
claims:
  - a row and its bytes are written and removed in one transaction
  - a pending blob's bytes are the only copy there is, and nothing but
    an explicit delete removes them
  - deleted_on_account survives a restart, so a tile does not flicker
    back on every launch
```

What stays in memory on the engine, because it must not outlive the
process: the addresses a drawing is waiting on with when to ask again,
and the addresses whose bytes arrived and did not hash.

## The `Image` port (open to veto: measurement only, asynchronous, per call)

```rust
pub struct PictureSize { pub width: u32, pub height: u32 }

pub trait Image {
    fn measure(&self, bytes: &[u8])
        -> impl Future<Output = Result<PictureSize, ImageUnreadable>>;
}
```

```yaml
asynchronous: >-
  a browser answers by loading the bytes into an image and waiting for
  an event; a synchronous port could not be filled there, and F099
  consumes this unchanged
impl Future, not async fn: >-
  the same reason ports.rs gives: `async fn` in a trait trips
  async_fn_in_trait, which -D warnings makes an error
passed per call, as `&impl Image`: >-
  storing it would mean Box<dyn Image> and boxed futures, or a third
  generic on Account reaching every call and every binding. It is
  needed by exactly one command
what stays in Rust: >-
  the byte cap, the pixel cap, the type sniffed from the leading bytes,
  the address. These are rules, and a shell that could get them wrong
  is a rule written twice
what is not here: >-
  decoding for display, downscaling and re-encoding. The app re-encodes
  nothing; a bounded copy is what the shell's picker asks for, which is
  platform glue (frontend/doc/architecture/attachments.md, "Where the
  bytes come in")
```

The order of the checks is the design and is `AttachableImage`'s: **size
first** against the byte cap, so forty megabytes never reach a decoder;
**then the type**, sniffed from the leading bytes and never believed
from a caller, because it travels on the record and a sibling reads it;
**then the dimensions**, which ADR-0034 requires of every `image/*`
entry and which double as proof the bytes decode; **then the pixel
count**, which only the dimensions can answer.

Two caps, because bytes are not pixels: `MAX_BLOB_BYTES` 10 MiB,
`ENVELOPE_OVERHEAD_BYTES` 117, `MAX_PLAINTEXT_BYTES` their difference,
`MAX_PIXELS` `1 << 26`. Named once, in the core, and never a second
copy.

## The facade's surface (message-shaped)

```yaml
attach_picture(note_id, bytes, &impl Image) -> AttachmentRef:
  async. Measures, refuses, seals, stores pending, and adds the entry to
  the open note in one act. The note is the one already open; a closed
  note is NoteNotOpen, as every other edit is
attachment_bytes(hash) -> Vec<u8>:
  async. This device's bytes opened, or one download for what it does
  not hold. The outcomes below are variants, not an empty answer
remove_attachment(note_id, hash) -> Edit:
  takes the entry off and queues the blob's delete in the same
  transaction, when no note names the address by then
transfer_pass() -> TransferOutcome:
  the pass beside sync_pass
attachments_not_on_device() -> usize:
  what a sync screen says; a count, because an entry carries no size
```

Every outcome is a variant carrying a message, so a binding turns it
into a kind and a sentence:

```yaml
AttachmentTooLarge { size_bytes, limit_bytes }
PictureUnreadable { reason }      # not an image, or no engine could
                                  # measure it
BlobNotYetStored { address }      # the account holds nothing there yet
BlobDeleted { address }           # a device removed the picture
BlobAddressMismatch { expected, actual }
AccountFull
```

`NoteOperation` gains **no** `AddAttachment` or `RemoveAttachment`
variant: an operation a shell can run with an arbitrary string would put
an address on a note with no bytes behind it, which is the one thing
content addressing cannot recover from. Both are commands of their own.

## The transfer (open to veto: which of the Dart policy carries over)

**Carried over, because ADR-0014 decided it, not the Dart client:**

```yaml
§5  deletes are an act, and they stay in sync_pass, first, before the
    pull and the push: on a full account the room a delete frees has to
    be free before the edit's version asks for it
§5  two acts delete: a local write that drops an entry, and a note
    leaving the device. Applying a version from the account deletes
    nothing
§6  an address the account holds nothing at yet is "not yet", never
    "gone": asked again, waiting longer each time up to a few minutes,
    and at once when the user asks to sync
§7  uploads and downloads run outside the record flush
§8  a full copy: what a note names and this device does not hold is
    downloaded once this session's pull has reached the end of the log,
    the most recently updated note first, behind an upload and behind
    anything a drawing is waiting on. Bytes that hash are kept whether
    or not a key here opens them
§8  the free: a confirmed row no note names any more loses its row and
    its bytes. It sends nothing and queues nothing, so a wrong free
    costs a download and never a picture. A pending row is never freed
r13 the web downloads on demand and does not widen — a configured flag,
    `keeps_every_attachment`, true natively and false for a browser,
    so F099 consumes this unchanged
```

The upload answers, each a claim to prove:

```yaml
confirmed:                the row leaves the pending set
account_full (507):       the row stays pending, the account becomes
                          full, and no further blob is sent until there
                          is room — the state the engine already keeps
blob_too_large (413):     the row stays pending and is marked; no pass
                          sends it again on its own, and a user-asked
                          sync clears the mark
blob_deleted (410):       the debt goes, the address is remembered
                          deleted, and the bytes stay until the edit
                          that removed the picture arrives and the free
                          takes them
hash_mismatch:            this build sealed or hashed wrongly. The row
                          stays pending; dropping it would lose the only
                          copy there is
unreachable / 5xx / 429:  the row stays pending, the pass ends
```

The download answers: bytes that hash are kept; bytes that do not are
kept nowhere and the address is refused for this process; 404 is "not
yet" and starts the wait; 410 is remembered as deleted.

**Not carried over**, and each with a reason under Boundaries: the
Dart back-off's exact numbers, its in-flight guards (the facade is
`&mut self`, so two passes cannot run), its status-tracker reporting,
its `close()` race with a sign-out, and F087's Wi-Fi rule.

**The free's read happens inside the transaction that forgets the
rows.** A pass reads what the notes name once and may download from that
read; it may not free from it. A stale read costs a download at worst
and a picture at best — a write that names a confirmed blob after the
read would find its bytes gone. Asking again can only keep more.

## What the shared HTTP code needs (and F103 touches too)

```yaml
ports.rs:  Method gains Put. Request already carries headers and a
           Vec<u8> body, so bytes need nothing else
http.rs:   the engine's request builder stops stamping application/json
           unconditionally — a content type is what the caller asks for;
           and the blob calls get their own classifier rather than
           Exchange's, because 404, 410, 413 and 507 mean things there
           that they do not mean for a record
wire.rs:   the blobs path and the four error codes as constants
```

## The fork's copy, and where it seals

Phase D. Before the reset is written, and inside the same transaction:

```yaml
addresses the arriving checkpoint names:  sealed again for the copy from
                                          bytes this device holds; the
                                          copy names the new addresses
addresses only the local branch names:    the copy takes them as they
                                          are; nothing is sealed
a picture this device holds no bytes for,
or cannot open:                           left off the copy, and the
                                          copy is still made — the
                                          picture is still on the note
                                          that stays (§4)
```

**Sealing inside the pull's transaction, open to veto.** The Dart side
splits every copy into prepare-then-write because its transactions are
asynchronous and a seal inside one makes the database wait
(`frontend/doc/architecture/attachments.md`, "A copy's pictures are
decided before the transaction that writes it"). The core's storage is
one synchronous connection: there is no second writer to starve, and
splitting it would need a two-phase dance for no gain. This is a
surprise worth writing down, because the reference implementation does
the opposite: it goes on `core/doc/architecture/attachments.md` as a
`trap:` block naming `fork.rs`.

---

# Files to Modify

New:

```text
core/crates/keepclone-crypto/src/blob_envelope.rs   the framing
core/crates/keepclone-sync/src/blobs.rs             the tables' rules
core/crates/keepclone-sync/src/transfer.rs          the pass
core/crates/keepclone-core/src/image.rs             the port
core/crates/keepclone-core/src/account/attachments.rs   the commands
core/crates/keepclone-sync/tests/attachments.rs     against FakeServer
core/crates/keepclone-core/tests/attachments.rs     the facade, a fake
                                                    Image
core/crates/keepclone-core/tests/live_attachments.rs   #[ignore]d
core/doc/architecture/attachments.md                the page
```

Changed:

```text
core/crates/keepclone-crypto/src/lib.rs      the module, re-exported
core/crates/keepclone-storage/src/migrations.rs  one appended step
core/crates/keepclone-sync/src/ports.rs      Method::Put
core/crates/keepclone-sync/src/http.rs       the content type; the blob
                                             classifier
core/crates/keepclone-sync/src/wire.rs       the path, the error codes
core/crates/keepclone-sync/src/engine.rs     the blob surface, the
                                             in-memory wanted set
core/crates/keepclone-sync/src/pass.rs       blob deletes, first
core/crates/keepclone-sync/src/fork.rs       the copy's re-seal
core/crates/keepclone-sync/src/apply.rs      a note forgotten queues its
                                             blobs' deletes
core/crates/keepclone-sync/src/lib.rs        modules, re-exports, the
                                             module map in the doc
                                             comment
core/crates/keepclone-sync/src/error.rs      the new variants
core/crates/keepclone-sync/tests/support/fake_server.rs  the three blob
                                             endpoints and their answers
core/crates/keepclone-core/src/account.rs    one mod line, the error
                                             variants, re-exports
core/crates/keepclone-core/src/lib.rs        re-exports
core/doc/architecture.md                     the index
core/doc/architecture/storage.md             the tables named
core/doc/architecture/sync.md                the pass, the tables list
core/doc/architecture/crypto.md              the blob envelope has an
                                             implementation now
doc/toolbox.md                               the live-test row
doc/adr/0014-…md, doc/adr/0034-…md           `binds:` gains the core
                                             paths this fills; no
                                             rationale and no claim
                                             changes
```

## Where F103 collides, and what to do about it

F103 (the account's lifecycle) executes before this task in the same
checkout. Both edit:

```yaml
core/crates/keepclone-core/src/account.rs: >-
  F103 adds enrol, unlock, sign-out, devices and probably reshapes
  `open`. F104 adds one `mod attachments;` line, the error variants and
  re-exports, and every method of its own in the new module file.
  Rebase on F103's `open`, whatever shape it took, and do not change it
core/crates/keepclone-core/src/lib.rs: >-
  both append to the same re-export lists. A textual conflict, not a
  semantic one
core/crates/keepclone-storage/src/migrations.rs: >-
  both may append a step. **Take the next free index from the list as
  it stands**, never the 0005 this plan would have written: a step once
  committed is never edited (00-RULES of the storage page)
core/crates/keepclone-sync/src/ports.rs and http.rs: >-
  F103 needs requests without a token (enrol); F104 needs Method::Put
  and a content type per request. If F103 made the request builder
  take its headers from the caller, use that rather than adding a
  second way
doc/toolbox.md: >-
  both add a live-test row. Append; do not rewrite the existing one
```

`depends_on` stays empty: F100's map has both units running now, and a
false dependency would block the board. The collision is a rebase, not
a gate.

---

# Task Checklist

## Phase A — the framing

1. `blob_envelope.rs`: `seal`, `open`, the address, the errors; the
   offsets exactly as `doc/encryption.md` states them, a version byte
   that is not 1 refused.
2. A deterministic vector in the crate's tests: each field at its
   offset, the address, a round trip, and an epoch the keyring does not
   hold.
3. `lib.rs` re-exports it. **Handoff entry in `40-log.md`.**

## Phase B — the bytes on the device, and the commands

4. The migration step: the three blob tables, at whatever index the list
   has reached.
5. `blobs.rs`: store a sealed blob, read bytes, confirm, mark too large,
   remember deleted, queue a delete, forget a row and its bytes, the
   pending set, the addresses a set of notes names.
6. `image.rs`: the port, `PictureSize`, `ImageUnreadable`, the caps.
7. `account/attachments.rs`: `attach_picture`, `attachment_bytes` for
   bytes this device holds, `remove_attachment`. The sniffed type, the
   two caps, the order of the checks.
8. Every path that forgets a note queues its blobs' deletes: the
   facade's `delete_record`, a tombstone applied, a purge.
9. `core/crates/keepclone-core/tests/attachments.rs` with a hand-written
   fake `Image`, and the claims: bytes attached come back byte for byte;
   the same bytes attached twice are two addresses; a picture over the
   byte cap and one over the pixel cap are each refused before anything
   is sealed or written; a note carrying only a picture is not empty;
   removing the entry queues the delete and takes the bytes; a note
   deleted takes its blobs' bytes. **Handoff entry.**

## Phase C — the transfer

10. `wire.rs`, `ports.rs`, `http.rs`: the path, the codes, `Put`, the
    content type, the blob classifier.
11. `transfer.rs`: the free, the uploads, the downloads, the ordering
    of §8, `keeps_every_attachment`, the backlog slice, the waits.
12. `pass.rs`: blob deletes before the pull and the push, in `sync_pass`.
13. `attachment_bytes` gains its download, and its four outcomes.
14. The fake server answers the three calls as the wire contract's table
    says, including the marker a `DELETE` leaves and the 200-not-201 of
    a repeated `PUT`.
15. `core/crates/keepclone-sync/tests/attachments.rs`, each a claim:

```yaml
- a blob a note names is uploaded, and only once confirmed does it
  leave the pending set
- a blob no record names is not uploaded and stays pending
- a note is pushed before its bytes, and a sibling opening it early is
  told "not yet" rather than "gone"
- a second device downloads every picture its notes name once its pull
  has reached the end of the log, and none before
- a device configured not to keep every attachment downloads only what
  was asked for
- bytes that do not hash to the address are kept nowhere
- a full account stops the uploads and lets the deletes and the
  downloads through
- a blob refused too large is not sent again until a sync is asked for
- an upload the account answers deleted settles the debt, and the free
  takes the bytes once the edit arrives
- the free lets go of a confirmed blob no note names, and never of a
  pending one
- a picture named between the free's read and its transaction keeps its
  bytes
```

16. **Handoff entry.**

## Phase D — the copy, the docs, the wire

17. `fork.rs`: the copy's pictures, by §4's table.
18. A test through the fork: after the horizon copy, the two notes share
    no address, the note that stays keeps every picture it had, and a
    picture only the local branch named is on the copy alone.
19. `core/doc/architecture/attachments.md`: the framing, the tables, the
    pass, the port, the copy rule, and the `trap:` blocks — sealing
    inside the pull's transaction, and the free's read being too old to
    free by.
20. `storage.md`, `sync.md`, `crypto.md`, `architecture.md`, the two
    ADRs' `binds`, `doc/toolbox.md`.
21. `live_attachments.rs`, `#[ignore]`d, `KEEPCLONE_SERVER_URL`, failing
    rather than passing vacuously when it is unset: a picture attached
    on one device opened on a second, a removal deleting it on the
    server, and an upload to a deleted address answered as deleted.
22. The done gate, then `50-result.md`. **Handoff entry.**

---

# Boundaries

```yaml
the server never reads content (ADR-0001): >-
  a blob is sealed before it leaves the device and the address is the
  hash of the ciphertext. Nothing may send a plaintext byte, a mime
  type or a dimension to the server: the entry travels inside the
  note's own seal (ADR-0034)
no binding, no UI: >-
  core/bindings/** and frontend/** are not edited. The bindings must
  keep compiling on both targets and nothing more. frontend/ is
  read-only reference for this whole task
no new crate, no slice meta.yml edit: >-
  `cairn arch check` is part of the gate; a new crate would be a
  registry change, and registry changes are where this task and F103
  would actually conflict
nothing may assume reqwest: >-
  every request goes through the Http port. `reqwest` stays named in
  core/crates/keepclone-sync/src/http/native.rs and nowhere else
no handles across the surface: >-
  ids and plain data only, bytes as byte slices, every error a variant
  with a message. A browser reaches this through postMessage and F099
  consumes it unchanged
NoteOperation gains no attachment variant: >-
  an address must never reach a note without bytes behind it
a malformed attachment member is not this task's: >-
  ADR-0034's "refused, not skipped" was the JSON reader's rule. Under
  ADR-0040 the set is CRDT metadata and
  loro/document.rs::attachment_ref skips a member with no mime. Do not
  change how the document reads one; record a finding if it bites
F087 is not shaped in: >-
  downloading only on Wi-Fi is its own task. `keeps_every_attachment`
  is the one switch, and it is about the web's bounded storage (r13)
no scheduler, no timers: >-
  when a pass is due is unit 2's and the shell's. This task adds a pass
  a caller runs, and nothing that decides when
no event stream: >-
  how a shell hears that a picture arrived is an event like any other
  and follows U008. `attachments_not_on_device` is a read, not a
  stream
do not touch the checkpoint rule, the gate, the horizon or the
quarantine: >-
  the blob transfer carries none of their state; a change there is a
  sign the transfer was folded into the record flush, which ADR-0014
  §7 forbids
```

---

# Definition of done

The executor establishes each line's baseline before its first edit.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                          # clean
cd core && cargo test                                         # all green
cd core && cargo test -p keepclone-core --test attachments    # green
cd core && cargo test -p keepclone-sync --test attachments    # green
cd core && KEEPCLONE_SERVER_URL=<a stack of this branch> \
    cargo test -p keepclone-core --test live_attachments -- --ignored
cairn arch check                                              # clean

# reqwest stays behind the port
grep -rn "reqwest" core/crates/ --include=*.rs \
    | grep -v "src/http/native.rs"                            # nothing

# the tables are in the one migration list
grep -n "blob_contents" core/crates/keepclone-storage/src/migrations.rs

# the framing is the crypto crate's, exported
grep -n "blob_envelope" core/crates/keepclone-crypto/src/lib.rs

# the live tests are shipped, not just written
grep -n "live_attachments" doc/toolbox.md

# the fork's copy no longer hands over the note's addresses
grep -n "attachment" core/crates/keepclone-sync/src/fork.rs
```

The last line is a reading, not a verdict: what settles it is the Phase
D test at checklist item 18.

---

# Risks

```yaml
the pull's transaction grows: >-
  a horizon fork that seals several pictures holds the pull page's
  transaction for the length of those seals. Shows as a live test that
  takes seconds on a note with pictures. The fallback is the Dart
  side's prepare-then-write split, and it is a change to fork.rs alone
a 10 MiB row through rusqlite: >-
  SQLite's default per-value limit is a gigabyte, so the cap is far
  under it, but every read and write allocates the whole blob. Shows as
  memory in the live tests. The Dart client buffers the same amount
  both ways, so it is a cost this app already accepts
the wasm target: >-
  the transfer is the first core code to move megabytes in a browser
  worker. Nothing here is target-gated, so a break shows as the wasm
  clippy line failing. If it does not build, the cause is a dependency
  and not this code
F103 lands first and moves `open`: >-
  expected, and the reason every new facade method lives in a module
  file of its own. Rebase; do not redesign
the free and a copy racing: >-
  the one place a wrong answer costs a picture. The claim at checklist
  item 15's last line is what holds it, and it is the test the Dart
  side needed too
```
