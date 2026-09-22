# Plan

Prepared 2026-09-22 against `344a02b` (`F112`, on `main` at `5acb828`).
The maintainer was not in this session, so **every fork below was closed
with a default**. Strike any line and the executor takes the other side.

---

# Open to veto

| # | Default taken | The other side |
|---|---|---|
| V1 | **Two slices.** The trash screen joins the existing `list` slice (`mobile/lib/notes/list/trash_screen.dart`): it is the same projection, drawn with the same `NoteCard`, `NoteCardMetrics`, `MasonryLayout` and `OpenNotesView`. The labels screen is a new `labels` slice (`mobile/lib/notes/labels/**`), and `list` gains one edge to `labels_screen.dart`, exactly as it already has one to `note_editor_screen.dart`. | Both screens in `list`: no registry churn, and a slice named "the notes list" owning a screen that is not one. |
| V2 | **A trashed card carries `Restore` and `Delete forever` in a fixed-height row beneath the card**, and the trash packs `metrics.heightOf(card) + kTrashCardActionsHeight`. Nothing in `note_card.dart` or `note_card_metrics.dart` changes and the prediction matrix is untouched. | Keep's own gesture: long-press to select, actions in the app bar — which is `F118`'s `NotesSelection`, so `F120` would depend on `F118`. |
| V3 | **`Empty trash` is *n* `DeleteForever`**, over the ids the view answered, behind one question naming the count, with the view paused for the run and drained once. The core has no `EmptyTrash` message, and `F118`'s V1 already settled that a batch here is *n* commands. | A new core message — a serial task in `F110`'s files before this one, for a screen that does not otherwise need one. |
| V4 | **Nothing counts what a fork copy would lose.** The frontend's history-cost sentence and its per-card "N notes share this note's history" line are not ported: the core counts no fork descendants and no Dart may. Same call as `F118`'s V5. | Port the sentence and compute the count in Dart — a rule in the shell. |
| V5 | **The window line is permanent, not a dismissible banner**: `Notes in Trash are deleted after <n> days.` from `TrashWindow`, above the cards, with no `Got it`. Keep's is permanent, and the frontend's dismissal was a device preference the core's `DeviceSettings` does not carry (it carries `note_sort` and nothing else). | Add a field to `DeviceSettings` — a core task before this one, for a dismissal. |
| V6 | **The trash draws one masonry and no `Pinned` header**, whatever `pinned_count` the view answers; `pinnedCount` is not read on this screen. Keep's trash has no pinned section. | Section the trash as the notes list does. |
| V7 | **A trashed note opens in `F113`'s editor with `readOnly: true`, and `Restore`/`Delete forever` are not offered inside it.** The editor's bottom bar is `F113`'s file; the card's own row is the route back. | Grow the editor's read-only bar — another unit's file. |
| V8 | **The labels screen has no select mode.** Ticking labels onto notes is `F118`'s tri-state sheet (its V6). This screen creates, renames, trashes, restores and purges, and nothing else. It is reached from the drawer's `Labels` (idle) and `Create new label` (the create row focused), the frontend's two entry points. | Port the frontend's three-mode screen, and collide with `F118` head-on. |
| V9 | **A name is judged only by the core.** Every create and rename is sent; `LabelNameEmpty`, `LabelNameInUse` and `NoSuchLabel` each get a sentence written here. The list is drawn in the order `Labels` answered. A `CreateLabel` whose name matches a trashed label comes back as that label under its old id — the core's answer, not a case the screen detects. | Pre-empt a duplicate in Dart, which is the fold `core/doc/architecture/application-api.md` says must exist once. |
| V10 | **Deleting a label does not send the list back to `Notes`** — `F118`'s open question, answered. A label stops existing either because this screen trashed it or because another device did; `F118`'s V12 already decided the second, and one behaviour for both beats two. The view goes empty and says `Nothing in <name>`. | The labels screen pops the ids it removed and the list swaps destination: one line in `notes_list_screen.dart` that cannot exist until `F118` has landed, so it is a lands-second rebase and not this task's. |
| V11 | *Superseded at execution: F118 landed first with the filter on `open(sort, filter)`, so by this row's own rule the trash calls `open(sort, const ViewFilter.trash())` and `OpenNotesView` is not changed (`40-log.md`).* ~~**`OpenNotesView` takes its filter at construction**, required, and `open(sort)`, `retry(sort)` keep their signatures. A trash screen's filter never changes for the life of the screen.~~ | `F118`'s shape — a parameter of `open()`, because that screen swaps destinations. Whoever lands second keeps `F118`'s and moves the trash's filter to the open call. |
| V12 | **No new pub dependency, no router, no cubit.** Both screens are `StatefulWidget`s over `CoreClient`; the labels screen re-reads `Labels` after every write rather than editing a local list — there is no `LabelsChanged` event, and a locally patched list is a second answer to a question the core already answers. | — |

