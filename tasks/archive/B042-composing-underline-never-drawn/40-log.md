# B042 — log

Branch `fix/B042-composing-underline-never-drawn`, cut from 4f4693cf
(main at the start).

## Baseline

- `fvm flutter test` at 4f4693cf: 1645 passed, all green.
- `fvm flutter analyze`: not taken before the first edit (an omission);
  it is clean on the branch, so no hit the base had can be hiding in it.
- `grep -c withComposing` on the controller: 1 (declared, never read).
- `grep -rn "\.text = " mobile/lib/notes`: nothing.

## Seen red first, on today's `buildTextSpan`

Controller unit tests (`note_body_controller_test.dart`), each failing
on the spans (one `oat milk` span, no underline anywhere):

- inside one run: the composed characters, and no others
- across two runs: its part of each, each keeping its marks
- over a heading: the heading's size stays
- over a struck-through base: the strike stays under it
- around a character outside the basic plane: in whole characters
- runs shorter than the text: the rest plain, the region underlined
- runs longer than the text: clipped, the region underlined

Widget tests, red with `Expected: 'milk'` / `'ead'`, `Actual: an empty
string`:

- body: in the body, the composed characters and no others
- checklist: in an unticked row; in a ticked row, the strike kept

Guards that pass today by construction: over an underlined run (one
underline, inside and out); not asked for / empty / collapsed region;
a read-only field.

## Where the plan's test list did not hold

- **A region past the text's end, or reversed, cannot be put into a
  controller in a debug test.** `TextEditingController.value`'s setter
  asserts `!composing.isValid || isComposingRangeValid`, so both cases
  failed in the arrange step, not in the paint. They are dropped from
  the unit test (a comment says why); the paint still reads
  `value.isComposingRangeValid`, which is what covers a release build.
- **The read-only guard is not a screen test over a trashed note.** The
  editor's lock (`_putBackBody`) clears the region of a trashed note, so
  the controller never holds one there and the test could not fail for
  the reason it names. It is a bare read-only, focused `TextField` over
  a `NoteBodyController` holding a region, in the controller test.

## Done gate

- `fvm dart format --output=none --set-exit-if-changed .`: 0 changed.
- `fvm flutter analyze`: No issues found.
- `fvm flutter test`: 1660 passed (1645 + 15 new), all green.
- `grep -c withComposing` on the controller: 3.
- the heading `## The controller paints the region the keyboard is
  composing`: one line; `cairn context` lists it under traps.
- `git diff --stat 4f4693cf...HEAD -- core/ mobile/packages/ doc/adr/
  frontend/`: empty. `grep -rn "\.text = " mobile/lib/notes`: nothing.
- `cairn arch check`: the ten `may_depend_on` notices on core slices,
  none from this change.

## Emulator (E0-E4)

Debug APK of 58745c9f (the doc commit after it changes no code),
x86_64, `cargo ndk` into jniLibs from a touched core. E0 did not
compose:

- With the AVD's hardware keyboard, Gboard's "Show on-screen keyboard"
  gives a floating keyboard with **no suggestion strip**; `oat` typed
  into the title draws no underline.
- Retried once with `hw.keyboard=no` and a cold boot: the docked
  keyboard now offers suggestions (`oat`, `oatmeal`, `Pat`) but the
  title, a plain `TextField`, still draws no underline, and
  `dumpsys input_method` shows `mComposingTextStart=-1`. The body
  (E1, recorded only as what it was) shows none either.

So E1-E4 are not reached on this emulator; the widget tests and the
phone steps carry the claim. This agrees with the U009 sentence in
`editor.md`, so it is left as it stands.

Restored: `hw.keyboard=yes` back in the AVD's `config.ini` and the
emulator restarted as it was launched (`emulator -avd S23_API_36`);
the dcb097b APK reinstalled with `install -r`, still on the
golden-path account; `adb reverse tcp:8080 tcp:8080` re-made (a
restart drops it); `show_ime_with_hard_keyboard` 0 and Gboard's
"Show on-screen keyboard" off again. The one test note (`oat` / `Oat`)
was deleted and then deleted forever from the trash.

Branch tip: 4e1429ee.

## Review round 1 (on 4e1429ee)

Fresh reviewer, detached worktree at 4e1429ee. Gate re-run: format
exit 0, analyze clean, `fvm flutter test` 1660 passed. Boundaries
hold: `git diff --stat 4f4693cf..4e1429ee -- mobile/lib` is the
controller alone; nothing under core/, mobile/packages/, doc/adr/,
frontend/; no `.text =` in lib/notes; no `spellCheckConfiguration` in
lib; `styleForRun`, the write paths, `composing_region.dart`,
`checklist_row.dart`, `note_body_field.dart`, `NoteTitleField`
untouched. `cairn context` on the controller lists the new heading
under traps.

### The cut, re-derived

`_underlined` walks the spans with `start` = the span's first unit and
hands `_cut` the region in the span's own units (`from`, `to`);
`_cut` clamps `from` into `[0, len]` and `to` into `[start, len]`, so
`end >= start` always and `clamp` never throws.

