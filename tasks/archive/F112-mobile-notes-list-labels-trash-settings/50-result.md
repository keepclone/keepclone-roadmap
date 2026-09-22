# Result

## Commit

```text
feat(notes): open the app on the account's notes, not a probe

Phase.open drew two buttons. It now draws the screen a person opens
the app for: their notes as Keep lays them out, pinned ones in their
own section, a way into the editor, a way to make one, and a way to
the account.

The list holds no rule. A view is opened under the sort the device
carries, counted, windowed and closed; which notes it holds, in what
order and where Pinned ends are the core's answers. The view id is the
generation, so a window answer for a view that was closed or re-opened
is dropped, and a view the core no longer holds is re-opened without
the person seeing anything about it. ViewCount is re-read before every
window, because a changed range runs over both lengths.

A card's height is known before the card exists, which is what lets
the masonry pack from heights and keeps the scroll extent exact. The
prediction and the widget are two descriptions of one card, and the
matrix test is what holds them together.

The open phase is also the only host the recovery kit can be offered
from, so it offers it once while the account has not saved it. It asks
before it sends anything: RecoveryKit mints a live key on the server,
and dismissing a dialog does not take that key back.

Closes F112
```

## Summary

`Phase.open` draws `NotesListScreen` over a new `list` slice. The
reviewer's two questions are the view's lifecycle
(`mobile/lib/notes/list/open_notes_view.dart`, and its test) and whether
the height prediction is exact
(`mobile/test/notes/list/note_card_metrics_test.dart`, 240 cases). Every
other file is a port or a slot.

The four decisions were taken as recommended: the whole view refreshed by
the changed range with the window shape kept (D1-A), the masonry with one
column as the toggle's other setting through the same code (D2-A), the
recovery kit offered once per process from `PhaseRoute` (D3-A), and the
list pausing while another route is on top (D4-B).

**D3-A as built asks before it mints.** The option's wording is "send
`RecoveryKit` and show the dialog", and taken literally it made a live
server-side API key at every cold start of a phone whose kit was
unsaved, whether or not anybody wanted one; review found it and the
offer is now a question — `Show the kit` or `Not now` — with nothing
sent until the answer is yes, and the question itself saying that a
fresh key is made for the kit. How often to ask, which is what D3
decided, is unchanged: once per process while the kit is unsaved, and a
decline remembered nowhere but this process — a question dismissed
without an answer decided nothing and is asked again. `40-log.md` has
the reasoning and where each failure goes.

## Changes

