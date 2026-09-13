# Log: F083

## Baseline, before the first edit

Branch `feat/F083-one-note-per-attachment` cut from `main` at `801238a`,
which carries B032 (done). `roady task path` warned that the plan is older
than B032's result; the plan already says to read `note_service.dart` as
B032 left it, and it was read that way.

```yaml
fvm flutter analyze: No issues found
fvm flutter test: All tests passed (2313)
cairn arch check: no findings
cairn adr check: no findings
grep plaintextHash|addressForPlaintext|... lib test (outside _gen): >-
  blob_repository, blobs_table, blob_service, blob_store; tests
  attachment_viewer, blob_store (13), blob_collector, note_attachments
grep -i dedup (the plan's file list): >-
  architecture.md:43, http_blob_transport_test.dart:141,
  attachments.md:44
grep plaintext doc/encryption.md: "265"
grep "another note may|same blobs, which is what content": >-
  editor_session.dart:231, note_service.dart:428 and :801,
  attachment_viewer.dart:14, attachments.md:218, attachment-grid.md:166,
  attachment_viewer_test.dart:193
grep "trashedAt != null" note_record_handler.dart: nothing (the rule is in note_service.dart)
grep copyHeld note_record_handler.dart: nothing
grep "else download|local first" ADR-0014: "231"
grep prepareFork|prepareDeleted record_handler.dart: nothing
```

Every line is where the plan expects it before the change.

## Judgement calls inside the plan

- **`_ownAttachments` refuses to run inside a transaction** (a
  `StateError`, like `markDirty` refusing to run outside one). The plan
  draws the boundary; the rail makes a seal moved into a resolution fail
  at once instead of silently holding the database.
- **`endSession` asks twice when it has to.** It seals first only when
  `_heldNotes` already names the note, so a plain close reads nothing
  extra. If that first look finds no row, or a version is held between the
  look and `_openNotes.remove`, it asks again after the remove. From then
  on a note holding nothing cannot come to hold anything (`_mustWait`), so
  an empty second answer is a release that finds nothing to copy.
- **`releaseHeldVersions` checks "open" before it seals, not after.**
  Sealing first and then skipping an open note would leave pending blobs
  no note names. The gap between the check and the release grows by the
  seal, and that gap is B032's.
- **Keep mine queues the copy once.** Emptying the list and trashing are
  one `_writeThenQueue`, so the copy's version names none even if the copy
  was already in the trash and the trash itself changed nothing.
- **The handler rewrites only the `attachments` key** of a prepared
  payload (`_naming`), so the envelope and any field a newer writer added
  stay as the row froze them. An empty list leaves no key, as
  `NoteSnapshot.toJson` does.
- **`RecordGateway.prepareFork` returns the row's own string** when the
  handler hands the map back untouched, so every kind without a hook
  resolves byte for byte what it did before.
- **`TestServices` wires a signed-in blob service by default**, over its
  own `blobStore` and a server that fails every call. A test that wants
  nobody signed in passes `blobService: () => null`. The fake server moved
  to `test_blobs.dart` as `UnreachableBlobServer`, because three test files
  and the support file now need it.

## Plan corrected: four files outside Files to Modify

