# Result

## Commit

Five commits on `agent1`: one per phase, and one for the review's
findings. The fourth carries the footer.

```text
feat(sync): frame an attachment so the server sees ciphertext and a name
feat(notes): let a note carry a picture, sealed on the device
feat(sync): carry a note's pictures to the account and back
feat(notes): give a horizon copy pictures of its own, and write the cost down

A forked copy that carried the staying note's addresses would mean
removing the picture from either note deleted it for both, which is the
one wrong answer in this design that costs a picture rather than a
download. The copy now seals every shared picture again under a content
key of its own, inside the pull page's transaction — the opposite of
what the Dart client does, and deliberate: the core's storage is one
synchronous connection, so there is no second writer to starve.

It is not free. A picture at the byte cap costs about 87 ms of that
transaction in a release build, and everything queued behind it waits.
The number is measured by a test that prints it, and written onto the
attachments page as a known cost with what would lift it.

Closes F104
```

```text
fix(sync): let go of a picture nobody can ask for again

A blob sealed here and removed before its first upload was kept for
good: no note named it, so no pass would send it, and the free read
"the only copy there is" as "never". It goes once no note names it
and the account has answered its delete, or none was ever owed.

The hash an entry carries is checked where a path is built from it
and where it is read off a record, because a URL resolver reads the
dots in a path; a horizon copy keeps the order its pictures had; and
the re-seal's measurement is ignored, with a row that reproduces it.
```

## Summary

The core can now carry a note's pictures end to end: seal them, keep
them, move them, free them, and give a forked copy its own.

Four things a reviewer should look at first:

```yaml
the framing:    keepclone-crypto/src/blob_envelope.rs — fixed offsets,
                a fresh content key per blob, sha256 over the whole byte
                string. Proved by a deterministic vector with its
                address pinned, not by a round trip
the tables:     migration 0005 and keepclone-sync/src/blobs.rs — the
                bytes are rows so that a row and its bytes are written
                and removed in one transaction, on both targets
the transfer:   keepclone-sync/src/transfer.rs — free, upload, download,
                beside the record flush; the deletes are an act and go
                out first in sync_pass instead
the fork:       keepclone-sync/src/fork.rs — the permanent break the
                plan named, fixed with a test that fails without it
```

What the review's findings changed, after the four phases:

```yaml
the free:     a pending row goes once no note names it and
              blob_deletes no longer holds it — the bytes of a picture
              removed before its first upload were kept for good
the address:  wire::blob_path refuses anything that is not one
              (SyncError::NotABlobAddress), and what the notes name is
              read through a filter, so a record naming a path never
              becomes a URL
the order:    the fork writes every entry again in the order it stood
              in, so a copy draws its pictures as the note did
the cost:     the re-seal's measurement is #[ignore]d, with a row in
              doc/toolbox.md that reproduces it
the leak:     a blob is unpadded, so its length is its picture's —
              said in doc/security.md and on attachments.md
```

The server sees ciphertext and an address. Nothing added here sends a
plaintext byte, a media type or a dimension: the entry travels inside
the note's own seal, and the fake server and the live tests assert
nothing that would need the account to have read a blob.

## Changes

New:

```text
core/crates/keepclone-crypto/src/blob_envelope.rs   seal, open, address
core/crates/keepclone-crypto/tests/blob_envelope.rs 16 tests
core/crates/keepclone-sync/src/blobs.rs             the tables' rules
core/crates/keepclone-sync/src/transfer.rs          the pass
core/crates/keepclone-sync/tests/attachments.rs     18 tests
core/crates/keepclone-core/src/image.rs             the Image port
core/crates/keepclone-core/src/account/attachments.rs  the commands
core/crates/keepclone-core/tests/attachments.rs     15 tests
core/crates/keepclone-core/tests/live_attachments.rs   3, #[ignore]d
core/doc/architecture/attachments.md                the page
```

Changed:

```yaml
keepclone-storage/src/migrations.rs: step 0005 — blobs, blob_contents,
    blob_deletes
keepclone-sync/src/wire.rs:   BLOBS_PATH, blob_path — which answers a
    Result, refusing a string that is not an address — and the four codes
keepclone-sync/src/blobs.rs:  the free's rule over every row; every read
    of what the notes name drops a misshapen hash; queue_delete refuses
    one
keepclone-sync/src/error.rs:  SyncError::NotABlobAddress
keepclone-sync/src/http.rs:   a content type per request; `send` reduced
    to the two statuses that are the account's own state, and one
    classifier per endpoint (Exchange, BlobExchange)
keepclone-sync/src/engine.rs: SyncConfig.keeps_every_attachment; the
    blob surface; pulled_to_end, wanted_blobs and refused_blobs in
    memory; delete_record queues a note's blobs' deletes
keepclone-sync/src/pass.rs:   the blob deletes first in sync_pass; a
    drained pull records that this session has read the log to its end
keepclone-sync/src/apply.rs:  a pulled tombstone queues them too
keepclone-sync/src/fork.rs:   the copy's re-seal
keepclone-sync/src/push.rs:   read_storage and account_state reachable
    from the transfer
keepclone-sync/src/lib.rs, error.rs: the module map and the re-exports
keepclone-sync/tests/support/: the fake server's three blob endpoints,
    blob bytes counted into GET /account/storage, and a device that
    downloads on demand
keepclone-core/src/account.rs: TransferOutcome, the seven refusal
    variants, PassOutcome as an error, the config the facade builds
keepclone-core/src/lib.rs:    the re-exports
docs: core/doc/architecture.md, architecture/{sync,storage,crypto}.md,
    doc/toolbox.md, ADR-0014 and ADR-0034 `binds`
```

