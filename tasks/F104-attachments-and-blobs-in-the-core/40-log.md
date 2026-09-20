# Log

## Baseline, before the first edit

Run from the checkout on `agent1`, with F103 already landed.

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                  clean
cd core && cargo test                                 all binaries ok,
                                                      0 failed
cairn arch check                                      10 notices (unused
                                                      may_depend_on), the
                                                      same ten F103 left
```

The gate's greps, before any edit:

```text
grep reqwest, minus src/http/native.rs   4 hits, all prose in doc
                                         comments: ports.rs:4,
                                         account.rs:12,14,95. No code.
                                         The gate line's "nothing" is
                                         about code; these predate the
                                         branch
grep blob_contents  migrations.rs        nothing
grep blob_envelope  crypto/src/lib.rs    nothing
grep live_attachments  doc/toolbox.md    nothing
grep attachment  sync/src/fork.rs        nothing
```

`account.rs:12` ("Native only for now: the engine sends through
`reqwest`") is stale as of F103, which made `keepclone-sync` an
unconditional dependency of the facade. Not this task's line to fix
unless an edit here lands on it.

## Reconciled with F103, before Phase A

F103 landed in this checkout after the plan was written. What the plan
said would have to be rebased, and what was actually found:

```yaml
Method::Put:        already there (ports.rs), with the native adapter's
                    arm. Nothing to add
engine.http() /
engine.keyring():   already there. The transfer reaches both through
                    the engine rather than taking a second handle
SecretString:       F103's newtype in keepclone-core/src/secret.rs,
                    redacting Debug and zeroized. Nothing this task
                    introduces is a secret string — a blob's bytes are
                    ciphertext and its key never leaves the envelope —
                    so it is used nowhere new here, deliberately
keepclone-sync
unconditional:      the facade already depends on it on both targets,
                    so the transfer needs no cfg
clear_account_data: drops every table and rebuilds the schema, so the
                    blob tables are covered by construction. Pinned by
                    a test that a signed-out device holds no blob bytes
migration index:    F103 appended no step — it added `rebuild` beside
                    `apply`. The list still ends at 0004, so the next
                    free index is the plan's own 0005
account.rs:         F103 reshaped `open`; every command added here lives
                    in account/attachments.rs and `open` is untouched
doc/toolbox.md:     F103's live row is appended to, never rewritten
```

## Phase A handoff — the framing

Built: `keepclone-crypto/src/blob_envelope.rs`, re-exported from the
crate's `lib.rs`, and `tests/blob_envelope.rs` (16 tests).

```yaml
surface: >-
  seal_blob(keyring, plaintext) -> SealedBlob {address, bytes};
  open_blob(keyring, bytes) -> Vec<u8>; address(bytes) -> String;
  is_address(&str) -> bool; FORMAT_VERSION, HEADER_LENGTH (101),
  OVERHEAD_BYTES (117)
errors: >-
  BlobSealError {NoEpoch, Random, Seal, WrongFieldSize};
  BlobOpenError {Malformed, UnsupportedVersion(u8),
  NoKeyForEpoch(u32), Decryption}. The last two are the split a caller
  needs: NoKeyForEpoch becomes readable when the epoch arrives,
  Malformed never does
```

Judgement calls, each open to veto:

- **`SealedBlob` struct rather than the plan's `(address, bytes)`
  tuple.** The two are useless apart and the crate already pairs a
  nonce with its ciphertext that way (`aead::Sealed`). No behaviour
  differs.
- **`address` and `is_address` are public.** A download is checked by
  hashing the body again, and an address arrives inside a note another
  device sealed; one predicate rather than a check per caller, as the
  Dart reference has it.
- **`NoKeyForEpoch` carries the epoch number.** The Dart side raises a
  `DecryptionFailure` naming the epoch in its message; a variant with
  the number is the same fact as data.

The vector is the crate's tests, not a file under `vectors/` — that
directory is written by the Dart suite and `core/doc/architecture/
crypto.md` states the envelopes have none there. Its address is pinned
as a constant, so a change to the framing, to a field's offset or to
the hash fails one named test rather than passing as two agreeing
implementations.

**Environment, not the task:** the machine's root filesystem was at
201 MB free part-way through Phase A and a `cargo test` run failed
with ENOSPC, showing as nine unrelated test failures. Dropping this
worktree's `core/target/debug/incremental` freed 7.4 GB; the suite is
green. Later phases run with `CARGO_INCREMENTAL=0` to keep it from
regrowing.

## Phase B handoff — the bytes on the device, and the commands

Built:

```yaml
migrations.rs:  step 0005 — blobs, blob_contents, blob_deletes. The list
                ended at 0004, so 0005 is the next free index after all