| Region against the spans | from / to in the span | Pieces |
|---|---|---|
| inside one run | 0 < from < to < len | before, inside (underlined), after |
| at a run's start / end edge | from = 0 or to = len | the empty side is not yielded |
| ends where a span starts (to = 0) | start = end = 0 | span untouched |
| starts where a span ends (from = len) | start = end = len | span untouched |
| spans two runs | first: to > len, second: from < 0 | tail of the first, head of the second, each its own style + underline |
| past the runs, in the leftover | the leftover is one more span in the list | cut like a run, base style + underline |
| up to the text's end | to = len of the last span | no trailing piece |
| length 0 (collapsed) | start = end | span untouched everywhere |
| empty (-1, -1) | `isComposingRangeValid` false | spans as before |
| reversed / past the end, release | guard false; without it the clamps give nothing / underline to the text's end, never a throw | spans as before |
| text empty | no spans | nothing |

Decoration of the inside piece: `combine([span.style.decoration,
underline])` on `copyWith`, so weight, style and heading size stay
(unit tests pin all three). A ticked row's strike reaches it only
where the span's style still carries the base's decoration:

| Run in a ticked row | Span decoration before B042 | Composing piece |
|---|---|---|
| plain, bold, italic | lineThrough | lineThrough + underline |
| underline mark | underline (B185) | underline |
| **heading** | **none** | **underline** |
| leftover (stale runs) | lineThrough (it is the base) | lineThrough + underline |

The heading row was checked with a throwaway test on `AppTheme.light`:
`textTheme.headlineSmall.decoration` is `TextDecoration.none` (every
Material typography style carries it), `styleForRun`'s
`.merge(heading)` replaces the base's `lineThrough` with it, and
composing `ead` in a ticked heading row "bread" draws `br` = none,
`ead` = underline. B042 loses nothing that was drawn before, but the
claim "every span's style is built from the base, so it already
carries the base's decoration" is false for a heading run as well as
for an underline-marked one.

### Mutations

Run over the 15 new tests (`--name` on the three files).

| Mutation | Caught by |
|---|---|
| `combine` replaced by `underline` alone | unit "over a struck-through base"; widget "in a ticked row: the strikethrough stays under it" |
| region start +1 | 6 unit + all 3 widget tests |
| region start -1 | 5 unit (incl. collapsed) + all 3 widget tests |
| region end -1 | 7 unit + all 3 widget tests |
| region end +1 | unit "across two runs", "outside the basic plane", "collapsed" only — every widget test composes up to the text's end, where the clamp hides it |
| draw when `withComposing` is false | unit "does not ask for it"; unit "read-only field, focused" |
| draw a collapsed region (one unit) | unit "the region is collapsed" |
| ignore the region in a span it only partly covers | unit "across two runs" only |
| leftover span left uncut | unit "runs shorter than the text" only |
| drop `isComposingRangeValid` | **nothing** — equivalent in debug: the value setter asserts a past-end or reversed region away, and the clamps make an invalid region draw nothing or up to the text's end, never throw. Stated in the test file; accepted |

### Defects

None in the code. The paint does what the acceptance criteria ask on
every region, and drops nothing that was drawn before.

### Doc nits

1. `mobile/doc/architecture/editor.md:327-329` — "to the span's own
   decoration — which already carries the base style's, because every
   span's style is built from it" is not true for a heading run
   (`merge(heading)` replaces it with `TextDecoration.none`) nor for an
   underline-marked run (B185's `copyWith`). The trap's reader would
   believe a ticked heading row keeps its strike under the composing
   word; it does not, and never had it. Say it carries whatever the
   run's style kept of the base, and name the two runs that keep none.
2. `mobile/lib/notes/editor/note_body_controller.dart:144-146` — the
   same claim in `_underlined`'s doc comment ("the decoration read here
   is the one the character is drawn with" is right; "styleForRun
   starts from it" implies the base's decoration survives, which a
   heading does not).
3. `50-result.md`, Summary — "That is why a checked row keeps its
   strikethrough under the composing word" needs the same two
   exceptions.
4. Minor, no change needed: `_bodyDrawnWith` (screen test) and
   `_drawnWith` (checklist test) are the same visitor twice.

The U009 sentence (editor.md:296-298) is still true; E0 agrees. No
narration; every added line is within 80 columns; the section follows
`traps/schema.yml` (heading as a claim, fenced `yaml` `trap:` with
`binds:`, prose after).

Phone steps P1-P4 are walkable on the S23 with SwiftKey and each says
what to see; P2 could say "tick an item first" (the checked section is
open by default, so it is reachable).

### Verdict

**accept after fixes**, smallest first:

1. Correct the base-decoration claim in `note_body_controller.dart`
   (`_underlined`'s doc comment) and in `editor.md`'s new section:
   the span carries what its run's style kept of the base — all of it
   for a plain, bold or italic run and the leftover, none for a heading
   or an underline-marked run (B185).
2. The same correction in `50-result.md`'s Summary.

### Findings to file

- **A heading in a ticked checklist item is not struck through.**
  `styleForRun` merges the theme's heading style, whose decoration is
  `TextDecoration.none`, over the row's `lineThrough` base. Same shape
  as B185 (an underlined word), one line up; widen B185 to "every
  mark and heading keeps the row's strike" or file beside it.
- **No widget test composes a region that ends before the text's
  end**; an end-off-by-one in the paint is caught only by the unit
  tests. Not a defect of B042 (the unit tests catch it), noted for the
  next change to the paint.

Accepted by the lead: rebased onto 24d1efa7; the two doc corrections from review round 1 (a heading run and an underline-marked run carry none of the base decoration) amended into the doc commit, 5bd312a6.
