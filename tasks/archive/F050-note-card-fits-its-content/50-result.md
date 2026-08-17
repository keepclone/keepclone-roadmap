# Result — F050

# Commit

```text
feat(notes): cut the note card back to what it shows

A card carried a pin button beside its title and an archive button on a
row of its own, both of which the editor already offers, and rendered a
chip per label with nothing bounding the count -- so a note with enough
labels to wrap overflowed its tile and drew the debug stripe. The card now
shows a title, a preview and at most three label entries, and its height
is a function of those rows rather than of the box the grid hands it.

Closes F050
```

# Summary

The card lost both action buttons and the bottom row that held one, and
gained a ceiling on its label strip: three entries, the third being a chip
reading `and N more` once there are more than three. Nothing on it is sized
by its parent any more, so its height follows from what it draws — which is
what `F054` needs in order to lay the list out from heights computed before
any card is built.

**Pin and archive are now reachable only by opening a note**, and the card
renders nothing about either state. That is the request and it matches Keep;
the section for pinned notes that replaces the marker is `F052`.

## The one thing that did not go as the task predicted

The task expected the tile to come down, since everything here subtracts. It
did for every ordinary card — 220 pixels of tile for a card that needs 80 —
but the *worst* case measured **256**, above the old 220, because the old
card overflowed that case rather than fitting it. There was no old worst case
to subtract from.

What closed the gap was the chip. A chip on a card names a label; nothing
taps it, so Material's 48-pixel tap target and its `labelLarge` text buy an
affordance the widget does not have. `MaterialTapTargetSize.shrinkWrap` and
`labelMedium` take a chip from 40 pixels to 30 and the worst case from 256 to
218.

That was the one change not in the plan, and it makes label chips visibly
smaller — it is what lets a fixed tile hold every card the list can produce.

**Review then spent 8 of those pixels back.** The count entry became a chip
like the labels beside it, and the strip gained the vertical gap `Wrap`
leaves out by default, so wrapped rows no longer sit flush. The tallest
arrangement is three chips either way, so only the run spacing shows in the
number: **226**, which is the extent now in the grid. It is above the 220 it
replaced, and above what the acceptance criteria asked for — see the
departures under Changes.

## For F054

The measured worst case, at 162 pixels — two columns on a small phone, the
narrowest column the list produces and the width labels wrap hardest at:

| row | height | what bounds it |
| --- | --- | --- |
| `Card` margin | 8 | `CardTheme` default, 4 top and bottom |
| `Padding` | 24 | `EdgeInsets.all(12)` |
| marker and title | 24 | one line of `titleMedium`; the 18-pixel marker fits inside it |
| gap | 4 | |
| preview | 60 | three lines of `bodyMedium` |
| gap | 8 | present only with labels |
| label strip | 98 | three chips of 30, each on a row of its own, two gaps of 4 between them |
| **total** | **226** | |

Two properties this leaves behind, both load-bearing for a computed height:

- **226 is a ceiling at any column width.** The strip cannot exceed three
  rows because it renders at most three entries, and a chip is one row
  however long the name is — `RawChip` lays its label out at `maxLines: 1`
  and fades it. A wider column only makes the card shorter (188 at 336
  pixels), never taller.
- **Everything else is a fixed line count.** One title line, three preview
  lines, two constant gaps. The only flexible widget left on the card is the
  `Expanded` around the title, and it divides the *row's width*, not the
  column's height — see the note under Changes.

Other measurements, for calibration: a card with a title, one line of
preview and no labels is **80**; with one label, **118**.

# Changes

| File | Change |
| --- | --- |
| `notes_list/widgets/note_card.dart` | pin and archive buttons out with the bottom row; `onTogglePinned`/`onToggleArchived` dropped; `Column` at `MainAxisSize.min`; new private `_LabelStrip` and `_LabelChip` |
| `notes_list/notes_list_screen.dart` | the two callbacks dropped at the call site; `mainAxisExtent: 220` becomes `noteCardTileExtent`, a documented constant of 226 that names `F054` as its remover |
| `notes_list/notes_list_cubit.dart` | `togglePinned` and `toggleArchived` deleted with their last callers |
| `test/notes/note_card_test.dart` | new: the label rule, the absence of controls, the overflow regression, the measured height |
| `test/notes/notes_list_screen_test.dart` | the pin-icon assertion inverted and renamed |
| `frontend/doc/architecture/labels.md` | where the three-label budget lives, and why it is not in `LabelIndex` |

`NoteService.togglePinned` and `toggleArchived` are untouched: the editor
drives both through `EditorSession`.

