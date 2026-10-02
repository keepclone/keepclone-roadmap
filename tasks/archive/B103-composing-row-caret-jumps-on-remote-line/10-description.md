# Keep a composing row's caret on its character when another device adds or removes a line above

# Abstract

In a checklist, while the phone's keyboard is composing a word in a
row, another device adds or removes a line above that row. The row
keeps its field (`T068`), but its caret moves: back by the length of
an inserted line, or forward into the next row after a deleted one.
This breaks the second-device experience that `F100` promises.

# Context

## What was seen

Device check of 2026-09-24, build `044e912` (main with `T068`), Galaxy
S23 with SwiftKey, and the emulator as the second device. `T068` steps
1 and 2 failed.

```yaml
insert "asd" between lines 1 and 2, phone at "Wond|" in line 3:
  phone caret: "|Wond"          # back by 4: "asd" plus its line break
insert "a" instead:
  phone caret: "Wo|nd"          # back by 2: "a" plus its line break
delete line 2, phone at the end of line 3, with a line 4 below:
  phone caret: line 4, "W|ond"  # forward by about the removed length
caret moved by hand first, then placed at "Wond|", then the insert:
  phone caret: "Wond|"          # correct
```

The caret moves by the size of the remote change, in the opposite
direction. That is what happens when the row's caret keeps its old
offset in the whole body while the row's start moves. The row's text
does not change, so `_writeRow` keeps the row's own caret. The wrong
offset has to come from the body-level caret that `_showRows` places
afterwards (`_placeCaret`).

## The cause (found in preparation)

It is the shell's, not the core's anchor. `30-plan.md` has the
derivation; in short:

- The core answers a caret to **every** `InsertText` and delete
  (`caret = at + len`), not only to the operations that decide it.
- While the rows are drawn, `_answered` keeps any answered caret in
  `_answeredCaret`, and nothing spends it until the next reconcile.
- Another device's edit is that next reconcile. It prefers the
  answered caret to the anchor and draws it as the caret an operation
  decided (`caretAnswered`, which also takes the focus). That caret
  counts the body from before the remote change, so it lands short by
  an insert above and past the row's end by a delete above.
- A caret moved by hand ends on `CaretMoved`, whose answer carries no
  caret. The anchor is used, and it is right.

Composing is incidental: a plain typed character leaves the same
caret. The plain-text body does not keep an answered caret at all.

## Related

- `B094` (backlog): a remote insert exactly at the caret. The
  maintainer decided A there. This task is about inserts and deletes
  on other lines above the caret, so it is a separate fault. The fix
  must not change `B094`'s decided behaviour.
- `B042`: the composing underline is not drawn. That is separate.
- The plain-text body (no checkboxes) was not checked for the same
  fault. The task checks it too, because `_showBody` uses the same
  anchor.

# Goal

A caret in a row where the keyboard is composing stays on the same
character when another device adds or removes lines above it. The
keyboard keeps its word.

# Acceptance Criteria

- The cause is named, and the task says whether it is in the shell or
  the core.
- The four cases above are pinned by widget tests over the fake core,
  answering a caret to a typed character as the core does. The three
  that fail on the phone fail on today's code: an insert of a short
  and a long line above the composing row, and a delete above with a
  row below, where the row below must not take the focus. The
  hand-placed case passes before and after.
- The same insert and delete above the caret in the plain-text body
  keep the caret. A test pins this, or the log says why the body
  cannot have the fault.
- `B094`'s behaviour is unchanged.
- T068 steps 1 and 2 pass on the phone with the emulator as the
  second device. The maintainer checks this later; `50-result.md`
  carries the steps.
- `mobile/doc/architecture/` (the editor page) says how a composing
  row's caret is carried, with a `trap:` block if the cause is
  something a reader would write again.
- The mobile gate in `CLAUDE.md` is clean, and the core gate if the
  core changed.

# Evidence

- Device check of 2026-09-24, a debug build of main at `044e912`, by
  the maintainer on a Galaxy S23 with SwiftKey and the emulator as the
  second device: `T068` steps 1 and 2 (a word half-typed in a
  checklist's third row while the emulator adds or deletes an item
  above) broke: the row kept its field, but its caret moved by the size
  of the line. `T068`'s result records it
- The maintainer's report of that walk
- `mobile/lib/notes/editor/open_note_editor.dart`: `_acceptRow`,
  `_holdCaret`, `_resolvedCaret`, `_showRows`, `_writeRow`,
  `_placeCaret`, `_rowWithCaret`
- `mobile/lib/notes/editor/input/composing_region.dart`
- `mobile/lib/notes/editor/note_checklist_body.dart`
- `T068`, `B070` (archive); `B094` (backlog)
