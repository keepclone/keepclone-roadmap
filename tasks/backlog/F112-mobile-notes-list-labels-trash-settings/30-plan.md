# Plan

# Open to veto

Defaults this preparation took because something had to be picked and
nothing a person would feel turns on them. Strike any line and the
executor takes the other side.

| # | Default taken | The other side |
|---|---|---|
| V1 | **No new pub dependency.** No `flutter_bloc`, no `provider`, no masonry package. The view state is one `ChangeNotifier` the screen owns, as `F113`'s `OpenNoteEditor` and `F111`'s screens do. | Add `flutter_bloc` — but `mobile/pubspec.yaml` is shared with the sibling units and whoever adds it first decides for all of them. |
| V2 | **The code lands in `mobile/lib/notes/list/`, under a new slice `list`.** `editor` already owns `mobile/lib/notes/editor/**`; the two subtrees do not overlap and neither `meta.yml` is written by two branches. | One `notes` slice over both — one registry file `F113`'s tree and this one both sit in. |
| V3 | **The coordinator class is `OpenNotesView`** (a `ChangeNotifier` in `open_notes_view.dart`), named after `OpenNoteEditor`. Not `NotesListCubit`: that name belonged to the Dart class that held the filter, the sort and the ordering, and those are the core's now. | Any other name; it appears in about six files. |
| V4 | **`note_palette.dart` is ported whole** (188 lines), including the swatch list `F118`'s colour sheet will need. A card's surface and the sheet's swatches are one table and `mobile/CLAUDE.md` says colours are decided in one file. | Port only the hex→surface half and let `F118` add the swatches — two passes over one file. |
| V5 | **`app_theme.dart` is not ported.** `main.dart` keeps its seeded `ColorScheme.fromSeed(seedColor: Colors.amber)`; the card's own text styles are defined in this unit off `Theme.of(context).textTheme`, as `F113`'s are. | Port the frontend's 452-line theme now and make the editor adopt it — a second unit's files, for no behaviour. |
| V6 | **The app bar is a plain `AppBar`**: the drawer button, the column toggle, the account button. No search field. `notes_search_bar.dart` draws a control that searches nothing and `F021` builds search in the core. | Draw the frontend's search-bar shape, disabled — a control that answers no tap. |
| V7 | **The column count is the shell's, 2 by default, toggled 1↔2 in the app bar, not persisted.** `F109` settled that it is not the core's; nothing in this tree stores a preference yet and adding a store is a dependency (V1). | Persist it — which means a pub dependency or a core field, i.e. a serial change. |
| V8 | **Strings are the frontend's, verbatim**: `Notes`, `Pinned`, `Others`, `Untitled note`, `No notes yet`, `Create new label`, `Archive`, `Trash`, `Settings`, `Help & feedback`, `Account`. | Re-word anything. |
| V9 | **The drawer's shell is drawn whole and its dead entries say so.** `Notes` is selected, `Account` works; `Archive`, `Labels`, `Trash`, `Settings` and `Help & feedback` use `F113`'s existing "not built yet" affordance rather than being absent, so the shape is right on a handset and the sibling units only fill them in. | Draw only the two live entries — then every sibling changes the drawer's layout instead of one tile. |
| V10 | **The `Pinned`/`Others` headers are `SliverToBoxAdapter`s over one `CustomScrollView`, one masonry sliver per section**, as the frontend has it. | One masonry over both sections — which draws the second section at the first's offsets. |
| V11 | **No `linux/` runner, no Rust target directory, no `cargo ndk`, no APK.** Everything the gate runs is Dart against fakes. | — |
| V12 | **The list does not replay `core/crates/keepclone-core/fixtures/golden-path.json`.** That fixture's step order is `test/core/golden_path_test.dart`'s probe's, and it windows the view while an editor session is still open — an order a real list would not drive. The probe keeps it. | Make the list drive the fixture — which needs the fixture's step order changed, i.e. a serial file. |

---

# Decisions for the maintainer

**Taken on 2026-09-21, each as recommended below and each still a line
the maintainer can strike:** D1 option A (the whole view, refreshed by
the changed range; the window shape is kept, so the day it stops scaling
`count` becomes a page size); D2 option A (the masonry, which is the look
`F054` already settled and Keep's own, with one column as the toggle's
other setting through the same code); D3 option A (the recovery kit is
offered once per process while it is unsaved, from `PhaseRoute`; the
standing row is `F121`'s); D4 option B (the list pauses while another
route is on top and drains once on return). The split is taken as
proposed: `F118`, `F119`, `F120` and `F121` are filed.

Four forks where a person using the app would feel the difference.

## D1 — How the list gets its cards: the whole view, or a moving window?

