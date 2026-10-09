# Result: the `#` label picker stands at the caret

Branch `fix/B044-label-picker-at-the-caret`, tip `20162d40`, on
`464892b1` (the lead's rebase). One commit, made under the lead's
permission; review round 2 is amended into it.
Executed under a lead: the lead runs the status changes and
`roady task review`, and gave the permission to commit in the worked
repository. Nothing was written to the store but this file, the log,
acceptance criterion 1's wording (round 2, the lead's decision) and
the frames.

## Commit

Committed as `20162d40`:

```text
fix(editor): open the # label picker under the word being typed

Typing # opened the label list under the whole text or the whole
checklist, so on a long note it stood a scroll away from the word.
It now opens under the line being typed, at the #, in the body and
in a checklist item, and moves with that line when the note scrolls.
Where there is no room under the line it opens on the side with more
room, cut to fit, chosen again whenever the line moves, and it never
covers the app bar, the bottom strip or the keyboard.

Closes B044
```

## Summary

The picker left the note's `Column`. It now stands over the note's
scroll view in a `Stack` that fills the `Scaffold` body (the visible
note area), as a follower of the field that holds the caret.

- `CaretAnchor` (new) is a `LayerLink` and the key of the field's
  `CaretAnchorTarget`; `caretRect(offset)` reads the caret's line off
  the field's own `RenderEditable`, and `scrolls` lists the scroll
  positions above the field. The screen owns the body's anchor; each
  `RowField` owns its row's.
- `AtTheCaret` (new) clips to the area and places the picker in its own
  layout: under the line, or on the side with more room, cut to it;
  left at the `#`, held inside the 16 dp margin. Its render object is a
  `RenderFollowerLayer` that sets its own offset, so a scroll moves the
  picker with the line in the same frame. It listens to the anchor's
  scrolls, so every scroll chooses the side and height again —
  including the field's own scroll that brings a caret line back into
  view after the frame.
- What the picker offers and what a tap does did not change:
  `note_editor_hashtag_test.dart` passes unchanged.

Where to look first: `widgets/at_the_caret.dart` (the layout-time read,
the side rule, the relayout on scroll) and `_note` /
`_pickerAtTheCaret` in `note_editor_screen.dart`.

## Acceptance Criteria

The tests are in `mobile/test/notes/editor/note_editor_hashtag_placement_test.dart`,
on a 1080 x 2400 phone at 2.625, upright unless said. "The area" is
measured as the app bar's bottom to `EditorBottomBar`'s top, not read
from the code.

```yaml
AC1 text note, under the line, at the # (held inside the note area
    when it would not fit), stays while the word grows, moves down with
    a wrap:
  - "the picker opens under the line being typed, starting at its #,
    not under the whole text": top = caret line bottom + 4, left = the
    #'s left, and more than 200 dp above the field's bottom
  - "the picker stands still while the word grows, and moves down with
    it, in the same frame, when it wraps": a token on the first of
    three lines; top = that line's bottom + 4; same rect after one
    more letter; after a wrap and a single pump, top = the new line's
    bottom + 4, left at the #
  - "lines another device adds above move the picker down with the line"
  - held inside the area: the four frames, where the card is held at
    the right margin (D1's clamp, the lead's decision)
AC2 checklist item, ticked or not:
  - "the picker opens under the line of the item being typed, low in a
    long list": item 9 of 20, top = line bottom + 4, left = #, and above
    the last item (not under the whole list)
  - "a ticked item opens it the same way": the typed item is the first
    of six ticked items; top = its line bottom + 4, above the last one
AC3 scrolling moves it with the line:
  - "scrolling the note moves the picker with the line": a jump of 80
    and one pump: the picker moved 80 and is still at line bottom + 4
AC4 never over the bars or the keyboard; above or cut when no room;
    every row seen and tapped:
  - "with the keyboard up and the caret on the last visible line, the
    picker opens above it, every row in reach": bottom = line top - 4;
    the card inside the area; each of the 9 rows, scrolled into view in
    the card, inside the area and first in the hit test at its centre
  - "at the largest font, with the keyboard up, every row is in reach
    inside the visible note area": the same at text scale 2.0
  - "a # typed on a line scrolled out of view is placed where the field
    scrolls that line, every row in reach", sideways with a 200 dp
    keyboard and upright with a 560 dp one: the reviewer's probe
  - "with a 300 dp keyboard up, on the last visible item, every row is
    in reach inside the visible note area", and the same with a 560 dp
    keyboard (checklist)
  - "a row over the text below the line is picked, not the text under
    it": the tap gives AddLabel l-2 and takes the token off
AC5 offers, pick, create, closing behave as today:
  - note_editor_hashtag_test.dart unchanged (no diff against 630c580d):
    24 of 24 pass
```

Mutations, each failing what it should (the first seven run in round 1
on the 10 tests then present, and rerun by the reviewer at `8d4c3860`):

```yaml
side rule off (always under the line):  3 keyboard tests fail
left at the caret, not the #:           first, wrap and checklist tests fail
offset set after the frame:             only the wrap-in-one-frame test fails
no relayout in update:                  only the another-device test fails
placed at layout, not following:        scroll test (and the 2 text
                                        keyboard tests) fail
checklist rows read through the body's
anchor:                                 the 3 checklist tests fail
picker wrapped in IgnorePointer:        the tap test and the 3 rows-in-
                                        reach tests fail
no listening to the scrolls (round 2):  the 2 probe tests and the 560 dp
                                        checklist test fail
```

