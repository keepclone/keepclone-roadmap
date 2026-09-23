# Result — T073

## Frames (for the maintainer, V1-V5)

```text
/tmp/claude-1000/{keepclone}-agent1/bcec0291-e24b-463a-b16d-dedde0501bfa/scratchpad/T073-frames/
  light-rest.png  dark-rest.png
      Default (hairline), Chalk, Coral, a selected Default; all flat
  light-in-hand-default.png  dark-in-hand-default.png
  light-in-hand-coral.png    dark-in-hand-coral.png
      the real NotesListScreen mid-drag: the card in the hand wears the
      selected border and the lift, its slot is empty, the rest flat
  T073_frames_test.dart   the scratch test that drew them (not committed)
```

## Commit

`01449a9` on branch `review/T073`, on `46b3ce5` (reviewed; the
message unchanged).

```text
feat(notes): draw every card flat, and lift only the card in hand

Keep draws its cards flat. A coloured card still carried Material's
default shadow, and the copy following the finger during a manual-order
drag had none, so the one card being moved looked like the rest.

Every card is now flat, coloured or not, in both brightnesses; an
uncoloured card keeps its hairline and a selected one its border. The
copy in the hand keeps the selected border and is lifted like the
checklist row in the hand: elevation 6, a halo of the text's colour in
dark. The shadow is paint, so no predicted height moves.

Closes T073
```

## Summary

`NoteCard` has one rule for its shadow: none, unless it is the copy in
the hand (`inHand`), which `_float` alone sets. The two numbers
(`inHandElevation` 6, `inHandDarkHalo` 0.35) are stated on `NoteCard`
and name `RowInHand` as the look they match, since the list slice may
not reach the editor's drag. The hairline, the selected border, the
geometry, `FloatingCard` and the trash view are untouched.

## Changes

```yaml
mobile/lib/notes/list/widgets/note_card.dart:
  every card elevation 0; inHand lifts to inHandElevation with the
  scheme's shadow in light and onSurface at inHandDarkHalo in dark;
  the class, _side and inHand docs state the rule
mobile/lib/notes/list/masonry_section.dart:
  _float passes inHand: true; its doc says the copy is lifted
mobile/test/notes/list/note_card_hairline_test.dart:
  a coloured note is flat; a selected note is flat; the card in the
  hand (uncoloured and coloured, each brightness) wears the selection
  at elevation 6; its shadow is the scheme's in light, the halo in
  dark. The swatch variable misnamed `chalk` (it is Coral) is `coral`
mobile/test/notes/list/notes_list_drag_test.dart:
  mid-drag the copy in the hand is the one card with a shadow and no
  list card has one; none after a drop, none after a cancel; a held
  card that has not moved is selected and flat
mobile/doc/architecture/settings.md:
  the trap's paragraph: every card flat, both modes; the copy in the
  hand is the one with a shadow
mobile/doc/architecture/notes-list.md:
  the lift: the selected border and the one shadow; it goes at the
  drop and at a cancel
```

## Tests

- Red first: the new hairline tests ran against `NoteCard` with the
  `inHand` parameter added and ignored (the deliberately broken rule),
  and against today's coloured rule (`fill == null ? 0 : null`): 8
  hairline tests and "the copy in the hand casts a shadow and no card
  in the list does" failed, each on the elevation or shadow colour it
  names. The drop, cancel and held-card tests pass on today's code
  (every card there is uncoloured and flat); they go red under the
  mutations below.
- Mutation table (each applied alone to the two test files, then put
  back):

| mutation | result |
| --- | --- |
| coloured card back to Material's default elevation | red (coloured flat, coloured in hand) |
| uncoloured card given the in-hand elevation | red (hairline file and all four drag checks) |
| uncoloured card's hairline dropped | red (hairline tests) |
| selected card given the in-hand elevation | red (selected flat; held card flat) |
| `_float` drops the flag | red (copy in the hand casts a shadow) |
| `colours.shadow` in both modes | red (dark halo) |
| elevation from `selected` rather than `inHand` | red (selected flat; held card flat). The mid-drag test cannot see it: the lift clears the selection, so no list card is selected during a drag; the held-card test was added to catch it in the drag file |
| `release()` leaves the overlay entry | red (after the drop; cancel leaves no shadow; the existing cancel test) |

- Done gate: see `40-log.md` (format 0 changed, analyze clean, full
  suite green).
- Greps: `? 0 : null` in note_card.dart: none. The shadow phrases in
  the two docs: none, also checked with the lines joined, since
  settings.md's phrase was broken across two lines and the gate's grep
  could not see it. The boundary `git diff --stat` (editor, app_theme,
  list/drag, trash_view, packages): empty.

## Documentation

`settings.md` (the trap "An uncoloured note disappears into a dark
ground") and `notes-list.md` (the lift) state the new rule. `editor.md`
on `RowInHand` is unchanged: the row's lift did not move.

## Follow-up

- V1-V5 stay open to the maintainer's veto; the frames are the
  evidence. If V4 is taken the other way, one pair of tokens shared by
  both drags touches F132's file.
- The plan's gate grep for "keeps the card's shadow" could not fail on
  settings.md (the phrase straddles a line break).

## Device check, 2026-09-24, build 044e912

Walked by the maintainer on a Galaxy S23.

- Steps 1 to 5: pass.
- V1 to V5 are confirmed by the maintainer.
