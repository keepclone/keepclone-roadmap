# Result — F125

## Commit

Committed on `feat/F125-per-picture-delivery-state` as one commit,
`e9f2ba1`, on top of `8b8dcf1` (the lead's instruction for this run):

```text
feat(sync): say which of a note's pictures the account holds

A card and a note carried a picture's hash, type and size and nothing
about its delivery. The too_large mark a 413 writes stopped in the sync
crate, and a transfer pass counted what it moved without naming it, so
no tile could say "not uploaded yet" or "too large", nor learn when
either stopped being true.

Every attachment carries Delivery { Delivered, Owed, TooLarge }, read
from the blob table once per projection and per Note answer, so a
cleared mark reads Owed on the next answer. A pass that stores or
refuses a picture raises its card's ViewChanged and its open note's
NoteChanged; one that downloads raises a single AttachmentsArrived
naming exactly what landed, before the status. The status names the
notes holding a refused picture, off the health axis (ADR-0032), and
decodes no note unless a refused row exists. The two copies of
attachment_of are one function. The wire is untouched.

The arrival event was T049's, absorbed here.

Closes F125
```

## Summary

The defaults V1 to V9 are implemented as the plan wrote them.

```yaml
vocabulary:
  CardAttachment.delivery: Delivery { Delivered, Owed, TooLarge }, on a
    Card's and a Note's attachments alike
  CoreEvent::AttachmentsArrived { hashes }: one per transfer pass that
    downloaded something, exactly the hashes it landed
  Status.notes_with_pictures_too_large: note ids, empty when none;
    health, severity, loudness, remedy and the badge untouched
event order of a transfer pass: views, open notes, arrivals, status
reads:
  the delivery lookup: one query of the pending rows, refused ones
    included, per projection and per Note answer; never cached
  the too-large note ids: only after an EXISTS probe finds a refused
    row; otherwise no note is decoded
unchanged: the wire, blobs::pending()'s too_large = 0 filter, Transfer's
  u32 counts, attachments_not_on_device, mobile/lib
```

Where to look first: `application/cards.rs` (the one `attachments_of`
and `delivery_of`), `account/attachments.rs` (`transfer_pass` marking
open notes, the lookup and the refused-note ids), and
`application/sync.rs` (`transferred`, the event order).

## Changes

```yaml
core/crates/keepclone-sync:
  src/blobs.rs: Undelivered { owed, too_large }; undelivered(), one
    read of every pending row; holds_refused(), the EXISTS probe
  src/transfer.rs: TransferOutcome names addresses (uploaded, refused,
    downloaded as Vec<String>; freed a count); Moved carries them
  src/engine.rs: undelivered_blobs(), holds_refused_blobs()
  src/lib.rs: exports Undelivered
  tests/attachments.rs: count assertions read .len(); the new
    outcome-names test
core/crates/keepclone-core:
  src/account.rs: TransferOutcome mirrors the addresses; re-exports
    UndeliveredAttachments
  src/account/attachments.rs: UndeliveredAttachments; transfer_pass
    marks open notes naming a stored or refused address;
    undelivered_attachments(); notes_with_refused_attachments()
  src/lib.rs: re-exports UndeliveredAttachments
  src/application/messages.rs: Delivery, CardAttachment.delivery,
    CoreEvent::AttachmentsArrived, Status.notes_with_pictures_too_large
  src/application.rs: exports Delivery; project() reads the lookup once
  src/application/cards.rs: attachments_of and delivery_of, the one
    conversion both callers use
  src/application/editor.rs: its own attachment_of removed; read_note
    reads the lookup once
  src/application/sync.rs: transfer() raises views, changed_notes,
    arrivals, status; Transfer counts from len()
  src/application/status.rs: fills notes_with_pictures_too_large
  tests/application_sync.rs: seven of the load-bearing tests, the 413
    one asserting the card's ViewChanged and the open note's
    NoteChanged, and one pinning a picture deleted on the account as
    Delivered
  tests/attachments.rs: the cleared-mark test, at account level
  tests/application.rs: the card literal gains delivery: Owed
core/bindings/flutter:
  src/third_party/keepclone_core/application/messages.rs: the Delivery
    stub tests/vocabulary_stubs.rs requires
  src/frb_generated.rs: regenerated
mobile/packages/keepclone_core/lib/src/rust: regenerated (five files)
mobile/test:
  notes/list/note_card_metrics_test.dart: delivery on both literals
  support/golden_path.dart: the decoder reads delivery
  sync/status_fixture.dart: the notesWithPicturesTooLarge parameter
core/doc/architecture:
  application-api.md: the card's delivery field and how it is read; the
    status's too-large list under ADR-0032; the new event, its place in
    the fixed order, and why a download raises no NoteChanged
  attachments.md: the facade surface, where the too_large mark
    surfaces, and the known gap an upload answered 410 leaves (below)
```

## Tests

The shared target served another checkout's artifacts more than once
(see 40-log.md). The numbers below were taken after touching every
`.rs` under `core/crates` and `core/bindings`.

```yaml
cargo fmt --check:                     clean
cargo clippy --all-targets -D warnings: clean
cargo test:                            891 passed, 0 failed, 39 ignored
  (#[test] attributes 896 against 2054129's 887: nine added here)
codegen generate on touched sources:   git status clean
codegen 'randomly pick one' check:     prints nothing
mobile fvm dart format .:              0 changed
mobile fvm flutter analyze:            no issues
mobile fvm flutter test:               1061 passed (on 8b8dcf1)
keepclone_core fvm flutter analyze:    no issues
keepclone_core fvm dart format .:      0 changed
mobile fvm flutter test tool/measure:  3 passed (release library and
  second_device built from this branch, backend on :8080; the library
  held this branch's EXISTS query before and after the run)
grep of the vocabulary:                3 (>= 3)
generated Dart naming AttachmentsArrived: 3 files (>= 1)
diff of mobile/lib against 8b8dcf1:    empty
person-facing wording under core/crates: none
```

Each load-bearing test was seen red against its mutation; the table is
in 40-log.md. `live_sync` and `live_attachments` were not run (V9: the
wire is untouched).

**Two claims no test observes.** The `EXISTS` guard that keeps the
too-large list from decoding notes, and "once per projection, once per
`Note` answer" for the delivery lookup, are cost claims. Nothing on
those paths counts reads or decodes, so they rest on the code and on
`T040`'s measure; the plan's Risks rows say so.

## Documentation

`application-api.md` and `attachments.md` as listed above. ADR-0032
already records where a refused picture is said and needed no edit.
Left alone: `doc/architecture/wire-contract.md`, since the wire is
unchanged, and every mobile doc, since no shell code changed.

## Follow-up

- `T051` ("Answer what a drawable picture is in one place") is
  satisfied by this change: `cards::attachments_of` is the one
  function both callers use. The maintainer may close it.
- `T048` (the retry command) must reproject and raise `changed_notes`
  when it clears marks, or an open card keeps drawing `TooLarge` until
  the next pass. The plan's Risks say the same.
- The sync-screen card that lists `notes_with_pictures_too_large` is
  `F135`'s, and the tile and viewer marks are `F116`'s, as planned.
- Known gap, recorded rather than fixed: an upload answered deleted
  (410) moves the picture to `Delivered` and raises its card's
  `ViewChanged`, but no `NoteChanged` for an open note; the removal
  edit's `NoteChanged` on the next pass heals it (`attachments.md`).