```yaml
new, mobile/lib/notes/list/:
  open_notes_view.dart          the view's lifecycle: open, count,
                                window, close; the changed-range drain
                                with its captured-id guard; NoSuchView
                                recovery; pause and resume
  notes_list_screen.dart        the scaffold, the app bar and its column
                                toggle, the two sections over one
                                CustomScrollView, the empty state, the
                                drawer hook, the plus, the card tap, and
                                the one call that pushes-and-drains
  widgets/note_card.dart        NoteCardGeometry and the card; the
                                reserved picture boxes, drawn flat
  widgets/notes_drawer.dart     the drawer, drawn whole
  layout/masonry_layout.dart    the packing, as a value with no widget
  layout/masonry_grid_delegate.dart   four methods forwarded to it
  layout/note_card_metrics.dart the height prediction, over the core's
                                Card, with the memo it bounds itself to
  layout/attachment_box_plan.dart     the space a note's pictures take,
                                from the record and never from a byte
  preview/card_preview_plan.dart      the rows a card draws, planned
                                once and measured
  preview/card_preview_view.dart      and drawn from that plan
  theme/note_palette.dart       the eleven colours, both brightnesses
  theme/card_text_styles.dart   the card's own numbers, and the ticked
                                count's sentence
new, mobile/lib/auth/:
  offer_recovery_kit.dart       the one-shot offer, where the secret
                                crossing is: the question, then the
                                mint only on Show the kit, then the
                                existing kit dialog
new, mobile/test/auth/:
  offer_recovery_kit_test.dart  the offer's nine claims, over a host
                                standing in for the composition root
changed:
  mobile/lib/main.dart          Phase.open draws the list; the probe's
                                two actions and its `said` line go, and
                                _Probe stays for `starting` and the core
                                that would not start; PhaseRoute gains
                                the kit one-shot and the account push
                                the drawer calls
  mobile/test/phase_route_test.dart    the announced phase looks for
                                the list's app bar; the account is
                                reached through the drawer; one test
                                for the account's notes drawing and one
                                for the kit being offered from here
  mobile/test/auth/no_secret_is_rendered_test.dart   the open-phase walk
                                is the list and its drawer, answered and
                                refused, plus a view the core refuses so
                                the list's own Failure sentence is inside
                                the walk
  mobile/test/notes/list/notes_list_screen_test.dart  the settings that
                                would not read, and the retry after them
  mobile/doc/slices/list/{meta.yml,list.md}          new slice
  mobile/doc/slices/app/meta.yml     app -> list; the auth edge gains
                                offer_recovery_kit and its `why` is
                                rewritten around the drawer
  mobile/doc/slices/README.md        a row
  mobile/doc/architecture.md         the index gains notes-list.md, and
                                the shape drops the probe
  mobile/doc/architecture/notes-list.md   new, with three `trap:` blocks
  mobile/doc/architecture/auth.md    the kit section names the second
                                place the kit is reached from, and that
                                the offer asks because the command mints
```

Nothing under `core/`, `frontend/`, `mobile/lib/core/`,
`mobile/test/support/`, `mobile/packages/` or `mobile/lib/notes/editor/`
is touched, and `mobile/pubspec.yaml` gains no entry.

## Tests

`cd mobile && fvm flutter test` — **607 passing** on the tree rebased
onto `5acb828`: 603 of them this task's, from 298 at the branch point,
and four from the two fixes it was rebased over. No core library is
present.

```yaml
the view's lifecycle    test/notes/list/open_notes_view_test.dart   16
the prediction matrix   test/notes/list/note_card_metrics_test.dart 252
  240 of them are the matrix: every arrangement that changes a height,
  at two column widths and three text scales, predicted = laid out,
  exactly
the packing             test/notes/list/masonry_layout_test.dart     13
the screen              test/notes/list/notes_list_screen_test.dart  13
  two of them the trouble path: the settings that would not read, and
  the notes drawn after a retry that answered
the kit offer           test/auth/offer_recovery_kit_test.dart       9
  asked once while unsaved; nothing minted before the yes; Show the kit
  mints exactly one and shows the kit; Not now mints none and does not
  come back; two draws while the settings read is in flight ask once
  and mint once; a question dismissed without an answer is asked again;
  a saved kit is never asked about; a refused settings read spends no
  offer; a refused mint says so
the shared walks        test/phase_route_test.dart (7),
                        test/auth/no_secret_is_rendered_test.dart (12)
```

Every claim of the view's lifecycle was proved able to fail: the
production line was broken, the red output recorded, and the line
restored. `40-log.md` carries each mutation and the assertion it
reddened. The same was done for the two masonry claims — a widget-side
number drifting from the metric, and the sliver's extent not being the
packed height — for the scroll position surviving a shrink, and for
every test added after review: the nine of the kit offer plus the
phase-route one, the two of the trouble path, and the refusal sentence
brought inside the no-secret walk.

```sh
cd mobile && fvm flutter analyze                             # No issues found!
cd mobile && fvm dart format --output=none --set-exit-if-changed .   # clean
cairn arch check 2>&1 | grep "mobile/" | wc -l               # 0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l               # 1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  # 0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l                 # 1
grep -n "appflowy\|flutter_bloc\|drift\|cryptography\|^  http:" mobile/pubspec.yaml | wc -l   # 0
grep -rn "write a note" mobile/lib/main.dart | wc -l                        # 0
grep -rn "\.pinned\b" mobile/lib/notes/list | wc -l                         # 0
grep -rn "package:keepclone/notes" mobile/lib/core mobile/lib/auth | wc -l  # 0
grep -rn "package:keepclone/notes/list" mobile/lib/notes/editor | wc -l     # 0
```

