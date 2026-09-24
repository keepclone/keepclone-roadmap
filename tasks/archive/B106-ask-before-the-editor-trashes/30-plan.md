# Plan: B106 — Ask before the editor's more sheet trashes a note

Shell only (`mobile/`). No core, wire or ADR change.

## The fork, and its default

```yaml
A_ask_first:               # DEFAULT, open to veto
  what:  Delete opens "Delete note?" with the account's window;
         Delete trashes and leaves, Cancel stays
  for:   the old client asked (F049, the maintainer's request); a
         feature the old client had is not dropped. The note leaves
         every device, and this shell offers no Undo after the editor
         trashes (see Boundaries), so the question is the only guard
  cost:  one tap more than Keep; one TrashWindow read per Delete

B_keeps_way:               # the alternative
  what:  no dialog; trash, leave, and an Undo snackbar on the list
  for:   Keep does exactly this; one tap
  cost:  this shell has no Undo after the editor trashes, so B is not
         "leave it as it is" but "build the Undo" (the list has to
         learn that the editor trashed); until then B is a bare,
         unguarded trash. B closes B106 as "won't ask" and turns it
         into that Undo finding
```

The maintainer filed B106 as "ask before", so A is the plan below.

## Analysis

```yaml
editor today:
  note_editor_screen.dart:
    _strip:  EditorBottomBar(onDelete: () => unawaited(_trash()), ...)
    _trash:  await _editor.trashIt(); pop if mounted
    _confirmDeleteForever: an inline AlertDialog ("Delete forever?",
             Keep / Delete) on a trashed note's sheet
  widgets/editor_bottom_bar.dart:
    _openMoreSheet: a live note's "Delete" pops the sheet, calls
             onDelete; a trashed note's "Restore" / "Delete forever"
  open_note_editor.dart:
    trashIt -> _leaving: marks the way out taken, closes the session,
             then sends Trash (the "session is closed by leaving" trap
             in architecture/editor.md)
list today:
  widgets/confirm_trash.dart: confirmTrashNotes(context, count:,
             windowDays:) -> Future<bool>; dismissed reads as false
  notes_list_screen.dart _trashSelection: reads
             widget.core.trashWindow(); on a throw says "The trash
             could not be read. Try again." and stops; asks; trashes;
             offers Undo
slices:
  list -> editor edge exists (note_editor_screen.dart,
             widgets/say_why_disabled.dart); editor -> list does not,
             and adding it makes a two-way edge the maintainer does not
             want (T077's reason)
editor's own lock (F140): a trash pulled from another device while the
  note is open locks it and says "This note was moved to Trash." once,
  with Restore (_followTheTrash). B105 (in flight, core) changes what
  that Restore records in undo; nothing here touches it
no Undo after the editor trashes: the editor pops and the list's
  _pushAndDrainOnReturn says nothing. The old client offered one
  (F049's criteria); a separate finding, not this task
```

## Implementation strategy

1. **Move `confirm_trash.dart` into the editor slice** (open to veto),
   words and signature unchanged:
   `mobile/lib/notes/editor/widgets/confirm_trash.dart`. The list's
   import follows it, and `mobile/doc/slices/list/meta.yml`'s `editor`
   edge gains the path as a third `via`. Its `why` gets a line: the
   question to trash notes is asked from the list and the editor in
   the same words, and it lives in the editor because the edge already
   runs that way. Precedent: `say_why_disabled.dart` on the same edge.
2. **The editor asks before it trashes.** `_trash` becomes: read
   `widget.core.trashWindow()`; on a throw, say the list's sentence
   and stop; ask `confirmTrashNotes(context, count: 1, windowDays:)`;
   on no, stop; on yes, `trashIt()` and pop as today. `trashIt`,
   `_leaving` and the session trap are untouched: the way out is taken
   only after a yes.
3. **A note trashed elsewhere while the question is up** (open to
   veto): on a yes, if `_editor.acceptsEdits` is false by then, send
   nothing and stay. The lock has already said "moved to Trash" with
   Restore; leaving would drop the person out of a note they may want
   to restore. The same guard `_label` takes after its await.
4. **The editor page** says, beside the more sheet, that Delete asks
   the list's question with the account's window before it trashes
   and leaves, and why (the note leaves every device; the old client
   asked; Keep does not, and was not followed here). No history
   narration.

### Shapes rejected

```yaml
editor -> list edge:     a two-way dependency between list and editor
new leaf slice for the question (as F143 moved the palette into a leaf
  `colour` slice):       a slice, a page and a README row for one
                         function; T063 (one yes/no dialog for the
                         shell) is where a shared home is chosen for
                         all three confirm files. Open to veto if the
                         maintainer would rather make that home now
a third dialog, inline in the editor:
                         the words would drift from the list's
asking without the window (a fixed "7 days", or no number):
                         the window is the account's (ADR-0013); F049
                         and the list both name it
asking anyway when the window cannot be read:
                         the list refuses in that case; one press, one
                         answer wherever it is made
```

