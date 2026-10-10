# Let the list tests' fakes show each view the notes the real core shows

# Abstract

The notes list's back-button tests use a fake core that decides which
notes each view shows, and its Notes shows only notes with no label. The
real core shows every live, unarchived note in Notes, labelled or not.
The tests pass today, but against a Notes that holds fewer notes than
the device's, so a test that tells Notes from a label's view by a
labelled note would pass for the wrong reason.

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

## The sweep, at adbb5139

The core's rule is `admits` in `application/views.rs:263-277`; a
label's view also needs the note to carry the label (`carries`), and
puts its archived notes last, in an Archive section
(`in_the_archive_section`, `leads`: 386-397). The list-test fakes that
decide which notes a view holds, and where each differs from it:

```yaml
notes_list_back_test.dart _Keep._in (57-66):
  Notes: unlabelled only                      the fault above
notes_list_drag_test.dart _Keep._in (72-87), _count (121-128):
  Label: unarchived only                      core: archived too, last
  Trash: nothing, though notes are trashed    core: the trashed notes
notes_list_selection_test.dart _Keep._in (78-95), _count (160-171):
  Trash: nothing, though notes are trashed    core: the trashed notes
notes_list_new_note_test.dart _Keep._in (68-85):
  Trash: nothing after the note is trashed    core: the trashed note
trash_view_test.dart _Trash._in (101-104):
  Archive, Label: every live note             core: archived ones, or
                                              ones carrying the label
```

No test opens a view where those last four differ today, so each is
the same latent fault as the first.

Decided (preparation, under the lead; `30-plan.md` lists each as open
to veto): every one of these is corrected here, with the counts the
core derives from what a view holds; the back tests' Notes check also
expects the labelled note, so the correction can be seen to fail.

# Goal

Every list-test fake that decides which notes a view holds admits what
the core admits.

# Acceptance Criteria

- The back tests' fake admits a live, unarchived labelled note to
  Notes, and the back tests' check of Notes expects it there.
- Every list-test fake that decides which notes a view holds answers
  each filter as the core's `admits` does: Notes the live unarchived
  notes; Archive the live archived ones; a label's view the live notes
  carrying the label, archived ones included and last; Trash the
  trashed ones. The pinned and archived counts each fake answers follow
  from what the view holds, as the core's do.
- Every test in the touched files still passes, or one that turns red
  is a finding filed, not a test bent to pass.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `F149`'s review, 2026-09-24/25.
- `mobile/test/notes/list/notes_list_back_test.dart:37-65` (at 0cddf6b)
- `core/crates/keepclone-core/src/application/views.rs:141-152` (at
  0cddf6b); `263-277`, `386-397` at adbb5139
- The sweep above, at adbb5139 (preparation, 2026-10-10)