---

# Boundaries

```yaml
the wire:
  - core/**, core/bindings/flutter/src/api.rs, the generated halves and
    mobile/packages/keepclone_core/** are NOT touched, and no new
    message is needed: trash, restore, deleteForever, trashWindow,
    labels, createLabel, renameLabel, trashLabel, restoreLabel,
    purgeLabel, openView/closeView/viewCount/viewWindow and
    ViewFilter.trash() are all typed already. If the executor comes to
    believe a message is missing, it stops and says so rather than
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
    layout/masonry_grid_delegate.dart, layout/attachment_box_plan.dart,
    preview/** and widgets/note_card.dart are not edited. The trash
    reuses them as they are; its own action row is a constant it adds
    to the height it packs with, never a term inside the metric
  - the prediction matrix in test/notes/list/note_card_metrics_test.dart
    is not relaxed and not re-baselined
what must not move into Dart:
  - no Dart folds a label name, compares two names, trims-and-compares,
    sorts the labels, or resolves an alias. Labels answers them in the
    core's own order with merged and purged entries already out, and
    `trashed` is a field on the answer, not something derived here
  - no Dart works out a retention deadline or draws a countdown: the
    window comes from TrashWindow and the Trash view already holds only
    what is inside it
  - no Dart decides what a purge does to the notes carrying a label.
    PurgeLabel is what strips it; the dialog says so because the core
    does it, not because the shell will
  - the trash reads no pinnedCount and infers no length from a changed
    range
  - nothing a Command, a Reply or a Failure carries is rendered. Each
    failure gets a sentence written in this task
the neighbours:
  - mobile/lib/notes/editor/** is F113's and is not edited; the trash
    reaches it only through NoteEditorScreen(readOnly: true), the port
    the registry already allows
  - main.dart is not restructured and gains no push site: both screens
    are pushed from notes_list_screen.dart, under the pause the drawer's
    other destinations already use
  - the drawer's Settings and Help & feedback tiles stay (Archive was
    filled by F118 before execution)
    _NotBuiltYet, and the drawer is not re-laid out
  - frontend/ is read-only: nothing under it is edited and nothing
    imports from it
  - the two "the slot F115 fills" comments in notes_list_screen.dart
    stay exactly where they are if F115 has not landed
out of this unit, each already a sibling task:
  - selection, the batch bar, the tri-state label picker, the sort
    sheet, the drawer's Archive and label rows — F118
  - dragging a card — F119
  - the settings screen, including the trash window's own control
    (SetTrashWindowDays, TrashDueUnder) — F121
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
git diff --name-only main -- mobile/lib/notes/list/layout mobile/lib/notes/list/preview mobile/lib/notes/list/widgets/note_card.dart mobile/lib/notes/editor | wc -l   # 0
grep -rn "toLowerCase()\|toUpperCase()\|compareTo(\|\.sort(" mobile/lib/notes/labels mobile/lib/notes/list/trash_screen.dart | wc -l   # 0
grep -rn "pinnedCount" mobile/lib/notes/list/trash_screen.dart | wc -l          # 0
grep -n "readOnly: true" mobile/lib/notes/list/trash_screen.dart | wc -l        # 1
grep -n "_NotBuiltYet" mobile/lib/notes/list/widgets/notes_drawer.dart | grep -c "Trash\|Labels\|Create new label"   # 0
grep -rn "^import 'package:keepclone_core" mobile/lib/notes | wc -l             # 0
```

`cd mobile && fvm flutter analyze`, `fvm flutter test` and
`fvm dart format .` are `doc/toolbox.md`'s rows; `cairn arch check` is
cairn's own. The rest are plain greps, which need none — the last is
`doc/toolbox.md`'s `keepclone_core` gate line narrowed to the two
directories this task writes.

## Claims the suite has to carry

The trash:

- the view is opened under `ViewFilter.trash()` and closed when the
  screen goes; the screen re-uses the notes list's own lifecycle rather
  than a second one;
- the line states the days `TrashWindow` answered, and not seven, and
  follows a different answer on a re-open; no card shows a deadline;
- there is no `Pinned` header even when the view answers a pinned count;
- restore sends exactly one `Restore` for that note and nothing else;
- delete forever asks first, cancelling sends nothing, and confirming
  sends exactly one `DeleteForever`;
