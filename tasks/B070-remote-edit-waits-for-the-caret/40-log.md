# B070 — log

## Baseline, on d9e5509 before the first edit

```yaml
fvm dart format .:        0 of 155 files changed
fvm flutter analyze:      No issues found
fvm flutter test:         961 passed
'\.text = ' in lib/notes: 0
anyComposing in lib:      5   # the getter, its doc and three uses; the gate wants 0
"Composition holds every row" in editor.md: 1   # the gate wants 0
```

The last two are the lines this task moves; neither contradicts the plan.

## The engine's last-known state follows the IME as well

`TextInputPlugin.didChangeEditingState` (pinned 3.41.9, :692) sets
`mLastKnownFrameworkTextEditingState` from every value the IME sends up,
not only from the framework's pushes. So the state a framework write is
compared against is the one the field last reported, and the plan's
predicate — carry the region where its characters stand in the field's
own value — is the engine's. L2 restates it against that sequence: the
last reported value, then each `setEditingState` in order.

## Plan corrected: the character backstop can never fire

The plan's carry clears the region on overlap "and whenever the
characters at the mapped range differ", the second as a backstop
against a misplaced ambiguous change, and L3's mutation is "drop the
character check". With the change taken from `diffTexts`, the check is
unreachable: the diff is exact, so everything before its start and
after its end is common to both texts, and a region it shifts or keeps
holds the same characters by construction. An exhaustive sweep (every
pair of texts over `{a,b}` up to five letters, every region) fired it 0
times. What an ambiguous change does misplace is the *side*: a change
the diff puts inside the word, where another reading puts it beside
the word, is cleared — a restart, never a lost character, which is V2's
accepted cost.

So the check is not written; the property it guarded is a unit test
instead ("a carried region always names the characters it named, over
every edit of every short text", exhaustive up to four letters), and
L3's mutation is **keep the region on overlap** (`_throughChange`
returning `region` where it returns null). The alternative — no overlap
rule, the characters alone deciding — was swept too and rejected: it
carries a region over a rewritten text whenever a letter coincides
(`aa` to `bab`, region over the second `a`), which V2 says clears.

## The rows' region is carried through the body, not through the row

`writeValue` carries through the field's own change, as the plan says,
and takes an explicit `composing:` for a row. A row's field is kept by
its line, so its region is carried through the whole body
(`carriedRowRegion`) and kept only where it lands on the same line —
which is what makes V3 hold even when the rows either side read the
same. Carried through the row's text alone, a removed line above a
composing row would clear it only where the new line's text differed.
`_showRows` keeps the body it is replacing for this; `_writeRow` writes
when the text differs **or** the carried region differs, so a composing
row whose line moved is cleared even where its text is unchanged.

## A row's fallback caret follows the change too

Beyond the plan's V6 (the title): `_writeRow` maps the row's own caret
through the change (`carriedOffset`) instead of keeping the raw offset.
The anchor's caret still wins right after, in `_placeCaret`; the point
is the value pushed in between. A row written with its region shifted
and its caret left where it was would push a caret outside the region
for one write, which a keyboard may read as the end of the word.

## L1-L5, each seen red

```yaml
L1:
  tests:
    - note_editor_screen_test "an edit before the composed word shifts
      it, the word still composing and the caret on its character"
    - note_editor_screen_test "an edit after the composed word leaves
      the word and the caret where they were"
  red on d9e5509: the body stays "Wond" (the hold)
  mutation: the hold put back at the top of _reconcileWhenReady —
    `if (body.isComposing || title.value.composing.isValid ||
    rows.all.any((row) => row.controller.isComposing)) return;` — both red
L2:
  test: note_editor_screen_test "no value written changes the open
    region's length or characters, which is what restarts the input
    method"
  mutation: writeValue writes `composing: TextRange.empty` — red (and L1
    with it); red under L1's mutation as well, since nothing is written
L3:
  tests: composing_region_test "an edit inside the word clears it",
    "the word rewritten clears it", "the word deleted clears it", and the
    exhaustive "a carried region always names the characters it named"
  mutation: _throughChange returns `region` on overlap (the plan's
    mutation is unreachable; see above) — all four red
L4:
  test: checklist_editor_test "a row lands while another row composes,
    whose region stays as it was" (restates "a row whose composition is
    open is not written over")
  red on d9e5509: row 0 stays "milk"
  mutation: the rows' part of the hold alone —
    `if (rows.all.any((row) => row.controller.isComposing)) return;` — red
L5:
  tests: note_checklist_body_test, group "a gesture on a row still
    composing draws at once, in a note made this session": "Indent from
    the handle draws the row one level in", "Outdent from the handle
    draws the row flat again", "a whole step sideways draws the row one
    level in"
  red on d9e5509: the row's left edge stays at the flat row's (92.0); the
    Outdent test throws on a null onOutdent, because the indent before it
    was never drawn and so no handle offered Outdent
  mutation: L1's — all three red
also:
  mutation: carriedRowRegion's line check dropped — composing_region_test
    "a removed line above the row clears it" and "an added line above the
    row clears it" red
```

## Tests restated, not deleted

`open_note_editor_test`: "a composition is never written over" (two
tests) became "a write carries the composition where its characters
stand" (before, after and inside the word), and "a region opening while
the note is being read holds the write" became "... is carried into the
write" — the re-ask after the awaits went with V5, so the region opened
mid-read is carried by the write instead. `checklist_editor_test`'s hold
test is L4.
