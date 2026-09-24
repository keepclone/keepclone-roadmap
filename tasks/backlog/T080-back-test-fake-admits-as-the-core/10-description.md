# Let the list's back test fake admit a labelled note to Notes, as the core does

# Abstract

The back tests' fake core decides which notes each filter admits, and
for Notes it admits only notes with no label. The core admits every
live, unarchived note to Notes, labelled or not. The tests pass today,
but against a Notes that holds fewer notes than the device's would.

# Context

Found in `F149`'s review, 2026-09-24/25.

```yaml
mobile, at 0cddf6b:
  test/notes/list/notes_list_back_test.dart:
    37-45 _Keep: 'in notes', 'in archive' (archived), 'at work'
      (labelId l-work); "Which notes a filter admits is this fake's,
      standing in for the core's"
    56-65 _in(filter):
      ViewFilter_Notes() => !note.archived && note.labelId == null,
                                             ^^^^^^^^^^^^^^^^^^^^^ not the core's
      ViewFilter_Label(:labelId) => note.labelId == labelId  (archived
        included, as the core)
    239-247 _checkShowsNotes: 'in notes' shown, filter is notes()
core, at 0cddf6b:
  core/crates/keepclone-core/src/application/views.rs:141-152 admits:
    ViewFilter::Notes => live && !standing.archived   (148)
    ViewFilter::Label { .. } => live                  (149)
```

Nothing fails today: the checks look for `in notes`, which has no
label, and the filter sent. The fault is a fake that misstates the
core, the same kind `T079` holds for the editor fakes' carets; `T079`
is scoped to carets in three editor fakes, so this is its own small
task rather than a widening.

# Goal

The back tests' fake admits to Notes what the core admits.

# Acceptance Criteria

- `_Keep._in` admits a live, unarchived labelled note to Notes.
- The other list-test fakes that decide admission by filter are swept
  for the same rule; each found is corrected here or named in the
  result.
- Every test in the file still passes, or one that turns red is a
  finding filed, not a test bent to pass.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `F149`'s review, 2026-09-24/25.
- `mobile/test/notes/list/notes_list_back_test.dart:37-65` (at 0cddf6b)
- `core/crates/keepclone-core/src/application/views.rs:141-152`