### By hand, by the maintainer, on a physical Android phone

No APK is built in this task and none of these can be seen in a widget
test or on the emulator.

| # | What to do | What should happen | Result |
|---|---|---|---|
| 1 | Open the app with twenty-odd notes of mixed length, two columns | The masonry has no overlaps and no gaps at the device's own font and text scale | |
| 2 | Raise the system font scale to the largest setting and reopen | Cards grow, nothing overlaps, nothing is clipped | |
| 3 | Open a note whose preview holds CJK or emoji | The prediction still matches: a font fallback the matrix's `TextPainter` did not use is the one thing it cannot see | |
| 4 | Scroll to the end of a few hundred notes and drag the scrollbar | The thumb is proportional and the last card sits flush | |
| 5 | Rotate to landscape, and fold if the device folds | The column toggle and the drawer still work; nothing overflows | |
| 6 | Switch to dark mode with several coloured notes on screen | Card surfaces and their text are legible in both brightnesses | |
| 7 | Tap the plus, type a few lines, come back | The new note's card is there and correct, and the list did not flicker | |
| 8 | Tap the drawer's Trash, then its Account | Trash says it is not built yet; Account opens the account screen | |
| 9 | Enrol a fresh account on a device that has never saved its kit | The list is asked once whether to save the kit, and the question says a fresh key is made for it; `Show the kit` shows the kit, `Not now` closes it for this launch, and neither is asked again after the kit is saved | |
| 9b | Under Account, Devices and keys, count the keys; force-stop and reopen the app twice, dismissing the offer each time | The key count has not moved: nothing is minted until `Show the kit`. Each dismissal took no decision, so the question is back on the next launch | |
| 9c | With the question on screen, tap outside it or use the back gesture, then rotate the phone | The question is gone, and the next draw of the list asks it again; rotating with it on screen leaves one question, not two | |
| 10 | Force-stop the app while the list is open, then reopen it | The list draws; nothing about a dropped view is shown | |

## Documentation

`mobile/doc/architecture/notes-list.md` is new and is the whole of this
scope: the view's lifecycle, the pause, how much of a view is asked for
and what its limit is, the height prediction, the extent, and what
happens to the scroll position when a view shrinks. Three `trap:` blocks
bind to the code they are about — the metrics memo being keyed by
instance because the core's `Card` compares its lists by identity, the
`Chip` outline and `_kChipHeight`, and the two index spaces. The index,
the slice registry and its README name it.

Its "Where the recovery kit is offered from" section carries why the
offer is a question: the command mints, so an offer made by minting
leaves a key behind, and it says where a refused settings read and a
refused mint each go. `mobile/doc/architecture/auth.md`, which is where
"showing the kit mints a key" already lived, names the open phase as the
second place the kit is reached from and points at that section.

`frontend/doc/` is untouched: it is the reference this was read from.

## Follow-up

- **`ADR-0031` is superseded as a decision and is still the behaviour to
  match.** Nothing in `doc/adr/` was edited here; whether the record is
  marked is the maintainer's call.
- The `.pinned` grep is a standing invariant of the list slice — the
  sections come from `pinned_count` and never from a card's own flag —
  and has no row in `doc/toolbox.md`. It belongs there once `F118` adds
  the drawer's filters and a second slice reads a view.
- `NotePalette.controlSurfaceOf` is ported and nothing calls it yet:
  it is the fill a control on a coloured note wears, and `F118`'s colour
  sheet is what needs it. Its contrast ceiling has no test in this tree.
- `masonry_layout.dart` was ported without `insertionIndexAt` and the
  nearest-centre search under it: nothing drags a card in this unit, and
  `F119` brings both back with the test that justifies them.
