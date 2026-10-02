# Result: B103

## Commit

```text
fix(editor): keep a row's caret on its word when a line moves above it

The core answers a caret to every insert and delete, and the shell kept
any answered caret while the rows were drawn. A typed character's caret
waited there until the next reconcile, which is another device's edit,
and won over the anchor although it counted the body from before that
edit: a line added above put the caret short, one removed above put it
in the row below, which took the focus. Only a return, a join, a row
value with a line break and a button's operation now keep the caret
they answer; every other answer clears it, and the anchor carries the
caret as it does in the one field.

Closes B103
```

## Summary

The cause is in the shell, not the core. The core answers
`caret = at + len` to every `InsertText` (and the span's start to every
delete); `_answered` kept any such caret in `_answeredCaret` while the
rows were drawn, and the next reconcile — another device's edit —
preferred it to the resolved anchor and drew it as an answered caret
(which also takes the focus). It counted the body from before the
remote edit, so the caret moved by the size of the change, in the
opposite direction. Composing is incidental.

The fix: `_sendEdit` carries `decidesCaret` through `_applied` to
`_answered`, which keeps the answered caret only when it is set and
otherwise sets `_answeredCaret` to null ("every answer sets it, null
included" still holds). Deciding: `_splitRow`'s `SplitLine`,
`_joinRow`'s `JoinWithPrevious`, `_acceptRow`'s operations when the
value brought a line break, and everything awaited through
`_operation` and `_picture`, as before. A plain typed character, a
`CaretMoved` and the title's and body's operations do not decide.
`_reconcileNow`'s `answered ?? caret`, `_placeCaret`'s focusing rule,
`_holdCaret`/`_resolvedCaret` and `composing_region.dart` are
unchanged, and no core file moved. One behaviour does move, and it is
`B094`'s case: in a checklist row, a remote insert exactly at the caret
now lands the caret after the inserted text, through the anchor, as
the body already does; before, the stale typed character's caret put it
in front by accident. `B094` is neither built nor blocked by this, and
gets its option A through the anchor when it lands.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _sendEdit/_applied/_answered take decidesCaret; _acceptRow passes
  breaks != 0, _splitRow and _joinRow true, _operation and _picture
  true; the doc comments on _answeredCaret and _answered say which
  answers count and why
mobile/test/notes/editor/note_checklist_body_test.dart:
  the group "a composing row's caret stays on its character when
  another device moves its line" (four tests, the fake answering
  at + len to InsertText through _composedWond), and "a return a
  keyboard types as text moves the caret to the row the core answers",
  and "a join puts the caret where the core answers, in the row above"
mobile/test/notes/editor/open_note_editor_test.dart:
  two body tests (a line added, a line removed above the composed
  word, with a line after it) with _Core.answersInsertCarets, off by
  default
mobile/doc/architecture/editor.md:
  "The caret after a checklist operation is the core's answer"
  corrected (which answers count); new trap section "A typed
  character's answer carries a caret the row already has"; a paragraph
  on how a composing row's caret is carried under "A row is kept by
  its id, and its composition through its own text"
```

## Tests

```yaml
red_before_green_after:
  a line added above keeps the caret at the word's end:
    before: caret 0 (expected 4)        after: green
  a one-letter line added above keeps the caret at the word's end:
    before: caret 2 (expected 4)        after: green
  a line removed above keeps the caret and the focus, and the row
  below is not touched:
    before: the Wond row lost the focus  after: green
  a caret moved away and back before a line is added above stays at
  the word's end:
    before: green                        after: green
body (open_note_editor_test.dart), line added / line removed above:
  green before and after (the body keeps no answered caret); seen red
  with _answered keeping every caret, checkboxes or not
a return a keyboard types as text moves the caret to the row the core
answers:
  green; seen red with the break path forced to decidesCaret: false
a join puts the caret where the core answers, in the row above:
  green; seen red with the join's decidesCaret false
existing return, join and AppendItem tests: unchanged and green
gate:
  fvm dart format . — 0 changed
  fvm flutter analyze — No issues found!
  fvm flutter test — 1360 passed (baseline 1352 + 8)
  diff against 6a34cb1 under core/, mobile/packages/,
  composing_region.dart — empty
  cairn context open_note_editor.dart lists the new trap
device: see "Device check" below
```

### Device check (emulator, non-composing variant)

**The remote half was not run, before or after: no second client
could be had.** The web app on `:9090` has never been signed in to the
test account, and signing it in needs the account's password, which an
agent does not enter. On the branch's debug APK the local paths the
change reroutes were walked on the emulator: a return, typing into the
new row, a join and backspaces in a checklist row. The caret went where
the answer said each time. The phone steps below are therefore the only
device check of the fix itself; steps 1 to 4 were walked on 2026-09-24,
see Device check at the end.

### Phone steps for the maintainer (T068 steps 1 and 2, composing)

The phone with SwiftKey or Gboard, the emulator on the same account as
the second device, both synced.

1. On the phone, make a checklist with four items: `L1`, `L2`, `Won`,
   `L4xx`. Put the caret at the end of `Won` and type `d`, so the
   suggestion strip shows `Wond` as a word in progress. Leave it.
2. On the emulator, add an item `asd` between `L1` and `L2`. On the
   phone: the caret stays after `Wond`, the keyboard stays up, and the
   suggestion strip still offers the word.
3. Repeat step 1's typing (a new half word at the end of the row), and
   on the emulator add a one-letter item `a` between the first two
   rows. Same expectation.
4. With a word half typed at the end of the `Wond` row and `L4xx`
   below it, delete an item above (`L2`) on the emulator. On the phone:
   the caret and the keyboard stay in the word's row; `L4xx` does not
   take the caret.
5. Control, which passed before: half type a word, tap elsewhere in
   the same row, tap back at the word's end, then add an item above on
   the emulator. The caret stays at the word's end.

## Documentation

`mobile/doc/architecture/editor.md` as listed above. Nothing under
`core/doc/` changed: the core's reply contract is unchanged and still
true.

## Follow-up

- **A return's answered caret raced by a remote edit.** A return (or a
  join, or a row value with a line break) keeps its answered caret
  until the reconcile reads the note. A remote edit that lands between
  the answer and that read (milliseconds) moves the text under a caret
  counted before it: the same stale-coordinates shape through a
  different trigger. Fixing it needs the answer's caret in a
  coordinate a remote edit carries (an anchor from the core). For the
  lead to file.
- The checklist tests' fake (`_Checklist.caretFor`) still answers no
  caret by default; a checklist test that types and then reconciles
  without answering the insert as the core does cannot see this class
  of fault. The trap says so; the default was left (plan, default 3).

## Device check

```yaml
date:    2026-09-24
by:      the maintainer
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
devices: the Galaxy S23 with SwiftKey, with emulator-5554 as the second
         device on the same account
frames:  none kept
```

- **Steps 1 to 3, an item added above a composing row: PASS.** With
  `asd` added between `L1` and `L2` on the emulator, the caret
  stayed after `Wond`, the keyboard stayed up and the strip still
  offered the word; the same with the one-letter item `a`.
- **Step 4, an item deleted above: PASS.** With `L2` deleted on the
  emulator, the caret and the keyboard stayed in the word's row, and
  `L4xx` did not take the caret.
- **Step 5, the control:** not in this walk.