- `Empty trash` asks first, names how many notes it is about to
  destroy, sends one `DeleteForever` per id the view answered, pauses
  the view for the run and drains it once; it is not offered on an empty
  trash;
- a note the core answers `NoSuchNote` for — deleted on another device
  while its card was drawn — leaves one sentence and no half state, and
  the rest of an `Empty trash` run still goes;
- a tap opens the editor with `readOnly: true`, and returning from it
  sends no operation for that note;
- an empty trash says `Nothing in Trash`;
- a trashed cell is exactly as tall as the height the packer was given,
  over the arrangements that change a height.

The labels screen:

- it draws the untrashed labels in the order `Labels` answered, and the
  trashed ones under their own heading with restore and delete forever;
- creating sends `CreateLabel` with what was typed, and the screen
  re-reads `Labels` afterwards rather than adding a row itself; the same
  for rename, trash, restore and purge;
- a name the core refuses with `LabelNameInUse` leaves the row open with
  one sentence and writes nothing; `LabelNameEmpty` and `NoSuchLabel`
  each have their own;
- a create the core answers by bringing back a trashed label is drawn as
  the answer came, with no case detected in Dart;
- trashing asks first and says the notes keep the label; purging asks
  first and says the name goes from every note and from their history;
  cancelling either sends nothing;
- a rename that changes nothing sends nothing;
- the drawer's `Labels` lands on an idle screen and `Create new label`
  on a focused create row.

Both:

- every screen in this task is driven over `FakeCoreClient`, and the
  whole suite passes with no core library present;
- nothing a `Command`, a `Reply` or a `Failure` carries is rendered
  (`no_secret_is_rendered_test.dart`'s open-phase walk grows both
  screens and their dialogs).

## By hand, by the maintainer, on a physical Android phone

Not the executor's gate: no APK is built in this task.

| # | What to do | What should happen |
|---|---|---|
| 1 | Trash a few notes, open the drawer's `Trash` | They are there, in their colours, laid out with no overlaps and no gaps |
| 2 | Raise the system font scale to the largest setting and reopen the trash | Cards and their action rows grow together; nothing is clipped and nothing overlaps |
| 3 | Restore one, delete one forever | The first is back in `Notes`; the second is gone and the question was asked |
| 4 | `Empty trash` on a few dozen notes | One question, then an empty screen; the list behind it is correct on return, and it did not redraw once per note |
| 5 | Tap a trashed note | It opens; typing does nothing and says why; back leaves it unchanged |
| 6 | Create, rename and delete a label, then delete it for good from `Deleted labels` | Each takes effect at once; the notes that carried it lose the name only at the last step |
| 7 | Put the phone in aeroplane mode and do all of 3, 6 | They apply; being offline is not an error here |

---

# Analysis

## What the tree has at `344a02b`

```yaml
mobile/lib/notes/list/notes_list_screen.dart   406 lines
  the Scaffold, the app bar, the drawer, the FAB, the two sections over
  one CustomScrollView, the empty state, _Trouble, _sayWhyNot, and
  _pushAndDrainOnReturn — the one call that pauses, pushes and drains
mobile/lib/notes/list/open_notes_view.dart     396
  open / count / window / close, the generation guard on every await,
  the NoSuchView re-open, pause() and resume(). `open(ViewSort)`
  hard-codes ViewFilter.notes() at two places
widgets/note_card.dart                         381  card, preview,
  attachments, onTap — nothing else
widgets/notes_drawer.dart                      125  Labels, Create new
  label, Archive, Trash, Settings, Help & feedback are _NotBuiltYet
layout/note_card_metrics.dart  402  heightOf / planFor / attachmentsFor
  / retain, memoised per instance
mobile/lib/notes/editor/note_editor_screen.dart
  already takes `readOnly`, built by F113 and tested; the doc comment
  says a trash screen is what passes it
```

## What the core answers, and what it does not

