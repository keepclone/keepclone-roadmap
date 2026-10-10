# Plan — T080: the list tests' fakes admit what the core admits

Read at main `adbb5139`. Test files only; no `lib/` and no core change.

## Open to veto

| # | Default taken | Rejected alternative, and why |
|---|---|---|
| V1 | **The back fake's Notes is the core's rule**: `!note.archived`. The fake holds no trashed note, so "live" adds nothing there. | Keep `labelId == null` and call the view "unlabelled notes" in the doc: the fake would still misstate the core it stands in for. |
| V2 | **`_checkShowsNotes` also expects `at work`**, and `_Keep`'s doc says the labelled note stands in Notes and in Work's view. | Change the fake only: putting the old rule back would turn nothing red, so the first criterion would have no evidence that can fail. |
| V3 | **The sweep corrects every filter branch of every list fake** that decides admission (drag, selection, new note, trash view), not only the Notes rule. | Correct Notes only and name the rest in the result: five known misstatements of the same kind stay in files this task already reads, each a few lines; "fold in small findings" says fix them here. |
| V4 | **The counts follow admission, as the core derives them**: `pinnedCount` is 0 in Trash; in a label's view archived notes come last, are not counted as pinned, and are `archivedCount` (the selection fake's `_count` already does this). The order inside a view is otherwise left as each fake has it. | Admission only: a label view holding archived notes with no Archive section, or a Trash with a Pinned section, misstates the core another way. Model the core's sorts too (the trash by when a note was trashed): no test reads them. |
| V5 | **The trash view fake's Archive and Label views hold no note**: none of its notes is archived and its `Labels` answers none. Trash and Notes keep today's rule. | Read label names off its cards: the core admits by label id, and the names there exist only to draw chips. |
| V6 | **The trash's seven days are not modelled**: a fake's trashed note is in Trash. | Give the fakes a trashed instant: no test here reaches the window; `trash_view_test.dart` already tests the screen's side of it. |
| V7 | **No new test opens a view only to exercise a corrected branch** (Trash in drag, selection, new note; Archive or Label in trash view). | One test per branch: it would test the fake, not the screen. |
| V8 | **Each fake keeps its own `_in`.** | One shared admission helper in `test/support/`: `mobile/CLAUDE.md` keeps fakes in their test file, the core's seam excepted; five fakes over different note shapes would need a shared note type too. |
| V9 | **No `depends_on`; T080 lands before or after `T061`.** The files both touch are named under Files to Modify; the parts differ. | Depend on `T061`: holds a test task behind a core change for a rebase of a few lines. |

No question here carries a signal: test files only, nothing shipped, no
ADR touched.

## Analysis

```yaml
core, the rule (core/crates/keepclone-core/src/application/views.rs):
  263-277 admits: Notes live && !archived; Label live (and `carries`,
          282ff: the note carries the label or an alias of it);
          Archive live && archived; Trash trashed within the window
  386-397 leads, in_the_archive_section: Pinned is never drawn in Trash;
          a label's view puts archived notes last, in an Archive section,
          and a pinned archived note stands there, not in Pinned
  141-181 pinned_count, archived_count: derived from the two above
fakes (mobile/test/notes/list/):
  notes_list_back_test.dart:
    37-46   _Keep's doc and _notes: 'in notes', 'in archive',
            'at work' (l-work)
    57-66   _in: Notes => !archived && labelId == null   <- the fault
    88-92   ViewCount: pinned 0, archived 0 (no pinned or archived
            labelled note, so true after the change)
    238-247 _checkShowsNotes: title, plus, 'in notes', filter, drawer mark
    cards carry `labels: const []`, so 'Work' is drawn only in the
    drawer and the bar
  notes_list_drag_test.dart:
    41-48   doc: "A core small enough to read, as
            notes_list_selection_test.dart has it"
    72-87   _in: Label => !archived && labelId ==; Trash => false under
            !trashed
    121-128 _count: pinned = every pinned note held; archived 0
    888-902 the one label-view test: three unarchived labelled notes
  notes_list_selection_test.dart:
    78-95   _in: label views sectioned (archived last); Trash => false
            under !trashed
    160-171 _count: pinned stops at an archived note in a label view;
            archivedCount in a label view; nothing says Trash is 0
  notes_list_new_note_test.dart:
    68-85   _in: `_created && !_trashed && switch`; Trash => false
    108-112 ViewCount: pinned 0, archived 0 (one unpinned, unarchived
            note: true in every view)
  trash_view_test.dart:
    65-66   doc: "Which notes the Trash filter admits is this fake's"
    101-104 _in: Trash ? trashed : !trashed, so Archive and Label hold
            every live note
    149     Labels answers []
views each file opens (grep of the drawer taps):
  back: Notes, Archive, Trash, Work      drag: Notes, Archive, Work
  selection: Notes, Archive, Work        new note: Notes, Work
  trash view: Notes, Trash
```

