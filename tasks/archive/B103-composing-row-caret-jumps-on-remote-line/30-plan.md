# Plan: B103

## Analysis

### The cause, derived

The shell keeps a caret from the answer to a typed character, and the
remote reconcile draws it in text that has moved since. The core is
right; the core's anchor is not involved.

```yaml
core, keepclone-document/src/editor/text.rs:
  insert_text:  answers caret = at + len(text), always (:56-69)
  delete_spans: answers caret = the first span's start (:289)
  CaretMoved:   answers no caret
mobile/lib/notes/editor/open_note_editor.dart:
  _answered (:465-474):     while the rows are drawn,
                            _answeredCaret = edited.caret, for every
                            operation a row sends
  _reconcileNow (:540-557): `answered ?? caret`: the answered caret
                            wins over the resolved anchor, and is drawn
                            with caretAnswered: true
  _showRows (:663-684):     caretAnswered makes `focusing` true;
                            _placeCaret puts the caret in the row whose
                            line holds that body offset, and focuses it
```

A typed character in a row sends `InsertText` and nothing else, and it
asks for no reconcile unless it brought a line break. So the answered
caret sits in `_answeredCaret` until the next reconcile, and the next
one is another device's edit.

Let the caret stand at the end of `Wond` in the third row, at body
offset `S` (the row's start plus 4). The `d` was `InsertText(at: S-1)`,
answered `caret = S`. The remote change moves the row's start by `k`
scalars (positive for an insert above, negative for a delete). The
reconcile places `S` in the new text:

```yaml
insert "asd" (k = 4):    offset 4 - 4 = 0 in Wond      "|Wond"   seen
insert "a"   (k = 2):    offset 4 - 2 = 2 in Wond      "Wo|nd"   seen
delete a line of r characters above (k = -(r+1)):
                         4 + r + 1 past Wond's start; Wond\n is 5, so
                         offset r in the row below, and that row takes
                         the focus (caretAnswered)   line 4, "W|ond"
                                                      seen, for r = 1
caret moved by hand, then back to "Wond|":
                         the last operation is CaretMoved, answered
                         with no caret, so _answeredCaret is null; the
                         anchor _rowCaretMoved held is resolved   "Wond|"
                                                      seen (correct)
```

All four observed offsets fall out of this, the fourth included, so it
is the cause. The note's line 2 on the phone was one character long;
the maintainer's "about the removed length" is `r`, one short of the
removed `r + 1`.

**Confirmed by a throwaway widget test** (removed again) over the
checklist test's `_Checklist` fake, with `caretFor` answering
`at + text.length` to `InsertText` as the core does: rows `L1`, `L2`,
`Won`, `L4xx`, `d` composed onto `Won`, then the remote note. Today's
code drew the caret at 0 (insert of `asd`), at 2 (insert of `a`), and
in the delete case moved the focus to `L4xx` at 2; the hand-placed case
drew 4. With `caretFor` answering null to `InsertText`, all four drew 4
and kept the focus.

### What was ruled out

```yaml
_holdCaret in _acceptRow against a stale _view:
  not stale. The core's view log holds only changes the shell did not
  make, and rebases them through the shell's own in-flight operations
  (view_log.rs, `rebase`), so an offset in the text after the keystroke,
  named with the view of the last read, maps to the right place. The
  hand-placed case holds its anchor the same way and is right.
the core's HoldCaret / ResolveCaret:
  not reached: the answered caret shadows the anchor. With the answered
  caret gone, the anchor carries the caret (the fake's experiment above;
  the core's own anchor tests cover the core's half).
B070's carry, T068's row identity:
  both hold. The row keeps its field, focus and region; _writeRow keeps
  the row's own caret; only the later _placeCaret moves it.
```

### Why the tests did not see it

The checklist test's fake answers `caret: null` to every operation
unless a test sets `caretFor`, and only the return and `AppendItem`
tests do. The real core answers a caret to every insert and delete. The
T068 tests (`a row is drawn by what it is, not by its line`) check the
field, the focus and the region, never the caret offset.

### The plain-text body

It cannot have this fault: `_answered` keeps an answered caret only
while the rows are drawn, so the one field always goes through the
anchor. A test pins that it stays so.

## Implementation Strategy

**Keep an answered caret only from an operation whose caret the field
cannot follow.** Every other answer sets `_answeredCaret` to null, as
every answer does today ("null included" stays), so a typed character
also clears an older return's caret the person has typed away from.

```yaml
decide the caret (the answer's caret is kept):
  - _splitRow's SplitLine (a return read from the key)
  - _joinRow's JoinWithPrevious
  - _acceptRow's operations when the value brought a line break
    (breaks != 0: a keyboard's return typed as text, a paste); the
    rows reshape and the caret goes to a row that has no field yet
  - every operation sent through _operation (AppendItem and the other
    checklist buttons), as today
do not (the answer's caret is dropped, _answeredCaret = null):
  - _acceptRow's operations with no line break: the row's field
    already holds the caret, and the anchor held after them carries it
  - CaretMoved (answers none anyway)
  - the title's operations and the body's (the body keeps none today)
```

How `_answered` learns which kind the answer belongs to is the
executor's (a flag carried from the send is the obvious one).

Shapes rejected on the way:

```yaml
drop the answered caret when the reconcile's reason is remote:
  `_wants` keeps one reason, the newest, so a return followed by a
  remote edit before its reconcile runs would lose the return's
  caret; and it leaves the typed character's caret in place for any
  other reconcile (a refusal) to draw wrongly.
the core stops answering a caret to InsertText and deletes:
  the answer is true, a paste with a line break needs it, and it would
  move the core's reply contract (application-api.md) and put the
  core, and B094's files, in this task.
hold an anchor at the answered caret:
  the answered caret is counted in the document at the time of the
  operation, not in a view the shell can name; HoldCaret cannot take
  it without a core change.
```

### Defaults taken, open to veto

```yaml
1-the_fix_is_in_the_shell_only:
  default: yes; no core file, no message change.
  why: the core's answer is correct; the shell misreads it.
2-a_line_break_in_a_row_value_keeps_the_answered_caret:
  default: yes (breaks != 0 decides the caret).
  why: that value reshapes the rows and asks for the automatic
       reconcile already; the caret goes to a row the shell cannot
       compute.
3-the_fake_is_not_changed_globally:
  default: the new tests set `caretFor` to answer as the core does;
       `_Checklist`'s default (null) stays.
  why: changing the default reaches every checklist test and would
       mix a fake's rewrite into a bug fix.
  cost: the next checklist test that leaves the default can miss a
       caret bug the same way. The trap says so.
4-the_return_then_remote_race_is_not_fixed_here:
  default: out of scope, reported as a follow-up for the lead to file.
  what: a return's answered caret counts the body before a remote edit
       that lands between the answer and the reconcile's read (a few
       milliseconds). It is the same stale-coordinates shape through a
       different trigger, and fixing it needs the answer's caret in a
       coordinate a remote edit carries (an anchor from the core).
5-where_the_doc_goes:
  default: the paragraph under "The caret after a checklist operation
       is the core's answer" is corrected (its "when the operation
       decides that" is what the code misread), and a new ### heading
       with a trap: block follows it:
       "A typed character's answer carries a caret the row already has".
       The paragraph on how a composing row's caret is carried goes
       under "A row is kept by its id, and its composition through its
       own text".
```

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _answered and the sends that reach it (_sendEdit/_applied,
  _acceptRow, _splitRow, _joinRow, _operation); the doc comment on
  _answeredCaret
mobile/test/notes/editor/note_checklist_body_test.dart:
  the four checklist tests, in a group of their own next to
  "a row is drawn by what it is, not by its line"
mobile/test/notes/editor/open_note_editor_test.dart:
  the plain-text body test, next to
  "a write carries the composition where its characters stand"
mobile/doc/architecture/editor.md:
  the corrected paragraph, the new trap section, the carry paragraph
```

## Task Checklist

1. Baseline: run the mobile gate before the first edit and record the
   test count.
2. Write the four checklist tests and see them. Each claims, after
   another device's edit lands while the row composes `Wond` with the
   caret at its end and the fake answering a caret to `InsertText` as
   the core does:
   - an insert of a long line above (`asd`): the caret stays at the end
     of `Wond`; the row keeps its field, its focus and its region
     (red today: caret at 0);
   - an insert of a short line above (`a`): the same (red today: 2);
   - a delete of a line above, with a row below: the same, and the row
     below neither takes the focus nor has its caret written (red
     today: the focus moves below);
   - the caret moved by hand and back before the insert: the same
     (green today; a guard that the fix keeps the anchor path).
3. Write the body test: a character typed in the one field, the core
   answering a caret to it, then a line inserted above and, as a second
   test or case, one deleted above; the caret stays on its character
   (green today; the log says why).
4. Make the change in `open_note_editor.dart` (Implementation
   Strategy). The three red tests go green; nothing else moves.
5. Show the answered caret still decides where it should: the existing
   return, join and `AppendItem` tests pass unchanged (`the row a
   return makes takes the caret the core answers`, `sends AppendItem,
   and the item takes the caret`), and a paste or a keyboard return
   typed as text into a row still moves the caret to the row the
   answer names. If no existing test covers the last, add one.
6. Show B094's behaviour is unchanged: no file under `core/` and not
   `input/composing_region.dart` is in the diff, and the caret after a
   remote edit is the resolved anchor's, unmodified. The existing
   `the caret lands where ResolveCaret says, not where it was` covers
   the body; the hand-placed test covers the rows.
7. Update `mobile/doc/architecture/editor.md` (default 5).
8. Device check on the emulator, the non-composing variant: a
   checklist with four rows, a letter typed at the end of the third
   (the emulator composes nothing), then a line added above and one
   deleted above from a second client on the same account (the stack's
   web app on `:9090` is the one at hand). The caret stays after the
   letter. Record what was run in `40-log.md`; if no second client can
   be had, say so there rather than skipping silently.
9. Write `50-result.md`, with T068 steps 1 and 2 for the maintainer,
   worded for a phone with SwiftKey or Gboard and the emulator as the
   second device:
   - a word half typed at the end of the third row (the suggestion
     strip showing); the emulator adds an item at the top, then a
     one-letter item, between the first two rows: the caret stays at
     the word's end, the suggestion stays;
   - the same with a row above deleted on the emulator and a row below
     the word's row: the caret and the keyboard stay in the word's row;
   - and the hand-placed control (the caret moved away and back before
     the insert), which passed before.
   Include the follow-up of default 4 in its Follow-up section.
10. Run the done gate.

## Boundaries

```yaml
core/:
  untouched. No core code, no message, no binding regeneration. B094
  changes the core's anchor and is its own task; this one must not
  pre-empt it.
mobile/lib/notes/editor/input/composing_region.dart:
  untouched. `_joinsTheWord` is B094's; `carriedOffset` and
  `carriedRegion` are right in this fault.
_holdCaret, _resolvedCaret, the anchor's timing:
  unchanged. They are what carries the caret correctly; the fix is to
  stop shadowing them.
_reconcileNow's preference `answered ?? caret`:
  keep it. An operation's own decided caret still wins over the anchor.
_placeCaret's focusing rule:
  unchanged. A remote edit never raises the keyboard; an answered caret
  may take the focus. The fix changes which carets count as answered,
  not what an answered caret may do.
the body's path (_bodyReported, _showBody):
  unchanged; it has no answered caret.
the fake's defaults (_Checklist.caretFor, FakeCoreClient):
  unchanged (default 3).
the return-then-remote race:
  not fixed here (default 4).
```

## Definition of done

```sh
cd mobile && fvm dart format .      # 0 changed
cd mobile && fvm flutter analyze    # No issues found
cd mobile && fvm flutter test       # all green; baseline + the new tests
git diff --stat 6a34cb1 -- core/ mobile/packages/ \
  mobile/lib/notes/editor/input/composing_region.dart   # prints nothing
cairn context mobile/lib/notes/editor/open_note_editor.dart \
  | grep -c "answer carries a caret the row already has"  # 1
```

And, not mechanical:

- the three red tests were seen red on today's code before the change
  (the log says with which failure);
- the emulator's non-composing check (step 8) is in the log;
- `50-result.md` carries the phone steps (step 9);
- every acceptance criterion in `10-description.md` is met.

## Risks

```yaml
a keyboard's return typed as text stops moving the caret:
  if the break detection is taken from the wrong value, the caret stays
  in the head row after a return the platform typed as `\n`. Step 5
  shows it.
a join or a return loses its caret to the keystroke that follows:
  already the rule ("null included"); a character typed before the
  return's reconcile runs clears it today too, and the reconcile then
  waits for the generation to settle. Nothing new, but the tests of
  step 5 are the ones that would show a change.
the device check cannot compose:
  the emulator types without a composing region. The cause does not
  need one, so the non-composing variant reproduces the fault before
  the fix; the composing variant is the maintainer's on the phone.
```
