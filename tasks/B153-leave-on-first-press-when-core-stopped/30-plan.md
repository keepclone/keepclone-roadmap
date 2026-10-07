# Plan: B153

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| A way out the core does not answer | Leaves on the first use | The session cannot be closed and a stopped core answers nothing again in this process (editor.md, "Stopped"); a refused way out already leaves | Stay, locked, with B142's sentence; the next back leaves |
| Delete forever, Restore, a `Trash` not done | Leave, then say over the screen beneath: "The app could not reach its own core, so the note was not deleted." / "... not restored." / "... not moved to the trash." | The person lands where the note still shows, told why; the gone close and the trash notice already speak over what is beneath | Stay in the editor with the lock's sentence |
| Back with no answer | Leaves, says nothing | Leaving is what was asked; a lost act was said by the lock | Say the core sentence over the list |
| Delete whose window read gets no answer | Stays, says "The app could not reach its own core, so the note was not moved to the trash." | Nothing was asked yet; "Try again" never works on a stopped core | Leave too; or keep today's sentence until `B183` |
| Whether a way out locks | It does not; it logs once at severe | The screen is going: the lock's sentence would flash, then outlive the editor over the list | Lock through `_inTrouble`, as every other ask does |

## Analysis

- `_asked` (`open_note_editor.dart:545-555`) catches `CoreRefused`
  only. Everything that ends a session goes through it:
  `_closeSession` (`:536-543`), the discard's trash in `leave()`
  (`:444-466`), and `_leaving`'s act (`:1908-1914`).
- `_leave` (`note_editor_screen.dart:218-234`) awaits `restore()` and
  `leave()`, then pops; a throw skips the pop. `_confirmDeleteForever`
  (`:930-953`) the same. `_trash` (`:849-879`) pops after `trashIt()`
  and says the notice only when it answered taken.
- `restore()` (`:1877-1881`) goes through `_changed`, which locks on
  trouble and throws nothing; nothing tells the screen the restore was
  not done.
- `_closeOnceGone` and `dispose` call `unawaited(_editor.leave())`.

## Implementation Strategy

1. `_asked` answers one of three: taken, refused, not answered. A
   failure that is not a refusal is logged once at severe (through its
   `toString`, as `_inTrouble` logs) and does not set `_trouble`.
   `leave()`, `_closeSession` and `_leaving` therefore throw nothing.
2. `trashIt()` and `deleteForever()` answer that outcome (a small enum
   in `open_note_editor.dart`). `restore()` answers whether it was not
   done because the core did not answer, now or before (the editor
   holds `trouble`).
3. The screen takes the messenger, navigator and route before any
   await, as `_trash` does, and after a way out not answered pops and
   says its sentence through that messenger. Back says nothing.
4. `_trash`: a window read that fails with anything but `CoreRefused`
   says the core sentence and stays; `CoreRefused` keeps today's
   sentence.
5. The sentences go beside `sayItWasDeletedForever` in
   `widgets/say_why_disabled.dart`, taking a messenger.
6. Remove `_allButClose` from both test files; those tests stop every
   command.

Rejected: popping in `_leave` before awaiting (loses the discard's
answer, `B141`); catching in the screen around each call (four places
to forget, and the gone close's unawaited `leave()` still throws).

## Files to Modify

- `mobile/lib/notes/editor/open_note_editor.dart` — `_asked`,
  `_leaving`, `trashIt`, `deleteForever`, `restore`, their comments.
- `mobile/lib/notes/editor/note_editor_screen.dart` — `_leave`,
  `_trash`, `_confirmDeleteForever`, their comments.
- `mobile/lib/notes/editor/widgets/say_why_disabled.dart` — the three
  sentences.
- `mobile/test/notes/editor/open_note_editor_test.dart`,
  `mobile/test/notes/editor/note_editor_screen_test.dart` — the claims
  below; `_allButClose` goes.
- `mobile/doc/architecture/editor.md` — in the lock's section, the row
  "does not lock: the ways out ... — B153's"; the Delete section's two
  tables (a window read and a `Trash` with no answer); "A session is
  closed by leaving" (a `CloseNote` with no answer is logged and the
  way out completes); a heading with a `trap:` block for the rule a
  next reader would break: a way out never waits on, or throws for, a
  core that does not answer.

## Task Checklist

1. Check the assumptions below against the tree, and that `B141` has
   landed (`leave()` answers the trash's answer).
2. Write the tests; see each red at the base.
3. Change the editor, then the screen, then the sentences.
4. Remove `_allButClose`; update the doc.
5. Run the product checks.

Claims the tests must prove (the screen test's `_Note.stops`, and the
editor test's `stopsAnswering`, throw `CoreUnavailable(stopped)` where
the reply would be, as the bridge's typed calls meet a stopped actor;
a stopped core answers no later command, so a fake stops every command
from the moment of the stop):

- Back, every command stopped after the draw: one back pops, nothing
  is said, `CloseNote` was sent once, and no error escapes.
- Delete forever, stopped: one tap on the dialog's Delete pops and
  the "not deleted" sentence is on the screen beneath.
- The More sheet's Restore, stopped: pops; the "not restored" sentence
  is on the screen beneath and the lock's sentence is not.
- Restore on a note the core had already stopped under (locked by
  trouble): the same.
- Delete, the core stopped after `TrashWindow` answered: the yes pops,
  says "not moved to the trash", and offers no Undo.
- Delete, the window read not answered: stays, the core sentence, no
  "Try again"; refused: "The trash could not be read. Try again."
- A wordless new note, stopped: back pops; "Empty note discarded" is
  not said.
- A gone note whose `CloseNote` meets a stopped core: no uncaught
  error.
- `leave()`, `trashIt()` and `deleteForever()` throw nothing on a
  stopped core, and `leave()` still sends `CloseNote` once.
- A refused `Trash`, `DeleteForever` or `Restore` keeps today's
  behaviour (leaves, says nothing new).

## Boundaries

- Do not change what an edit, a read or a button act does on trouble
  (`_inTrouble`, `_changed`, the lock); only the ways out.
- Keep a refused way out as it is: it leaves, with nothing new said.
- Keep `leave()` answering a second call false at once (`B154`
  relies on the second back popping).
- Keep the `TrashWindow` read (`B183`'s to remove) and `_trash`'s
  `unreadable` guard.
- Do not touch `_followTheLock` (`B139`) or `_leave`'s snackbar
  timing (`B128`).
- No core or message change. No new dependency.
- Shared files: `open_note_editor.dart` with `B141` (`leave()`), and
  `note_editor_screen.dart` and `editor.md` with `B139`. **Land after
  `B141`** (`depends_on`). `B139` may land before or after.

## Definition of done

Product checks, from `doc/toolbox.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step: a stopped core cannot be brought about on a phone on
demand; the widget tests drive the real screen.

Assumptions about the tree at 688e613c, after `B141`:

- `_asked` is the only place a way out's command is awaited; nothing
  else in `leave()` can throw (`_readHoldsNothing` catches `Object`,
  `_picksAnswered` waits on futures that complete).
- `_allButClose` is used only at the lines named in
  `10-description.md`.
- No other screen calls `trashIt`, `deleteForever` or `restore`.

## Risks

- A test that waited for an uncaught error to fail it would now pass
  silently; the claims above check the pop and the sentence, not only
  the absence of an error.
- Noticed, not this task's: a More-sheet Restore on a trashed note
  locked by a refusal (not trouble) is not sent and leaves silently,
  as today.
