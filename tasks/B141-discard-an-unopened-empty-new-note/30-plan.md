# Plan: B141

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| A new note never drawn | Discarded without a read | Nothing on this device could have put content in it: the fields took no input and no pick starts before the first draw | Read anyway and keep on a refusal (today: a blank card) |
| The trash refused as well | Pop, say nothing more | The lock or "This note could not be opened." has said why; `leave` already pops on a refused `CloseNote` | Say a sentence of its own over the list |
| "Empty note discarded" after a refused trash | Not said, for every new note | It says something that did not happen; same line of `leave` | Leave the drawn-note path as it is |

## Analysis

- `leave()` (`open_note_editor.dart:444-466`): a new note with no words
  is read (`_readHoldsNothing`, `:508-525`), closed, and trashed when
  the read finds nothing. A refused read answers "not empty", so a
  note whose first read was refused is kept.
- `leave()` answers `true` after the trash whatever `_asked` answered.
- `isOpen` (`:266`) is false until a read has been drawn; nothing sets
  `_note` but `_show`.
- The screen (`note_editor_screen.dart:218-234`) says "Empty note
  discarded" on `true` and pops either way.

## Implementation Strategy

In `leave()`, for a new note with no words: when the note was never
drawn, treat it as empty without calling `_readHoldsNothing`; then,
for any empty new note, answer what `_asked` answered for the trash.
Update the doc comments on `leave` and `_readHoldsNothing`.

Rejected: deciding on `unreadable` instead of `isOpen` (a note locked
after its draw may hold what was typed before the lock, and must still
be read); a new flag (isOpen already says it).

## Files to Modify

- `mobile/lib/notes/editor/open_note_editor.dart` — `leave()` and its
  doc comment; `_readHoldsNothing`'s comment.
- `mobile/test/notes/editor/open_note_editor_test.dart` — the editor's
  claims.
- `mobile/test/notes/editor/note_editor_screen_test.dart` — the
  screen's claims ("Empty note discarded" said or not; Delete on a
  note that could not open).
- `mobile/doc/architecture/editor.md` — "A new note's pictures are read
  before it is closed, after the pick answers" (a note never drawn is
  not read; the sentence follows the trash's answer), and in the
  lock's section the clause "what Delete should say before the first
  read is `B140`'s", which becomes what Delete does there.

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests; see each red at the base where it changes
   behaviour.
3. Change `leave()`.
4. Update the comments and the doc.
5. Run the product checks.

Claims the tests must prove (fakes in the test files; reads refused as
the real core refuses them, and `Trash` answered on its own, as the
core's `trash` reads none of what a `Note` read reads):

- A new note whose first read is refused `Internal`: `leave()` sends
  no `Note`, sends `CloseNote` once and `Trash` once, and answers
  discarded; on the screen, back pops and says "Empty note discarded".
- The same with the trash refused (`NoAccount`): `leave()` answers not
  discarded; the screen pops and does not say it.
- A drawn empty new note whose trash is refused: not said either.
- A new note holding a picture is kept (the `B120` tests, unchanged).
- A note that could not open: the More sheet's Delete says the lock's
  sentence and sends no `TrashWindow` and no `Trash`.
- A note not made here, never drawn, then back: `CloseNote` only, no
  trash.

## Boundaries

- Do not change `_asked`, `_closeSession` or `_leaving`: `B153` makes
  them survive a stopped core. A core that does not answer is not
  this task's; its tests do not stop the core.
- Do not change `_readHoldsNothing`'s decisions for a drawn note, nor
  the picture wait (`_picksAnswered`).
- Do not touch `_leave`'s snackbar timing (`B128`) or the second back
  (`B154`).
- No core or message change. No new dependency.
- Shared files: `open_note_editor.dart` (`leave()`) and `editor.md`
  with B153. **Land this before B153**, which builds on `leave()`'s
  answer. B139 is independent.

## Definition of done

Product checks, from `doc/toolbox.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step: a refused first read cannot be brought about on a
phone on demand.

Assumptions about the tree at 688e613c:

- `_note` is set only by `_show`; `isOpen` is false for a note whose
  first read failed or is still out.
- `holdLeaveFor` refuses while `acceptsEdits` is false, so no picture
  operation exists before the first draw.
- No current test expects "Empty note discarded" after a refused
  trash.

## Risks

- Back pressed before the first read answers, on a new note, now
  skips the read too. The result is the same (an empty new note is
  trashed); a test that relied on the read being sent would show it.
- A new note another device wrote into within the moment before its
  first read: discarded. Not a case a person can make.
