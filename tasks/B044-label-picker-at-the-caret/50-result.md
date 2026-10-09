# Result: the `#` label picker stands at the caret

Branch `fix/B044-label-picker-at-the-caret`, tip `e963ed23`, cut from
`630c580d`. One commit, made under the lead's permission.
Executed under a lead: the lead runs the status changes and
`roady task review`, and gave the permission to commit in the worked
repository. Nothing was written to the store but this file, the log and
the frames.

## Commit

Committed as `e963ed23`:

```text
fix(editor): open the # label picker under the word being typed

Typing # opened the label list under the whole text or the whole
checklist, so on a long note it stood a scroll away from the word.
It now opens under the line being typed, starting at the #, in the
body and in a checklist item, and moves with that line when the note
scrolls. Where there is no room under the line it opens on the side
with more room, cut to fit, and it never covers the app bar, the
bottom strip or the keyboard.

Closes B044
```

## Summary

The picker left the note's `Column`. It now stands over the note's
scroll view in a `Stack` that fills the `Scaffold` body (the visible
note area), as a follower of the field that holds the caret.

- `CaretAnchor` (new) is a `LayerLink` and the key of the field's
  `CaretAnchorTarget`; `caretRect(offset)` reads the caret's line off
  the field's own `RenderEditable`. The screen owns the body's; each
  `RowField` owns its row's.
- `AtTheCaret` (new) clips to the area and places the picker in its own
  layout: under the line, or on the side with more room, cut to it;
  left at the `#`, held inside the 16 dp margin. Its render object is a
  `RenderFollowerLayer` that sets its own offset, so a scroll moves the
  picker with the line in the same frame.
- What the picker offers and what a tap does did not change:
  `note_editor_hashtag_test.dart` passes unchanged.

Where to look first: `widgets/at_the_caret.dart` (the layout-time read
and the side rule) and `_note` / `_pickerAtTheCaret` in
`note_editor_screen.dart`.

## Acceptance Criteria

The tests are in `mobile/test/notes/editor/note_editor_hashtag_placement_test.dart`,
on a 1080 x 2400 phone at 2.625. "The area" is measured as the app
bar's bottom to `EditorBottomBar`'s top, not read from the code. Each
was run against a mutation (below) and on the base (below).

```yaml
AC1 text note, under the line, at the #, stays while the word grows,
    moves down with a wrap:
  - "the picker opens under the line being typed, starting at its #,
    not under the whole text": top = caret line bottom + 4, left = the
    #'s left, and more than 200 dp above the field's bottom
  - "the picker stands still while the word grows, and moves down with
    it, in the same frame, when it wraps": a token on the first of
    three lines; top = that line's bottom + 4; same rect after one
    more letter; after a wrap and a single pump, top = the new line's
    bottom + 4, left at the #
  - "lines another device adds above move the picker down with the line"
AC2 checklist item, ticked or not:
  - "the picker opens under the line of the item being typed, low in a
    long list": item 9 of 20, top = line bottom + 4, left = #, and above
    the last item (not under the whole list)
  - "a ticked item opens it the same way"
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
  - "with the keyboard up, on the last visible item, every row is in
    reach inside the visible note area" (checklist)
  - "a row over the text below the line is picked, not the text under
    it": the tap gives AddLabel l-2 and takes the token off
AC5 offers, pick, create, closing behave as today:
  - note_editor_hashtag_test.dart unchanged (git diff 630c580d shows no
    change to it): 24 of 24 pass
```

Mutations, each run on the new file and each failing what it should:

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
```

On the base: the new test file run against `630c580d`'s `mobile/lib/`
(checked out over the branch's, then put back): all 10 fail. The
picker there stands under the whole text or checklist, so every
position check misses, and on a long note the tap test cannot reach
the row.

## Changes

```yaml
mobile/lib/notes/editor/widgets/caret_anchor.dart:   new; CaretAnchor and
                                                     CaretAnchorTarget
mobile/lib/notes/editor/widgets/at_the_caret.dart:   new; the clip, the
                                                     side rule, the follower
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
mobile/test/notes/editor/note_editor_hashtag_placement_test.dart: new, 10 tests
mobile/doc/architecture/editor.md:                   see Documentation
```

## Tests

```yaml
fvm dart format .:       clean
fvm flutter analyze:     No issues found
fvm flutter test:        2053 passed, 0 failed, at e963ed23 (10 of them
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
   keyboard down: the list opens right under that line, starting at
   the `#`. Type until the word wraps: the list moves down a line with
   it and does not flash at the old line.
3. In a checklist, type `#wo` in an item, ticked and unticked: the
   list opens under that item, not under the list.
4. With the list open, scroll the note: the list moves with the line,
   and is cut at the app bar or the strip rather than drawn over them.
5. Watch the side near the middle of the screen (the plan's third
   risk): the side is decided on each keystroke, not on scroll, so it
   should not flip while scrolling.

Frames (D7), drawn from `e963ed23` in Roboto with the Material icons,
light theme (`AppTheme.light`), 1080 x 2400. The scratch test that
draws them is beside them.

```yaml
<store>/tasks/B044-label-picker-at-the-caret/artifacts-e963ed23/:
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
  the left edge on this phone (D1's clamp).
- The debug banner in the corner is the test harness's `MaterialApp`.

## Documentation

`mobile/doc/architecture/editor.md`: the paragraph that left the
placement to B044 is replaced by "The picker stands under the line
being typed" (where, the side rule, what it covers, how it follows, who
holds the anchors, an OD) and a trap, "The picker reads the field in
its own layout", bound to the two new files and the screen. "The shape"
names the picker as the third thing outside the scroll view.

## Follow-up

None filed.

Noticed:
- On a phone the 280 dp card fits at the `#` only while the `#` is in
  the line's first third or so; past that it is held at the right
  margin (D1's clamp), and in a checklist almost always. Whether a
  narrower card should follow the `#` further is a look question for
  the maintainer, seen in the frames.

Rebased by the lead onto 464892b1 with no conflict; the tip reviewed and accepted is `8d4c3860` (the same change as `e963ed23`).
