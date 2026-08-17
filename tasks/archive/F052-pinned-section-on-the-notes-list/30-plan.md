# Plan — F052

# Analysis

## The data is already right

`watchNotes` orders `pinned` descending before whatever sort order is chosen
(`note_repository.dart:39-41`), so pinned notes are already at the top of
every view. `NotesListCubit._subscribeToNotes` passes `archived: state.view
== NotesView.archived` to that one query (`notes_list_cubit.dart:57-58`), and
`_emitVisibleNotes` filters the label view over the same ordered list through
`LabelIndex.carriesLabel` without reordering it (`notes_list_cubit.dart:82-90`).
All three views hand the screen one pinned-first list. Nothing has to be
queried, sorted or recomputed; the list has to be cut in one place and given
two headers.

`NotesListState` carries `List<NoteListItem> notes` and already has derived
getters behind a `const NotesListState._()` — `viewTitle` and `_labelName`
(`notes_list_state.dart:38-49`) — so there is a slot for two more and
freezed does not need re-running.

## What `F054` actually landed, checked against the tree

This is the part the plan turns on, so it is read from the code rather than
from `F054`'s result:

| Where | What is there |
| --- | --- |
| `notes_list_screen.dart:221` | `_NotesBody`, a `StatelessWidget`: the empty state, then `ValueListenableBuilder<SyncStatus>` → `attentionMessagesFor` → `LayoutBuilder` → `_NotesMasonry` |
| `notes_list_screen.dart:281` | `_NotesMasonry`, stateful, owning the geometry: a `NoteCardMetrics` memo and one `MasonryLayout`, recomputed in `didChangeDependencies`/`didUpdateWidget` and **never in `build`** (`_readsTheSameAs`, :325) |
| `notes_list_screen.dart:375` | its `build` returns **`GridView.builder`** — a `BoxScrollView`, not a sliver — with `padding: _gridPadding` (`EdgeInsets.all(12)`, :35) and `gridDelegate: MasonryGridDelegate(_layout)` |
| `masonry_grid_delegate.dart:22` | `MasonryGridDelegate extends SliverGridDelegate`, returning a `SliverGridLayout` |
| `masonry_layout.dart:28` | `MasonryLayout` takes `heights`, `columnCount`, `width` and the two spacings — nothing account-wide, so a second instance over a second list needs no change here |

So the four-sliver shape holds, but **not for free**: the delegate is
sliver-ready and the call site is not. `GridView.builder` cannot go into
`CustomScrollView.slivers`; it has to become a stock `SliverGrid` with the
same delegate, and something has to own the scroll view that holds both
grids. That swap is this task's structural change, and it is the reason the
work lands in `_NotesMasonry` and not only in `_NotesBody`.

One thing that would have bitten: `_readsTheSameAs` compares `items` with
`listEquals`, and the two getters return a freshly built list on every call.
`NoteListItem` is freezed, so equality is by value and the comparison still
short-circuits the recompute. No caching of the sublists is needed.

## A pin survives archiving here

`NoteService.toggleArchived` writes only `archived`
(`note_service.dart:170-174`), so the Archive view can contain pinned notes
and will section them. Keep behaves differently — it unarchives on pin — but
changing that is a domain decision this task must not make.

# Implementation Strategy

## Four slivers in one `CustomScrollView`, two instances of one widget

`_NotesBody` builds a `CustomScrollView`; `_NotesMasonry` stops returning a
box and returns a sliver, so it can appear in it twice:

```text
CustomScrollView
├─ SliverToBoxAdapter  _SectionHeader('Pinned')      only when pinned is non-empty
├─ _NotesMasonry(items: state.pinnedNotes)           SliverPadding > SliverGrid
├─ SliverToBoxAdapter  _SectionHeader('Others')      only when both are non-empty
└─ _NotesMasonry(items: state.otherNotes)
```

With nothing pinned it is one `_NotesMasonry` over `state.notes` and no
headers at all.

**Two instances, not one widget computing two layouts.** Each instance keeps
its own `NoteCardMetrics` memo and its own `MasonryLayout` over its own
heights, which is exactly what two sections need: one layout sliced in half
would leave the `Others` grid drawing at the pinned block's scroll offsets.
It also leaves `_NotesMasonry`'s state machine — `_recompute`,
`_readsTheSameAs`, the memo — untouched; only its `build` changes. Folding
both sections into one state object and emitting a `SliverMainAxisGroup` was
the alternative, and it duplicates that machinery for nothing.

