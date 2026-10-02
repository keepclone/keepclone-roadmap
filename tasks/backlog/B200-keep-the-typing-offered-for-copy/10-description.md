# Keep the typing offered for copy until the person copies it

# Abstract

When typing could not be added because the note changed meanwhile, the
editor says "What you typed last could not be placed" with a Copy
button, and that message is the only copy of the typing. Any later
message, such as the trash notice, replaces it and the typing is gone
without a word. Copy also runs typing from different places together: a
"!" typed in two rows comes back as "!!".

# Context

Found in `B156`'s preparation and again in `B152`'s review (round 1's
doc nit, round 2's nits), 2026-09-27; read at b79caf1f.

```yaml
the offer:
  mobile/lib/notes/editor/widgets/say_why_disabled.dart:140-160
    sayTypingCouldNotBePlaced: removeCurrentSnackBar, then a SnackBar
    with a Copy action (so it persists until dismissed: persist
    defaults to action != null), on ScaffoldMessenger.of(context) -
    the app's messenger, which outlives the editor route
  mobile/lib/notes/editor/note_editor_screen.dart:317 the one caller
  mobile/lib/notes/editor/open_note_editor.dart:1034-1043 _typedIn:
    one field's refused inserts, concatenated in order ('\n' for a
    split); the title's before the body's
what removes it (each calls removeCurrentSnackBar before its own):
  editor: note_editor_screen.dart:451 (_say), :872 (the trash notice),
    :907 (the trash Undo's trouble); say_why_disabled.dart:54, 70, 92,
    118 (a greyed control's reason, the lock sentences); note_pictures
    .dart:207
  elsewhere, once the editor has closed: notes_list_screen.dart:466,
    labels_screen.dart:217, sync_screen.dart:290, copy_review_screen
    .dart:330, set_aside_card.dart:196
  B156 (ready) adds a lock sentence for a refused write, said through
    the same messenger
the doc: mobile/doc/architecture/editor.md, "The sentence is the only
  copy once the field is drawn" (~385-388) names the loss as a trap
```

The reference: Keep never shows the person a sentence carrying their
words; it has no refusal of this kind. The bar is `B152`'s own: what
was typed is not lost silently. Here it is lost silently whenever a
second sentence follows before Copy is pressed — trashing the note just
after is enough.

## Noted, not in scope

- **A retirement between two replayed operations** reads as moved:
  `B152`'s replay compares the read with the burst's counted-in text,
  not with the text after the operations already taken, so a second
  retirement inside one read gap hands over only the refused remainder
  while the part already taken is in the note. The same conservative
  shape as `B152`'s veto 5; it needs two retirements in one read gap.
  Nothing lost, only more said than happened (`B152`'s review round 2).

## Open questions

- Where the typing stays until the person has it: the snack bar made
  unremovable by the other sentences while it stands (they queue), a
  persistent element in the editor instead of a snack bar, or the
  typing kept somewhere the person can reach after the sentence goes.
- Whether the hand-over should keep the places apart (one line per
  place, or a separator) or stay one string.
- Whether the offer should go when the editor closes, or follow the
  person to the list.

# Goal

What could not be placed stays within the person's reach until they
copy it or dismiss it themselves; no later sentence takes it silently,
and what Copy hands over says, or at least keeps apart, the places it
was typed.

# Acceptance Criteria

- A widget test: after the moved-burst sentence, a second sentence
  (the trash notice, a greyed control's reason) is said, and the typing
  is still reachable by one action; red at the base.
- A test for a burst at two places: what Copy hands over keeps the two
  inserts apart as the chosen shape says; red at the base (`!!`).
- `mobile/doc/architecture/editor.md`'s "only copy" paragraph says what
  is true after the change.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/widgets/say_why_disabled.dart:140-160`,
  `mobile/lib/notes/editor/open_note_editor.dart:1034-1043`, the
  `removeCurrentSnackBar` call sites above, at b79caf1f
- `B152`'s `40-log.md`: review round 1 "Doc nits" (the snack bar) and
  round 2 "Nits" (`!!`, the retirement between replays); `B152`'s
  `50-result.md` Findings
- `B156`'s preparation, 2026-09-27
