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
