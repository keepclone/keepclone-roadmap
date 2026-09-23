# Plan: F119 — drag a card into a new position

## Analysis

- Core: `Command::MoveNote { note_id, previous_note_id, next_note_id }`
  (`messages.rs:91`) writes `rank_between(rank(prev), rank(next))`
  (`account/notes.rs:513`). It does not compare the bounds, so an
  out-of-order pair answers a rank that is not between them.
  `CoreNotes.moveNote` (`mobile/lib/core/core_notes.dart:45`) sends it.
  Manual answers pinned-first, then rank asc.
- `notes_list_screen.dart`: `_NotesScrollView` slices `view.cards` at
  `pinnedCount` into two `_MasonrySection`s, each with its own
  `MasonryLayout`. A long press calls `_selection.select`.
- `NoteCard`'s press is one `GestureDetector.onLongPressStart`; move and
  end join the recognizer that selects (trap "one recognizer").
- `OpenNotesView.pause()/resume()` nest and coalesce changed ranges.
- `masonry_layout.dart` lacks `insertionIndexAt`, left out for F119.
- `frontend/` (F026, `notes_list_screen.dart:525-1024`): offered in
  the active view under manual only. The press selects; `kTouchSlop`
  starts the drag and clears the selection. An overlay copy follows the
  finger, anchor captured once. The slot is `Opacity(0)`, which keeps
  the recognizer alive. The section re-packs only on a target change,
  and `findChildIndexCallback` keeps the elements. `SettlingCard` tweens
  180 ms, the drop is clamped to its section, and `_settled` holds the
  order. `EdgeDraggingAutoScroller` re-aims. No failure handling.

## The drag, as pictures (veto before layout is spent)

```text
SC  four states of one drag, two columns, Others section; F is dragged

 rest              lifted             making room        dropped
 Pinned            Pinned             Pinned             Pinned
 [A ] [B ]         [A ] [B ]          [A ] [B ]          [A ] [B ]
 Others            Others             Others             Others
 [D ] [E ]         [D ] [E ]          [D ] [::]<-gap     [D ] [F ]
 [F ] [G ]         [  ] [G ]            ╔F═╗ [E ]        [E ] [G ]
 [H ]              [H ] ╔F═╗          [G ] [H ]          [H ]
                        ╚══╝ finger     ╚══╝
 long press:       move > slop:       target moves:      one MoveNote(F,
 F selected        selection clears,  E G H slide 180ms  prev D, next E);
                   F floats, its      to the preview     F held at the gap
                   slot draws nothing packing            until the answer
```

Between sections: dragging F over `Pinned` or its header aims at the
nearest slot in Others, i.e. its head. A, B and every pinned card stay
still. The drop sends `MoveNote(F, prev null, next D)`, and nothing is
pinned.

## Open to veto (defaults taken)

| # | Question | Default | Why |
|---|---|---|---|
| V1 | Start | long press, then move past slop, on the recognizer that selects | Keep and the old client; no handle |
| V2 | Where offered | Notes view under Manual only; any other sort, the archive, a label view or the trash only select | the old client's rule; a label view's order is the global one seen through a filter |
| V3 | Across the pinned boundary | clamped to its own section; never pins or unpins | the old client; Keep keeps them apart; the core cannot rank across |
| V4 | Others making room | animated, 180 ms easeOut, paint-only | the old client and F132's AC3 |
| V5 | Card in the hand | overlay copy, selected border, solid, no shadow | F132's AC2 (no shadow) over the old client |
| V6 | Selection | the press selects; the drag clears the selection; a still press stays selected | the old client |
| V7 | After the drop | held at the gap until the core's answer is drawn; a refusal slides it back with one sentence | F132's AC6 (no flicker), the old client's `_settled` |
| V8 | Edge | auto-scroll while held near the top or bottom, re-aiming on each tick | the old client; "across a scroll" |

## Implementation Strategy

The shell owns the drag, which is view state; the core owns the order.
- A pure value, `CardDrag`, holds the anchor, the start scroll offset,
  `from`, the target, the preview order, `moves` and `neighbours`. It
  works on one section's ids and knows nothing about ranks.
- `_MasonrySection` moves to its own file and becomes the drag's host.
- The screen owns the policy: offered or not, the pause, send, sentence.
- The view is paused from lift to answer, so no range redraws under the
  finger; the resume after the answer draws the core's order.

