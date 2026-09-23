# B073 — result

## Commit

```text
fix(labels): go back to the notes when the label on view is deleted

Deleting the label a view showed, to the trash or for good, left the
list on that label's empty view under a stale title; the old client
went back to the notes. The Labels answer the list already reads
decides it by id: absent or trashed sends the view to Notes, without
a word, on return from the labels screen or, for another device's
delete, when the drawer next opens.

Closes B073
```

Committed on the task branch as one commit on top of 2bf9507.

## Summary

Each `Labels` read looks up the label destination on view by its id.
If the id is missing from the answer, or the label carries `trashed`,
the list switches to `Notes` through `_show`: the title, the view under
the notes filter and the drawer's mark all follow. Nothing is said. If
the label is still there, only its title changes, as before. No new read
of `Labels` was added. The three moments stay as they were: start, the
drawer opening, and return from the labels screen. No name is compared.

## Changes

- `mobile/lib/notes/list/notes_list_screen.dart` — `_readLabels` goes
  home when `_kept` answers null. `_kept` replaces `_renamed`: it
  returns the retitled destination, or null when the label is gone.
- `mobile/lib/notes/list/notes_destination.dart` — the `emptySentence`
  comment no longer says a gone label is drawn empty.
- `mobile/test/notes/list/notes_list_screen_test.dart` — the fake
  answers `TrashLabel` / `PurgeLabel`, and four new tests are added.
- `mobile/doc/architecture/notes-list.md` ("One screen, several
  destinations") and `mobile/doc/architecture/labels.md` ("Deleting a
  label", last paragraph) — both say the list goes home, and when.

## Tests

- New tests, each red under its mutation (see the log):
  - trashing the label on view sends the list home on return
  - deleting it for good does the same
  - deleting another label leaves the view where it is
  - a label trashed elsewhere sends its view home when the drawer opens
- "a label renamed there is the title on return" stays green.
- Gate results:
  - `fvm dart format .`: 0 changed
  - `fvm flutter analyze`: No issues found
  - `fvm flutter test`: +1002, all passed
  - the gate grep: no hits
- Not checked by hand on a device.

## Documentation

Only the two paragraphs the plan names and the destination comment were
changed. ADR-0018 is untouched: the change follows it (labels are
matched by id), and it records nothing about the list.

## Follow-up

- Core task candidate, from the plan and not filed: a payload-free
  `CoreEvent.labelsChanged`. With it, another device's delete would send
  the view home the moment it is pulled, instead of at the next drawer
  open.
