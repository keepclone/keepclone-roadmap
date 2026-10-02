# Load the notes list once when a change arrives while it opens

# Abstract

When the notes list opens and a change arrives while its first load is
still running, a second load starts beside the first instead of waiting
for it. That doubles the requests to the core on every open, and the two
loads may apply their results out of order, which has not yet been shown
to damage the list. A second request to open the list while one is
running is also dropped without telling the caller.

# Context

```yaml
mobile/lib/notes/list/open_notes_view.dart:127-155
  open(): _following ??= _core.events.listen(_followed) at :152, then
  await _redraw(...) at :155 - not through _drain
mobile/lib/notes/list/open_notes_view.dart:90,214-227
  _draining is set only inside _drain, so it is false for that window
mobile/lib/notes/list/open_notes_view.dart:201-207
  _followed sets _pending and calls unawaited(_drain()), which then
  proceeds at once
mobile/lib/notes/list/open_notes_view.dart:233
  and runs a second _redraw concurrently with the first
mobile/lib/notes/list/open_notes_view.dart:128
  a second open() while the first is in flight returns silently, with
  no signal to its caller
```

`_drain` exists to make exactly one redraw run at a time and to fold
what arrived while it did. The first draw is the one that does not use
it, and the window is the one where a `ViewChanged` is most likely —
the view has just been opened.

The visible cost is twice the `ViewCount` and `ViewWindow` traffic at
every open. The unproven cost is two splices completing in the wrong
order.

# Goal

Every draw goes through one gate, including the first, and a second
caller of `open()` is not answered with silence.

# Acceptance Criteria

- `open()`'s first draw goes through `_drain` and the pending-range
  mechanism.
- A test lands a `ViewChanged` while the first draw is in flight and
  asserts exactly one `ViewCount`/`ViewWindow` pair per drain.
- A second `open()` while one is in flight either waits for it or says
  it did nothing; it does not return silently.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — `open()`'s first draw runs outside `_drain`, and
  `open()` returns silently on `_opening`
- `mobile/lib/notes/list/open_notes_view.dart:90`, `:127-155`,
  `:201-227`, `:233`