**From the user's side.** Somebody with three hundred notes opens the
app. Two things are visible: how long the first screen takes to appear,
and whether the scrollbar tells the truth — whether dragging it to the
middle lands in the middle, and whether it stops jumping around as they
scroll.

The core answers a view in three commands: `ViewCount` says how many
cards it holds, `ViewWindow(offset, count)` clones a range of them, and
`ViewChanged { from, to }` says which positions stopped being what the
view last answered. What it does *not* do is stream: a projection
already built a `Card` for every note the filter admits, once per
command or pass, whether the shell asks for one card or all of them
(`application-api.md`, "What a reprojection costs"). So a window does
not save the core any work; it saves a bridge crossing.

**Google Keep.** Keep's list is scrollable to the end immediately and
the scrollbar's thumb is stable. I cannot verify how Keep fetches.

```text
SD  the two shapes, on a view of 300 notes

 A) the whole view                     B) a moving frontier
  open ─▶ count 300                     open ─▶ count 300
       ─▶ window(0,300) ─▶ 300 cards         ─▶ window(0,40) ─▶ 40 cards
       pack all 300 heights                  pack 40; the other 260 have
       extent = the packed height            no height yet
                                             extent = 40 packed + a guess
  a change at 0..300                          × 260
       ─▶ count ─▶ window(0,300)         scroll near 40 ─▶ window(40,40)
  a change at 7..8                            the extent moves under the
       ─▶ count ─▶ window(7,1)                thumb as each window lands
```

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Ask for the whole view, refresh by the changed range.** `count`, then `window(0, count)`; every `ViewChanged { from, to }` re-reads `count` and re-windows only `from..to`. | Every height is known, so the packing and the extent are exact and the scrollbar is honest at every offset. `note_card_metrics.dart` and its matrix test port unchanged. An edit in place costs one card over the bridge. | A note created at the head makes `moved_range` report `0..len` (a documented trap), so the whole view is re-fetched: 300 cards over the bridge for one new note. The first draw carries every card. |
| **B** | **A moving frontier**: window ahead of the scroll, extend as it moves. | The first draw is one screenful. | The packing needs heights before layout, so the extent past the frontier is a guess and the thumb moves as windows land. Which index a scroll offset maps to is unknown past the frontier — the binary search in `masonry_layout.dart` has nothing to search. New design with no test behind it, in the unit that is supposed to get to a baseline. |
| **C** | **Drop the masonry** and use a uniform-extent grid, which needs no heights at all (see D2). | Genuinely lazy. | Answers D2, not D1 — and loses the look. |

**Recommendation: A.** The core is already paying for every card on
every pass; what A adds is the crossing, and `F110` measured the bridge
at 0.13 ms for a command. The window *shape* is kept in full — the
refresh path really does window `from..to` — so the day this stops
scaling, the number `count` is replaced by a page size and nothing else
in the screen changes. Say in `mobile/doc/` that this is a baseline
choice and what its limit is, beside `T027`'s note about the projection
walk.

## D2 — The packing: masonry, uniform grid, or one column?

**From the user's side.** Keep's phone list is a staggered two-column
grid: a three-line note is a short card and sits beside a twenty-line
one, so the screen is not half white space. The top bar carries a toggle
to one column, where each card is full width and still as tall as its
contents. Neither view crops a card to a fixed box.

```text
OD  three shapes, same six notes (■ = card, height = content)

 A) masonry, 2 columns     B) uniform grid          C) one column
 ┌────┐ ┌────┐             ┌────┐ ┌────┐            ┌──────────┐
 │ ■1 │ │ ■2 │             │ ■1 │ │ ■2 │            │    ■1    │
 │    │ └────┘             │    │ │    │            │          │
 └────┘ ┌────┐             └────┘ └────┘            └──────────┘
 ┌────┐ │ ■4 │             ┌────┐ ┌────┐            ┌──────────┐
 │ ■3 │ │    │             │ ■3 │ │ ■4 │            │    ■2    │
 └────┘ │    │             │ …  │ │    │            └──────────┘
 ┌────┐ └────┘             └────┘ └────┘            ┌──────────┐
 │ ■5 │ ┌────┐             ┌────┐ ┌────┐            │    ■3    │
 │    │ │ ■6 │             │ ■5 │ │ ■6 │            │          │
 └────┘ └────┘             │ …  │ │ …  │            └──────────┘
                           └────┘ └────┘
 no gaps; heights known    gaps + clipped text      no packing needed
 before layout             ("…" is lost content)
```

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Port the masonry** — `note_card_metrics` predicts each card's height from the `Card`'s preview runs and attachment plan, `masonry_layout` packs, a `SliverGridDelegate` forwards four methods to it. | Keep's look, exactly. Extent exact: `SliverGrid.estimateMaxScrollOffset` falls back to `gridDelegate.getLayout(constraints!).computeMaxScrollOffset(...)` when the child delegate declines, and the builder delegate always does (`widgets/sliver.dart:901-914`, `widgets/scroll_delegate.dart:174-179`). The prediction matrix test is the asset `ADR-0031` left and it ports as-is. | A card is described twice — by the widget and by the metric — and a drift draws cards on top of each other. The matrix test is what holds them together and it is not optional. Depends on D1 = A. |
| **B** | **Uniform-extent `SliverGrid`** (`SliverGridDelegateWithFixedCrossAxisCount`). | No prediction, no matrix test, truly lazy, works under D1 = B. | Every card is the same height: short notes get white space, long ones get cropped. This is not what Keep looks like, and the crop loses content the person wrote. |
| **C** | **One column, self-sizing `SliverList`.** | No prediction either; the framework measures each card as it builds it. | The extent is extrapolated from what is on screen, so the scrollbar lies and jumps. Half the screen is empty next to a short note. It is Keep's *other* view, not its default. |

