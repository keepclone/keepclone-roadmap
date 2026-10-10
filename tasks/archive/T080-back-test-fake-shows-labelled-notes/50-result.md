# Result — T080

## Commit

```text
test(notes): let the list tests' fakes show each view what the core does

The five list-test fakes that decide which notes a view holds each
misstated the core somewhere. The back tests' Notes held only notes
with no label, so a check that Notes shows a labelled note could not
be written. Trash held nothing in three fakes that trash notes; a
label's view dropped archived notes in the drag fake; the trash view
fake's Archive and label views held every live note. Each now admits,
orders and counts as the core's views.rs does, and the back tests'
Notes check expects the labelled note as well.

Closes T080
```

## Summary

Test files only, under `mobile/test/notes/list/`. Each fake's `_in`
now answers every filter by the core's `admits`
(`core/crates/keepclone-core/src/application/views.rs:263-277`); the
drag and selection fakes share one `_leads` / `_last` pair, as the core
uses one `leads` / `in_the_archive_section` (386-397) for both the
order and the counts (160-181). The back tests' `_checkShowsNotes` also
expects `at work`, which is what lets the correction be seen to fail.

Steps the lead's brief took over: `roady task start` and
`roady task review` were not run (the lead runs status commands); the
commit was made on the task branch by this session, with the lead's
permission; the store's files are left for the lead to commit.

## Acceptance Criteria

```yaml
- criterion: the back fake admits a live unarchived labelled note to
    Notes, and the Notes check expects it
  evidence: notes_list_back_test.dart passes, 18 of 18, in the full run
  can_fail: yes — with the old rule (!archived && labelId == null) put
    back and the new expectation kept, 6 of 18 fail, exactly the six
    tests that end on _checkShowsNotes (the three "from X shows Notes",
    and the drawer, Archive-selection and label-selection "next one
    shows Notes"). Each failing line:
      Expected: exactly one matching candidate
        Actual: _TextWidgetFinder:<Found 0 widgets with text "at work": []>
  verdict: met
- criterion: every list fake answers each filter as admits does, with
    counts that follow from what the view holds
  evidence: the table below, each row read against views.rs at adbb5139
  can_fail: only by reading — V7 adds no test that opens a view only to
    exercise a corrected branch, so Trash in drag, selection and new
    note, and Archive or a label in trash view, are opened by no test
  verdict: met
- criterion: every test in the touched files still passes, or a red one
    is filed
  evidence: the full run, below; no test turned red, so nothing filed
  verdict: met
- criterion: analyze and test clean
  evidence: fvm flutter analyze "No issues found!"; fvm flutter test
    below
  verdict: met
```

## Per fake and filter

Rules from `views.rs`: `admits` 263-277 (Notes 270, Label 271 plus
`carries` 282, Archive 272, Trash 273); `leads` 386 and
`in_the_archive_section` 395, which drive `pinned_count` 160 and
`archived_count` 172.

| Fake | Filter | Before | After | Follows |
|---|---|---|---|---|
| back | Notes | unarchived, unlabelled | unarchived | 270 |
| back | Archive, Label, Trash | unchanged | unchanged (no trashed note) | 271-273 |
| drag | Notes, Archive | live, (un)archived | unchanged | 270, 272 |
| drag | Label | live, unarchived, label | live, label; archived last | 271, 395 |
| drag | Trash | nothing | trashed | 273 |
| drag | pinned count | every pinned note held | leading pinned, not in Trash, not archived in a label view | 160, 386 |
| drag | archived count | 0 | archived notes in a label view | 172, 395 |
| drag | order | pinned first | pinned first except in Trash; label view's archived last | 386, 395 |
| selection | Notes, Archive, Label | unchanged | unchanged | 270-272 |
| selection | Trash | nothing | trashed | 273 |
| selection | pinned count | stopped at an archived note in a label view | also 0 in Trash | 160, 386 |
| selection | order | pinned first | pinned first except in Trash | 386 |
| new note | Notes, Label | live (label: carrying Work) | unchanged | 270-271 |
| new note | Archive | nothing | unchanged (never archived) | 272 |
| new note | Trash | nothing | the note once trashed | 273 |
| new note | counts | 0, 0 | unchanged (one unpinned, unarchived note) | 160, 172 |
| trash view | Notes, Trash | live, trashed | unchanged | 270, 273 |
| trash view | Archive, Label | every live note | nothing (no note archived; `Labels` answers none) | 271-272 |
| trash view | pinned count | the `pinnedCount` setting, every view | the setting in a trash view, 0 elsewhere | 160 |

The seven-day trash window is not modelled (V6): a fake's trashed note
is in Trash.

## Changes

```yaml
mobile/test/notes/list/notes_list_back_test.dart:
  _Keep doc says where each note stands; _in's Notes is !archived;
  _checkShowsNotes and its doc expect 'at work' as well
mobile/test/notes/list/notes_list_drag_test.dart:
  _in per filter, with _leads and _last; _count from them; _Keep doc
mobile/test/notes/list/notes_list_selection_test.dart:
  _in per filter, with _leads and _last; _count from them; _Keep doc
mobile/test/notes/list/notes_list_new_note_test.dart:
  _in's Trash holds the trashed note; _Keep doc
mobile/test/notes/list/trash_view_test.dart:
  _in per filter; the pinnedCount setting answers a trash view only;
  _Trash doc and the setting's doc
```

## Tests

```yaml
fvm dart format .:      0 changed
fvm flutter analyze:    No issues found!
fvm flutter test:       +2245: All tests passed! (no test added or
                        removed)
red run (old Notes rule, new expectation):
  fvm flutter test test/notes/list/notes_list_back_test.dart
  +12 -6, Some tests failed.
```

No device, no core build, no stack: the plan names none.

## Documentation

Only the doc comments over the fakes changed. Nothing under
`mobile/doc/`, `doc/` or `core/` (Boundaries).

## Follow-up

None.

## Noticed

- Two small steps past the plan's letter, both inside `_in` / `_count`:
  the drag and selection fakes no longer put pinned notes first in
  Trash, so the order agrees with the 0 pinned count, as the core's
  one `leads` rule makes them agree; and the trash view fake's
  `pinnedCount` setting answers only a trash view, so Notes there no
  longer claims a pinned note it does not hold.

Accepted tip after the lead's rebase onto `052267e9`: `6271aaa7` (the reviewed
change, unchanged in content).