**Three departures from the letter of the acceptance criteria**, all
deliberate:

- **The title keeps an `Expanded`.** The criterion says no `Expanded`, under
  the heading "no part of the card is sized by its parent". This one is
  inside the title `Row`, where it divides horizontal space: without it a
  `Text` in a `Row` is laid out unbounded and overflows sideways. It cannot
  affect the card's height — the title is one line — and removing it would
  mean rebuilding the title as a `Text.rich` with the marker as a
  `WidgetSpan`, which is more machinery for no gain. Nothing on the vertical
  axis flexes; there is no `Spacer` and no `Flexible`.
- **`and N more` counts what is not shown, so five labels read `and 3
  more`.** `20-prompt.md` says `and 2 more` for five labels, which is the
  four-label case; `10-description.md` defines `N` as "the number not shown"
  and caps the strip at three entries. Followed the description.
- **`mainAxisExtent` is 226, where the criterion asked for a number below
  220.** That criterion assumed the worst-case card would shrink; it never
  fit 220 in the first place (see above), and at review the count entry
  became a chip and the strip gained its missing run spacing, which puts the
  tallest card at 226. The property the criterion was protecting still
  holds: the extent is measured, it matches the worst case exactly, and no
  card can exceed it. `F054` deletes it.

# Tests

`cd frontend && fvm flutter test` — **907 passing**, none skipped.
`fvm flutter analyze` — no issues. `fvm dart format .` — clean.

New, in `test/notes/note_card_test.dart`:

- `a card with more than three labels names the rest as a count` — five
  labels render three chips, the last of them `and 3 more`
- `a card with three labels shows all three as chips` — the cap is three
  entries, not two chips
- `a card offers nothing to press but the note itself` — no `IconButton`, no
  pin icon in either state, no archive icon
- `a card whose labels wrap does not overflow its tile` — the regression
- `the worst case card fits the extent the list gives it` — where the 226
  comes from; it is a measurement, not a guess
- `a card with one line and no labels is far shorter` — the height follows
  the rows

**The regression test was watched failing first**, as the task asked. Against
the unchanged card it reported `A RenderFlex overflowed by 180 pixels on the
bottom` for the five-label arrangement and `by 36 pixels` for the three-label
one; the measurement case reported 600, the height of the test surface,
because the old `Column` took whatever it was given. Those numbers are in the
log and the observed one is in a comment on the test, since `takeException`
returns null both for a card that fits and for an arrangement that never
wrapped.

Changed: `notes_list_screen_test.dart`'s `pinning a note shows its pinned
icon in the list` is now `pinning a note puts no pin icon on its card` —
same arrange, inverted assertion. That pinning is *visible* is `F052`'s to
prove, in its section tests.

# Documentation Updates

- `frontend/doc/architecture/labels.md` — the paragraph on `LabelIndex`
  owning label order now also says where the display budget lives: three
  entries, in `_LabelStrip` beside the card, because a budget in the index
  would reach the drawer and the pickers, which show every label there is.
- `noteCardTileExtent` carries its derivation in a doc comment: the rows it
  is made of, that a one-line card gets the same box anyway, and that `F054`
  deletes it.
- Nothing in `doc/adr/` is affected. `frontend/doc/architecture/sync-status.md`
  describes `NoteCard`'s `attentionMessage`, which is unchanged, and the
  pin and archive it mentions are the editor's.

# Follow-up

- **The trash card has the same fixed extent and none of the bug.**
  `trash_screen.dart` still lays out at `mainAxisExtent: 220`, and
  `TrashedNoteCard` fills it with an `Expanded` rather than exceeding it
  (`trashed_note_card.dart:55`). It renders no labels, and its two icon
  buttons stay — restore and delete-forever are the only way to act on a
  trashed note, and the editor offers neither. So it wants the cosmetic half
  of this task and not the fix, and it is deliberately untouched here.
  Nothing on the board covers that half: `T020` gives the trash card its
  stored preview and `F054` says in as many words that the trash keeps its
  fixed-extent grid. After both, the trash is the last screen laying out
  from a guessed number — worth a task, and cheap once `T020` has given it a
  read model whose height can be computed.
- **The card is still stretched by its tile**, so none of this is visible as
  a shorter card until `F054` lands: `Card` fills the box the grid gives it,
  and a note with one line still occupies 226 pixels. The height model is
  the deliverable here, not a change on screen.
- `document_text_preview.dart` is cited in `10-description.md` as capping the
  preview at 100 characters. It caps at 3000 now — `F053` raised it for the
  ten-line body `F054` brings. The card's three ellipsised lines are what
  bounds the preview today, not the stored string.
