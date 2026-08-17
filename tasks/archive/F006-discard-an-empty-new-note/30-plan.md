# Analysis

Position 29 of 34 in the v1 execution order.

The plan asked for the debounce to be checked against the code first, and it
mattered: `createNote` marks the note dirty at creation, and neither the 5s
debounce nor the 5s sync loop waits for the editor to close. A note left
empty on screen for about ten seconds is on the account by the time the user
backs out.

That would be a problem for a *deletion*. It is not one for a **trashing**,
which is what Keep's discard turns out to be — the note is created, and
backing out puts it in the trash. The trashed snapshot converges everywhere
and the retention window drops it seven days later, so the discard needs no
mechanism of its own and nothing has to beat the flush; it only has to run
before it, so the version taken on close is the trashed one.

# Implementation Strategy

Three seams, all of them already there:

- **What counts as content** is one predicate, used to decide "empty".
- **Which notes may be discarded** is `justCreated`, known only to the
  screen that created the note and carried to the session that will settle
  it.
- **Where the discard happens** is `NoteService.endSession`, which already
  settles a closing editor. It reads the note back from the database rather
  than trusting what the editor was showing, so the session has to wait for
  its last write before settling.

The user is told through a notice stream, the way conflict copies already
are: the editor is gone by then, and the list is the screen that can still
say anything.

# Files to Modify

- `notes/domain/note_content.dart` (new) — what counts as content.
- `notes/domain/note_service.dart` — the discard, and the notice.
- `notes/domain/editor_session.dart` — `justCreated`, and settling behind
  the last write.
- `notes/presentation/note_editor/note_editor_screen.dart` — carries
  `justCreated` to the session.
- `notes/presentation/notes_list/notes_list_screen.dart` + `_cubit.dart` —
  the button says the note is new; the screen says it was discarded.
- `doc/architecture.md` (root and frontend).

# Task Checklist

- [x] Backing out of a new note nobody wrote in trashes it and shows
      `Empty note discarded`.
- [x] An existing note that was emptied is kept.
- [x] Labels, pin and archive do not save a note from being discarded.
- [x] The discard runs before the commit on close, so one trashed version
      goes out rather than an empty live one and then a correction.
- [x] Tests at both levels: the rules in `note_service_test.dart`, the path
      the user takes in `notes_list_screen_test.dart`.
- [x] `fvm flutter analyze` and `fvm flutter test`.

# Risks

- **Deciding emptiness on a stale read** would trash a note that had just
  been typed into. Closed by having the session wait for its last write.
- A discarded note is only visible again once F011 builds the trash screen.
  Until then it is gone from the user's point of view, which is what the
  snackbar says.
