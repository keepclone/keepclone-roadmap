# Plan — B112

Core only: one session method, the editor function under it, their
tests and four core docs. **No message change** and **no shell code
change** (Analysis, last two blocks). The task needs no runs-alone
slot and can run beside `B107`.

## Analysis

Ranked by what the fix rests on; file:line at d04fe2b.

```yaml
1 the attach is an undo step:
  keepclone-document/src/session.rs:476-481  add_attachment ->
    self.run(editor::add_attachment): caret_moved, then the operation
  keepclone-document/src/editor/text.rs:499-509  editor::add_attachment
    -> finish(document, true) (editor.rs:93-100) -> document.commit():
    an ordinary commit, one undo step. An identical reference writes
    nothing (text.rs:504)
  keepclone-core/src/account/attachments.rs:84-115  attach_picture:
    seal, session.add_attachment (107), then write_note_with_blob
    (108-113): blob stored Pending and the note in one transaction
    (keepclone-sync/src/engine.rs:625-647)
2 the undo drops the entry with no delete owed:
  keepclone-core/src/application/editor.rs:196-216  undo/redo ->
    Account::edit_note(NoteOperation::Undo|Redo)
  keepclone-core/src/account/notes.rs:351-376  edit_note: session
    rewind, strip_purged_labels, engine.write_note (374). No blob
    bookkeeping; queue_delete is only reached through
    write_note_removing_blob (engine.rs:656-680)
3 the pass forgets the only bytes:
  keepclone-sync/src/transfer.rs:151-157  free_unnamed first, then
    upload_owed(&named): an unnamed row is never uploaded
  keepclone-sync/src/blobs.rs:380-394  free_unnamed: keeps a row only
    if a note names it, or it is Pending with a delete owed. An undone
    attach is neither: row and bytes forgotten ("no note ever named
    the address", 365-379)
4 the Redo that dangles:
  session.rs:545-550  redo re-adds the entry; notes.rs:374 stores it;
    the address now names bytes neither this device nor the account
    holds: BlobNotYetStored here and everywhere, for good. Uploaded
    first instead: the undo leaves the account's bytes with no delete
    owed, the orphan ADR-0014 "Nothing finds an orphan" says only a
    bug leaves
5 the pattern to copy (B101, 6016cf2):
  session.rs:498-511  remove_attachment: caret_moved(); commit();
    editor::remove_attachment (uncommitted, answers bool);
    commit_outside_undo() only if it wrote. Loro composes an excluded
    commit into both stacks like an import, keeping redo (B105's
    measurement; document.md trap "A write the session makes on its
    own has to be kept out of undo")
6 after the fix no undo step writes the attachments map:
  attach and removal outside undo; write_content (copy review,
  session.rs:513-530) already outside; an import is never a step.
  So B101's spent attach step, and its dead press, cannot arise
```

**Message change: no.** `Operation::AttachPicture`
(application/messages.rs:467) and `Reply::Edited { changed, automatic,
caret, can_undo, can_redo }` (527-536) keep every field; no `Command`,
`Failure`, `Event` or `Note` field moves. Only the *value* of
`can_undo`/`can_redo` answered after an attach changes. `core/bindings/`
and `mobile/packages/keepclone_core/` are not regenerated.

**Shell change: no.** `OpenNoteEditor._picture`
(mobile/lib/notes/editor/open_note_editor.dart:1356) answers through
`_answered` (477-479), which sets `_canUndo`/`_canRedo` from the core's
reply; `editor_bottom_bar.dart:135` enables Undo from it. After an
attach on a fresh note the button stays dark because the core says so.
No mobile test reads `canUndo` after an attach (the fake in
`open_note_editor_test.dart:1178-1184` answers `canUndo: true` to every
edit, generically). One sentence in `mobile/doc/architecture/pictures.md`
is V4 below, doc only.

