# Fill in notes missing from the end of the list

# Abstract

If the notes change between the list asking the core how many there are
and fetching them, the list can come out short, missing its last notes,
and it stays that way until some unrelated change redraws it. Showing
fewer notes rather than wrong ones is right, but the app knows the list
is short and neither reloads nor says so.

# Context

```yaml
mobile/lib/notes/list/open_notes_view.dart:295-312
  _spliced: break at :309 when neither the fetched window nor _cards
  can supply a position; the comment at :307-309 takes a short list
  over a wrong one
mobile/lib/notes/list/open_notes_view.dart:235-252
  the race it answers: ViewCount and ViewWindow are two calls, and the
  view can change between them
mobile/lib/notes/list/open_notes_view.dart:268
  the short list becomes _cards
```

Taking a short list over a wrong one is right. Stopping there is not:
the count said there are more notes, the shell knows it could not fill
them, and it neither refetches nor says so. The gap persists until some
other `ViewChanged` happens to redraw.

# Goal

A short splice is a temporary state the list gets itself out of.

# Acceptance Criteria

- A splice that cannot cover the count schedules another draw, through
  the same drain, rather than settling.
- It cannot loop: a view that keeps changing does not spin, and a
  bounded number of attempts ends in something the screen can show.
- A test produces a count and a window that disagree and asserts the
  list ends up complete.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — `_spliced` breaks on a short window and drops the
  tail silently
- `mobile/lib/notes/list/open_notes_view.dart:235-252`, `:268`,
  `:295-312`
- `B052` — the other thing `open()`'s draw path does not do
