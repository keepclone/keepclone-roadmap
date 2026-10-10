# Keep the notes on screen when a read of the list is refused

# Abstract

When the notes list loses its live view of the notes in the core, as
after the core restarts, and the reload that reopens it is refused, the
list throws away the notes it already showed: it clears them before it
knows the reload will work. On top of that, the screen hides the notes
behind a "could not be read" panel on every refused read of the list.
Keep never takes notes off screen because a refresh failed.

# Context

```yaml
mobile/lib/notes/list/open_notes_view.dart _recoverFrom
  the NoSuchView path: re-opens the view, then sets _cards = const [],
  _pinnedCount = 0, _archiveStart = 0 before the recovering _redraw
  has read anything
mobile/lib/notes/list/open_notes_view.dart _redraw, _stopWith
  if that redraw is refused or the core is gone, _stopWith notifies
  with _cards still empty
mobile/lib/notes/list/notes_list_screen.dart _body
  any trouble returns a TroublePanel in place of the list, whatever
  the view still holds
```

`NoSuchView` is the core's answer for a view it no longer holds: the
core was started again (a core whose thread died, or a hot restart
against a live core). The notifier re-opens the view and redraws it.
That usually works. When the redraw is refused too, the notes that
were already loaded are gone from the notifier, not merely hidden.

The reset is not needed for the redraw to be right. The recovery's
redraw asks for the whole view, so every position the core answers
for replaces what is held, and the splice rebuilds the list to the
new count.

The screen half is separate: today every refused read of the list,
recovery or not, shows the trouble panel instead of the notes, even
though the notifier still holds them. The labels, editor and devices
screens do the same with their own content.

Decided (default, open to veto in `30-plan.md`): a refused read of
the list or the trash while notes are held shows the notes, with the
sentence and Try again in a banner at the top of the list, in the
place and look of the sync banners. With no notes held, the panel
stays. It covers every refused read, not only the recovery: the
screen cannot tell them apart. The labels, editor and devices screens
keep their panels.

# Goal

A failed read of the list leaves the notes that were already read on
screen, and says so above them.

# Acceptance Criteria

- The held cards, and where the pinned and archive sections end, are
  not replaced until the re-opened view has answered; a refused or
  failed recovery leaves them as they were.
- A refused read of the list or the trash while notes are held shows
  the notes, with the sentence and Try again above them; with no notes
  held, it shows the trouble panel as before.
- A test drives a `NoSuchView` whose recovery is then refused and
  asserts the cards are still there.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — a refusal on a refresh blanks a list the notifier
  still holds
- `mobile/lib/notes/list/open_notes_view.dart` `_recoverFrom`,
  `_redraw`, `_stopWith`
- `mobile/lib/notes/list/notes_list_screen.dart` `_body`
