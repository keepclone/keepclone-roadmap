# Keep the notes on screen when a refresh is refused

# Abstract

When the notes list loses its live view of the notes in the core, as
across a hot restart, and the reload that reopens it is refused, the
list goes blank instead of keeping the notes it already showed: it
clears them before it knows the reload will work. Keep, and this app
everywhere else, leave the notes up and say something went wrong.

# Context

```yaml
mobile/lib/notes/list/open_notes_view.dart:320-354
  _recoverFrom, the NoSuchView path
mobile/lib/notes/list/open_notes_view.dart:351-352
  _viewId = reopened; _cards = const []; _pinnedCount = 0;
  - before the recovering _redraw at :353 has fetched anything
mobile/lib/notes/list/open_notes_view.dart:233-270
  and if that redraw is refused, _stopWith (:342-347) notifies with
  _cards still empty
mobile/lib/notes/list/open_notes_view.dart:104
  which is what the screen reads
```

A view dropped across a hot restart is the ordinary case, and the
recovery usually works. When the second read fails too — the core
still settling, a refusal in flight — the notes that were already
loaded and unchanged are gone from the model, not merely from the
screen.

Keep leaves the notes up and says something went wrong. That is also
what this shell does everywhere else: `notes_list_screen.dart`'s
trouble state sits over a list it does not clear.

# Goal

A failed refresh leaves the notes that were already read on screen.

# Acceptance Criteria

- The held cards are not cleared until the recovery has something to
  put in their place.
- A refusal during the recovery shows the trouble state over the notes
  rather than instead of them.
- A test drives a `NoSuchView` whose recovery is then refused and
  asserts the cards are still there.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — a refusal on a refresh blanks a list the notifier
  still holds
- `mobile/lib/notes/list/open_notes_view.dart:104`, `:233-270`,
  `:320-354`
