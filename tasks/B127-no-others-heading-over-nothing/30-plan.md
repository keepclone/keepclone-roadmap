# Plan — B127: no Others heading under Pinned when every note is pinned

Read at main `7a590648`. A change to one condition, two comments, one
doc paragraph and two widget tests. It touches no batch or selection
code, and it can land before or after T061 (see "Beside T061 and
B126").

## Open to veto

| # | Default taken | Rejected alternative, and why |
|---|---|---|
| V1 | **Head `Others` only over notes**: `others.isNotEmpty && (pinned.isNotEmpty \|\| archived.isNotEmpty)`. Keep's phone app and the old client both draw no `Others` over nothing. | Keep the ternary and change only its empty branch to `false`: the same rule, read in two branches where one reads. |
| V2 | **Keep building the empty `Others` `MasonrySection`**; only its heading goes. | Guard the section with `others.isNotEmpty` too: it changes the scroll view's keyed slivers that drag and selection run over, and the heading is the whole finding. |
| V3 | **Two tests**: Notes in `notes_list_screen_test.dart` beside the two heading tests there; a label's view in `notes_list_selection_test.dart`, in the `a label view` group among its heading tests. | One test in the screen test only: its fake answers every view with `archivedCount: 0` and no filter, so it cannot stand for a label's view, which the criteria name. |
| V4 | **No device check.** The heading is decided in the widget tree from the core's two counts; a widget test drives the real widget. | A run on the emulator: it shows nothing a widget test cannot, and costs a device slot the lead schedules. |
| V5 | **No `depends_on` on T061, either order.** The two tasks share files but no function (below). | Wait for T061: no shared code to wait for. |

No question carries a signal. The open question in the description is
closed there ("Decided"): the empty heading came in with the first list
and was kept by B102 only to stay in scope.

## Analysis

```yaml
main at 7a590648:
  mobile/lib/notes/list/notes_list_screen.dart:
    _NotesScrollView.build (1144-1197):
      slices cards into pinned, others, archived by the core's
        pinnedCount and archivedCount
      1151-1152: comment "An empty Others is still headed under Pinned
        alone, as in Notes."
      1153-1155: headsOthers = others.isNotEmpty
                     ? pinned.isNotEmpty || archived.isNotEmpty
                     : pinned.isNotEmpty && archived.isEmpty
      1173: if (headsOthers) const _SectionHeader('Others')
      1174-1182: the Others MasonrySection, built in every case
    _SectionHeader doc (1200-1202): "There is no Others header when it
      is the only section drawn: a header over the only section claims
      there is another."
  the false branch is the bug: no others, some pinned, none archived
    gives true, so Notes with every note pinned heads an empty Others,
    and so does a label's view with every note pinned and none archived
  mobile/doc/architecture/notes-list.md:392-397, under the trap heading
    "A section per masonry, an index space per section": "Others is
    headed over live unpinned cards when either of the other two is
    drawn, and - as in Notes - under a Pinned with nothing else, where
    it is empty"
  tests that pin the heading rule today:
    notes_list_screen_test.dart:
      310 Pinned and Others come from the core's count (1 of 3 pinned)
      326 a card the core counts under Others is drawn under Others
      344 and no header at all when nothing is pinned
    notes_list_selection_test.dart, group 'a label view' (1271):
      1280 draws Pinned, Others and Archive
      1299 with only live unpinned notes draws no heading
      1313 with pinned and archived notes and no others draws no Others
      1329 with every note archived draws only Archive
      1346 with live and archived notes heads both, and nothing Pinned
    none has every note pinned and none archived
  why the empty heading exists: 344a02b3 (F112) drew Others whenever
    Pinned was drawn, with no reason given; B102 (468176d1) wrote
    today's rule and its log says the false branch keeps Notes "as on
    main"
frontend (frozen reference): _sections heads Others only if others is
  not empty; F052's test "a list with everything pinned shows no
  others header"
```

## Implementation Strategy

Change `headsOthers` to the rule in V1. It reads: `Others` is headed
when it holds a card and another section is drawn. Every case the
B102 tests pin keeps its result; only "no others, some pinned, none
archived" changes, from headed to not.

The comment above `headsOthers` and `_SectionHeader`'s doc say the
rule and its two reasons: a header over the only section claims there
is another, and a header over an empty section claims notes that are
not there. Neither comment says what the code used to do.

In `notes-list.md`, the paragraph at 392-397 changes. The sentence
that goes is "`Others` is headed over live unpinned cards when either
of the other two is drawn, and — as in Notes — under a `Pinned` with
nothing else, where it is empty; a label view holding pinned and
archived notes and no others draws no `Others` at all." Its
replacement says: `Others` is headed when it holds a card and either
of the other two is drawn, so a view whose notes are all pinned, or
all pinned or archived, draws no `Others`. The paragraph's last
sentence gains the second reason above. The executor words it; no
"as before" or "no longer".

Shapes rejected: V1 and V2 above.

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _NotesScrollView.build: headsOthers and the comment above it
  _SectionHeader: its doc comment
mobile/test/notes/list/notes_list_screen_test.dart:
  one test beside 'and no header at all when nothing is pinned'
mobile/test/notes/list/notes_list_selection_test.dart:
  one test in group 'a label view', among the heading tests
  (1299-1360), not beside the batch tests that follow them
mobile/doc/architecture/notes-list.md:
  the heading paragraph at 392-397
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the two tests; see them fail on the unchanged code.
3. Change `headsOthers`, the comment above it, and `_SectionHeader`'s
   doc.
4. Rewrite the doc paragraph.
5. Format, analyze, test.

What each test must prove (the executor picks the setup and the
mutation that shows each one can fail):

- **Notes, every note pinned**: `Pinned` is drawn, `Others` is not,
  and each card is drawn once.
- **A label's view, every labelled note pinned, none archived**: no
  `Others` heading and `Pinned` over the cards, even while the account
  holds unpinned notes outside the label (the heading follows the
  view's counts, not the account's).
- **The cases B102 and F112 pinned keep their results**: the eight
  tests listed in the Analysis pass unchanged.

## Beside T061 and B126

```yaml
B127 touches:
  notes_list_screen.dart: _NotesScrollView.build (1151-1155),
    _SectionHeader doc (1200-1202)
  notes-list.md: one paragraph at 392-397, under "A section per
    masonry, an index space per section"
  notes_list_screen_test.dart: one new test near 344-351
  notes_list_selection_test.dart: one new test near 1313-1360
T061 touches (its plan):
  notes_list_screen.dart: _run (553-724) and the label sheet host
  notes-list.md: "A batch is one command per note, drained once" and
    the trash yaml (about 1022-1050)
  test fakes that answer per-note batch commands
B126 (held, after T061): _run, _archiveSelection, batch tests in
  notes_list_selection_test.dart
overlap: same files, no shared function or paragraph; hunks hundreds
  of lines apart. The one place a merge could touch both is
  notes_list_selection_test.dart, if T061 or B126 changes the `_Keep`
  or `_Note` constructors the new test calls; that is a rebase edit,
  not a conflict of behaviour.
```

## Boundaries

- **No batch or selection code**: `_run`, `_archiveSelection`,
  `NotesSelection`, `act_on_selection.dart`, the label sheet host. T061
  rewrites them now and B126 after it.
- **The `Pinned` and `Archive` heading rules stay**: each headed when
  it holds a card.
- **The `Others` `MasonrySection` is built in every case**, keyed
  `others` as now (V2). Drag reads each section's own layout, and the
  section list's shape is not this task's.
- **The trash view is untouched**: it draws one masonry with no
  headings and does not use `_NotesScrollView`.
- **No other paragraph of `notes-list.md`**, in particular not the
  batch section or the trash yaml T061 is rewriting.
- **No change to the existing heading tests' assertions.** If one
  fails, the rule is wrong, not the test.
- `frontend/` is read, never edited.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- `headsOthers` appears only in `_NotesScrollView.build`, and
  `_NotesScrollView` is built from one place in
  `notes_list_screen.dart`.
- The `_SectionHeader` in `notes_list_screen.dart` is private to that
  file; the ones in `settings_screen.dart` and `devices_screen.dart`
  are other classes and stay as they are.
- No test asserts an `Others` heading, or reads its position, in a
  view whose notes are all pinned. The pin-all batch test in
  `notes_list_selection_test.dart` (near 460-497) asserts only
  `Pinned`.
- `notes-list.md:392-397` is the only doc text that states when
  `Others` is headed.

## Risks

- A test elsewhere uses the `Others` heading as a position anchor with
  every note pinned. The grep at `7a590648` found none; the full
  `fvm flutter test` run is what would show one.
- T061 lands first and reshapes the `_Keep` fake. The label-view test
  then needs its setup adjusted on rebase; its claim does not change.
