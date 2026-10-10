# B052 plan — one gate for every draw of the notes list

## Open to veto

| # | Default taken | Rejected alternative |
| --- | --- | --- |
| 1 | A second `open()` while one is in flight waits for that open and its first draw | Return a bool saying it did nothing: no caller reads it (`_start`, `_chooseSort`, `_show`), so it is an answer nobody uses |
| 2 | The first draw is held by a pause like every other draw | Draw the first view even under a pause, as today: keeps a bypass inside the one gate, for a case reachable only when a route was pushed before the settings read answered |
| 3 | `open()` on a view that is already open stays a no-op that returns at once | Make it wait for the draw in flight: not part of the finding, and no caller reaches it |
| 4 | No test tries to make the two loads splice out of order; the order contract rules it out (description, "Decided") | A `WithholdingCore` test releasing answers out of order: it would test an order the real core never produces |
| 5 | `impact` lowered 5 → 4: the list is never wrong, only read twice | Keep 5 |

## Analysis

`OpenNotesView` (`mobile/lib/notes/list/open_notes_view.dart`) holds the
notes list's view of a core projection. Line numbers are at main
`17dc452d`.

- `open()` (:152-173) sets `_viewId`, starts following events (:169)
  and awaits `_redraw(0.._beyondAnyLength)` (:172) directly.
- `_drain()` (:313-328) is the gate: a bool `_draining`, a loop that
  takes `_pending` and redraws while not paused, not disposed and open.
  `_followed` (:300-306), `resume()` (:243) and `retry()` (:274) call it.
- During the first draw `_draining` is false, so a `ViewChanged` starts
  a second `_redraw`. Its `_toFetch` (:385-391) sees an empty held list
  and widens to the whole view: a second full count and window.
- Under the order contract in `mobile/lib/core/core_client.dart` the
  second load always splices after the first. The list is right; the
  read is wasted.
- `_drain()` returns at once when a drain is running, so a caller that
  awaits it (`open` after this change, `resume`, `retry`) can be
  answered before its range is drawn. The same holds for `open()`
  returning on `_opening` (:156).
- `_recoverFrom` (:423-458) calls `_redraw` itself; it always runs
  inside a draw, so it stays inside the gate once the first draw does.

## Implementation strategy

1. `open()` puts the whole view into `_pending` and draws through
   `_drain()`, instead of calling `_redraw` itself.
2. `_drain()` becomes something every caller can await to the end of
   the drain that will draw its range: a caller arriving while a drain
   runs waits for that drain, not for nothing.
3. A second `open()` while one is in flight waits for the open in
   flight, which includes its first draw.
4. Update the doc comments on `open()` and `_drain()`, and
   `mobile/doc/architecture/notes-list.md`, to say the above.

Rejected on the way:
- Folding the event's range into the first draw and skipping the second
  pass: the first window may have been read before the change.
- A second flag that only guards the first draw: two gates where the
  finding asks for one.

## Files to modify

| File | Why |
| --- | --- |
| `mobile/lib/notes/list/open_notes_view.dart` | `open()` through the gate; the gate awaitable to its end; a second `open()` waits; doc comments |
| `mobile/test/notes/list/open_notes_view_test.dart` | the claims below; `a destination chosen while the first open is in flight wins` re-arranged, since `showAnother` now waits for the held open |
| `mobile/doc/architecture/notes-list.md` | the lifecycle SD and its claims say every draw, the first included, goes through one drain; the paragraph on a destination chosen while the first open is in flight says the second choice is answered once its view is drawn |

## Task checklist

1. Check the assumptions below against the tree.
2. Write the tests for the claims and see the ones about the first draw
   and the second `open()` fail on the current code.
3. Change `open_notes_view.dart`.
4. Re-arrange the existing in-flight destination test so its claim
   (the last destination asked for wins, the first view is closed)
   still holds and it no longer awaits a call the held answers block.
5. Update the doc comments and `notes-list.md`.
6. Run the product checks.

Claims each test must prove:
- A `ViewChanged` landing while the first draw is in flight sends no
  command until that draw has landed; then one `ViewCount` and one
  `ViewWindow` for the range it named; the cards show the change.
- A second `open()` while one is in flight is not complete before the
  first open's draw has landed, and is complete after it.
- `showAnother` while a draw of the old view is held completes only
  after the new view is drawn.
- A range that arrives as a drain is finishing is drawn, not left in
  `_pending`.
- A drain that had nothing to draw leaves the gate open: a later range
  is drawn.
- A view opened under a pause asks the core for no count or window
  until the last pause is lifted, and is drawn once then.

## Boundaries

- `_recoverFrom` and its reset of `_cards`, `_pinnedCount` and
  `_archiveStart` (:453-456) belong to `B053`. Do not change them.
- `_spliced`'s short-list `break` and its comment belong to `B054`. Do
  not change them.
- `_redraw`, `_toFetch`, `_spliced`, `_stillHolds` and the generation
  check keep their behaviour. The change is in who calls `_redraw`, not
  in what it does.
- `showAnother` keeps clearing the id before it sends anything.
- Pause semantics stay: pauses nest, `pausedDuring` resumes in a
  `finally`, a redraw already in flight at a pause still lands.
- Do not change `notes_list_screen.dart`, `trash_actions.dart`, or
  `test/support/` (`FakeCoreClient`, `WithholdingCore`): they are shared
  seams, and no caller needs to change.
- No new dependency.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No phone or emulator step: nothing the person sees changes.

Assumptions about the tree:
- `open()` is called only from `notes_list_screen.dart` `_start` (:211)
  and from `showAnother`, which the screen calls at :748 and :791; no
  caller does anything after awaiting it.
- `_drain()` is called only from `_followed`, `resume` and `retry`.
- Only `open_notes_view_test.dart` drives `OpenNotesView` directly.
- `a destination chosen while the first open is in flight wins` is the
  one test that awaits `showAnother` while every answer is held.
- No branch in flight touches `open_notes_view.dart` or `notes-list.md`
  (checked against `U015` and `F154`).

## Risks

- **An awaitable gate can lose a range.** If the gate is marked free
  only after the drain's future completes, an event between the loop's
  last check and that point finds the gate busy and is never drawn.
  Shows as a list that misses a change until the next one.
- **A drain that finishes without awaiting** can leave the gate marked
  busy for good. Shows as a list that stops updating; most screen tests
  would fail.
- **A test that awaits `open`, `showAnother`, `resume` or `retry` while
  answers are held now waits** and times out instead of passing. Re-
  arrange it; do not weaken its claim.
- If either race above took effort to find, it is a trap for
  `notes-list.md` (`doc/architecture/traps/schema.yml`).
