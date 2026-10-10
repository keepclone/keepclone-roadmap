# Load the notes list once when a change arrives while it opens

# Abstract

When the notes list opens and a change arrives while its first load is
still running, a second whole load starts beside the first instead of
waiting for it, so every such open reads the whole list from the core
twice. The list still ends up right, because the core answers in the
order it was asked. A second request to open the list while one is
running also returns at once, before anything is drawn.

# Context

```yaml
mobile/lib/notes/list/open_notes_view.dart:152-173
  open(): starts following events at :169, then awaits _redraw at
  :172 directly - not through _drain
mobile/lib/notes/list/open_notes_view.dart:99,313-328
  _draining is set only inside _drain, so it is false for that window
mobile/lib/notes/list/open_notes_view.dart:300-306
  _followed unions the range into _pending and calls _drain, which
  starts at once and runs a second _redraw beside the first
mobile/lib/notes/list/open_notes_view.dart:385-391
  the second _redraw computes its window while the held list is still
  empty, so _toFetch widens it to the whole view
mobile/lib/notes/list/open_notes_view.dart:156
  a second open() while one is in flight records its sort and filter
  and returns at once
```

`_drain` exists to run one redraw at a time and to fold what arrived
while it ran. The first draw is the one that does not use it, and the
window is the one where a `ViewChanged` is most likely: the view has
just been opened.

Decided: the two loads cannot land out of order. `CoreClient.send`
promises that commands are served and answered in the order they were
sent (`mobile/lib/core/core_client.dart`). Each load sends its window
only after its own count has answered, so the first load's window is
always sent, answered and spliced before the second's. The cost is the
traffic, not a wrong list: a second `ViewCount` and a second whole
`ViewWindow` on every open that a change overtakes.

Decided: a second `open()` while one is in flight waits for the open in
flight, its first draw included, rather than answering whether it did
anything. No caller reads such an answer today
(`notes_list_screen.dart` `_start`, `_chooseSort`, `_show`), and
waiting is what a caller of `showAnother` would expect.

Decided: the first draw is held by a pause like every other draw. A
view opened while a route covers the list is drawn when the last pause
is lifted.

# Goal

Every draw of the list goes through one gate, the first included, and a
second caller of `open()` is not answered before the view is drawn.

# Acceptance Criteria

- A change that arrives while the first draw is in flight sends nothing
  to the core until that draw has landed; it is then drawn once, asking
  only for the range it named.
- The list ends up showing the change.
- A second `open()` while one is in flight completes only once the view
  it asked for has been drawn or has stopped with a trouble.
- `open()` completes only once its first draw has landed, stopped with
  a trouble or been held by a pause, also when a draw of the view it
  replaced is still running.
- A change that arrives as a draw finishes is still drawn.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — `open()`'s first draw runs outside `_drain`, and
  `open()` returns silently on `_opening`
- `mobile/lib/notes/list/open_notes_view.dart:99`, `:152-173`,
  `:300-328`, `:385-391`
- `mobile/lib/core/core_client.dart` — the order commands are answered in