Criterion 6 covers every comment in `frontend/`, and two more described
the old rule: `NoteRepository.addAttachment` ("which is also what content
addressing already says") and `AttachmentApiClient.upload` (a 200 is "the
same image on a second note"). `test_blobs.dart` took the shared helper
and fake. The held-release tests went into `editor_session_test.dart`,
where B032's seams and helpers for `endSession` already are. All four were
added to the plan's list.

`note_service_test.dart` needed nothing: none of its `resolveDeleted`
tests passes a trashing branch. The rejoin test "is dropped rather than
restored when the edit was a trash" already goes through the reconciler,
which is the test the plan's `trashing_branch_copied` risk names.

## A test deleted, not rewritten

`note_attachments_test.dart` "names one address once when two notes hold
it" built the state this task makes impossible, and it never tested the
`select distinct` it was named for: the repository collects into a `Set`
either way.

## What the tests can and cannot see

Each guarantee was broken in a scratch copy, one at a time, and restored
(`cmp` against the copy):

```yaml
engine resolves the frozen row, not the prepared one:
  fails: the three gate tests that compare the copy's addresses
trashing rule removed from prepareDeleted:
  fails: [is dropped rather than restored when the edit was a trash,
          seals nothing for an edit that was a trash]
keep mine does not empty the copy:
  fails: all three keep-mine tests
every copy takes every address over:
  fails: nine tests across the gate, the rejoin pass and the releases
prepare moved inside the transaction, guard removed:
  fails: seals nothing while the transaction that writes the copy is open
prepare moved inside the transaction, guard kept:
  fails: all four gate tests (the guard throws)
endSession seals after _openNotes.remove:
  fails: nothing
```

The last one is expected, not a gap in the tests. Once B032 landed, a note
holding a version holds the next one whether it is open or not, so the
version that arrives while the editor seals is held either way. Sealing
before the remove is what the plan asks for and what the code does; no test
can tell the two orders apart.

## Review, 2026-09-13: three changes from the maintainer

- **The signed-out skip is logged.** `_ownAttachments` left a picture off
  without a word when there was no blob service, while `copyHeld` logs its
  own three failures. `_sealedAgain` now logs an info line for that case.
  `NoteService` takes an optional `Logger` the way `BlobService` and
  `EditorSession` do, and `TestServices` passes one through
  (`noteLogger`). The gate's signed-out test checks for exactly one info
  record. With the line removed, that test and nothing else fails.
- **Implementation alternatives left ADR-0014.** Sealing inside the
  transaction, sealing after it, and sealing later on the attachment loop
  describe how the change is built, not what was decided. They are now a
  yaml block under the trap in `attachments.md`. The ADR keeps the four
  product-level ones and has 16 alternatives. §4's two-sentence paragraph
  "Decided before the transaction that writes the copy" still gives the
  same reasons in the ADR. It was left, and it was raised with the
  maintainer.
- **F084 gains the keep-mine gap.** This went through `task-update` rather
  than a hand edit. Context now says `keepMineOf` drops a picture only the
  original had, and gives the maintainer's rule: a local write that drops
  an entry deletes that blob, unless the same write moved it. It also says
  ADR-0014 §5 will need the third act. Checking the rule against the fork
  path found a case it does not describe. `RecordGateway.receive` flushes
  and then applies the account's version over a note whose edit is still
  queued. A picture only that edit named leaves the note's list at the
  apply, and it reaches the copy one transaction later, at the gate. That
  was added to F084 as an open question, not decided. Scores and status
  are unchanged. The goal and criteria did not change, and
  `ai_confidence` was already 3, so only its reason was updated.
- **Both follow-ups resolved by the maintainer.** The detach wording is
  already covered by F084's acceptance criteria. The launch release needs
  no device check: moving a picture needs no service, so without one only
  pictures both notes name are left off, and those stay on the held
  version. The restore path always runs inside a flush and so always has
  a service.

## Second review round, 2026-09-13

- **§4's transaction paragraph is one sentence**, at the maintainer's
  call: "A copy's pictures are decided before the copy is written." The
  reasons live under the trap in `attachments.md`.
- **F084's open question is answered, by the maintainer.** It follows
  from ADR-0014, where the device that removes a picture is the one that
  deletes it:
  - Applying a version from the account never deletes on the server. On
    the fork path the picture was never in the account's version, and the
    conflict copy takes it over at the gate.
  - An apply may free local bytes, but never those of a blob still
    waiting to upload.
  - It is not a third act. §5 keeps two, with the first widened to "a
    local write drops an entry the same write did not move".

  F084 records all three as decided. What is left open there is where
  the rule lives, an implementation shape for preparation.
  `ai_confidence_reason` changed to match; scores and status did not.
