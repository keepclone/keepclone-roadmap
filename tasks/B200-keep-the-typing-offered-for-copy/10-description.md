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
doc nit, round 2's nits), 2026-09-27; read again at 24386b0e.

```yaml
the offer:
  mobile/lib/notes/editor/widgets/say_why_disabled.dart:175-208
    sayTypingCouldNotBePlaced: removeCurrentSnackBar, then a SnackBar
    with a Copy action (so it persists until dismissed: persist
    defaults to action != null), on ScaffoldMessenger.of(context) -
    the app's one messenger, which outlives the editor route
  mobile/lib/notes/editor/note_editor_screen.dart:413-418 the one caller
  mobile/lib/notes/editor/open_note_editor.dart:1146-1149, 1184-1195
    _typedIn: one field's refused inserts, concatenated in order ('\n'
    for a split); the title's before the body's, joined by '\n'
what removes it (each calls removeCurrentSnackBar before its own):
  editor: note_editor_screen.dart:289 (the discard), 589 (_say), 1144
    (the trash notice), 1189 (the trash Undo's trouble);
    say_why_disabled.dart:56, 72, 94, 132, 159 (the trash sentences, a
    greyed control's reason, the lock sentences, B156's included);
    note_pictures.dart:207
  elsewhere, once the editor has closed: notes_list_screen.dart:534,
    labels_screen.dart:220, sync_screen.dart:395, copy_review_screen
    .dart:413, set_aside_card.dart:197
the doc: mobile/doc/architecture/editor.md:409-412, "The sentence is
  the only copy once the field is drawn", names the loss
the rule it breaks: ADR-0043 r6, "A character a person typed is never
  silently lost"
```

The reference: Keep never shows the person a sentence carrying their
words; it has no refusal of this kind. The bar is ADR-0043 r6 and
`B152`'s own: what was typed is not lost silently. Here it is lost
silently whenever a second sentence follows before Copy is pressed —
trashing the note just after is enough.

Decided (defaults open to the maintainer's veto, `30-plan.md`):

- **Where the typing stays:** in a banner on the app's messenger
  (`MaterialBanner`, Copy and Dismiss), not a snack bar. No code in the
  app shows or removes a messenger banner, so no sentence can replace
  it; it stays until the person presses Copy or Dismiss.
- **Whether it follows the person:** yes, as the snack bar does today.
  The banner is the app messenger's, so it stays over the list, the copy
  review or another editor once this one closes. The person can go to
  the copy the core kept and still copy the typing there.
- **The hand-over's shape:** one line per place. A place is a run of
  inserts each starting where the one before it ended; the title's
  places come before the body's.

## Noted, not in scope

- **A retirement between two replayed operations** reads as moved:
  `B152`'s replay compares the read with the burst's counted-in text,
  not with the text after the operations already taken, so a second
  retirement inside one read gap hands over only the refused remainder
  while the part already taken is in the note. The same conservative
  shape as `B152`'s veto 5; it needs two retirements in one read gap.
  Nothing lost, only more said than happened (`B152`'s review round 2).
- **The bound's sentence** ("This note changed" when it did not) is
  `B201`'s.
- **Deletions inside a burst are not applied to what Copy hands over.**
  A corrected typo comes back with the typo. Nothing is lost; only more
  is handed over than stands. The extent of a backspace is the core's to
  decide (P001), so the shell cannot remove it exactly.

# Goal

What could not be placed stays within the person's reach until they
copy it or dismiss it themselves; no later sentence takes it, and what
Copy hands over keeps apart the places it was typed.

# Acceptance Criteria

- After the moved-burst offer, a later sentence (the trash notice, a
  greyed control's reason, the lock's sentence) leaves the offer on
  screen. One tap on its Copy still puts the typing on the clipboard.
- The offer stays after the editor closes, on the screen beneath, until
  the person presses Copy or Dismiss.
- Copy puts the typing on the clipboard, and that offer goes. Dismiss
  takes the offer away and puts nothing on the clipboard. Neither takes
  away a second offer that is waiting.
- A clipboard that refuses the typing leaves it within reach.
- What Copy hands over has one line per place: a "!" typed at the end
  of row 0 and one at the end of row 2 come back as "!\n!", not "!!". A
  run typed at one place comes back as one line, as today.
- A burst that only deleted is said as today: the sentence, no Copy.
- `mobile/doc/architecture/editor.md`'s "only copy" paragraph and its
  Copy line say what is true after the change.
- The mobile gate (`fvm dart format .`, `fvm flutter analyze`,
  `fvm flutter test`) is clean.

# Evidence

- `mobile/lib/notes/editor/widgets/say_why_disabled.dart:175-208`,
  `mobile/lib/notes/editor/open_note_editor.dart:1146-1149, 1184-1195`,
  the `removeCurrentSnackBar` call sites above, at 24386b0e
- `B152`'s `40-log.md`: review round 1 "Doc nits" (the snack bar) and
  round 2 "Nits" (`!!`, the retirement between replays); `B152`'s
  `50-result.md` Findings
- `B156`'s `30-plan.md` Risks (its lock sentence replaces the offer)
- No `showMaterialBanner`, `removeCurrentMaterialBanner`,
  `hideCurrentMaterialBanner` or `clearMaterialBanners` under
  `mobile/lib/` at 24386b0e; every `MaterialBanner` there is a widget
  drawn in a screen's own body
