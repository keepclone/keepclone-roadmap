# Say only what happened when the core refuses the view it just handed over

# Abstract

`B152` resends typing refused for a retired view once, against the view
the read hands over; if the core refuses that view too, nothing is sent
a third time and the editor says "This note changed while you typed.
What you typed last could not be placed." with Copy. In that case the
note did not change — the core refused a view it had just handed over,
a core defect — so the first half is untrue; only the second holds.

# Context

Found in `B152`'s execution, 2026-09-27 (its `50-result.md`, Findings,
"The bound's sentence is the moved one"); read at b79caf1f.

```yaml
mobile/lib/notes/editor/open_note_editor.dart:984-990 _burstSentAgain:
  !stands (the note moved)  ||  note.view == _resentAgainst (the bound)
  -> _unplaced = the refused inserts; one sentence for both
mobile/lib/notes/editor/widgets/say_why_disabled.dart:140-160
  sayTypingCouldNotBePlaced: "This note changed while you typed. What
  you typed last could not be placed." + Copy
mobile/doc/architecture/editor.md (the resend trap):
  "the read hands over the view the last resend named: a core refusing
  the view it handed over. Said as moved, and nothing is sent a third
  time"
```

Reachable only through a core defect (a view refused right after the
core issued it), so rare; but the sentence then tells the person
another device changed their note when nothing did.

# Goal

When the bound is what stopped the resend, the editor says that what
was typed last could not be placed (with Copy, as now) without saying
the note changed.

# Acceptance Criteria

- An editor or widget test where the fake core refuses the resend
  against the view it handed over: the sentence said does not claim
  the note changed, and Copy still offers the typing. Red at the base.
- The moved case keeps its sentence; `B152`'s tests pass.
- The resend trap in `mobile/doc/architecture/editor.md` says what the
  bound's case says.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:984-990`,
  `mobile/lib/notes/editor/widgets/say_why_disabled.dart:140-160` at
  b79caf1f
- `B152`'s `50-result.md`, Findings; its `40-log.md` (the bound's
  probe)
