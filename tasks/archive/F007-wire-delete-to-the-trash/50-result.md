# Commit

```text
feat(notes): wire the editor's delete to the trash

The more sheet's Delete entry has been a placeholder since the bottom bar
was built. It now trashes the note through NoteService, pops the editor and
offers an undo, which is the first time the deletion path runs outside
tests: trashed snapshot, retention window, DELETE /sync/records/{id}.

Trashing writes the same snapshot a pin does, so delete joins the entries
read-only disables. Which entries those are is NoteAction's own property
now rather than a name the sheet keeps a list of.
```

# Summary

Everything below the UI already existed and was tested. What was missing was
one call: `_MoreButton`'s exhaustive switch sent `NoteAction.delete` to
`showNotYetImplementedDialog`.

`EditorBottomBar` gains an `onDelete` callback beside `onUndo`, `onRedo` and
`onMarkup`, and `NoteEditorScreen` owns the act — it is the one action that
ends the screen, and the bar has neither the route to pop nor a messenger to
offer the undo on. The bar stays drivable from a widget test without a
session, a database and a sync module behind it, which is what it was shaped
for.

Nothing in the list layer changed: the query the list watches already
excludes trashed notes, so the card leaves on its own.

# Changes

**`note_actions_sheet.dart`** — `NoteAction.writes`, so `readOnly` disables
delete as well as labels. Trashing queues the same snapshot a pin does, so
on a note this device may not write it would put a row behind the gate and
make read-only a lie (`doc/adr/0024-unapplicable-records-are-quarantined.md`
— the same reasoning already written into `NoteEditorScreen`'s class
comment). The flag lives on the action rather than as a list in the sheet,
because which entries write changes as each feature lands.

**`editor_bottom_bar.dart`** — `onDelete`; `NoteAction.delete` leaves the
placeholder arm of the switch.

**`note_editor_screen.dart`** — `_trashNote`: trash, pop, say so. The
navigator and the messenger are read before the write, because both are
found through a context whose route is about to be gone; the messenger is
the app's root one, so the notice outlives the pop and lands over the list.

**No confirmation, and nothing waits for the server.** Trashing is an
ordinary edit that syncs as a snapshot
(`doc/adr/0013-deletion-via-tombstone-and-purge.md`), which is also what
makes the undo a `restore` rather than an unwind: it clears the stamp and
queues a snapshot of its own, so the undo reaches the other devices. The
note comes back with `updatedAt` moved, which is the honest outcome —
rewinding a timestamp on every device that already applied the trashing is
not something this model can do.

# Tests

`fvm flutter analyze` — no issues.

`fvm flutter test` — 762 passed, 10 skipped. The skips are the
live-backend file skipping itself with no server up; run separately below
against a real one, where all 10 pass and none skip.

**Widget tests.** The screen's delete tests are driven from
`NotesListScreen`, not from the editor alone, because half of what delete
does is leave the note out of the list:

- trashes the note, pops the editor and leaves the list — and the note is
  *trashed*, asserted on `trashedAt` rather than on the row being gone
- and says so, offering to undo it — the undo clears the stamp and the card
  comes back
- a note this device may not write cannot be deleted

In `editor_bottom_bar_test.dart`: delete calls back rather than opening the
placeholder dialog, and both writing entries refuse a frozen note while the
other three stay offered. The test that asserted delete was inert is gone,
and the placeholder sweep is now three actions rather than four.

**Against a real backend.** `a trashed note is purged once its window has
run out` in `test/integration/live_backend_sync_test.dart` walks the whole
path: device D trashes with a window already elapsed, the trashed snapshot
goes out, the purge follows it in the same pass, the account is left holding
only a tombstone for that id, and device B's next flush drops the note. Run
against `docker compose up --build -d` on `localhost:8080`: 10 tests, all
passed, none skipped.

# Documentation

`frontend/doc/architecture.md`:

- the bottom bar's placeholder list loses delete, and gains a paragraph on
  why deleting is the screen's though the control is the bar's
- the read-only paragraph covers the more sheet's two writing entries and
  says why trashing is one of them
- "What's not here (yet)" says the editor's delete is built, and that a
  deleted note is simply gone from view until F011 builds the trash screen

# Follow-up

- **F011** is unchanged and still needed: there is no trash screen, so once
  the undo snackbar passes a deleted note is gone from view until it purges.
- `doc/prototype.md`'s "Trash / soft-delete (7-day bin, Keep's window)" is
  still unticked, correctly — the bin is F011. That list has older drift in
  it (applying pulled changes and conflict resolution are both built and
  both unticked); left alone here rather than fixed in passing.
- The snackbar reads `Note moved to trash`. Worth a second opinion against
  Keep's own wording, which is the one product claim in this change that was
  not checked against the real app.