The measuring cost does not double: each instance measures only its own
notes.

`_NotesMasonry` is a sliver after this and is only valid inside a
`CustomScrollView`. Its doc comment says so.

## Padding, so the unsectioned list is unchanged

The grid's padding moves onto a `SliverPadding` around the `SliverGrid`:

| Case | Padding |
| --- | --- |
| No pinned notes | `_gridPadding` (`EdgeInsets.all(12)`) — identical geometry to today |
| Sectioned, each grid | `EdgeInsets.fromLTRB(12, 0, 12, 12)` |
| Sectioned, each header | `EdgeInsets.fromLTRB(12, 12, 12, 8)` |

That gives 12 above the first header, 8 from a header to its grid, and 24
between a section's last card and the next header — a section break wider
than the 12 between cards, which is what tells the two apart.

## The split lives in `NotesListState`

Two computed getters — `pinnedNotes` and `otherNotes` — beside `viewTitle`.
They partition an already-ordered list and read `item.note.pinned`.

In the widget it would be business logic in presentation, which
`frontend/CLAUDE.md` forbids; in the cubit it would mean two stored lists
that can disagree with `notes`. A getter is derived, cannot drift, and is
testable in a plain VM test with no widget at all.

## The headers

`_SectionHeader`, a private widget in a `SliverToBoxAdapter`: `Pinned` and
`Others` in sentence case, `Theme.of(context).textTheme.labelMedium` on
`colorScheme.onSurfaceVariant`, wrapped in `Semantics(header: true)`.

Not Keep's uppercase small caps. This app is Material 3 seeded and takes
every text style from the theme (`frontend/CLAUDE.md`, "Theming"); forcing
uppercase and a letter-spacing would be the one hardcoded typographic
decision in the tree, and it would be wrong at raised font scales.

`SliverToBoxAdapter` rather than `SliverPersistentHeader`, because the
criteria ask for headers that scroll away with the content.

## The empty cases

One rule covers both: **headers appear if and only if at least one note is
pinned.**

- Nothing pinned — one grid sliver over `state.notes`, no headers, identical
  to today's list.
- Everything pinned — the `Pinned` header and its grid, and nothing after it.
- No notes at all — `_NotesBody` returns the existing empty state before the
  scroll view is built. Untouched.

## Shapes rejected on the way

- **A header injected as an item in one grid.** A masonry has no concept of a
  full-width row, so the header would be laid into one column.
- **`SliverMasonryGrid` from `flutter_staggered_grid_view`**, the original
  shape here. The package was refused on 2026-08-15 as unmaintained and
  `F054` built `MasonryGridDelegate` instead; the finding survives only as
  proof that two grid slivers compose.

# Files to Modify

| File | Change |
| --- | --- |
| `frontend/lib/notes/presentation/notes_list/notes_list_state.dart` | add `pinnedNotes` and `otherNotes` getters beside `viewTitle` |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | `_NotesMasonry.build` → `SliverPadding` over `SliverGrid`; `_NotesBody` → `CustomScrollView` with the section branch; new `_SectionHeader`; the section paddings |
| `frontend/test/notes/notes_list_state_test.dart` | new; VM tests for the partition |
| `frontend/test/notes/notes_list_screen_test.dart` | four widget tests for the sections |

Unchanged on purpose: `layout/masonry_layout.dart`,
`layout/masonry_grid_delegate.dart`, `notes_list_cubit.dart`,
`note_card.dart`, `note_service.dart`, `note_repository.dart`,
`pubspec.yaml`, and the whole of the trash.

# Task Checklist

1. Add `pinnedNotes` / `otherNotes` to `NotesListState`; write
   `notes_list_state_test.dart` — partitions in order, all-pinned, none
   pinned, empty — and run it.
2. Turn `_NotesMasonry.build` into
   `SliverPadding(sliver: SliverGrid(gridDelegate: MasonryGridDelegate(_layout),
   delegate: SliverChildBuilderDelegate(_buildCard, childCount: …)))`, with
   the padding passed in by the caller. Leave `_recompute`,
   `_metricsFor` and `_readsTheSameAs` alone.