## Implementation Strategy

```text
OD  one fake after the change (selection's shape; the others alike)
_in(filter):
  Notes   -> !trashed && !archived
  Archive -> !trashed && archived
  Label   -> !trashed && labelId == id        archived last
  Trash   -> trashed
_count(view):
  pinned   = leading pinned, not in Trash, not archived in a label view
  archived = archived held, in a label view only
```

- Back fake: V1 and V2; the doc over `_Keep` says where each note
  stands.
- Drag fake: Label admits archived notes and sections them last;
  Trash admits trashed notes; `_count` as the selection fake's, with
  Trash answering 0 pinned. The doc's "as the selection test has it"
  becomes true.
- Selection fake: Trash admits trashed notes; `_count` answers 0 pinned
  in Trash.
- New note fake: Trash admits the note once trashed; Notes and Work
  stop admitting it then, as today.
- Trash view fake: V5; the doc says which views this core can answer.
- Keep each `_in` a single switch per filter where that reads more
  plainly than today's shared `!trashed` guard; the executor picks the
  shape.

## Files to Modify

```yaml
mobile/test/notes/list/notes_list_back_test.dart:
  _Keep doc, _in, _checkShowsNotes and its doc
mobile/test/notes/list/notes_list_drag_test.dart:      _in, _count
mobile/test/notes/list/notes_list_selection_test.dart: _in, _count
mobile/test/notes/list/notes_list_new_note_test.dart:  _in
mobile/test/notes/list/trash_view_test.dart:           _Trash doc, _in
```

Overlap with tasks on the same files:

```yaml
T061 (executing): "mobile/test/** that answer per-note batch
  commands: answer the batch" -> selection_test (the SetPinned,
  SetArchived, SetColour, Trash, Restore arms) and trash_view_test
  (DeleteForever per note -> EmptyTrash). T080 changes _in and _count,
  not those arms. back, drag and new note answer no batch command.
T083 (backlog): changes the `Command_Note` arms of back_test (87) and
  new_note_test (97), among many; T080 does not touch them.
T082 (prepared): open_note_editor_test.dart only; no overlap.
```

## Task Checklist

1. Check the assumptions below against the tree; if `T061` has landed,
   find `_in` and `_count` again in the two files it changed.
2. Back fake and `_checkShowsNotes` (V1, V2). Confirm the claim below
   can fail: with the old Notes rule back, the back tests that end on
   Notes are red.
3. Drag, selection, new note and trash view fakes (V3-V5).
4. Run the product checks. A test that turns red is filed with
   `--milestone none` and named in the result (third criterion), not
   bent.
5. In the result, a table per fake and per filter: the rule before, the
   rule after, and the line of `views.rs` it follows.

Claims the tests must prove (the executor picks how):

```yaml
- Notes, after every back that lands there, holds the labelled note as
  well as the unlabelled one; with the old rule the back tests that end
  on Notes fail
- every existing test in the five files passes under fakes that admit
  what the core admits
```

## Boundaries

- **Nothing under `mobile/lib/`, `core/` or `mobile/doc/` changes.** The
  screen decides nothing about admission; a fake that misstated it hid
  no screen bug that this task fixes.
- **Only `_in`, `_count` (or the `ViewCount` answer), the docs over
  them, and `_checkShowsNotes` change** in the five files. The command
  answers stay as they are: the write arms are `T061`'s, the `Note`,
  `Trash` and `Restore` arms `T083`'s.
- **No test's notes, actions or assertions change to keep it green**,
  `_checkShowsNotes`'s added expectation aside.
- **`test/support/` is not touched** (`fake_core_client.dart`,
  `withholding_core.dart`, `golden_path.dart`): no fake there decides
  admission.
- **No other test file**: `notes_list_screen_test.dart`,
  `open_notes_view_test.dart`, `notes_drawer_test.dart`,
  `notes_list_label_test.dart`, `notes_list_pictures_test.dart` name a
  filter only to check what the screen sent.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree at `adbb5139`, checked before the first edit:

- Under `mobile/test/` and `mobile/tool/`, only the five files above
  decide which notes a view holds by its filter (a grep for
  `ViewFilter_` and `is ViewFilter_` finds them and nothing else that
  admits).
- No test in the drag, selection or new note file opens Trash; no test
  in the trash view file opens Archive or a label's view.
- No drag test holds an archived labelled note.
- The back fake's cards carry no label chip, so `at work` is drawn once
  in Notes and `Work` only in the drawer and the bar.

## Risks

- A test relied on a misstated rule, for instance a finder that expects
  one card where Notes now draws two. The test run shows it; it is filed,
  not bent.
- A corrected branch no test opens is wrong in a way nothing shows. Only
  the result's table, read against `views.rs`, catches it.
- `T061` executing at the same time edits the same two files; a rebase
  conflict in selection or trash view is the sign, resolved by keeping
  both changes.
