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

## Review: fix first (the lead, relaying the reviewer)

The reviewer broke five claims with no test going red (their M8-M12):
the title's region and caret, the row carried through the body rather
than its own text, a row rewritten when only its region differs, and the
row's fallback caret. Each now has a test, driven through `_showRows` or
`_show`, and each was seen red:

```yaml
_writeTitle puts the caret at the end:
  - open_note_editor_test "the title carries its composition and its
    caret / a remote edit after the composed word leaves both"
_writeTitle always clears the region:
  - the same group, "before ... shifts both" and "after ... leaves both"
_writeRow carries through the row's own text (carriedRegion over
  was.text -> text):
  - checklist_editor_test "a line added above a composing row clears
    its region, and no field keeps it"
  - checklist_editor_test "a row whose text stays but whose line moved
    is written, its region cleared"
_writeRow skips a row whose text is unchanged (region ignored):
  - the same two
_caretCarried returns the raw caret:
  - checklist_editor_test "a row written with no anchor keeps its caret
    on its character", the title's "before" test, and both body tests
    below
the body's fallback caret left raw (the old clamp in _showBody):
  - note_editor_screen_test "with no anchor to spend, the caret follows
    the change and stays inside the shifted word" ("REMOTE Wond",
    caret 11, region 7..11)
  - open_note_editor_test "a remote edit arriving before the anchor does
    carries the caret through the change" (restated from "... keeps the
    raw offset": the caret is 12, not 8; editor.md's anchor section
    follows)
an adjacent insert treated as after the word (the _joinsTheWord check
  dropped):
  - composing_region_test "letters landing right after the word are part
    of it" and "a letter landing right before the word is part of it"
```

**Rule added, the lead's, as V2's consequence and open to the
maintainer's veto:** a change against either end of the composed word
that leaves a letter touching it (anything but whitespace or
punctuation) is a change to the word, and clears the region. `Wond` to
`Wonder` or `xWond` clears; `Wond tail` keeps; `REMOTE Wond` keeps and
shifts. Why: a region kept over `Wond` inside `Wonder` lets the
keyboard's next suggestion replace `Wond` and leave `er` behind it,
doubling letters. Written as "the character now touching the carried
region, when the change touched that end", which covers a deletion that
joins a word onto it as well as an insert. Two tests put `xyz` straight
against the word and now read `xyz abc` / `xyz ab`, still a shift.

The body's fallback caret, used when no anchor answered, is carried
through the change like the rows' and the title's, so a write without
an anchor never puts the caret outside a shifted region.

`editor.md`: the row trap no longer promises a clear "whenever the two
rows read the same" — a prefix/suffix diff can place a new identical
line after the composing row, which then keeps its region, and nothing
is lost either way. The main trap says two remote changes on both sides
of the word clear it (one spanning change, reaching into the word).

## Rebased onto e1a18cb for the phone check

0298919 on d9e5509 became 0750adb on e1a18cb (B068, F121, B051, F119,
B072, B073, F125, D018, B071, B080 and T065 in between); no conflicts.

```yaml
fvm dart format .:        0 of 174 files changed
fvm flutter analyze:      No issues found
fvm flutter test:         1106 passed
'\.text = ' in lib/notes: 0
anyComposing in lib:      0
"Composition holds every row" in editor.md: 0
cargo ndk (arm64-v8a, x86_64) build --release: pass
flutter build apk --debug (arm64, x64): pass
emulator-5554: installed over the review's data, which it opens
```

## Fresh review, rebased onto 09c7c8f

0750adb on e1a18cb became cfd1ad4 on 09c7c8f (B077, B086, F128, B082,
F129, F131, F136, B089, F130, B090, F137, F139 in between). One file
conflicted, `note_editor_screen_test.dart`, at two seams, both kept
whole:

```yaml
seam 1: main's group "the label sheet over the open note" and this
        task's group "another device's edit is drawn while the keyboard
        composes" both landed after the # picker test; the label group
        closed, then this one
seam 2: _Note's answers: main's _made, _carried and _label (the label
        sheet, with `labels` now mutable) beside this task's _resolved
        (Command_ResolveCaret); both dispatch arms were already merged
auto-merged, read: open_note_editor.dart, editor.md, architecture.md
        — no main change touched the write paths or the hold's lines;
        F139's trashed_at is not read by any of them
```

Gate after the rebase, before any review edit: format 0 of 178 changed,
analyze clean, 1165 passed. After the review's edits: 0 of 178, clean,
1168 passed; `.text = ` 0, `anyComposing` 0, the old heading 0.

### Mutations, each run against the tests that pin it

```yaml
M1  the whole hold back in _reconcileWhenReady:     red, 7 (L1 x3, L2, L5 x3)
M2  writeValue writes TextRange.empty:               red, 4 (L1 x3, L2)
M3  _throughChange keeps the region on overlap:      red, 5 (L3)
M4  the rows' part of the hold alone:                red, 3 (L4 and the
                                                     two line-moved tests)
M6  _joinsTheWord dropped:                           red, 4
M6b the glue for insertions only:                    green before this
    review; red, 2, once the two tests below were added
M7  carriedRowRegion's line check dropped:           red, 4
M8  the title's caret at the end:                    red, 1
M9  the title's region cleared:                      red, 2
M10 a row carried through its own text:              red, 2
M11 a row skipped when only its region differs:      red, 2
M12 every fallback caret left raw:                   red, 4
```

### What the review changed

- **The glue rule's deletion half had no test.** The carry's doc and
  this log say a deletion that joins a word onto the composed one
  clears it, and M6b (glue for insertions only) left every test green.
  Added: "a space deleted after the word joins the next word onto it",
  "... before the word joins it onto the one before", and "edits on
  both sides of the word clear it" (editor.md's third bullet, which had
  none either).
- `editor.md`: "Two rules come out of it" headed four bullets; and the
  paragraph on why waiting is not an option read as the old
  behaviour's history ("drew nothing") — now conditional.

### The phone's step 2, diagnosed (not fixed here; its own bug)

The core's anchor names the character **at** the caret: `anchor(at)`
takes Loro's cursor on the character at `at` with `Side::Middle`
(`keepclone-document/src/loro/document.rs:449-464`), and Loro's
`get_relative_position` resolves an id to that character's index
whatever the side. Every line ends in its `\n`, so `Wond` is `Wond\n`
and the caret at 4 anchors the newline. The emulator's insert at the
end of the text lands before that newline, and the anchor resolves
after `REMOTE`. The shell's carry then saw letters glued to the word's
end and cleared the region: SwiftKey restarted over `WondREMOTE`.

The screen tests could not see it: the fake answers the anchor with
the offset the test chose (`resolvesTo = 4`).