**Recommendation: A**, with C available for free as the column toggle's
"1" setting — `masonry_layout` with `columnCount: 1` is the same code
and keeps the extent exact, which a `SliverList` would not.

## D3 — Does the recovery kit get shown here, and how often?

**From the user's side.** Somebody has just created an account on this
phone. The kit — the one thing that gets their notes back if the phone
is lost — has never left the app. `F111` built the dialog and the
account screen's "Not saved yet" row, and could not show it at
enrolment: the core raises `PhaseChanged` *before* the `Open` reply
lands, so the opening screen is already being replaced when it could ask
(`F111`'s `50-result.md`, leftover 2). Whatever draws `Phase.open` is the
only host there is.

The shell cannot tell "just enrolled" from "opened the app again":
nothing in this tree remembers anything across a launch, and
`settings.account.recovery_kit_saved` is the only fact available.

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Once per process, while the kit is unsaved.** The first time this process reaches `Phase.open`, if `Settings.account.recoveryKitSaved` is false, send `RecoveryKit` and show the dialog; dismissible. | Uses only what exists. The person who just enrolled sees it at the first possible moment. Someone who keeps putting it off is asked again — which, for the one unrecoverable loss in this product, is the right side to err on. | A person who has decided not to save it is asked on every cold start until they do. |
| **B** | **Never automatically**; the kit stays reachable from the account screen, and `F121`'s settings screen grows a standing "save your kit" row. | Asks nobody twice. | The person most likely to lose the account is the one who never opens settings. Nothing prompts at enrolment, which is the moment it matters. |
| **C** | **Once per install**, remembered outside the core. | Asks exactly once. | There is nowhere to remember it: a preferences package is a new dependency (V1) and a core field is a change to `api.rs`, which is serial. Rejected on cost, not on merit. |

**Recommendation: A, and the standing nudge goes to `F121`** — they are
different affordances and the second is a settings row, not a dialog.

**Where it lives matters more than which option wins.** The dialog needs
a `SecretCrossing`, which is `lib/auth/`'s and is deliberately the one
file in that slice naming either crossing. So the one-shot belongs to
`PhaseRoute` in `main.dart` — the `app` slice, which already reaches
`auth` — and not to the list, which would put a `notes → auth` edge in
the registry for one dialog. `lib/auth/` gains one small entry point
(`offer_recovery_kit.dart`, a function taking a `BuildContext` and a
`CoreClient`) and the `app → auth` edge gains it as a `via`. If the
maintainer takes B, none of this is built and `main.dart` changes only
to draw the list.

## D4 — What the list does while the editor is on top of it

**From the user's side.** Somebody taps the plus and types a shopping
list. Every keystroke is an `Edit`, and every `Edit` reprojects the open
view and raises `ViewChanged` (the golden-path fixture shows exactly
this: one `ViewChanged` per keystroke on the list's view). The list is
behind a full-screen route and nobody can see it.

| | Option | Pro | Con |
|---|---|---|---|
| **A** | **Keep draining.** Every `ViewChanged` re-counts and re-windows while the editor is open. | One code path, no pause flag. | Two commands per keystroke for a screen nobody is looking at, and under D1 = A a head-insert range re-fetches the whole view per keystroke. |
| **B** | **Pause while another route is on top.** The screen sets a flag before it pushes and clears it after the push returns; changed ranges are unioned into one pending range while paused and drained once on resume. | The list is fresh the instant it is visible and asks nothing while it is not. Makes "refresh after coming back from the editor" explicit rather than incidental. | One more state to get wrong — a screen that pushes without pausing, or pauses without resuming, is a list that stops updating. That is a test. |
| **C** | **Close the view before pushing, re-open on return.** | Nothing is held. | A re-open is `Start`-shaped work per navigation, and it loses nothing the pause does not. |

**Recommendation: B.** It is also the honest reading of the union rule:
one pending range, coalesced, is what `moved_range` already hands the
shell — "at most one `ViewChanged` per open view per command or pass".

---

# Analysis

## What `mobile/` draws today (at `9db7ea9`)

```yaml
lib/main.dart:
  PhaseRoute routes on Phase. noAccount -> ConnectScreen, enrolled ->
  OpeningScreen, open -> _Probe with two actions: 'write a note'
  (createNote + push NoteEditorScreen(justCreated: true)) and
  'the account' (push AccountScreen). _Probe also draws the 'starting'
  state and 'the core did not start: <refusal>'
lib/core/:  the seam, F110's, complete for this unit —
  core_views.dart   openView, closeView, viewCount, viewWindow
  core_notes.dart   createNote, setPinned, ..., labels, trashWindow
  core_sync.dart    settings, setNoteSort, status, schedule
lib/notes/editor/:  F113's, landed. NoteEditorScreen(core:, noteId:,
  readOnly: false, justCreated: false) is the only entry point; it
  handles a refused OpenNote itself (open_note_editor.dart:157-162)
test/support/:  FakeCoreClient (two members, plus a golden-path replay
  mode) and CoreHarness. 298 tests green with no core library present
```

`Phase.open` is the only route that is not a screen, and `_Probe`'s
other two uses (`starting`, and the core that would not start) stay.

## What the core answers, and what the shell must do with it

```yaml
open:     OpenView(sort, filter) -> ViewOpened { view_id }
          the sort is Settings.device.note_sort; the filter is
          ViewFilter.notes() for this unit
size:     ViewCount -> Counted { count, pinned_count }
          pinned_count is where the Pinned section ends. A windowed
          shell cannot find it by scanning and must not try
read:     ViewWindow(id, offset, count) -> Window { cards }
fresh:    ViewChanged { view_id, from, to, origin } — a half-open
          range, at most one per open view per command or pass
close:    CloseView. There is no reaper and no timeout: a screen that
          never closes leaks a projection per navigation
gone:     a command naming a dropped view answers NoSuchView — the same
          answer a hand-closed view gives, so there is one case
```

Three properties of `moved_range` the refresh has to be designed around,
all documented as traps on `application-api.md`:

- **A card diff, not an id diff.** The view holds `Vec<Card>` and
  compares by equality, so an edit that changes a card without moving it
  *is* reported. The shell must therefore redraw the cards in the range,
  not merely reorder the ones it holds.
- **An insertion at the head reports the whole tail as moved.** The scan
  names the first differing position and the last, untrimmed. `0..len`
  is normal, not a defect.
- **The range runs over both lengths.** A view that shrank names the
  positions its cards left behind, so `to` may be past the new end and
  the shell drops what is no longer there. This is why the refresh reads
  `ViewCount` again before it windows: the count is the only statement
  of the new length, and a length the shell infers from `to` is wrong
  whenever the view shrank.

## What the `Card` carries, and what it does not

`Card { id, title, preview: CardPreview { lines: [PreviewLine { runs:
[PreviewRun { text, bold, italic, underline }], heading, indented }],
tickedCount, truncated }, pinned, colour, labels: [String],
showsCheckboxes, attachments: [CardAttachment { hash, mime, isImage,
width, height }] }`.

Everything the height prediction needs is on it. What it does not carry:
the body, `updated_at`, anything about the trash's remaining time, and
the marker slot — which composes three account-level facts and is
`F115`'s to join in the shell.

**`Card.pinned` is not what draws the sections.** `pinned_count` is. No
card carries a pin marker or a pin control in Keep or in the frontend,
and reading `Card.pinned` in this unit would be the shell re-deriving a
boundary the core already answered.

## What is ported out of `frontend/`, and what is not

```yaml
ported, input changed from a drift note to a Card:
  notes_list/layout/masonry_layout.dart          253
  notes_list/layout/masonry_grid_delegate.dart   100
  notes_list/layout/note_card_metrics.dart       402
  preview/note_preview_plan.dart                 319  cuts nothing now:
    the Card's preview already carries the lines, the runs, the ticked
    count and the truncation flag. What survives is the row plan and
    the height arithmetic, not the body-cutting
  preview/note_preview_view.dart                  79
  notes_list/widgets/note_card.dart              683  minus the marker
    slot (F115), the attachment tiles (F116), the selection border and
    the long-press recognizer (F118)
  notes_list/widgets/app_drawer.dart             191  shell only
  core/theme/note_palette.dart                   188
  notes_list/notes_list_screen.dart             1025  the scaffold, the
    app bar, the sections and the masonry state. Not the cubit, not the
    selection, not the sheets
  note_text_styles.dart, checked_items_label.dart 91
not ported:
  notes_list_cubit.dart, notes_list_state.dart — the filter, the sort,
    the ordering and the label index are the core's
  notes_search_bar.dart, settling_card.dart, sort_order_sheet.dart,
    selection_app_bar.dart, note_reorder_drag.dart
  core/util/name_order.dart, rank_between.dart — the fold and the rank
    are the core's (application-api.md)
  core/theme/app_theme.dart (V5)
```

---

# Implementation Strategy

## The screen

`NotesListScreen(core: CoreClient)` — a `StatefulWidget` owning one
`OpenNotesView`, one `ScrollController` and the column count.

```text
CD  what this unit adds

  main.dart ─────▶ NotesListScreen ──────▶ OpenNotesView ──▶ CoreClient
   (Phase.open)       │  ScrollController     (ChangeNotifier)
                      │  columnCount          viewId, cards,
                      │                       pinnedCount, paused
                      ├─▶ NotesDrawer ──▶ AccountScreen (auth)
                      ├─▶ FAB ──▶ createNote ──▶ NoteEditorScreen
                      ├─▶ NoteCard ──▶ NoteEditorScreen
                      └─▶ CustomScrollView
                            SliverToBoxAdapter('Pinned')
                            NotesMasonry(cards[0..pinnedCount])
                            SliverToBoxAdapter('Others')
                            NotesMasonry(cards[pinnedCount..])
```

The `ScrollController` lives in the `State` and is created once. The
column count is a field on the `State`, not on the notifier: it changes
nothing the core knows about.

**The slot `F115` fills** is a named `const SizedBox.shrink()` above the
first sliver and one `actions` position in the `AppBar`, each with a
comment naming `F115`. Nothing of the indicator or the banner is built.

**What `F116` fills**: `note_card_metrics` reserves the attachment
collage's box from the `Card`'s `attachments` (`isImage`, `width`,
`height`), and `NoteCard` draws a flat placeholder in exactly that box.
The reservation never depends on a byte, so a card is the same height
before a download as after — which is why the box is computed here and
the picture arrives later.

## `OpenNotesView`

One `ChangeNotifier`. It holds: the view's id, the cards that have
arrived, the pinned count, whether a fetch is in flight, the pending
changed range, whether the screen is paused, and whatever went wrong.
It holds no filter, no sort and no ordering.

```text
SD  a changed range, end to end

 core ──▶ ViewChanged{ id, from, to } ──▶ union into pending ──┐
                                                              │
   drain (one at a time, only while not paused):              │
     id := the view id held now  ───────────── gate ──────────┘
     count ← ViewCount(id)                     await
     id still the one held?  no ─▶ drop, write nothing
     lo := min(from,count)  hi := min(to,count)
     cards ← ViewWindow(id, lo, hi-lo)         await
     id still the one held?  no ─▶ drop, write nothing
     splice, set pinnedCount, notifyListeners
     drain again if anything arrived meanwhile
```

**The view id is the generation.** Every await is followed by a check
that the id captured before it is still the one the notifier holds; a
re-open after `NoSuchView` mints a new id, and a `dispose` clears it. So
the two defect shapes this repository keeps meeting — a view closed
while its window is in flight, and a newer range event overtaking an
older window answer — have one guard and no counter.

**Nothing infers a length.** The count is re-read before every window
because it is the only statement of the new length; the splice rebuilds
the list from `count` and the fetched range, never from `to`.

**`NoSuchView` is not an error the person sees.** It means the core no
longer holds this view — a second `Start`, or a Dart hot restart against
a live core. The notifier opens a view again and redraws from scratch.

**Being offline is not an error either.** None of the four commands this
unit sends reaches a server.

## Sections

`cards[0..pinnedCount]` and `cards[pinnedCount..]`, sliced from the one
list the core ordered. The header exists if and only if `pinnedCount >
0`, and there is no `Others` header when nothing is pinned — a header
over an empty grid claims there is more below it. Each section gets its
own masonry instance with its own layout: one layout sliced in half
would draw the second section at the first's offsets, and the failure is
quiet. The two index spaces are the known trap here.

## The masonry, ported

`MasonryLayout` is a value with no widget in it: rects, the exact
extent, and the index range an offset can see. Three properties carry
over from `frontend/doc/architecture/notes-list.md` and are what make a
`SliverGridDelegate` legal:

- scroll offsets never decrease as the index grows, which is what
  `RenderSliverGrid.performLayout` assumes when it takes its leading
  offset from the first index it builds;
- the first visible index is the smallest whose *trailing* edge is past
  the offset, found by binary search over a non-decreasing table — not
  the first index past the offset;
- `computeMaxScrollOffset` returns the packed height, and `SliverGrid`
  uses it because the builder delegate's own estimate is null
  (`widgets/scroll_delegate.dart:174-179`, `widgets/sliver.dart:901-914`).

The card is still described twice — by `NoteCard` and by
`NoteCardMetrics` — and the matrix test asserting the prediction equals
the laid-out height, exactly, at two column widths and three text
scales, is the approach rather than a nicety. Two mirrored constants
come with it: Flutter's private `_kChipHeight` (32), and the fact that a
`Chip`'s one-pixel outline adds two pixels each way through `Ink`'s
decoration padding, which Material's own arithmetic does not account
for.

## Scroll position across a changed range

The list does not anchor to a card, and neither does Keep: the scroll
offset is a number and survives a redraw because the `State` and its
`ScrollController` do. What can move it is the extent shrinking under
it — `ScrollPosition.applyContentDimensions` calls
`correctForNewDimensions`, which defers to
`ScrollPhysics.adjustPositionForNewDimensions` and, when it answers
something other than the current pixels, calls `correctPixels`
(`widgets/scroll_position.dart:642-682`, `698-710`).
`RangeMaintainingScrollPhysics` is what Material's default physics
carries, and it enforces the new boundary unless the position was
already out of range or an animation is running
(`widgets/scroll_physics.dart:576-619`). So a view that shrank leaves
the person at the new end rather than at zero, and that is the claim to
test.

## Permanent failures, each a design point with a test

```yaml
a view id the core no longer holds:
  NoSuchView on ViewCount or ViewWindow -> re-open, re-count, re-window.
  The person is shown nothing. One path, because Start-dropped and
  hand-closed answer alike
a window answer for a view that was closed or re-opened:
  the id captured before the await is no longer the one held -> the
  answer is dropped and nothing is written
the screen goes while a fetch is in flight:
  dispose clears the id and sends CloseView. The in-flight answer is
  dropped by the same guard. A screen that never closes leaks a
  projection per navigation
a card whose note is gone (NoSuchNote):
  the card was drawn from a window that was true a moment ago. Tapping
  it pushes the editor, which refuses the open itself
  (open_note_editor.dart:157-162); the list stays standing and is
  refreshed when the route returns
createNote refused:
  no editor is pushed and the list says what it can without rendering
  the failure (AccountFull is the one that will actually happen)
the core is not there (CoreUnavailable):
  the actor is gone — a different thing from a refusal. The list says
  so and offers to try again; PhaseRoute owns start()
```

---

# Files to Modify

```yaml
new, mobile/lib/notes/list/:
  notes_list_screen.dart        the scaffold, app bar, drawer hook, FAB,
                                the sections, the push-and-pause
  open_notes_view.dart          the view's lifecycle, the window, the
                                refresh, the failures
  widgets/note_card.dart        one card, and NoteCardGeometry
  widgets/notes_drawer.dart     the drawer, one live entry plus Account
  layout/masonry_layout.dart    ported
  layout/masonry_grid_delegate.dart  ported
  layout/note_card_metrics.dart ported, over Card
  preview/card_preview_plan.dart     ported from note_preview_plan
  preview/card_preview_view.dart     ported from note_preview_view
  theme/note_palette.dart       ported
  theme/card_text_styles.dart   ported from note_text_styles
new, mobile/test/notes/list/:   one file per screen and per layout piece,
                                including the prediction matrix
new, mobile/lib/auth/offer_recovery_kit.dart      only if D3 = A
changed:
  mobile/lib/main.dart          Phase.open draws NotesListScreen; the
                                probe's two actions and _theAccount /
                                _writeANote go. _Probe stays for
                                'starting' and the core that would not
                                start. The kit one-shot lands here if
                                D3 = A
  mobile/test/phase_route_test.dart      the two tests that assert 'the
                                account is open' and tap 'the account'
                                are re-pointed at the list
  mobile/test/auth/no_secret_is_rendered_test.dart   'the probe on the
                                open phase' walks the list instead. It
                                must keep passing: no Command, Reply or
                                Failure may reach a Text or a SnackBar
  mobile/doc/slices/list/{meta.yml,list.md}   new slice
  mobile/doc/slices/app/meta.yml    app -> list via notes_list_screen;
                                app -> auth gains offer_recovery_kit if
                                D3 = A; the probe's wording in the
                                auth edge's `why` is corrected
  mobile/doc/slices/README.md       the table gains a row
  mobile/doc/architecture.md        the index gains notes-list.md; "the
                                shape today" loses the probe
  mobile/doc/architecture/notes-list.md   new: the windows contract, the
                                refresh, the prediction and its traps
```

The `list` slice's edges: `list -> core` via `mobile/lib/core/**`, and
`list -> editor` via `mobile/lib/notes/editor/note_editor_screen.dart`
(the card and the FAB push it). `app -> list` via
`mobile/lib/notes/list/notes_list_screen.dart`. **Do not declare an edge
before an import goes through it** — `cairn arch check` reports
`may_depend_on X: no import goes through any of its via` as a finding,
and the gate line counts findings under `mobile/`.

---

# Task Checklist

1. Establish the baseline: run every line of the done gate at `9db7ea9`
   and record what each answered.
2. Port the pure layout pieces first, against the `Card` type, with
   their tests: `masonry_layout`, `masonry_grid_delegate`,
   `card_preview_plan`, `card_preview_view`, `note_card_metrics`,
   `note_palette`, `card_text_styles`. These need no screen and no fake.
3. Port `NoteCard` and stand the prediction matrix up. It is the test
   the whole approach rests on; nothing after this is worth doing if it
   cannot be made exact.
4. Write `OpenNotesView`: open, count, window, close; the changed-range
   drain with its captured-id guard; `NoSuchView` recovery; pause and
   resume.
5. Write `NotesListScreen`: the sections over one `CustomScrollView`,
   the empty state, the app bar with the column toggle and the account
   button, the drawer, the FAB, the card tap, the two `F115` slots.
6. Re-point `main.dart` at the screen and delete the probe's two
   actions. Re-point `phase_route_test.dart` and the open-phase case in
   `no_secret_is_rendered_test.dart`.
7. If D3 = A: add `lib/auth/offer_recovery_kit.dart` and the one-shot in
   `PhaseRoute`, with its `via`.
8. Write `mobile/doc/architecture/notes-list.md` and the slice registry
   entries; update `mobile/doc/architecture.md` and
   `mobile/doc/slices/README.md`. Carry the two traps that bind this
   code — the chip outline and the sliver extent — onto the new page
   with `trap:` blocks naming `mobile/lib/notes/list/layout/**`.
9. Run the gate; propose the commit message.

---

# Boundaries

```yaml
the wire:
  - core/bindings/flutter/src/api.rs, the generated halves and
    mobile/packages/keepclone_core/** are NOT touched. This unit needs
    no new message. B041 is changing those files right now (a `view`
    number on Edit/HoldCaret/Note); if the executor believes a message
    is missing it stops and says so rather than editing them
  - core/ is not edited at all and no Rust is compiled: no core/target,
    no cargo ndk, no linux/ runner, no APK. `fvm flutter test` passes
    with no core library present
the seam:
  - mobile/lib/core/** is F110's and is shared with the sibling units.
    Do not add a typed extension there; openView, closeView, viewCount,
    viewWindow, createNote and settings are already on core_views.dart,
    core_notes.dart and core_sync.dart
  - mobile/test/support/fake_core_client.dart and core_harness.dart are
    the one shared fake. Do not grow them — a double that withholds or
    delays a reply is a decorator in the test file that needs it
  - mobile/pubspec.yaml gains no entry
the editor:
  - mobile/lib/notes/editor/** is F113's and is not edited. It is
    reached only through NoteEditorScreen's constructor. `readOnly:` is
    not used in this unit — the trash screen is F120's
frontend/:
  - read-only. Nothing under frontend/ is edited and nothing imports
    from it
what must not move into Dart:
  - no Dart code decides which notes a view holds, in what order, where
    the pinned section ends, what a card shows, how a label name folds,
    what a rank is, or how long a note stays in the trash. Card.pinned
    is not read: pinned_count is what sections the list
  - the list never scans, filters or sorts what it holds. A changed
    range is answered by asking the core again
  - no length is inferred from a changed range's `to`; ViewCount is the
    only statement of a view's length
main.dart, the shared file:
  - the Phase.open arm and the deletion of the probe's two actions are
    the whole change. PhaseRoute's phase routing, the `starting` state,
    the core-did-not-start state and _Probe itself stay. Do not
    restructure the composition root
  - no router is added. Plain Navigator pushes, as mobile/CLAUDE.md says
out of this unit, each already a sibling task:
  - selection, the batch bar, the sort sheet, the colour and label
    sheets, the drawer's Archive and Label filters — F118
  - dragging a card into a new position — F119
  - the trash and labels screens — F120
  - the settings screen and the standing recovery-kit nudge — F121
  - the sync indicator and the copy-notice banner — F115; the slots are
    left and named, and nothing of them is built
  - the attachment tiles on a card — F116; the box is reserved here
  - search — F021
```

---

# Definition of done

## The executor's gate — every line was run at `9db7ea9` and does what it says

```sh
cd mobile && fvm flutter analyze                             # No issues found!
cd mobile && fvm flutter test                                # all green
cd mobile && fvm dart format --output=none --set-exit-if-changed .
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

At `9db7ea9` the first eight answered exactly as written; of the last
four, `write a note` answered `1` (it is the thing being deleted),
`.pinned` and the editor line are errors because
`mobile/lib/notes/list/` does not exist yet, and the seam line answered
`0`. The executor re-establishes those after the first files land. The
four narrow lines are about this change and nothing else:
the probe's action is gone from the composition root; the list sections
on `pinned_count` and never on a card's own flag; the seam and the auth
slice did not learn about the list; and the editor did not learn about
the list that pushes it.

Claims the suite has to carry:

- a view is opened with the sort `Settings.device.noteSort` carries, and
  closed when the screen goes;
- a screen disposed while a window is in flight closes its view and
  writes nothing into a disposed notifier;
- a window answer that arrives after the view was re-opened is dropped;
- `NoSuchView` on a count or a window is recovered from, and nothing
  about it reaches the screen;
- a changed range that names the whole tail redraws from the core's own
  count and window; a range naming one position costs one card;
- a view that shrank drops the cards that are no longer there, and the
  scroll position ends inside the new extent rather than at zero;
- `Pinned` and `Others` are the core's `pinned_count`, the header is
  absent when nothing is pinned, and no note appears in both sections;
- the predicted height equals the laid-out card's, exactly, across the
  matrix — including a note with pictures, where the box is reserved and
  no byte is fetched;
- the packed extent is what the sliver reports, so scrolling to the end
  leaves the last card flush;
- an empty account draws the empty state and sends no `ViewWindow`;
- the list asks for nothing while another route is on top of it, and is
  fresh when that route is left;
- nothing a `Command`, a `Reply` or a `Failure` carries is rendered
  (`no_secret_is_rendered_test.dart`, re-pointed);
- the whole suite passes with no core library present.

## By hand, by the maintainer, on a physical Android phone

Not the executor's gate — no APK is built in this task, and none of
these can be seen in a widget test or on the emulator.

| # | What to do | What should happen | |
|---|---|---|---|
| 1 | Open the app with twenty-odd notes of mixed length, two columns | The masonry has no overlaps and no gaps at the device's own font and text scale | |
| 2 | Raise the system font scale to the largest setting and reopen | Cards grow, nothing overlaps, nothing is clipped | |
| 3 | A note whose preview holds CJK or emoji | The prediction still matches: a font fallback the test's `TextPainter` did not use is the one thing the matrix cannot see | |
| 4 | Scroll to the end of a few hundred notes and drag the scrollbar | The thumb is proportional and the last card sits flush | |
| 5 | Rotate to landscape, and fold if the device folds | The column toggle and the drawer still work; nothing overflows | |
| 6 | Dark mode, with several coloured notes | Card surfaces and their text are legible in both brightnesses | |
| 7 | Tap the plus, type, come back | The new note's card is there and correct, and the list did not flicker | |
| 8 | If D3 = A: enrol a fresh account | The recovery kit is offered once, and not again after it is saved | |

---

# Risks

```yaml
the prediction cannot be made exact for some arrangement:
  shows as cards overlapping. The matrix test is what notices. The rule
  from ADR-0031 stands — say so rather than adding a tolerance, which
  hides the next drift as well as this one
the whole-view fetch (D1 = A) is slower than it reads:
  shows as a visible pause opening an account with many notes. The
  window shape is kept in full, so the remedy is one number. Write the
  limit down in mobile/doc/architecture/notes-list.md beside T027's
the pause flag (D4 = B) is set without being cleared:
  shows as a list that stops updating after one navigation. It is one
  screen and one push site in this unit, and F118 through F121 each add
  more — the test is what keeps it honest as they land
two sections, two index spaces:
  an itemBuilder reaching the whole card list instead of its own
  section's slice compiles, renders, and repeats the pinned notes under
  Others. Neither empty case catches it; an ordering assertion does
the drawer is touched by three sibling units:
  F118 adds the filters, F120 the trash and labels entries, F121
  settings. Each adds a tile; nobody re-lays the drawer out
```
