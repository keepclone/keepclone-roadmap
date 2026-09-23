# F119 log

## Baseline (before the first edit, at d9e5509)

```yaml
format:   155 files, 0 changed (the first run, before pub get had
          resolved in this worktree, printed a flutter_lints include
          warning; nothing else)
analyze:  No issues found
test:     961 passed
rank:     grep -rniw rank mobile/lib/notes -> nothing
pinned:   grep .pinned under mobile/lib/notes/list -> selection.dart:75 only
```

V1-V8 taken as written (the lead's instruction).

## Plan corrections and additions

- **The dragged slot is kept alive while it is dragged** (not in the
  plan). The gap follows the finger, so an Others drag never scrolls its
  own card out of the sliver's cache; a pinned card carried far down
  Others does, because its gap stays at the tail of Pinned. The sliver
  then drops the element, the recognizer goes with it, the drop is never
  heard and the pause is never lifted: a list that stops updating. A
  known production limit, so fixed and tested here (M14 below). It is
  the third bullet of the "element outlives every re-pack" trap.
- **The auto-scroller is handed the card's rect again after every
  step.** `EdgeDraggingAutoScroller` keeps the rect it was given in the
  list's own coordinates, so under a finger that holds still it stops
  once that rect is on screen. The old client did not re-feed it.
- **`insertionIndexAt` clamps above and below the packed area** (head,
  tail). The old client's nearest-centre rule sends a point over the
  right-hand pinned card to the *second* Others slot, which would break
  AC2 ("the nearest slot in its own section") half the time. The bounds
  trap binds `masonry_layout.dart` too for that reason.
- **`drag/floating_card.dart`** is a file the plan did not list: the
  overlay copy in a helper of its own keeps the section's functions
  short. No behaviour beyond V5.
- **The plan's "hit-test the pointer against the pinned section's
  layout" mutation has no line to change** here: each section only ever
  holds its own layout. The mutation that stands for it is dropping the
  above-the-area clamp (M4), which sends a card carried over the right
  pinned card to Others' second slot.
- **"A drop on its own slot" is a drop that never left it.** Carried
  away and back to the old centre, the card is over E, which has taken
  that slot: the old client's rule reads that as "before E" and names
  d and e. The first version of the test did that and failed; the test
  drops within the card's own slot instead.
- `masonry_grid_delegate.dart`'s comment named the screen as where the
  layout is built; it names `masonry_section.dart`, where the section
  lives. The list slice page said "Three things follow" over four
  bullets; reworded without a count as a fifth went in.

- The gate's `grep -rniw rank mobile/lib/notes` caught the word in
  `card_drag.dart`'s doc comments (no code). Reworded, so the line holds
  as written rather than being read as "no rank in code".
- The shared scratchpad is shared with other agents: a gate output file
  there was overwritten by another worktree's cargo run. The gate was
  re-run in the foreground; its lines in the result are from that run.

## Rebase onto 72033c8 (B068 landed)

On the coordinator's word the branch was rebased from d9e5509 onto
72033c8. The rebase applied cleanly: git merged notes-list.md on its
own, and both halves are in it (the drag section with its two traps, and
B068's `NoteNotInTrash` paragraph in the trash section). The fakes here
need no `noteNotInTrash`. The gate re-run on the rebased tree: format 0
changed, analyze clean, 1001 tests (998 plus B068's three), the three
greps as before, and the boundary diff empty.

## Red first

Each mutation applied alone to the committed tree, the named test run
with `--plain-name`, the file restored. All red.

```yaml
M1:  {mutation: "swap previousNoteId and nextNoteId in CardDrag.moveIn",
      test: "a drop between d and e sends one move naming d and e"}
M2:  {mutation: "screen's _move: previousNoteId falls back to the card
       before next in _view.cards (neighbours from the whole list)",
      test: "the neighbours come from the section: at the head of Others
       no pinned card is named previous",
      note: "first attempt stayed green because the mutation itself was
       wrong (a fold that always answered []); fixed, then red"}
M3:  {mutation: "insertionIndexAt answers length - 1 past the extent",
      test: "a drop past Others' last card names no next card"}
M4:  {mutation: "drop the point.dy < 0 clamp in insertionIndexAt",
      test: "an Others card carried over Pinned moves no pinned card,
       pins nothing, and lands at the head of Others"}
M5:  {mutation: "remove `if (!moves) return null` in moveIn",
      test: "a drop back on its own slot sends nothing"}
M6a: {mutation: "slot opacity 1 while dragged",
      test: "its slot paints nothing and e steps into the slot it left"}
M6b: {mutation: "_order answers lifted.base, not the preview",
      test: "its slot paints nothing and e steps into the slot it left"}
M7:  {mutation: "remove findChildIndexCallback",
      test: "the drag survives the section re-packing several times"}
M8:  {mutation: "remove _view.pause() from the screen's _lifted",
      test: "a change raised mid-drag moves nothing until the drop"}
M9:  {mutation: "set _held = null in _dropped instead of the preview",
      test: "the card stays where it was let go until the answer"}
M10: {mutation: "compute the refusal sentence without _say",
      test: "a refused move puts the card back and says so, and the list
       is live again"}
M11: {mutation: "pointerInLayout without the scroll term",
      test: "the list scrolls while the card is held at the bottom edge,
       and the drop names cards from below the fold"}
M12: {mutation: "_offersDrag => true",
      tests: ["under Last edited the press selects and nothing moves",
              "in the archive the press selects and nothing moves",
              "in a label view the press selects and nothing moves"]}
M13: {mutation: "remove _selection.clear() from _lifted",
      test: "a drag ends the selection its press made"}
M14: {mutation: "wantKeepAlive => false",
      test: "a pinned card carried far down the list still drops, at the
       tail of Pinned, and the list is live again",
      note: "run first against the auto-scroll test, where it stayed
       green: there the gap follows the finger and never leaves the
       screen. The case it guards needed a test of its own"}
```

## Review: fix first (closed on the branch, still one commit)

- **A cancel was never handled.** After the long press is accepted the
  recognizer stays `possible`, so a pointer cancel (home or back
  gesture, a call, screen off, a parent intercept) fires
  `onLongPressCancel` and never `onLongPressEnd`. The copy stayed, the
  slot stayed empty, the view stayed paused. `NoteCard` exposes the
  cancel; the section treats it as a drop nowhere.
- **A second lift was possible while the first answer was out.** Its
  neighbours would come from the held order, which the core has not
  confirmed. The lift is refused while an answer is out; the press only
  selects.
- **Two test gaps closed:** a thrown send leaves the list live, and two
  moves inside one frame are read against the layout on screen.
- **`base` can be stale at the drop.** `pause()` stops the drain loop
  but not a `_redraw` already awaiting its window, which lands mid-drag.
  If it moved a card out of the section (pinned elsewhere), neighbours
  from the lift's copy would cross the boundary. The drop reads the
  section from the view's current cards (`CardDrag.rebasedOn`: `from`
  found again, the target clamped); the preview still draws from the
  lift's copy. Pinned by a widget test that withholds the window of a
  redraw started before the lift, and two unit tests.
- **The SC in notes-list.md was wrong:** shortest-column packing turns
  [d f e g h] into [d][gap] / [e][g] / [h], so only e slides. Redrawn,
  with a caption to match. The plan's copy in the store is left alone.

Red first, same method:

```yaml
M15: {mutation: "leave onLongPressCancel unwired in the section",
      test: "a cancel mid-drag drops the card nowhere and leaves the
       list live"}
M16: {mutation: "remove the `_held != null` guard in _lift",
      test: "no card lifts while a drop is waiting for its answer"}
M17: {mutation: "delete the screen's `on Object` catch in _move and the
       finally around the resume in _dropped",
      test: "a move that throws says the core is gone and leaves the
       list live"}
M18: {mutation: "_aim reads against lifted.drag, not _drawnTarget",
      test: "two moves inside one frame are read against the layout on
       screen"}
M19: {mutation: "the drop takes its ids from lifted.base",
      test: "a redraw in flight at the lift lands mid-drag, and the drop
       names neighbours from the section as it is then"}
```

Gate after the fixes, on 72033c8: format 0 changed, analyze clean, 1008
tests passed; the rank grep is empty, `.pinned` still only
selection.dart:75, and the boundary diff is empty.

## Delta review: fix first

- **`rebasedOn` rebased the target by index, not by neighbour** — the
  M19 fix above was itself wrong. With d pinned mid-drag, f dropped on
  its own slot sent MoveNote(f, g, h): one slot off for every card that
  left before the target. Replaced by `CardDrag.moveAcross(seen, now)`:
  the neighbours from the preview over the lift's copy (what the person
  saw), each replaced by the nearest card beyond it still in the
  section; a drop on its own slot as seen sends nothing; a card that
  left is skipped; a dragged card that left sends nothing. If the two
  kept are out of order in the current section, the next becomes the
  card after the previous there. The held order is `CardMove.appliedTo`
  over the current ids.
- A first cut also sent nothing when the note already sat beside the
  two kept neighbours in the current section. That contradicted the
  coordinator's pin (e pinned, f dropped between d and g →
  MoveNote(f, d, g)) and went.
