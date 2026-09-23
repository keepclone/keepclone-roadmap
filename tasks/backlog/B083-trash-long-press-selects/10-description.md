# Select a trashed card on a long press instead of opening it

# Abstract

In the trash no recognizer claims a long press on a card, so it ends as
a tap and opens the note read-only. Keep selects the card instead.

# Context

```yaml
mobile/lib/notes/list/trash_screen.dart:441-453 (e9f2ba1; trash_view.dart
  after B071): NoteCard with onTap (-> _read, :283) and no onLongPress;
  TrashCardActions acts on one card
B071: pins "a long press selects nothing"; its Follow-up names this gap
frontend/.../trash/ (old client): tap opens the editor, per-card Restore
  and Delete forever (trash_screen.dart:163-169); no selection at all
```

Keep's trash selects on a long press, with Restore and Delete forever
over the selection. The old client had none, so this is v4, not v2.

Open: reuse `selection.dart` and `act_on_selection.dart` with a trash
bar, or a smaller selection of its own? One Delete forever question
with a count, one command over many (as `T061` asks for Empty trash)?

# Goal

A long press in the trash selects a card as Keep does, and the
selection restores or deletes forever what it holds.

# Acceptance Criteria

- A long press selects a trashed card and opens nothing; while a
  selection stands, a tap toggles a card.
- The bar offers Restore and Delete forever (asked first) over the
  selection; back or close clears it.
- Widget tests, red first, through the trash destination; `fvm dart
  format`, `fvm flutter analyze`, `fvm flutter test` clean.

# Evidence

The lines above at `e9f2ba1`; `B071`'s 50-result; `F120`.