On the base (`630c580d`'s `mobile/lib/` checked out over the branch's,
then put back): in round 1 the 10 tests then present all fail. The
picker there stands under the whole text or checklist, so every
position check misses, and on a long note the tap test cannot reach
the row. The ticked test as moved in round 2 misses there by 252 dp
(692 against 440).

Against the round-1 code (`8d4c3860`): the 2 probe tests fail with the
reviewer's rects (top 31.9 and 46.1; the app bar ends at 56). The
560 dp checklist test passes there, because the 20 dp inset covered
it; the log's "Review round 2" says why the inset is gone.

## Changes

```yaml
mobile/lib/notes/editor/widgets/caret_anchor.dart:   new; CaretAnchor (link,
                                                     caretRect, scrolls) and
                                                     CaretAnchorTarget
mobile/lib/notes/editor/widgets/at_the_caret.dart:   new; the clip, the
                                                     side rule, the follower,
                                                     the relayout on scroll
mobile/lib/notes/editor/note_editor_screen.dart:     the picker leaves the
                                                     Column; SizedBox.expand
                                                     > Stack over the
                                                     wrapped scroll view;
                                                     _pickerAtTheCaret picks
                                                     the anchor by row id
mobile/lib/notes/editor/note_body_field.dart:        wraps its TextField in
                                                     the screen's anchor
mobile/lib/notes/editor/widgets/checklist_row.dart:  _RowText wraps its
                                                     TextField in the row's
                                                     anchor
mobile/lib/notes/editor/checklist_fields.dart:       RowField holds an anchor
mobile/lib/notes/editor/widgets/inline_label_picker.dart: the Card has no
                                                     margin; rows, order,
                                                     keys unchanged
mobile/test/notes/editor/note_editor_hashtag_placement_test.dart: new, 13 tests
mobile/doc/architecture/editor.md:                   see Documentation
```

## Tests

```yaml
fvm dart format .:       0 changed
fvm flutter analyze:     No issues found
fvm flutter test:        2056 passed, 0 failed, at 20162d40 (13 of them
                         the new placement tests; the 24 of
                         note_editor_hashtag_test.dart unchanged)
cairn arch check:        no findings
not run:                 nothing on a device; the emulator is not this
                         agent's
```

Phone steps for the maintainer (the emulator cannot compose text):

1. A text note longer than the screen. Put the caret on a line near
   the bottom, raise the keyboard, type `#wo`. The list opens above
   the line, whole, between the app bar and the strip. Tap a label: it
   goes on the note and `#wo` goes.
2. Type `#` and a few letters in the middle of a long note with the
   keyboard down: the list opens right under that line, at the `#` or
   held at the right margin. Type until the word wraps: the list moves
   down a line with it and does not flash at the old line.
3. In a checklist, type `#wo` in an item, ticked and unticked: the
   list opens under that item, not under the list.
4. With the list open, scroll the note: the list moves with the line,
   and is cut at the app bar or the strip rather than drawn over them.
5. With the keyboard up, scroll a long note so the caret's line is out
   of view, then type `#`: the field brings the line back and the list
   stands whole beside it, not cut by the app bar.
6. Watch the side near the middle of the screen (the plan's third
   risk): the side is chosen again on every scroll, so a slow scroll
   across the point where both sides fit may flip it; say whether that
   reads badly.

Frames (D7), drawn from `20162d40` in Roboto with the Material icons,
light theme (`AppTheme.light`), 1080 x 2400. The scratch test that
draws them is beside them. Compared with the round-1 frames, only
frame 2 changed, by 0.06% of its pixels (the card's edge, after the
inset's removal); all four were drawn again. The round-1 frames stay
under `artifacts-e963ed23/`.

```yaml
<store>/tasks/B044-label-picker-at-the-caret/artifacts-20162d40/:
  B044-1-text-note-mid-screen.png:          under the line, 4 dp below,
                                            rows over the text below it
  B044-2-text-note-last-line-keyboard-up.png: above the last line,
                                            whole, clear of the strip
  B044-3-checklist-item-low-in-a-long-list.png: item 12 of 16, too
                                            little room under it, so
                                            above it
  B044-4-note-scrolled-with-the-picker-open.png: scrolled 240 dp, still
                                            under its line
  B044-frames_test.dart:                    the scratch test
```

What the frames show beyond the tests:

- The keyboard is not drawn in frame 2: the empty band under the strip
  is where it stands.
- In all four the card is held at the right margin, not at the `#`:
  a 280 dp card fits at the `#` only while the `#` is within 115 dp of
  the left edge on this phone. The lead decided D1's clamp stands, as
  Android's popups and Keep's suggestions shift left to fit.
- The debug banner in the corner is the test harness's `MaterialApp`.

## Documentation

`mobile/doc/architecture/editor.md`: the paragraph that left the
placement to B044 is replaced by "The picker stands under the line
being typed" (where, the side rule, what it covers, how it follows, who
holds the anchors, an OD) and a trap, "The picker reads the field in
its own layout", bound to the two new files and the screen. Round 2
adds to the trap that every scroll that moves the field lays the
picker out again, and why. "The shape" names the picker as the third
thing outside the scroll view.

## Follow-up

None filed.

Noticed: nothing beyond the task. The card held at the right margin
was raised as a look question in round 1 and decided by the lead.

Rebased by the lead onto 464892b1 with no conflict; the tip put to
review in round 1 was `8d4c3860` (the same change as `e963ed23`).
Round 2 is amended into it as `20162d40`.

Rebased by the lead onto c9c78988 with no conflict; the accepted tip is `97c45d62` (the same change as `20162d40`); format, analyze, 2056 tests and the architecture check were rerun clean on it.
