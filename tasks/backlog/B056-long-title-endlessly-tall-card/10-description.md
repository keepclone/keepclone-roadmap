# Stop a very long title from making a card endlessly tall

# Abstract

A note card shows its whole title with no limit on lines, so a pasted
2,000-character title makes one card as tall as it likes and it can take
a whole column of the list. A comment in the code says that is what Keep
does, but it was copied from the old client unchecked; what Keep does is
checked on a phone first.

# Context

```yaml
mobile/lib/notes/list/widgets/note_card.dart
  _TextRows: a bare Text(card.title ...) with no maxLines and no overflow
  NoteCardGeometry.previewBounds, its doc: "The title has no such bound.
    It wraps for as many lines as it takes and never fades out, which is
    what Keep does" - beside the preview, which is bounded at 10 lines
mobile/lib/notes/list/layout/note_card_metrics.dart
  _titleHeight: measures the title with no line limit
frontend/lib/notes/presentation/notes_list/widgets/note_card.dart
  the identical comment and the identical unbounded Text
```

The preview is bounded and the title is not, deliberately — a title is
normally a line or two, and fading it out would look wrong. A title is
also a plain text field a person can paste anything into, and one card
then owns the whole column of a masonry list.

The claim about Keep was inherited rather than verified. It is written
down in three places: `F054`'s accepted criterion ("The title is not
bounded … which is what Keep does"), `ADR-0031`'s empirical claim `r1`
("a title that wraps freely"), and the core's `application-api.md`
("laid out unbounded"). `F112`'s review says the opposite ("where Keep
clamps"), also without a handset. This task reverses the first two on
purpose; the record and the doc are corrected with it.

Decided (open to the maintainer's veto, `30-plan.md`): the title is
bounded at three lines and ends in an ellipsis, like the preview's last
line. Not decided: what Keep actually shows. That is the maintainer's
check on a handset with Keep, recorded here before execution; its
answer replaces the number and the overflow if they differ.

# Goal

A very long title does not make an unbounded card, and every place that
states the title rule says what is true.

# Acceptance Criteria

- Keep's card with a very long title is checked on a handset and what it
  shows (lines, overflow) is recorded in Context.
- The card's title is bounded to match (three lines, ending in an
  ellipsis, unless the check says otherwise), and a one- or two-line
  title looks exactly as it does now.
- A screen reader still reads the whole title.
- The comment in `mobile/`, `ADR-0031`'s `r1` and the core's
  `application-api.md` say what was found; `frontend/` is not edited,
  since `F117` freezes it as a reference.
- A widget test asserts the height of a card with a very long title,
  and the card's predicted height equals its laid-out height for it.
- Frames of cards with titles of one, two, three lines and 2,000
  characters are in the task for the maintainer's veto.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — a 2,000-character title makes an unbounded card
  where Keep clamps
- `mobile/lib/notes/list/widgets/note_card.dart`: `_TextRows`,
  `NoteCardGeometry.previewBounds`
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart` —
  the same gap, and where the claim came from
- `F054` — the masonry the card's height feeds