sync/blobs.rs:  BlobState, BlobRow, and the accessors Phase B has callers
                for: store_sealed, blob, bytes_of, holds_bytes,
                queue_delete, addresses_notes_name, addresses_of_note,
                queue_deletes_of_note, not_on_device
sync/engine.rs: write_note_with_blob, write_note_removing_blob,
                blob_bytes, blob_state, attachments_not_on_device;
                delete_record queues the note's blobs' deletes
sync/apply.rs:  an applied tombstone queues them too (§5's "a tombstone
                pulled")
core/image.rs:  Image, PictureSize, ImageUnreadable, sniff_media_type,
                MAX_BLOB_BYTES / ENVELOPE_OVERHEAD_BYTES /
                MAX_PLAINTEXT_BYTES / MAX_PIXELS
core/account/attachments.rs: attach_picture, remove_attachment,
                attachment_bytes (device-held only; the download is
                Phase C), attachments_not_on_device
tests:          keepclone-core/tests/attachments.rs, 15 tests
```

Judgement calls, each open to veto:

- **Phase B's `blobs.rs` carries only the accessors it has callers for.**
  The plan's item 5 lists confirm, mark-too-large, remember-deleted,
  forget, the pending set and the delete queue's readers as well; those
  arrive in Phase C beside `transfer.rs`, which is their only caller.
  The workspace lints make `dead_code` an error under `-D warnings`, so
  writing them here would leave the phase's tree red — and the plan
  requires every phase to end green. Nothing is lost: the same code, one
  commit later, with the test that names it.
- **The plan's `blob_contents` claim loses to ADR-0014 §6.** The plan
  says "No row for an address whose state is `deleted_on_account`"; §6
  says that on an upload the account answers deleted, "the bytes stay
  until the edit that removed the picture arrives, when the full copy
  frees them". Taken the ADR: the state is remembered and the bytes
  stay, because the note on this device may still show the picture and
  dropping them is the one failure that costs a picture. The free (§8)
  is what takes them.
- **A seventh outcome, `PictureTooManyPixels { pixels, limit_pixels }`.**
  The plan folds the pixel cap into `AttachmentTooLarge { size_bytes,
  limit_bytes }`, whose sentence would then lie: a two-megabyte PNG
  declaring forty thousand square is not too many bytes. Same user
  action, honest numbers.
- **`PictureUnreadable { reason }` carries no address**, as the plan
  writes it. It answers both "these bytes are not a picture" on the way
  in and "no key here opens them" on the way out; the caller knows the
  address it asked for.
- **A pulled tombstone queues the note's deletes**, skipping any address
  another note still names. §5 lists "a tombstone pulled" under a note
  leaving a device, and a delete is idempotent, so the deleting device
  and this one may both send it.
- **The `Image` port is built on both targets** although `Account` is
  still native-only: it reaches for nothing native, and F099 is meant to
  consume it unchanged.

`remove_attachment` queues the delete but no test here observes the
queue — there is no reader for it on the facade and there should not be.
The claim is Phase C's, against the fake server's `DELETE`.

## Handback after Phase B

Phases A and B are finished, each green and committed on `agent1`
(`188d3d9`, `ed85f0b`). Phase C — the wire, the transfer pass and the
fake server's three blob endpoints — is the largest of the four and is
next; this agent stopped at the boundary rather than start it with the
context left, because a phase abandoned half-way leaves the tree broken.

What the next agent needs beyond the plan and the two handoffs above:

```yaml
already there from F103:  Method::Put with its native arm, engine.http(),
                          engine.keyring(). ports.rs needs nothing
still to do in Phase C:   wire.rs (the blobs path, the four codes),
                          http.rs (the content type per request, the blob
                          classifier), transfer.rs, pass.rs's deletes
                          first, attachment_bytes' download and its four
                          outcomes, the fake server's three endpoints
blobs.rs:                 add confirm, remember_deleted, mark_too_large,
                          clear_too_large_marks, pending, forget,
                          store_downloaded, owed_deletes, settle_delete,
                          owes_delete, known_addresses beside their
                          callers — see the Phase B handoff for why they
                          are not there yet
a claim owed from B:      removing an attachment queues the delete, and
                          deleting a note queues its blobs' — provable
                          only once the fake server sees the DELETE
```
