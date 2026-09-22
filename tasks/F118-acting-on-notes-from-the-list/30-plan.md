# Plan

Prepared 2026-09-22 against `845e070` (`F112`, on `main` at `5acb828`).
The maintainer was not in this session, so **every fork below was closed
with a default**. Strike any line and the executor takes the other side.

---

# Open to veto

| # | Default taken | The other side |
|---|---|---|
| V1 | **A batch is *n* per-note commands.** The core has no command over a set of ids and no reply that reports a partial outcome, so an action loops over the selection, sending `SetPinned`/`SetArchived`/`SetColour`/`AddLabel`/`RemoveLabel`/`Trash` once per note, with the view paused for the run and drained once at the end. | A new core message taking `Vec<NoteId>` — which is `api.rs`, both generated halves and the fixture, i.e. a serial task before this one. |
| V2 | **Pin sets a value and never toggles per note**: a mixed selection pins everything; only an all-pinned selection unpins (the frontend's rule, and Keep's). `Card.pinned` is read for that in exactly one function, `everySelectedIsPinned` in `selection.dart`. `pinned_count` still sections the list, and `F112`'s `.pinned` gate narrows from "nowhere in the slice" to "that one file". | Always pin, with an `Unpin` row in the overflow, and no `.pinned` read anywhere. |
| V3 | **Every selected note is attempted, whatever the one before it answered.** What applied stays; the selection is left holding exactly the notes that were refused and the mode stays open; one sentence says how many could not be done. On a clean run the notes leave the view, the prune empties the selection, and that is what ends the mode. | Stop at the first refusal, or stop early on `SignedOut` (which will refuse the rest anyway). |
| V4 | **Archive and trash keep the frontend's snackbar and its `Undo`** — `'2 notes archived'`, `'1 note moved to trash'` — and `Undo` is the same runner with the value flipped, over the ids captured *before* the write. | No undo; the archive and the trash screens are the way back. |
| V5 | **Trashing from the bar asks first**, with the frontend's wording and the account's own window from `TrashWindow` — but **without its history-cost sentence**: nothing in the core counts what a fork copy would lose, and no Dart may count it. | Keep's own behaviour: no question at all, just the undo snackbar. |
| V6 | **The label picker is a bottom sheet in this slice**, tri-state over the account's untrashed labels, and it **does not create labels**: `F120`'s labels screen owns creating, renaming and trashing. | Port the frontend's full-page picker with its filter field and create row — which is the screen `F120` is building, so the two would collide. |
| V7 | **The colour sheet is new here** (the shell's editor has none yet), ported from the frontend's: it applies live and stays open, `Default` first, then `NotePalette.swatches` in order, and a selection whose colours disagree shows `Default` ticked. | Wait for an editor colour sheet and share one — a second unit's file, for no behaviour. |
| V8 | **The sort sheet is ported whole** — `Manual`, `Last edited`, `Date created`, `Title`; the in-force reversible row is toggleable and carries the arrow; a row not in force is taken at its natural direction — and it opens from a **new app-bar action** (`Icons.sort`, `Sort order`), because `F112` dropped the search pill that used to hold it. Choosing the sort already in force writes nothing and re-opens nothing. | A `⋮` overflow with one `Sort` entry; or the frontend's pill, which would bring back a search control that searches nothing. |
| V9 | **One screen, four destinations.** The drawer sets a `NotesDestination` (a `ViewFilter` and the title beside it) on `NotesListScreen` and the view is re-opened under it. No route is pushed, no second screen class, no router. The app bar's title says which view is open — Keep names its destination; the frontend showed no title at all. | A pushed screen per destination, which is what `F120`'s trash is and what a drawer destination is not. |
| V10 | **`F118` fills the drawer's `Archive` tile and inserts one row per untrashed label** above the existing `Labels` tile. `Labels`, `Create new label`, `Trash`, `Settings` and `Help & feedback` stay `_NotBuiltYet` for `F120` and `F121`. | Fill `Create new label` here too — the same collision as V6. |
| V11 | **The FAB stays in every view and creates a plain note**, as the frontend's does; it is hidden only while selecting. | Keep's behaviour: a note created in a label view carries that label — one extra `AddLabel` after `CreateNote`. |
| V12 | **A label that stops existing while its view is open is not special-cased.** The view goes empty and the empty state says `Nothing in <name>`. | Fall back to the notes view, as the frontend's cubit did — which means re-reading `Labels` on every redraw. |
| V13 | **The bar is the same in every view except that the overflow's first row reads `Unarchive` in the archive.** Pin stays offered there: the note stays archived and moves to the archive's own pinned section, which is what the core already orders. | Match Keep, where pinning from the archive unarchives — that is a rule, so it would be the core's and a task of its own. |
| V14 | **No new pub dependency, no new slice edge, no router.** The selection is one `ChangeNotifier`; the sheets and the tri-state rows are plain Material. | — |

---

# Boundaries

```yaml
the wire:
  - core/**, core/bindings/flutter/src/api.rs, the generated halves and
    mobile/packages/keepclone_core/** are NOT touched, and no new
    message is needed: every command this unit sends is already typed
    in mobile/lib/core/ (setPinned, setArchived, setColour, addLabel,
    removeLabel, trash, restore, setNoteSort, openView, closeView,
    viewCount, viewWindow, labels, trashWindow). If the executor comes
    to believe a message is missing, it stops and says so rather than
    editing those files
the seam:
  - mobile/lib/core/** is F110's and is shared with the sibling units.
    Add no typed extension there
  - mobile/test/support/fake_core_client.dart and core_harness.dart are
    not grown. A test supplies its own `answering:` closure and matches
    the generated Command_* classes, as notes_list_screen_test.dart
    already does
  - mobile/pubspec.yaml gains no entry
the layout, which F112 proved exact:
  - layout/note_card_metrics.dart, layout/masonry_layout.dart,
    layout/masonry_grid_delegate.dart, preview/** and
    layout/attachment_box_plan.dart are not edited
  - selection is NOT a layout input. The selected card's border is a
    BorderSide on the card's own `Card.shape`, drawn inside its box, so
    a selected card is exactly as tall as an unselected one and
    NoteCardGeometry never hears about selection. If that ever fails the
    answer is a Positioned.fill overlay, never a term in the geometry
  - the prediction matrix in test/notes/list/note_card_metrics_test.dart
    is not relaxed and not re-baselined
what must not move into Dart:
  - no Dart code sorts, filters or scans what the view holds, folds or
    compares a label name, computes a rank, or works out a retention
    deadline (the window comes from TrashWindow)
  - pinned_count still sections the list. Card.pinned is read only by
    everySelectedIsPinned, and Card.colour only to seed the colour
    sheet's tick
  - a batch's outcome is composed from the replies the core gave; no
    refusal is guessed, retried silently, or turned into a rule
  - nothing a Command, a Reply or a Failure carries is rendered. Each
    failure gets a sentence written in this slice
the neighbours:
  - mobile/lib/notes/editor/** is F113's and is not edited; it is
    reached only through NoteEditorScreen and say_why_disabled, the two
    ports the registry already allows
  - main.dart is not restructured and gains no push site
  - frontend/ is read-only: nothing under it is edited and nothing
    imports from it
  - the two "the slot F115 fills" comments in notes_list_screen.dart
    stay exactly where they are if F115 has not landed; if it has, its
    widgets are left alone
out of this unit, each already a sibling task:
  - dragging a card — F119. Leave it the single long-press recognizer
    it needs (see the strategy); build no drag affordance
  - the trash and labels screens, and creating a label — F120
  - the settings screen and the standing kit nudge — F121
  - the sync indicator and the copy notice — F115
  - the picture tiles inside the reserved boxes — F116
  - search — F021
```

---

# Definition of done

## The executor's gate

Establish the baseline before the first edit; the narrow lines are about
this change and are answered once its files exist.

```sh
cd mobile && fvm flutter analyze                                    # No issues found!
cd mobile && fvm flutter test                                       # all green, no core library
cd mobile && fvm dart format --output=none --set-exit-if-changed .
cairn arch check 2>&1 | grep "mobile/" | wc -l                      # 0
git diff --name-only main -- core frontend mobile/lib/core mobile/test/support mobile/packages mobile/pubspec.yaml | wc -l   # 0
git diff --name-only main -- mobile/lib/notes/list/layout mobile/lib/notes/list/preview | wc -l                              # 0
grep -rln "\.pinned\b" mobile/lib/notes/list | wc -l                # 1  (selection.dart)
grep -rn "selected\|selection" mobile/lib/notes/list/layout | wc -l # 0
grep -rn "ViewFilter\." mobile/lib/notes/list/open_notes_view.dart | wc -l   # 0  (the filter is a parameter)
grep -rn "\.sort(\|compareTo(\|toLowerCase()\|toUpperCase()" mobile/lib/notes/list/widgets/label_sheet.dart mobile/lib/notes/list/widgets/sort_order_sheet.dart mobile/lib/notes/list/act_on_selection.dart | wc -l   # 0
grep -n "_NotBuiltYet" mobile/lib/notes/list/widgets/notes_drawer.dart | grep -c "Archive"   # 0
```

`cd mobile && fvm flutter analyze`, `fvm flutter test`, `fvm dart format .`
and the `keepclone_core` import lines are `doc/toolbox.md`'s rows;
`cairn arch check` is cairn's own. The rest are plain greps, which need
none.

## Claims the suite has to carry

Selection:

- a long press selects that card, and a tap while selecting adds and
  removes rather than opening the editor;
- deselecting the last note leaves selection mode, and so do the close
  control and the system back;
- the plus is not offered while selecting, and the drawer's edge swipe
  is off;
- a note that leaves the view — trashed on another device, archived by
  the batch just run, filtered out by a destination change — leaves the
  selection, and a selection pruned to empty ends the mode;
- a selected card is exactly as tall as an unselected one.

A batch:

- one command per selected note, and exactly one `ViewCount` +
  `ViewWindow` pair for the whole run: the view is paused for it and
  drained once;
- a mixed selection pins rather than inverting; an all-pinned selection
  offers and performs unpin;
- a run in which one note is refused applies the rest, says how many
  could not be done, and leaves the selection holding exactly those;
- the view is not left paused when a run throws;
- archiving says `2 notes archived` and `Undo` archives nothing and
  un-archives those two; trashing asks first, names the account's own
  window, and its `Undo` restores exactly the ids that were trashed;
- cancelling the question sends nothing.

The sheets:

- the colour sheet seeds its tick from the colours the selection
  carries, shows `Default` ticked when they disagree, stays open, and
  each tap writes to every selected note;
- the label sheet ticks a label the whole selection carries, dashes one
  some of them carry, and a press on a dashed row adds it to all;
- the sort sheet sends `SetNoteSort` and re-opens the view under the
  chosen sort; picking the sort already in force sends nothing and
  re-opens nothing; a reversible row in force flips its direction and a
  row not in force is taken at its natural direction; `Manual` is
  selectable and carries no direction.

The destinations:

- the drawer lists the labels in the order `Labels` answered, and a
  trashed one is in no list and in no sheet;
- the drawer's `Archive` and a label row each close the open view and
  open one under the right `ViewFilter`, and the title says which;
- a window answer for the view that was just closed is dropped, not
  drawn (the generation guard `F112` built, now exercised by a swap);
- the archive's bar offers `Unarchive` and says `2 notes unarchived`;
- an empty archive says `Nothing in Archive`, an empty label view
  `Nothing in <name>`, and an empty notes view still `No notes yet`;
- nothing a `Command`, a `Reply` or a `Failure` carries is rendered
  (`no_secret_is_rendered_test.dart`'s open-phase walk grows the bar and
  the sheets);
- the whole suite passes with no core library present.

## By hand, by the maintainer, on a physical Android phone

Not the executor's gate: no APK is built in this task.

| # | What to do | What should happen |
|---|---|---|
| 1 | Long-press a card, then add a few more | The bar counts them; the cards show their border and nothing shifts or re-flows |
| 2 | Pin a mixed selection, then pin it again | Everything is pinned and moves under `Pinned`; the second press unpins |
| 3 | Colour twelve selected notes, tapping three swatches in a row | Each tap repaints all twelve; the sheet stays open; the list does not flicker once per note |
| 4 | Archive a selection, then `Undo` | The notes go and come back in their old places |
| 5 | Open `Archive`, then a label, then `Notes` | The title follows; each view draws its own notes; nothing from the previous one lingers |
| 6 | Change the sort, force-stop the app, reopen | The list comes back in the order chosen |
| 7 | Put the phone in aeroplane mode and run a batch | It applies; being offline is not an error here |

---

# Analysis

## What the tree has at `845e070`

```yaml
mobile/lib/notes/list/notes_list_screen.dart   406 lines
  a Scaffold with a plain AppBar (title 'Notes', the column toggle, the
  F115 action slot), the drawer, the FAB, the two sections over one
  CustomScrollView, the empty state, _Trouble with its retry, and
  _pushAndDrainOnReturn — the one call that pauses, pushes and drains
mobile/lib/notes/list/open_notes_view.dart     396
  the view's lifecycle. `open(ViewSort)` hard-codes
  `ViewFilter.notes()` at two places (the open and the NoSuchView
  re-open); the id is the generation and every await is gated on it;
  pause() unions the ranges that arrive and resume() drains once
widgets/note_card.dart                         381  onTap only
widgets/notes_drawer.dart                      125  Archive, Labels,
  Create new label, Trash, Settings, Help & feedback are _NotBuiltYet
theme/note_palette.dart                        181  the eleven swatches
  and controlSurfaceOf, ported whole by F112 and called by nothing yet
```

## What the core answers, and what it does not

```yaml
already typed in mobile/lib/core/, called by nothing yet:
  setPinned, setArchived, setColour, addLabel, removeLabel, trash,
  restore, setNoteSort, labels, trashWindow
  ViewFilter.archive() and ViewFilter.label(labelId:) exist and have no
  call site in mobile/lib
not in the core at all:
  a command over a set of note ids; a reply reporting a per-id outcome;
  a colour filter or a pinned filter; any event saying the sort changed
the two consequences:
  - a batch is n commands and its partial outcome is composed here (V1)
  - SetNoteSort writes this device's meta row and re-sorts no open view;
    a view's sort and filter are fixed at OpenView. Choosing either
    closes one view and opens another
```

## What is ported out of `frontend/`, and what changes

```yaml
ported, input changed from a drift note to a Card:
  notes_list/widgets/selection_app_bar.dart   the bar: close, the bare
    count, pin/unpin, colour, label, and an overflow holding
    archive-or-unarchive and delete, and nothing else
  notes_list/widgets/sort_order_sheet.dart    whole, over ViewSort
  note_editor/widgets/note_colour_sheet.dart  whole, over NotePalette
  the selection's rules of engagement from notes_list_screen.dart and
    notes_list_cubit.dart: long press through one
    GestureDetector.onLongPressStart, PopScope as the only intercepted
    pop, the FAB and the drawer swipe off while selecting, the ids
    captured before a write, the prune to what is visible
  trash/widgets/trash_confirmations.dart      the question only, minus
    its history-cost sentence (V5)
not ported:
  labels_screen.dart's select mode — its tri-state row is what this
    unit's own sheet copies (V6); the screen is F120's
  everything the cubit did that is now the core's: the filter, the
    order, the tie-breaks, the label index and its alias resolution
```

---

# Implementation Strategy

## The pieces

```text
CD  what this unit adds to the list slice

  NotesListScreen ─┬─▶ NotesSelection      (ChangeNotifier: a Set<String>)
                   ├─▶ NotesDestination    (ViewFilter + its title)
                   ├─▶ actOnEach(...)  ──▶ CoreClient   n commands
                   ├─▶ SelectionAppBar ──▶ colour sheet | label sheet
                   │                       | overflow: archive | delete
                   ├─▶ sort sheet      ──▶ setNoteSort + re-open
                   └─▶ NotesDrawer     ──▶ onDestination(NotesDestination)
                           │
                   OpenNotesView.open(sort, filter) / showAnother(...)
```

**`NotesSelection` holds ids, never cards.** A note another device edits
arrives as a new `Card` under the same id, and `isSelecting` is derived
from the set being non-empty, so no second flag can disagree with it.
The screen prunes it to the ids the view answered on every redraw, which
is what ends the mode after an archive or a trash — nothing clears it
explicitly.

**`actOnEach` is the whole of "a batch".**

```dart
Future<BatchOutcome> actOnEach(
  Iterable<String> noteIds,
  Future<void> Function(String noteId) act,
);
// BatchOutcome { List<String> applied; Map<String, Failure> refused; }
```

The caller pauses the view, awaits it, resumes, and writes one sentence.
The pause is what turns *n* reprojections into one redraw, and a
`try/finally` around the run is what stops a throw leaving the list
paused for ever.

**`OpenNotesView` gains the filter it already had hard-coded.**
`open(ViewSort sort, ViewFilter filter)` records both; the `NoSuchView`
re-open uses the recorded pair; `retry()` takes no arguments any more.
One new method, `showAnother({sort, filter})`, closes the open view,
clears the cards and the pinned count, and opens the new one — every
step behind the existing generation guard, so a window answer for the
view just closed is dropped exactly as a re-open's is.

**The labels arrive ordered.** `Labels` answers them sorted by the
core's own fold, with merged and purged ids already out, so the drawer
and the sheet draw them in the order they came and drop only the ones
carrying `trashed` — which the core's own comment calls "hidden from the
picker". Nothing here sorts or compares a name.

**The sheets are not pushes.** A modal bottom sheet leaves the list
visible, so it does not pause the view and does not go through
`_pushAndDrainOnReturn`; only a full-screen route does.

**The long press is one recognizer.** `NoteCard` takes `selected` and
`onLongPressStart` and hangs the press off a single
`GestureDetector`, not `InkWell.onLongPress`: `F119`'s drag needs
`onLongPressMoveUpdate` and `onLongPressEnd` from the same recognizer,
and a second recognizer beside it loses the gesture arena.

## Where the rules stay the core's

```yaml
which notes a destination holds:  ViewFilter, at OpenView
in what order:                    ViewSort, at OpenView
where Pinned ends:                pinned_count, per ViewCount
what a batch did:                 one Done or one Refused per command
what a label is called, which ids resolve to it, and the order they
  are listed in:                  Labels
how long the trash keeps a note:  TrashWindow
```

The shell decides only what a person asked for: which ids are selected,
which destination is showing, which sheet is open, and which sentence
answers a refusal.

---

# Files to Modify

```yaml
new, mobile/lib/notes/list/:
  selection.dart              NotesSelection, and everySelectedIsPinned
                              — the one place Card.pinned is read
  notes_destination.dart      a ViewFilter and the title beside it
  act_on_selection.dart       actOnEach and BatchOutcome
  widgets/selection_app_bar.dart   facts and callbacks, no notifier
  widgets/note_colour_sheet.dart   live, stays open, Default first
  widgets/label_sheet.dart         tri-state over the untrashed labels
  widgets/sort_order_sheet.dart    four orders, the arrow on the row in
                              force
  widgets/confirm_trash.dart       the question, and the window it names
changed:
  notes_list_screen.dart      the app-bar swap, the sort action, the
                              destination, the long press and the tap,
                              PopScope, the FAB and the swipe, the
                              prune, the runs and their sentences
  open_notes_view.dart        the filter as a parameter, showAnother,
                              retry()
  widgets/note_card.dart      `selected` (a BorderSide on Card.shape)
                              and the long press; the constructor grows
                              two parameters and nothing else
  widgets/notes_drawer.dart   Archive live, one row per untrashed label,
                              the selected destination marked; the other
                              tiles untouched
  mobile/doc/architecture/notes-list.md   a section on the selection and
                              what a batch is; the destination swap; the
                              `Card.pinned is never read` paragraph
                              narrowed to the one function that reads it
  mobile/doc/slices/list/list.md          "what is not here" shrinks
new tests, mobile/test/notes/list/:
  selection_test.dart, act_on_selection_test.dart,
  selection_app_bar_test.dart, note_colour_sheet_test.dart,
  label_sheet_test.dart, sort_order_sheet_test.dart,
  notes_drawer_test.dart
changed tests:
  notes_list_screen_test.dart, open_notes_view_test.dart,
  note_card_metrics_test.dart (unchanged assertions; it must stay green),
  mobile/test/auth/no_secret_is_rendered_test.dart (the walk grows)
```

---

# Task Checklist

1. Establish the baseline: run every line of the gate and record what
   each answered.
2. `NotesSelection` and `everySelectedIsPinned`, with their unit test.
3. `NoteCard`: `selected` and the long press through one
   `GestureDetector`. Re-run the prediction matrix before going on — a
   selected card must measure the same as an unselected one.
4. `actOnEach`/`BatchOutcome` with its test: the applied, the refused,
   and no early stop.
5. `SelectionAppBar` with its test — facts in, callbacks out, no core.
6. Wire selection into the screen: the bar swap, tap and long press,
   `PopScope`, the FAB and the drawer swipe, the prune on every redraw,
   the pause around a run, and one sentence per refusal.
7. Pin, then archive and trash with their snackbars, their `Undo` and
   the question.
8. The colour sheet, then the label sheet over `Labels`.
9. The sort sheet and its app-bar action; `setNoteSort` then re-open.
10. `OpenNotesView.open(sort, filter)` and `showAnother`; the drawer's
    Archive and label rows; the title; `Unarchive` in the archive.
11. The two docs. Narrow the `Card.pinned` paragraph rather than
    deleting it, and say why the one read is allowed.
12. Run the gate; propose the commit message.

---

# Risks

```yaml
the selection border becomes a layout input:
  shows as the prediction matrix failing, or as cards overlapping on a
  phone. Drawing it on Card.shape is what keeps it out; step 3 is where
  it is proved, before anything else is built on the card
a run leaves the view paused:
  shows as a list that stops updating after one batch, and every
  sibling unit adds more pause sites. try/finally, and a test that
  asserts the view is live after a run that threw
n commands after SignedOut (V3):
  shows as a long pause and one sentence at the end. Accepted: the
  alternative is the shell reasoning about which failures are terminal
the three-way collision on notes_list_screen.dart:
  F115 fills the app-bar action and the first sliver, F116 wraps the
  body in a PictureSource and moves attachment_box_plan.dart out of
  layout/. None of the three touches the same lines, but whoever lands
  second rebases by hand. F118 also grows NoteCard's constructor, which
  F116 deliberately does not
a batch stamps one timestamp on every note it touched:
  the core orders the tie by id, so a selection archived together comes
  back in a stable order. Nothing to build; it is what a test asserting
  an order after a batch has to expect
removing a merged label may not stick:
  the core resolves alias ids when it projects a view but writes the id
  it was given. A label removed from a selection could come back on the
  next redraw. It is the core's to answer and no Dart may paper over it
  by folding names — if the test shows it, stop and report it
```