```yaml
already typed in mobile/lib/core/, called by nothing yet:
  trash, restore, deleteForever, trashWindow, labels, createLabel,
  renameLabel, trashLabel, restoreLabel, purgeLabel
  ViewFilter.trash() exists and has no call site in mobile/lib
the core's answers this screen rests on:
  ViewFilter::Trash admits a note only while trashed_at is inside the
    window, so "what the trash holds" needs no date arithmetic here
  TrashWindow -> days (the account's setting, 7 by default, 1..365)
  Card carries no trashed_at and no deadline, by design
  Labels -> [Label{id, name, trashed}], in the core's own fold order,
    with merged and purged entries already out
  CreateLabel: blank -> LabelNameEmpty; an active name -> LabelNameInUse;
    a trashed label's name -> LabelCreated under that label's own id
  RenameLabel: blank -> LabelNameEmpty; unknown -> NoSuchLabel;
    another's name -> LabelNameInUse. A collision is refused, never
    merged: the merges that exist are two devices creating one name
    concurrently, and those are the engine's to collapse
  TrashLabel hides a label and touches no note; PurgeLabel is the one
    command that strips the id — and its aliases — off every note
not in the core at all:
  EmptyTrash, or any command over a set of ids; a reply reporting a
    per-id outcome; a count of fork descendants; a CoreEvent saying the
    labels changed
the three consequences:
  - Empty trash is n commands, composed here (V3)
  - the frontend's history-cost sentence is not portable (V4)
  - the labels screen re-reads Labels after each write (V12)
```

## What is ported out of `frontend/`, and what changes

```yaml
ported, input changed from a drift note to a Card:
  trash/trash_screen.dart          the screen, minus its cubit and its
    banner dismissal (V5); the empty state's `Nothing in Trash`
  trash/widgets/trashed_note_card.dart   only its two actions, as a row
    beneath F112's NoteCard (V2); its _SharedHistoryLine is dropped (V4)
  trash/widgets/trash_confirmations.dart  confirmDeleteForever and
    confirmEmptyTrash, minus _historyCost (V4)
  labels/labels_screen.dart        the edit half only: the create row,
    the inline rename row, the Deleted labels section, and the two
    confirmations. Its select mode is F118's sheet (V8), and its
    LabelIndex/namesMatch/compareNames underside is the core's now
not ported:
  trash_cubit.dart, trash_state.dart, label_service.dart,
  label_index.dart, name_order.dart — every one of them is rule state
```

---

# Implementation Strategy

## The pieces

```text
CD  what this unit adds

  NotesListScreen ──▶ NotesDrawer   onTrash / onLabels / onCreateLabel
        │                             (pushed under the existing pause)
        ├──▶ TrashScreen ──▶ OpenNotesView(filter: ViewFilter.trash())
        │        │                   ──▶ CoreClient  trashWindow
        │        ├──▶ NoteCard + NoteCardMetrics + MasonryLayout
        │        ├──▶ _TrashCardActions  restore | delete forever
        │        └──▶ NoteEditorScreen(readOnly: true)
        └──▶ LabelsScreen ──▶ CoreClient  labels, createLabel,
                              renameLabel, trashLabel, restoreLabel,
                              purgeLabel
```

**The trash is the notes list's machinery under a different filter.**
`OpenNotesView` gains a required `filter` on its constructor and the
notes list passes `const ViewFilter.notes()` (V11); everything else
about the lifecycle — the generation guard, the `NoSuchView` re-open,
`pause`/`resume` — is reused unchanged. The trash screen pushes the
editor through the same `_pushAndDrainOnReturn` shape, because a
full-screen route over it is a full-screen route.

**The action row is packed, not measured.** The masonry takes a list of
heights, and the trash gives it `metrics.heightOf(card) +
kTrashCardActionsHeight` with the row built inside a `SizedBox` of that
same constant. The height is exact by construction rather than by
prediction, which is why `note_card_metrics.dart` does not change and
the matrix does not move.

*At execution `act_on_selection.dart` was on `main`, so `Empty trash`
goes through its `actOnEach` rather than a loop of its own
(`40-log.md`).* **`Empty trash` is one loop over the ids the view answered**, written in
the trash screen — not a shared runner. `F118` is building
`act_on_selection.dart` for the same shape in a file this task does not
create, and one loop of a dozen lines is cheaper than a shared file two
branches both add.

**The labels screen holds one piece of view state: which row is open.**
Nothing else. Every action writes through the core and then re-reads
`Labels`; the screen never patches its own list, never decides whether a
name is taken, and never orders anything. A refusal leaves the row open
with a sentence, so what was typed is not lost.

**The window line is a sliver above the cards**, not a card and not part
of the packing, so it cannot disturb a height.

## Where the rules stay the core's

```yaml
which notes the trash holds, and for how long:  ViewFilter::Trash
what the window is:                             TrashWindow
what a delete forever does:                     DeleteForever
what the account's labels are, what they are
  called, and in what order:                    Labels
whether a name may be used:                     LabelNameInUse /
                                                LabelNameEmpty
which trashed label a create brings back:       LabelCreated
what happens to the notes carrying a label:     TrashLabel (nothing) /
                                                PurgeLabel (stripped)
```