- M21 ("keep a neighbour that left") stayed green on the pin with a
  *next* neighbour gone: the order guard replaces an unknown next with
  the card after the previous, which is right. A previous neighbour that
  left is not covered by that guard, so a test with d pinned and f
  dropped over e (→ MoveNote(f, null, e)) was added; M21 is red there.
- A cancel stops the auto-scroll: the test puts the finger 200 px past
  the bottom edge, because with a small overhang a scroller left running
  stops by itself and the mutation stays green.
- notes-list.md:392 was 83 characters; the paragraph is rewritten
  (moveAcross, and why an index is one slot off). The three longer
  lines left in that file are not this task's.
- `_lift` is tried on every move, so an answer that lands while the
  same press still moves lifts the card late; said in `_pressMoved`'s
  comment and in the doc's answer bullet.

```yaml
M20: {mutation: "rebase by index (the rebasedOn code) at the drop",
      test: "a card dropped on its own slot sends nothing after one
       before it was pinned elsewhere"}
M21: {mutation: "kept = seen, not now (keep a neighbour that left)",
      test: "a previous neighbour pinned elsewhere is skipped, and the
       card goes to the head of the section"}
M22: {mutation: "drop the `now.contains(noteId)` check",
      test: "a dragged card that left the section mid-drag moves
       nothing"}
M23: {mutation: "a cancel removes the copy only (no scroller stop)",
      test: "a cancel near the bottom edge stops the scroll"}
```