3. Rebuild `_NotesBody` as a `CustomScrollView`, branching on
   `state.pinnedNotes.isEmpty`.
4. Add `_SectionHeader` — `textTheme.labelMedium`,
   `colorScheme.onSurfaceVariant`, `Semantics(header: true)`, the header
   padding from the table above.
5. Add the four widget tests, in the file's `testWithHarness` style:
   - `pinning a note puts it under the pinned header` — two notes, one
     pinned; both headers found, and the pinned card sits above the
     `Others` header by `tester.getTopLeft(...).dy`. This is the assertion
     `F050` gave up when it removed the pin icon, and the reason this task
     is in v1.
   - `a list with nothing pinned shows no headers`
   - `a list with everything pinned shows no others header`
   - `the archive view sections its pinned notes too` — archive a note, pin
     it, open the archive through the drawer. Documents the divergence from
     Keep recorded in `10-description.md`.
6. `fvm dart format .`, `fvm flutter analyze` clean, `fvm flutter test`
   green.
7. Write `50-result.md`, with the pin-versus-archive product question as a
   follow-up.

# Boundaries

- **Touch these files and nothing else:** `notes_list_state.dart`,
  `notes_list_screen.dart`, `notes_list_screen_test.dart`, and the new
  `notes_list_state_test.dart`.
- **Nothing under `layout/` changes.** `MasonryLayout` and
  `MasonryGridDelegate` already take a section's worth of heights; a second
  instance is the entire mechanism.
- **The geometry stays out of `build`.** `F054`'s rule: measuring costs a
  `TextPainter` layout per card and this list rebuilds whenever sync
  publishes. Keep `_recompute` on the `didChangeDependencies` /
  `didUpdateWidget` path and keep `_readsTheSameAs` guarding it.
- **`_buildCard` indexes the list its own instance was handed.** Never
  `state.notes`.
- **The nothing-pinned path renders exactly as today**: one grid,
  `EdgeInsets.all(12)`, no headers.
- **No new dependency.** No change to `NotesListCubit`, `NoteService`,
  `NoteRepository` or `NoteCard`. The trash keeps its own flat grid.
- **The decisions above are settled** — the sliver shape, where the split
  lives, the empty cases, the header wording, and why every view gets
  sections. Do not re-open them.
- **Do not act on the pin-versus-archive question.** It is a follow-up.

# Definition of done

```bash
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # zero issues
cd frontend && fvm flutter test
grep -n "GridView" lib/notes/presentation/notes_list/notes_list_screen.dart   # returns nothing
```

No `build_runner` run is needed: getters on the `._()` extension are
hand-written and freezed does not generate them.

# Risks

- **The empty-pinned path must be a true no-op visually.** Most users have
  nothing pinned, so the common case is the one a section rewrite is most
  likely to regress — spacing and padding included, now that the padding has
  moved from `GridView` to a `SliverPadding`. The "no headers" test guards
  the headers; check the padding by eye against the current build.
- **Two grids mean two index spaces.** An `itemBuilder` that indexes
  `state.notes` instead of its own instance's list compiles, renders, and is
  wrong — the `Others` section would repeat the pinned notes. The
  "everything pinned" and "nothing pinned" tests do not catch it; the
  ordering assertion in `pinning a note puts it under the pinned header`
  does.
- **`_NotesMasonry` becomes a sliver**, so putting it anywhere but a
  `CustomScrollView` throws at layout. Every path through `_NotesBody` goes
  through the scroll view, and the "nothing pinned" test walks the one that
  is easiest to leave behind.
- **Two sections mean two layouts, not one.** A single `MasonryLayout` over
  every note, sliced in half, would leave the `Others` grid starting at the
  pinned block's scroll offsets.
- **`SliverToBoxAdapter` headers scroll away**, which is what the criteria
  ask for. If someone later wants them to stick, that is
  `SliverPersistentHeader` and a different decision — do not pre-empt it.
- **The Archive shows a `Pinned` section, unlike Keep.** Correct for this
  app's data model and deliberate; if it reads as a bug at review, the fix
  is in `NoteService`, not here. It is raised as a follow-up, not acted on.