Rejected: `LongPressDraggable`/`DragTarget` (a second recognizer
loses to the one that selects); a reorderable-grid package (its own
layout; the masonry is ADR-0031's); the last pinned card as `previous`
(out-of-order ranks give a wrong rank).

## Files to Modify

```yaml
mobile/lib/notes/list/layout/masonry_layout.dart:  insertionIndexAt (containing card, else nearest centre; +1 below centre)
mobile/lib/notes/list/drag/card_drag.dart:          new; the pure drag value
mobile/lib/notes/list/drag/settling_card.dart:      new; paint-only tween from old slot to new
mobile/lib/notes/list/masonry_section.dart:         new; _MasonrySection moved out, hosts the drag, overlay, auto-scroller
mobile/lib/notes/list/widgets/note_card.dart:       onLongPressMoveUpdate / onLongPressEnd on the same detector
mobile/lib/notes/list/notes_list_screen.dart:       offered-or-not, clear selection, pause/resume, moveNote, sentence
mobile/doc/architecture/notes-list.md:              "Dragging a card" + two traps (below)
mobile/doc/slices/list/list.md:                     the file map
tests: test/notes/list/masonry_layout_test.dart, card_drag_test.dart (new), notes_list_drag_test.dart (new)
```

## Task Checklist

- [ ] P0 Baseline: run the gate and note the test count. Read
      `notes_list_selection_test.dart`'s `_Keep` and `_Withholding`
      fakes, and copy them into the new test file.
- [ ] P1 `insertionIndexAt` with its unit tests (above or below a
      centre, another column, past the end, above the top, empty).
- [ ] P2 `CardDrag` with its unit tests: the preview order, a target
      either side of `from` does not move, the neighbours at the middle,
      head, tail and a section of one, and the pointer after a scroll.
- [ ] P3 Section: lift (overlay copy, slot at opacity 0), re-pack on a
      target change only, keep elements across the re-pack, settle.
- [ ] P4 Screen: gate V2, clear the selection, pause on lift, send one
      `moveNote`, hold until the answer is drawn, resume in a `finally`,
      and give the refusal sentence.
- [ ] P5 Edge auto-scroll, re-aiming on scroll.
- [ ] P6 Docs, then the gate, then the by-hand list in `50-result.md`.

## Load-bearing tests (each seen red first, with the mutation named)

Gestures use `tester.startGesture` → wait past `kLongPressTimeout` →
`moveBy`/`moveTo` → `up`. Assert on `FakeCoreClient.commands`.

| Claim | Mutation a reviewer repeats |
|---|---|
| a drop between D and E sends one `MoveNote(F, D, E)` | swap previous and next in `neighbours` |
| a drop at the head of Others names `previous: null` with notes pinned | take neighbours from `view.cards`, not the section's slice |
| a drop at a section's tail names `next: null` | clamp the target to `length - 1` |
| dragged over Pinned: no pinned card moves, no `SetPinned`, `previous: null` | hit-test the pointer against the pinned section's layout |
| a drop on its own slot sends nothing | drop the `moves` check |
| mid-drag the slot paints nothing and E slides to the preview slot | slot opacity 1 / re-pack from the original order |
| the drag survives several re-packs | remove `findChildIndexCallback` |
| a range raised mid-drag moves nothing until after the drop | remove the pause on lift |
| held by a withholding fake, F draws at the gap, not at its old slot | clear the held order on drop instead of on the answer |
| a refused move puts F back and shows the sentence | swallow the refusal |
| held at the bottom edge, the list scrolls; drop names below-fold neighbours | pointer mapped without the scroll delta |
| under Last edited, in the archive and in a label view, the press selects and no `MoveNote` is sent | remove the V2 gate |
| the drag clears the selection; a still press keeps it | skip the clear on lift |

Docs: `notes-list.md` gains "Dragging a card" with two traps,
*neighbours come from the section* (binds `masonry_section.dart`,
`card_drag.dart`) and *the dragged element survives the re-pack*
(binds `masonry_section.dart`); "one recognizer" gains a sentence.

## Boundaries

- No change under `core/`, `mobile/packages/`, `mobile/lib/core/` or
  `mobile/test/support/`. `moveNote` exists; F119 changes no message.
- `frontend/` is read-only. Nothing is imported from it.
- No edit under `mobile/lib/notes/editor/`. The checklist drag is F132's.
- `open_notes_view.dart` gains nothing (`pause`/`resume` suffice); if
  wrong, log it before changing it.
- No rank, and no `Card.pinned` read, in the drag. The section is
  `pinnedCount`'s (trap "Two sections, two index spaces").
- The trash screen's masonry offers no drag.
- No new `pub.dev` dependency.

## Definition of done

```sh
cd mobile && fvm dart format .                 # 0 changed
cd mobile && fvm flutter analyze               # No issues found
cd mobile && fvm flutter test                  # all green, count above P0's
grep -rniw "rank" mobile/lib/notes             # nothing
grep -rnE "\.pinned\b" mobile/lib/notes/list  # selection.dart:75 only, as before
git diff --stat -- core mobile/packages mobile/lib/core frontend   # empty
```

By hand, on the phone (what a widget test cannot see):
1. Lift and carry a card in two columns, then in one. The others slide
   and nothing flickers on the drop.
2. Drag the last note of a long list to the top in one gesture, using
   the edge scroll.
3. Drop a note, then check that the order holds on the second device
   after a pass.
4. Drag an Others card over Pinned. Nothing pins, and it lands at the
   head of Others.

## Risks

- Overlay and slot drift apart after a scroll, naming wrong neighbours:
  the auto-scroll test.
- The pause outlives a refused or thrown send: the refusal test asserts
  a later range is drawn.
- The scroll view's recognizer wins before the long press: by-hand 1.