**ADR-0014 holds as written.** §5 says the removal has "no undo"; it
says nothing about the attach, and "Keep mine" (the copy review's cost
line) is untouched. No ADR edit. ADR-0039 r9 ("reverts this device's
last operation") already has the removal as an exception, documented
in `document.md`; the attach joins it there.

## Implementation Strategy

`Session::add_attachment` commits outside undo, in `remove_attachment`'s
exact shape. The rule sits on the one operation that adds a picture.

```yaml
S1 the session method (same name and signature):
  caret_moved()          # the person's act: ends the typing step,
                         # forgets the pending toggle, disarms
  document.commit()      # a pending write stays the person's step
  wrote = editor::add_attachment(document, reference)?   # uncommitted
  if wrote: document.commit_outside_undo()
  Edit::changed() / Edit::unchanged()
  editor::add_attachment stops committing and answers bool, as
  editor::remove_attachment, strip_labels and write_trash_stamp do;
  its doc says the caller decides whose undo step it is
S2 the blob path is unchanged: attach_picture still calls
  write_note_with_blob after the session write
rejected:
  B: the undo queues the delete (blob bookkeeping on the rewind, and
     the attach's Redo silently does nothing) - maintainer, 2026-09-24
  C: free_unnamed keeps what an open session could redo (the sync
     crate learns session state; a process dying leaves the orphan)
  routing from the account (B105's shape): one meaning, one caller;
     an undoable variant left beside it keeps the path open
```

## Files to Modify

```yaml
core/crates/keepclone-document/src/editor/text.rs:
  add_attachment uncommitted, answering bool; doc comment
core/crates/keepclone-document/src/session.rs:
  add_attachment as S1, documented as remove_attachment is (why no
  step: the bytes are the only copy until uploaded, and an undo would
  drop the entry with no delete owed, ADR-0014 §5; what stays)
core/crates/keepclone-core/src/account/attachments.rs:
  attach_picture's doc comment: the attach is no undo step, and why
core/crates/keepclone-document/tests/session.rs:
  the session method's tests (T4-T8); holding_a_picture (~641) commits
  explicitly if editor::add_attachment's commit was what it relied on
core/crates/keepclone-core/tests/application_editor.rs:
  T1-T3 and T9 beside B101's "a picture's delete is final" group; the
  flipped B101 test (1252-1275)
core/doc/architecture/document.md:
  rule list (447-451: one operation outside undo -> two), operation
  table add_attachment row (1067-1068), the trap's removal paragraph
  (1256-1271) as V3
core/doc/architecture/application-api.md:579-585  "The attach takes an
  undo step" -> neither takes one, and why
core/doc/architecture/attachments.md:186-188  attach_picture row: no
  undo step; a wrong picture is deleted from the viewer
mobile/doc/architecture/pictures.md  (V4, one sentence)
```

## Tests

Each claim with the mutation a reviewer repeats; "red today" means seen
red on d04fe2b before the fix (`40-log.md` names each).

```yaml
T1 (application_editor) type, attach, Undo: the typing is taken back
   and the picture stays; Redo puts the typing back and the picture
   is still there, once. Red today.
   mutation: commit_outside_undo -> commit in add_attachment
T2 attach on a fresh note, Undo, TransferPass: the pending blob is
   uploaded (the server holds it) and AttachmentBytes answers its
   bytes. Red today. mutation: as T1
T3 the address never dangles: attach, Undo, TransferPass, Redo,
   SyncPass, TransferPass: every note naming the address has bytes
   behind it on the account. Red today. mutation: as T1
T9 an uploaded picture outlives an Undo: attach, TransferPass, Undo,
   SyncPass: the note still names it and no delete is owed or sent.
   Red today (the confirmed branch: the orphan). mutation: as T1
FLIP B101's undo_after_a_picture_delete_never_brings_it_back_and_
   reaches_the_typing: undone becomes [("",0), ("",0)] - the first
   press takes "milk" (AC3); redone stays [milk, milk]; doc comment
   loses the spent-attach sentence; renamed to what it now pins
   (the first undo after a picture delete takes the typing). Red today
T4 (session) an attach leaves nothing to undo (can_undo false on a
   note with no earlier step). mutation: as T1
T5 typing before an attach is still the next undo, and one undo
   leaves no other step. mutation: drop caret_moved()
T6 a pending write before an attach stays an undo step.
   mutation: drop the document.commit() before the add
T7 attaching the reference the note holds writes nothing (version
   unchanged, changed false). mutation: drop the contains check
T8 an attach leaves the redo it found (type, undo, attach, redo: the
   typing comes back). mutation: as T1
unchanged, green: the other four B101 application tests, B101's
   session tests, operations.rs attachments_are_added_and_removed_by_
   hash, the_note_answers_a_screen_everything_it_draws (can_undo true
   from its earlier edits), a_picture_on_a_note_in_the_trash_is_not_
   removed, application_copies (attach closes the note)
```

## Task Checklist

1. Baseline: `cargo fmt --check`, clippy, `cargo test` counts before
   any edit (cargo once the lead frees a target directory).
2. T1-T3, T9 and the FLIP written; each seen red.
3. T4-T8 written; T4 and T8 seen red, T5-T7 by their mutation after S1.
4. S1: `editor::add_attachment`, then `Session::add_attachment`;
   `attach_picture`'s doc comment.
5. The four docs (V3, V4); grep `core/doc` and `mobile/doc` for any
   other sentence calling an attach an undo step, or naming the spent
   attach step.
6. The gate below.

## Boundaries

```yaml
- no Command, Operation, Reply, Failure, Event or Note field changes;
  core/bindings/ and mobile/packages/keepclone_core/ untouched
- keepclone-sync untouched: blobs.rs (free_unnamed, queue_delete,
  addresses_notes_name), transfer.rs, engine.rs write_note_with_blob
- Session::remove_attachment, strip_labels, write_trash_stamp,
  write_content, undo, redo untouched; loro/document.rs's UndoManager
  setup untouched (commit_outside_undo is the mechanism)
- Account::edit_note and strip_purged_labels untouched: the spent
  label step and any loop over spent steps are B113's
- no mobile code or test; mobile/lib untouched; no ADR edit
- fork.rs and editor/content.rs call Document::add_attachment, the
  trait primitive, not editor::add_attachment: untouched
```

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test          # green; count = baseline + new
grep -n "self.run(|document| editor::add_attachment" \
  core/crates/keepclone-document/src/session.rs   # nothing
grep -n "commit_outside_undo" \
  core/crates/keepclone-document/src/session.rs   # a line inside
                                                  # add_attachment
grep -n "The attach takes an undo step" \
  core/doc/architecture/application-api.md        # nothing
grep -rn "attach step the removal spent" core/doc # nothing
git diff --stat -- core/bindings mobile/lib mobile/packages \
  core/crates/keepclone-sync                      # empty
```

Every new test and the FLIP seen red before the fix; the acceptance
criteria in `10-description.md` hold.

## Open to veto

| # | Question | Default taken |
|---|---|---|
| V1 | Does an attach keep a redo the person already had (type, undo, attach, redo brings the typing back)? | Yes: what `commit_outside_undo` does, and B101's removal does the same. Clearing it needs a new document call |
| V2 | Does the attach still end the typing step and forget a pending toggle? | Yes: the person's act, as today through `run` and as the removal |
| V3 | The trap paragraph on the spent attach step (`left_prior`, dead press) | Rewrite: the picture paragraph says attach and removal are both outside undo; keep one sentence on Loro keeping a map key over an excluded commit, since B113's label path rests on it |
| V4 | A sentence in `mobile/doc/architecture/pictures.md`, "Bringing a picture in" | Yes, doc only: an attach is no undo step; a wrong picture goes from the viewer's Delete. No mobile gate: no code changes |
| V5 | The FLIP rewrites a B101 test rather than adding a new one | Rewrite: it pins exactly AC3, and a second test for the same sequence would pin it twice |

## Risks

- **Loro folds the excluded attach into an open group.** A commit
  outside undo inside an open group does not close it (`document.md`,
  the strip's measurement); S1 ends the step first (`caret_moved`), so
  no group is open. What shows it: T5.
- **`holding_a_picture` relied on the editor's commit.** If the
  checkpoint export does not commit pending ops, the helper reads an
  empty note and B101's session tests fail at setup, not at their
  assertion. Fix in the helper, not in the editor function.
- **Merge with `B107`** (ready, touches `account/attachments.rs`):
  this task changes one doc comment there; a textual conflict at most.
