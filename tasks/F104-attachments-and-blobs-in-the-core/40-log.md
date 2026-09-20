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

## Phase C handoff — the wire and the transfer

Built:

```yaml
wire.rs:        BLOBS_PATH, blob_path(address), and the four codes
                (blob_not_found, blob_deleted, blob_too_large,
                hash_mismatch)
http.rs:        ContentType per request; `send` reduced to the two
                statuses that are the account's own state, and one
                classifier per endpoint — Exchange for a record,
                BlobExchange for a blob
blobs.rs:       store_downloaded, confirm, remember_deleted,
                mark_too_large, clear_too_large_marks, pending,
                owed_deletes, settle_delete, forget, free_unnamed,
                addresses_by_note_recency
transfer.rs:    transfer_pass (free, uploads, downloads),
                send_blob_deletes, download_blob, retry_refused_blobs,
                TransferOutcome, Downloaded, the back-off's two
                constants
pass.rs:        the blob deletes first in sync_pass, before the record
                deletes, the pull and the push; finish_pull records
                that this session has read the log to its end
engine.rs:      SyncConfig.keeps_every_attachment; pulled_to_end,
                wanted_blobs and refused_blobs in memory
facade:         Account::transfer_pass, retry_refused_attachments, and
                attachment_bytes' download with its four outcomes
fake server:    PUT/GET/DELETE under /attachment/blobs/{address}, the
                201-then-200 of a repeat, the marker a DELETE leaves,
                and blob bytes counted into GET /account/storage
tests:          keepclone-sync/tests/attachments.rs, 14 tests
```

Judgement calls, each open to veto:

- **507 is classified before the 5xx sweep, and `send` no longer
  classifies statuses at all.** The first shape of this had one `send`
  turning every 429 and 5xx into `ServerUnavailable`; 507 sits inside
  that range and never reached the blob classifier, so a full account
  read as "the server is not answering". `send` now takes out only 426
  and 401 — the two that are the account's state and are recorded the
  same way for every caller — and each classifier reads the rest.
- **`keeps_every_attachment` is on `SyncConfig`, and the facade derives
  it from the target rather than taking it from `ServerConfig`.** The
  plan calls it "a configured flag". `ServerConfig` is constructed in
  `enrolment.rs`, which another worktree is changing for the cherry-pick
  after this task, and a field there would have collided. It is also
  the better home: the web's bounded storage is a property of the
  target, not of the account, so nothing on the wire carries it and
  F099's build gets `false` without a shell having to say so.
- **A sync the user asks for is its own command**, `retry_refused_blobs`
  / `Account::retry_refused_attachments`, rather than a second kind of
  pass. It mirrors `retry_rejected`, which is what the shell already
  calls on the user's "try again". It clears the too-large marks and
  ends every wait; the addresses whose bytes did not hash stay refused,
  because §8 scopes that refusal to the process.
- **A blob delete that is not a reason to end the pass settles the
  debt.** The account answers 204 for a stored blob, a deleted one and
  an address it never held alike, so only unreachable / 5xx / 401 / 426
  keep the row. A malformed address kept forever would be re-sent on
  every pass for the life of the device.
- **The free's read has no caller-supplied set at all.** The plan says
  the free may not free by the pass's earlier read; `blobs::free_unnamed`
  therefore takes only the connection and the peer and reads the notes
  itself, so freeing by a stale set is not expressible rather than
  merely avoided. The pass still reads `named` once, for the uploads and
  the downloads, where a stale read costs a download at worst.
- **The eleventh claim is tested as "a picture another note names keeps
  its bytes through the free".** The core's pass is `&mut self` on one
  synchronous connection, so no write can land between the free's read
  and its transaction inside one pass; the window the plan names is
  across passes. The test takes it there: a second note starts naming a
  confirmed address after the pass that uploaded it, the first note lets
  it go, and the free keeps the bytes.
- **Two claims got a test each beyond the plan's eleven**: a transfer
  pass on a signed-out device asks the server nothing, and what the
  account holds is the ciphertext rather than the picture (ADR-0001 at
  the one place bytes leave the device).

Corrections to phase B's tests, not to its code: two tests in
`keepclone-core/tests/attachments.rs` opened an `Account` over
`NativeHttp` and asked for bytes the device does not hold. That was a
local read in phase B and is one download now, so they panicked in
`block_on` for want of a tokio reactor. Both now open over the engine's
fake server, which is what being told "nothing here yet" needs.

What phase D needs beyond the plan:

```yaml
the fork's re-seal:  seal_blob/open_blob are the crypto crate's;
                     blobs::store_sealed writes the copy's bytes, and
                     fork.rs already holds the transaction
the measurement:     the maintainer asks for the longest transaction
                     the fork's re-seal produces for a picture at the
                     byte cap, printed rather than asserted, and written
                     onto core/doc/architecture/attachments.md with
                     what it blocks
do not touch:        src/device.rs and src/enrolment.rs and their
                     tests — a sign-out fix lands there by cherry-pick
                     after this task
```

## Phase D handoff — the copy, the docs, the wire

Built:

```yaml
fork.rs:        reseal_shared_pictures, in the pull page's transaction:
                an address the arriving checkpoint also names is opened
                and sealed again under a fresh content key, and the copy
                names the new one. `behind_horizon` and `keep_as_copy`
                take the keyring and the reset document to do it
tests:          four more in keepclone-sync/tests/attachments.rs — the
                two notes share no address, the shared picture is sealed
                again and opens to the same bytes, a copy is still made
                when a shared picture has no bytes here, and the
                measurement below
live tests:     keepclone-core/tests/live_attachments.rs, three
                #[ignore]d tests, green against a backend of this branch
docs:           core/doc/architecture/attachments.md (new), and the
                edits to architecture.md, sync.md, storage.md,
                crypto.md, doc/toolbox.md, ADR-0014 and ADR-0034 binds
```

**The measurement the maintainer asked for.** The re-seal runs inside
the pull page's transaction, and the core has one synchronous
connection, so whatever it costs is what everything queued behind it
waits — a keystroke's write included.
`a_forked_copy_reseals_a_capped_picture_inside_the_pulls_transaction`
times a forking pull with a picture at the byte cap against the same
fork with a 64-byte one, and prints both rather than asserting a bound:

```text
release  10 MiB picture: ~91 ms    64-byte picture: ~3.7 ms
debug    10 MiB picture: ~6.2 s    64-byte picture: ~24 ms
```

So ~87 ms per picture, five or six frames, and it multiplies: a forked
note carrying four pictures holds the transaction about a third of a
second. It is written onto `attachments.md` as a known cost under its
own `trap:` heading, with what would lift it — a second read connection
in WAL mode on native, inside `keepclone-storage`, which no shell sees
and which would let reads proceed rather than shortening the write.
Not done here: it is a storage-crate change and outside this task's
boundaries.

Judgement calls, each open to veto:

- **The copy's entry keeps its `mime`, `width` and `height` and changes
  only its `hash`.** A re-seal changes the ciphertext and nothing about
  the picture, and ADR-0034 requires the dimensions of every `image/*`
  entry; re-measuring would mean an `Image` port inside the pull, which
  no shell hands the engine there.
- **A picture with no bytes here is dropped from the copy, and the copy
  is still made.** §4 says so, and the reason is worth keeping in view:
  the picture is still on the note that stays, so the entry costs
  nothing to drop and a copy refused would cost the user their edit.
  The same arm covers bytes no key here opens.
- **The live test's third case asserts the marker, not a race.** The
  plan asks for "an upload to a deleted address answered as deleted".
  Producing a real upload against a deleted address needs a device
  holding bytes for an address the account has a marker at, which no
  command sequence reaches without a fault injector the live harness
  has not got. The test drives the same server state through the
  download and across a restart, which is what a device actually does
  with a marker; the upload arm is proved against the fake server
  (`an_upload_the_account_answers_deleted_settles_the_debt`).
- **`doc/toolbox.md` grew its existing live row rather than a second
  one.** The plan said append, not rewrite; a fourth `--test` on the
  same command is the append, and a row of its own would have described
  the same invocation twice.

Left alone deliberately: `core/crates/keepclone-core/src/account.rs:13`
("Native only for now: the engine sends through `reqwest`") is stale as
of F103, as the baseline entry records. This task's edits to that file
did not land on it, and rewriting a module comment this task did not
touch would widen the diff a reviewer has to read.

## Review findings, fixed on `agent1`

Five findings from the maintainer's review, each fixed in this pass. The
blocker first, because the orderings are what its rule rests on.

**A pending blob's bytes were never freed.** `free_unnamed` considered
only rows in a state other than pending, and `blobs::forget` had no
other caller: a picture attached and removed before its first upload
kept up to 10 MiB on the device for good — no note named it, so no pass
would ever send it, and the free refused it because "the only copy there
is" was read as "never". The rule now: a row goes when no note names it
and, if it is pending, `blob_deletes` no longer holds its address. The
orderings walked, and what each leaves on disk:

```yaml
removed before the first transfer pass, delete not yet sent:
  kept. The debt says the removal has not reached the account
the delete has gone out and settled:
  freed, row and bytes, in the next transfer pass
the note deleted with a confirmed and a pending picture on it:
  both freed once the pass has sent both deletes
removed, then the same address named again before the free:
  kept, and uploaded — the free reads what the notes name inside its
  own transaction, so the second note's name is seen
the removal arrives from another device (no local debt):
  freed at once. That device owes the server the delete (§5), and a
  blob no note names is never uploaded from here either
no note ever named the address:
  freed. Nothing can ask for it, and nothing was ever owed
```

Tests: `the_free_lets_go_of_every_picture_whose_note_and_delete_have_gone`
(fails without the fix: the pending row and its bytes survive),
`a_picture_whose_delete_is_still_owed_keeps_the_only_copy_of_it` (fails
without it on its second half) and
`a_picture_named_again_before_the_free_is_kept_and_still_uploaded`, which
is the guard against the fix freeing too much.
`a_blob_no_record_names_is_not_uploaded_and_stays_pending` asserted the
leak in its name: it is now
`a_blob_no_record_names_is_never_uploaded` and asserts what it was about.

The finding named `keepclone-core/tests/attachments.rs:367`; the test
that asserted the leak is `keepclone-sync/tests/attachments.rs:367`. The
core-level test at that line is about a sign-out and is untouched.

**The hash on a record was never checked.** It went verbatim into a URL,
and a resolver reads `..` in a path, so a record naming
`../../sync/records/{id}` would have aimed a blob's `DELETE` at another
endpoint. Two guards, following what the engine already does rather than
inventing a third answer: `wire::blob_path` returns
`SyncError::NotABlobAddress` (a typed error — the shape is not a
quarantine question, because the record opens and reads perfectly well
and quarantining it would freeze a note over one entry), and every read
of what the notes name drops an entry whose hash is not an address, so
one never becomes a debt, an upload, a download or a missing count. The
edit that takes such an entry off a note still lands and queues nothing:
refusing it would leave a note carrying something nobody can remove.
Test: `a_record_naming_a_path_instead_of_an_address_reaches_no_url`.

**The fork's re-seal re-ordered the copy's list.** Fixed rather than
recorded: it needed no new document operation. Every entry is written
again in the order it stood in, each in a commit of its own, because a
tag is `<lamport>.<peer>.<counter>` and only a commit moves the lamport
— ten adds inside one change would sort `10` between `1` and `2`. Test:
`a_horizon_copy_draws_its_pictures_in_the_order_the_note_had`.

Writing that test took three attempts, and the reason is worth keeping:
the order of two entries added on two devices is decided by
`(lamport, peer)`, and when the lamports tie the random peer id decides.
A test that let the phone attach straight after the laptop passed or
failed by which peer id was drawn. It now has the phone type before it
attaches, which puts its lamport clearly ahead, and asserts the note's
order before the fork as well — so a run where that assumption stops
holding fails loudly instead of passing for the wrong reason.

**The measurement ran on every `cargo test`.** Two 10 MiB pictures, ~6 s
in a debug build, for a number cargo hides and an assertion the tests
above already make. It is `#[ignore]`d, and `doc/toolbox.md` has a row
of its own for it (release, `--nocapture`), which is where
`attachments.md` now points. Re-run under the new code in debug: 5.28 s
against 21.9 ms, the same shape as the recorded 6.2 s / 24 ms. The
release numbers on the page were not re-measured — no release build on
this machine, where disk is short — and nothing in this pass changes
what the re-seal does per picture.

**Blob size leakage was written down nowhere.** A blob is the plaintext
and 117 bytes, unpadded, so the row's length is the file's length; a
record gets ADR-0041's padding and an attachment does not. Stated as a
fact and its reason in `doc/security.md` under what the server knows
anyway, and on `attachments.md` beside the framing. No ADR was written:
this pass records a property of the design as built, and
`doc/adr/` belongs to another agent this session.

Judgement calls, each open to veto:

- **The pending row waits for the debt, not merely for the notes.**
  Freeing it the moment no note names it would be simpler and would also
  have closed the finding. The debt is kept as the second condition
  because it is the only local record that the removal has not reached
  the account, and freeing before it has cannot be undone.
- **A misshapen hash is dropped, not quarantined.** The record is
  readable and every other entry on it is fine; `apply.rs` quarantines a
  row it cannot open, which is not this case.
- **`blob_path` returns a `Result` rather than taking a checked type.**
  An address type through `blobs.rs`, the engine and the facade is the
  tidier answer and a much larger diff than this task's remainder
  deserves; it is in the result's follow-ups.

A pre-existing wrinkle this pass leaves alone, also in the follow-ups:
naming an address again after its delete is queued does not take the
delete off the queue, so the pass tells the account to delete a blob a
note names, and the upload that follows is answered `blob_deleted`.