## Files to modify

```yaml
mobile/lib/notes/list/widgets/confirm_trash.dart:
  moved to mobile/lib/notes/editor/widgets/confirm_trash.dart
mobile/lib/notes/list/notes_list_screen.dart:    the import only
mobile/lib/notes/editor/note_editor_screen.dart: _trash asks first
mobile/doc/slices/list/meta.yml:  the editor edge's via and why
mobile/test/notes/editor/note_editor_screen_test.dart:
  the new tests; the _Note fake answers Command_TrashWindow (it falls
  to Reply.done today, which trashWindow() reads as trouble) and can
  refuse it
mobile/doc/architecture/editor.md:  the sentence (strategy 4)
```

## Task checklist

1. Branch from `main` **after F143 is merged** (F143,
   `feat/F143-editor-on-the-notes-colour`, edits
   `note_editor_screen.dart`, `editor_bottom_bar.dart`,
   `architecture/editor.md` and both slices' `meta.yml`). Keep this
   task's hunks to `_trash`, the import and the edge.
2. Baseline: `fvm flutter analyze`, `fvm flutter test`,
   `cairn arch check`.
3. Write the tests below; see each fail on today's code, for the
   reason it names.
4. Move the function, repoint the list's import, update the list's
   edge. `cairn arch check` reports no error.
5. Make `_trash` ask; tests green.
6. The editor page's sentence.
7. The done gate; `50-result.md` with the device steps below.

### What the tests must show (claims, not recipes)

- a live note's more sheet Delete asks "Delete note?" naming the
  window the core answered (one other than 7), and no `Trash` has
  been sent while the question is up
- Delete in the dialog sends exactly one `Trash`, and the editor's
  route is gone
- Cancel sends no `Trash` and the editor stays; tapping outside the
  dialog does the same
- a `TrashWindow` the core refuses asks nothing, sends no `Trash`,
  keeps the editor and says "The trash could not be read. Try again."
- a note trashed elsewhere while the question is up sends no `Trash`
  on Delete and stays, locked (strategy 3)
- a trashed note's sheet still offers Restore and Delete forever, and
  neither shows "Delete note?" (a regression guard: it may pass before
  the change, and the result says so)
- the list's batch trash still asks as before: its existing tests stay
  unchanged and green

## Boundaries

```yaml
- no Undo snackbar after the editor trashes: the old client had it and
  this shell does not, but it is a separate finding (the list has to
  learn the editor trashed; a different change)
- do not touch the editor's inline "Delete forever?" dialog
  (_confirmDeleteForever): its words differ from the list's
  confirmDeleteForever, which is T063's or its own finding
- do not merge confirm_trash.dart with confirm_delete_forever.dart or
  confirm_label_delete.dart: that is T063
- do not change the dialog's words, buttons, or confirmTrashNotes'
  signature: the list's tests pin them
- do not touch OpenNoteEditor.trashIt / _leaving: the way out is taken
  there, after the yes, and the session trap depends on it running
  exactly once
- do not touch _followTheTrash, the lock or its snackbar (F140), nor
  anything Restore does (B105 changes its undo in the core)
- no editor -> list import; no new slice
- frontend/ is read-only
```

## Definition of done

```sh
cd mobile && fvm dart format .           # changes nothing
cd mobile && fvm flutter analyze         # No issues found
cd mobile && fvm flutter test            # all green
cairn arch check                         # no error (notices only)
ls mobile/lib/notes/list/widgets/confirm_trash.dart   # no such file
grep -rn "confirmTrashNotes(" mobile/lib # three: the definition in
                                         # editor/widgets, the list's
                                         # call, the editor's call
```

Plus every acceptance criterion in `10-description.md`.

### Device steps for `50-result.md`

On a build with this change:

1. Set the trash window in Settings to something other than 7. Open a
   note, More → Delete: "Delete note?" names that number.
2. Cancel: the editor stays; back, and the note is still in the list.
   Again, tapping outside the dialog: the same.
3. More → Delete → Delete: the editor closes and the note is in Trash.
4. Open that note in Trash: More offers Restore and Delete forever,
   and neither asks "Delete note?".
5. Select one note in the list, Delete: the same question, word for
   word.

## Risks

```yaml
- the fake falls to Reply.done for TrashWindow: an un-updated fake
  puts every Delete test on the "could not be read" branch, passing or
  failing for the wrong reason. Shows as that sentence on screen where
  the dialog was expected
- a conflict with F143 in note_editor_screen.dart or the slice metas:
  branching after F143 lands removes it; a conflict outside _trash,
  the import or the edge means the branch point was wrong
- the moved file's doc comment speaks of [count] notes: it still asks
  for a batch too; do not rewrite it beyond what the move needs
```