The facade's surface, all message-shaped — ids and plain data, bytes as
byte slices, every refusal a variant with its numbers:

```text
attach_picture(note_id, bytes, &impl Image) -> AttachmentRef
attachment_bytes(address) -> Vec<u8>
remove_attachment(note_id, address) -> Edit
transfer_pass() -> TransferOutcome
retry_refused_attachments()
attachments_not_on_device() -> usize
```

`NoteOperation` gained no attachment variant, no binding and no
frontend file was touched, no crate and no slice `meta.yml` was added,
and `reqwest` is still named only in `src/http/native.rs`.

## Tests

The plan's done gate, run on this branch after the last edit.

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                  clean
cd core && cargo test                                 596 passed,
                                                      0 failed
cd core && cargo test -p keepclone-core --test attachments   15 passed
cd core && cargo test -p keepclone-sync --test attachments   21 passed,
                                                      1 ignored
cd core && cargo test -p keepclone-sync --test attachments \
    -- --ignored --nocapture   the measurement, in debug: 5.28 s at the
                               cap against 21.9 ms at 64 bytes
cd core && KEEPCLONE_SERVER_URL=http://localhost:8104 \
    cargo test -p keepclone-core --test live_attachments \
    -- --ignored                                      3 passed, before
                                                      the review fixes
cairn arch check                                      10 notices
                                                      (unused
                                                      may_depend_on) —
                                                      the same ten the
                                                      baseline had

grep reqwest, minus src/http/native.rs   4 hits, all prose in doc
                                         comments; the same four the
                                         baseline had. No code
grep blob_contents  migrations.rs        line 103
grep blob_envelope  crypto/src/lib.rs    line 14
grep live_attachments  doc/toolbox.md    lines 616, 638, 658
grep attachment  sync/src/fork.rs        lines 152, 156, 161, 178
```

The live tests ran against a stack of this branch on ports of its own
(`docker compose -p keepclone-f104`, API on 8104), taken down with `-v`.
The machine-wide stack on 8080/9090 was not touched. They were not run
again for the review's fixes: what they cover is the account's three
blob statuses, the free is device-local, and the address check only
refuses a string no server would have answered for — neither changes a
request this branch sends.

Nothing was checked by hand or on a device: this task adds no UI.

## Documentation

`core/doc/architecture/attachments.md` is new and is where the subject
now lives: the framing, the tables and why the bytes are rows, the
`Image` port and the order of its checks, the facade's surface, the
transfer against the deletes that are not in it, the fork's re-seal and
what it costs, the size its length gives away, and the live tests. Five
`trap:` blocks on it:

```yaml
Bytes are not pixels, so there are two caps:
  dropping the pixel cap hands every device a decode it cannot survive
A 507 is not a 5xx:
  the tidier shared classifier is the bug — 507 sits inside 500..=599,
  so a full account would read as a server not answering
An entry's hash is the one string on a record that becomes a URL:
  a resolver reads the dots in a path, so the shape is checked where a
  path is built and where the hash is read off a record
The free reads the notes inside the transaction that forgets the rows:
  freeing by a set read earlier in the pass is a picture lost, so it is
  made inexpressible rather than merely discouraged
The re-seal holds the pull page's transaction:
  the reference implementation does the opposite, and here is the
  measured cost of not doing it that way
```

Updated in the same pass: the core's `architecture.md` index (the row,
the traps paragraph, the "what is built" note), `sync.md` (the pass's
eleven steps, the tables, the in-memory list, the fork's step 2, the
status classification, the live tests), `storage.md` (step 0005),
`crypto.md` (the blob envelope has an implementation now),
`doc/toolbox.md` (the live row grew a fourth `--test`, and the re-seal's
measurement got a row of its own), `doc/security.md` (a blob's length is
its picture's, and why it is not padded), and the `binds` of ADR-0014
and ADR-0034.

Left alone deliberately: no ADR was written or amended beyond `binds` —
every decision here was already ADR-0014's, ADR-0034's or ADR-0038's,
and the judgement calls are in `40-log.md` where the maintainer can
veto them. `frontend/` was read as reference and not edited.

## Follow-up

```yaml
a second read connection, WAL, native: >-
  the 87 ms the fork's re-seal holds the one synchronous connection for
  is written down as a known cost. Lifting it is a keepclone-storage
  change no shell and no other crate sees, and it was outside this
  task's boundaries. The Dart side's prepare-then-write split is the
  other way out and is a change to fork.rs alone
a stale module comment: >-
  core/crates/keepclone-core/src/account.rs:13 still says "Native only
  for now: the engine sends through reqwest", which F103 made untrue.
  This task's edits to that file did not land on it
the bindings do not expose any of this: >-
  Account is still native-only and no binding exposes attach, open or
  the transfer pass. F099 consumes the Image port and the
  keeps_every_attachment switch unchanged, which is what they were
  shaped for
no scheduler: >-
  when a transfer pass is due is unit 2's and the shell's. This task
  adds a pass a caller runs and nothing that decides when
a queued delete is not taken back: >-
  naming an address again after its delete is queued leaves the delete
  queued, so the pass tells the account to delete a blob a note names
  and the upload that follows is answered blob_deleted. The bytes stay
  on the device, so nothing is lost, but the picture never reaches a
  sibling. Taking the debt off in write_note_with_blob and in apply is
  a few lines and its own test; it is not what the review asked for
an address as a type, not a checked string: >-
  wire::blob_path refuses a string that is not an address and the reads
  of what the notes name filter one out. A ContentAddress newtype minted
  by the crypto crate and carried through blobs.rs, the engine and the
  facade would make the check unforgettable rather than remembered in
  two places
```