The shell decides only what a person asked for: which screen is open,
which row is being renamed, which question is on screen, and which
sentence answers a refusal.

---

# Files to Modify

```yaml
new, mobile/lib/notes/list/:
  trash_screen.dart            the screen: the view under
                               ViewFilter.trash(), the window line, one
                               masonry, the empty state, the app bar's
                               Empty trash, and the editor push
  widgets/trash_card_actions.dart   the fixed-height row and its
                               constant
  widgets/confirm_delete_forever.dart   the two questions
new, mobile/lib/notes/labels/:
  labels_screen.dart           the screen and its two entry points
  widgets/label_rows.dart      the create row, the idle row, the
                               rename row, and the deleted-label row
  widgets/confirm_label_delete.dart  the two questions
changed:
  mobile/lib/notes/list/open_notes_view.dart   not changed at
                               execution (V11 superseded)
  mobile/lib/notes/list/notes_list_screen.dart  one argument at the
                               OpenNotesView it builds, and three
                               drawer callbacks that push under the
                               existing pause
  mobile/lib/notes/list/widgets/notes_drawer.dart   Labels, Create new
                               label and Trash live; the other tiles
                               untouched
  mobile/doc/architecture/notes-list.md   a section on the trash as the
                               same machinery under another filter, and
                               why its action row is packed rather than
                               predicted
  mobile/doc/slices/list/list.md          "what is not here" shrinks
  mobile/doc/slices/list/meta.yml         the edge to labels
  mobile/doc/slices/README.md             a row for labels
new docs:
  mobile/doc/slices/labels/{meta.yml,labels.md}
  mobile/doc/architecture/labels.md       what the screen may and may
                               not decide, and the three refusals
  mobile/doc/architecture.md              the index gains it
new tests, mobile/test/notes/:
  list/trash_screen_test.dart, list/trash_card_actions_test.dart,
  labels/labels_screen_test.dart
changed tests:
  mobile/test/notes/list/open_notes_view_test.dart (not changed),
  mobile/test/notes/list/notes_list_screen_test.dart (the drawer's
  three live tiles),
  mobile/test/auth/no_secret_is_rendered_test.dart (the walk grows)
```

---

# Task Checklist

1. Establish the baseline: run every line of the gate and record what
   each answered.
2. *Void at execution (V11 superseded).* `OpenNotesView`'s filter on the constructor, with its test; the notes
   list passes `ViewFilter.notes()` and nothing about it changes.
3. The trash screen's shell: the view, the window line, one masonry over
   `NoteCard`, the empty state, the tap into the read-only editor.
4. The action row and the packed constant — prove a trashed cell's
   height before building anything else on it.
5. Restore, then delete forever with its question, then `NoSuchNote`.
6. `Empty trash`: the question that counts, the loop, the single drain.
7. The labels screen: the list, the create row, the inline rename.
8. Trash, restore and purge a label, with their two questions.
9. The three refusals and their sentences.
10. The drawer's three tiles and the two entry points into the labels
    screen.
11. The `labels` slice's registry and page; the two architecture docs
    and the list slice's page.
12. Run the gate; propose the commit message.

---

# Risks

```yaml
the action row drifts from the height it is packed with:
  shows as trashed cards overlapping, or a gap under each one. The row
  is a SizedBox of the same constant the packer is given, and step 4 is
  where it is proved, before anything else is built on the card
the three-way collision on notes_list_screen.dart and notes_drawer.dart:
  F118 fills the drawer's Archive tile and its label rows and rewrites
  the screen's app bar and body; F115 fills the app-bar action and the
  first sliver; F121 fills the Settings tile. None of the four touches
  the same tile or the same line, but whoever lands second rebases by
  hand. open_notes_view.dart is the one real overlap: F118 makes the
  filter a parameter of open(), this task a parameter of the
  constructor, and the lands-second keeps F118's shape (V11)
a label the list is filtered by is trashed here:
  by V10 the list is not told, and its view goes empty. If the
  maintainer vetoes V10 the wiring is F118's file and not this one
n DeleteForever on a large trash:
  shows as a long pause under one question. Accepted, and the view is
  paused so it costs one redraw; the alternative is a core message (V3)
a refusal mid-run leaves the trash half empty:
  expected, and the screen says how many could not be deleted rather
  than claiming the trash is empty. The next redraw is the core's answer
purging a label rewrites every note carrying it:
  one command, one commit in the core, and the open notes view behind
  this screen redraws from the changed range on return. If a test shows
  a stale name on a card, it is the core's to answer and no Dart may
  paper over it by re-reading a name
