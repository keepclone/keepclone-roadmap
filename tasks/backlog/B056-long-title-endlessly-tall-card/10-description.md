# Stop a very long title from making a card endlessly tall

# Abstract

A note card shows its whole title with no limit on lines, so a pasted
2,000-character title makes one card as tall as it likes and it can take
a whole column of the list. A comment in the code says that is what Keep
does, but it was copied from the old client unchecked; what Keep does is
checked on a phone first.

# Context

```yaml
mobile/lib/notes/list/widgets/note_card.dart:225-228
  a bare Text(card.title ...) with no maxLines and no overflow
mobile/lib/notes/list/widgets/note_card.dart:71-75
  "The title has no such bound. It wraps for as many lines as it takes
  and never fades out, which is what Keep does" - beside the preview,
  which is bounded at 10 lines
frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:85-86,408-409
  the identical comment and the identical unbounded Text
```

The preview is bounded and the title is not, deliberately — a title is
normally a line or two, and fading it out would look wrong. A title is
also a plain text field a person can paste anything into, and one card
then owns the whole column of a masonry list.

The claim about Keep was inherited rather than verified, so the first
thing this needs is a look at what Keep actually does.

# Goal

A very long title does not make an unbounded card, and the comment says
what is true.

# Acceptance Criteria

- Keep's behaviour with a very long title is checked on a handset and
  recorded.
- The card's title is bounded to match, with whatever overflow Keep
  uses, and an ordinary one- or two-line title looks exactly as it does
  now.
- The comment in `mobile/` says what was found; `frontend/` is not
  edited, since `F117` freezes it as a reference.
- A widget test asserts the height of a card with a very long title.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — a 2,000-character title makes an unbounded card
  where Keep clamps
- `mobile/lib/notes/list/widgets/note_card.dart:71-75`, `:225-228`
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:85-86`,
  `:408-409` — the same gap, and where the claim came from
- `F054` — the masonry the card's height feeds