The pin "e pinned elsewhere, f dropped between d and g → MoveNote(f, d,
g)" is the test "a neighbour pinned elsewhere is skipped for the next
card beyond it". The mutations ran before the rebase, on the same code.

## Rebase onto 9890705 (F121 landed)

One conflict, in mobile/doc/slices/list/list.md's "What is not here"
line: F121 added "(its own slice, `settings`)", and this task removed
"dragging a card". Kept both. notes_list_screen.dart and note_card.dart
merged on their own (F121's `onSettings` and the dark hairline sit
beside the drag). One seam: F121 made `onSettings` required, so
notes_list_drag_test.dart's two pumps pass it. Gate on the rebased
commit: format 0 changed, analyze clean, 1050 tests passed; the rank
grep is empty, `.pinned` still only selection.dart:75, the boundary
diff is empty.

## Second delta review: two untested behaviours

- **The hold after a card left.** The code already built the held order
  over the current section (`appliedTo(ids)`, ids from `widget.cards`),
  not over the lift's copy, so no change was needed; it was untested.
  The scenario that pins it is h pinned elsewhere mid-drag and f
  dropped at the head (held f d e g). With e gone instead, f already
  sits in place in the current order, so a mutation would not show.
- **Both immediate neighbours gone:** a `moveAcross` unit test. Its
  first version aimed f at target 6, which puts f between i and j in a
  7-card section rather than between h and i, so only one neighbour was
  gone and the mutation stayed green. Target 5 is between h and i; red.
- One sentence in notes-list.md on the order guard, and on a pair made
  non-adjacent by an arrival still being sent (the core ranks between
  the two). The paragraph was reflowed to keep every line within 80.

```yaml
M24: {mutation: "held = appliedTo(the lift's copy)",
      test: "the dropped card is held at the gap until the answer, over
       the section as it is after a card left"}
M25: {mutation: "moveAcross answers nothing when both immediate
       neighbours are gone",
      test: "both neighbours gone, it names the nearest two beyond them"}
```

Rebased onto 2bf9507 (B051, core only) with no conflict. Gate on the
rebased commit: format 0 changed, analyze clean, 1052 tests passed; the
rank grep is empty, `.pinned` still only selection.dart:75, the boundary
diff is empty.
