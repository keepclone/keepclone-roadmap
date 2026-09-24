# Plan — B101

One task, core and shell together: the core change is one session
method and its docs, the shell change one sentence in one dialog. They
are independent in the tests (the shell's run over the fake core), but
the sentence is only true once the core half lands, so they ship
together. **No message changes**: `RemoveAttachment` exists and keeps
its reply; only its undo behaviour changes. The bindings are not
regenerated; the task needs no runs-alone slot.

## Analysis

```yaml
the write path today:
  application/editor.rs (run):  Editing::Remove -> Account::remove_attachment
  account/attachments.rs:       session.remove_attachment(address)
                                then engine.write_note_removing_blob
  keepclone-document session.rs (remove_attachment):
                                run(editor::remove_attachment)
                                -> caret_moved(), one ordinary commit
  editor/text.rs (remove_attachment):
                                every tagged key of the hash deleted,
                                finish(document, true) -> commit()
                                -> one undo step
  keepclone-sync engine.rs:     merge_edit, and queue_delete unless another
                                note names the address, in one transaction
what undo re-inserts today:
  the document entry only (the attachments map is an observed-remove set
  in a Loro map, loro/document.rs ATTACHMENTS). The blob_deletes row is
  untouched, send_blob_deletes sends it regardless of what notes name,
  free_unnamed keeps this device's bytes because the note names them
  again. Result: drawn here, BlobDeleted everywhere else.
redo left over:
  none of B101's making: a commit outside undo pushes nothing on either
  stack and keeps both (B105's measurement). A redo step the person
  already had stays and redoes their own edit.
the attach step (read in loro-internal 1.16 undo.rs perform and
map_delta.rs transform):
  an excluded commit is composed into the stack items like an import;
  a map diff transformed over one that touched the same key drops the
  key. The attach's undo therefore writes nothing after the delete,
  and Loro pops the next item in the same press ("this undo is a
  no-op"): the spent attach is skipped, the step below it is taken,
  and only what was written is pushed to redo. So the attach can
  neither be undone nor redone back onto the note. To be proven by
  the tests below, not assumed.
  corrected in execution (40-log.md): undo.rs transforms with
  left_prior = true, which keeps the key. The attach's undo writes
  the removal again and counts as executed: a dead press (changed,
  nothing shown), and the next press takes the step below. Its redo
  recomputes empty and is skipped. The entry never comes back.
a delete pulled from another device:
  an import, never an undo step; the same transform drops the local
  attach's undo. Expected green today; pinned as a guard.
the trash (B087):
  RemoveAttachment is Command::Edit, in writes_into_the_note; pinned
  by a_picture_on_a_note_in_the_trash_is_not_removed. Unchanged.
a note no session holds:
  not reachable: Account::remove_attachment answers NoteNotOpen, and
  no list command removes a picture (Keep has none either).
callers of Session::remove_attachment / editor::remove_attachment:
  account/attachments.rs and keepclone-document tests (operations.rs,
  convergence.rs) only. fork.rs calls Document::remove_attachment,
  the trait method, not the editor's.
```

## Implementation Strategy

`Session::remove_attachment` itself commits outside undo. The rule sits
on the one operation that removes a picture, so no path can write the
removal as an undo step.

```yaml
D1 the session method, not a routing layer (open to veto):
  Session::remove_attachment(hash) -> Result<Edit, DocumentError>,
  same name and signature:
    caret_moved()                 # as today: the person acted, from the
                                  # viewer; ends the typing step, so the
                                  # split B080 measured is not relied on
    document.commit()             # pending writes stay the person's
    wrote = editor::remove_attachment(document, hash)?   # uncommitted
    if wrote: document.commit_outside_undo()
    Edit { changed: wrote, .. }
  editor::remove_attachment stops committing and answers bool, like
  editor::strip_labels and editor::write_trash_stamp; a hash the note
  does not hold writes nothing.
  rejected:
    a new session method routed from the account, B105's shape: B105
      routed because set_meta is a generic register write with undoable
      uses; remove_attachment has one meaning and one caller, and
      leaving it undoable beside a new method keeps an undo path open
    clearing the note's undo history (the description's option B):
      loses the person's earlier steps for nothing the outside commit
      leaves open
    keeping the step and un-queuing the delete on undo: the maintainer
      decided on no undo, and ADR-0014 §5 says so
D2 the blob path is unchanged: Account::remove_attachment still calls
  write_note_removing_blob after the session write; the queued delete
  and the free behave as today.
D3 the dialog (open to veto on the words): _confirmDeletion keeps its
  title and buttons and gains the body "This cannot be undone." and
  `scrollable: true`, as confirm_delete_forever.dart's _confirm has, so
  a large text scale does not cut the sentence off. It stays the
  viewer's own function: folding it into one shared yes/no dialog is
  T063's (which lists three copies; this is a fourth).
D4 the shell has no undo logic of its own for pictures: can_undo rides
  on the core's reply, so the core tests pin "the tile does not come
  back". The fake in note_pictures_test.dart is not touched: no test
  there reads canUndo after a remove.
```

## Files to Modify

```yaml
core/crates/keepclone-document/src/editor/text.rs:
  remove_attachment uncommitted, answering bool; its doc comment says
  the caller decides whose undo step it is
core/crates/keepclone-document/src/session.rs:
  remove_attachment as D1, documented as strip_labels and
  write_trash_stamp are: why no undo step (the bytes go with it,
  ADR-0014 §5), what stays, that a spent attach step is skipped
core/crates/keepclone-core/src/account/attachments.rs:
  remove_attachment's doc comment: not an undo step, and why
core/crates/keepclone-document/tests/session.rs:
  the session method's own tests
core/crates/keepclone-core/tests/application_editor.rs:
  the behaviour tests below, beside the picture tests
core/doc/architecture/document.md:
  the rule list (three writes outside undo -> four; this one is an
  operation of the person's, the others are the session's own), the
  operation table's remove_attachment row, and a paragraph in the trap
  "A write the session makes on its own has to be kept out of undo"
  after the trash stamp's (its binds already cover session.rs; add
  account/attachments.rs to binds only if the paragraph names it)
core/doc/architecture/application-api.md:
  "attach is an Operation and remove is too: ... take an undo step" ->
  the remove takes none, and why
core/doc/architecture/attachments.md:
  the remove_attachment row: no undo step
mobile/lib/notes/pictures/attachment_viewer.dart:
  _confirmDeletion as D3, and its doc comment
mobile/test/notes/pictures/attachment_viewer_test.dart:
  the dialog's sentence, in the "deleting asks first" group
mobile/doc/architecture/pictures.md:
  "The viewer": the dialog's sentence, and that the delete is no undo
  step ("an edit of the note like any other" is no longer true)
```

## Task Checklist

1. Baseline: `cargo fmt --check`, `clippy`, `cargo test` counts, and
   `fvm flutter analyze` / `fvm flutter test` counts, before any edit
   (cargo once the lead frees a target directory).
2. Core behaviour tests, each seen red on today's code:
   - "milk" typed, a picture attached, the picture deleted: Undo does
     not bring the entry back; the undo that answers changed takes the
     typing (the attach step is spent); Redo puts "milk" back and no
     entry
   - a picture attached and deleted with nothing else done: no Undo
     and no Redo brings the entry back
   - after the delete, `can_redo` is what it was before it (no step of
     the delete's own)
3. Guards, expected green today (a red one is in scope, not a
   follow-up):
   - a picture deleted on another device and pulled into the note open
     here: Undo and Redo here never bring the entry back
   - the delete is still owed after the delete and after an Undo (the
     account is still told to delete the bytes)
   - a picture on a trashed note is refused (the B087 test, unchanged)
4. The session method's tests in keepclone-document: the removal is no
   undo step, the step before it is the next undo, a hash not held
   commits nothing, a pending write is committed as the person's
   before the removal. Red-checked by mutation (commit as a step).
5. `editor::remove_attachment` and `Session::remove_attachment` as D1;
   the account's doc comment.
6. The three core doc places; grep the core docs for any other
   sentence calling a picture's removal an undo step.
7. Shell: the widget test for the sentence, seen red; then D3; then
   `pictures.md`. `fvm dart format .`
8. The gate.

## Boundaries

```yaml
- no Command, Operation, Reply, Failure or Note field changes;
  core/bindings/ and mobile/packages/keepclone_core/ untouched
- write_note_removing_blob, blobs.rs (queue_delete, free_unnamed,
  send_blob_deletes) untouched: the bytes are freed as today
- Session::add_attachment, and every other session operation, keep
  their undo behaviour: attaching stays an undo step
- strip_labels, write_trash_stamp and NoteWrite::on_session untouched;
  loro/document.rs's UndoManager setup untouched (commit_outside_undo
  is the mechanism, not a new origin)
- writes_into_the_note and the B087 refusal untouched
- the viewer's title, its Cancel/Delete buttons and dismiss-as-Cancel
  stay; no shared dialog widget is introduced (T063)
- note_pictures.dart and open_note_editor.dart untouched
- no ADR edit: ADR-0014 §5 already says "with no undo"
- the undo of an attach before any delete (the entry leaves without a
  queued delete) is not changed here; see Risks
```

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                            # green; count =
                                                 # baseline + new
cd mobile && fvm dart format .                   # no files changed
cd mobile && fvm flutter analyze                 # no issues
cd mobile && fvm flutter test                    # green; count =
                                                 # baseline + new
grep -n "commit_outside_undo" \
  core/crates/keepclone-document/src/session.rs  # a line inside
                                                 # remove_attachment
grep -n "This cannot be undone" \
  mobile/lib/notes/pictures/attachment_viewer.dart   # one line
grep -n -A2 "remove is too" core/doc/architecture/application-api.md
                   # no longer "both ... put an entry on the record and
                   # take an undo step" (lines 573-575 at 41bbf91)
git diff --stat -- core/bindings mobile/packages   # empty
```

Every new behaviour test was seen red before the fix (`40-log.md`
names each), and the acceptance criteria in `10-description.md` hold.

## Risks

- **A spent attach step lights Undo.** A note whose only step is the
  attach of a picture since deleted answers `can_undo` true, and the
  press writes nothing and goes dark (Loro pops the spent item and
  finds nothing below). Accepted, as B080's spent strip step is; open
  to veto. What shows it: the second test in step 2.
- **Loro keeps the attach's undo writing.** If the map transform does
  not drop the key as read, the attach's undo writes a delete and
  pushes a redo that re-adds the entry. What shows it: step 2's redo
  assertions. Then the executor stops and reports; a post-rewind strip
  keyed on owed deletes (B080's shape) is the maintainer's call.
- **Found in preparation, outside this task:** an Undo of an attach
  takes the entry off without queuing a delete; a transfer pass then
  forgets a still-pending blob's only bytes (`free_unnamed`, "no note
  ever named the address"), and a Redo names an address with no bytes
  anywhere. Reported to the lead as a finding; not fixed here.
