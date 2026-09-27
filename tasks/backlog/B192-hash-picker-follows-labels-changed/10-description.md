# Let an open # picker show a label renamed or deleted elsewhere at once

# Abstract

With a `#` open in a note, a label renamed, deleted or made on
another device (or on the labels screen of this one) does not change
the picker's rows: it reads the labels once per open note. After
`B084` it reads them on every keystroke, so the rows are stale until
the next one. The core already raises `LabelsChanged`; the picker
does not listen.

# Context

Found in `B084`'s preparation, 2026-09-27 (its `30-plan.md`, Seams
and risks: "A label renamed on another device while a `#` is open
shows on the next keystroke's answer, not at once; as today, the
picker does not follow `LabelsChanged`").

```yaml
the person:
  types "#wo" in a note; on another device "Work" is renamed "Job"
  and a pass pulls it; the picker still offers "Work" until they type
  again (after B084) or reopen the note (today). Picking the stale
  row labels the note with the label by id, so nothing is lost; the
  row reads wrong
mobile, at 5bd312a6:
  mobile/lib/notes/editor/note_editor_screen.dart
    _bodyChanged (342-349): the labels are read the first time a #
      opens, then kept (_labelsOnFile) for the open note
    _rereadLabels (485-489): read again only after the label sheet
      makes a label
  mobile/lib/notes/list/notes_list_screen.dart:201 is the one
    listener of CoreEvent_LabelsChanged (F142); the editor has none
after B084 (ready): LabelsMatching { query } is asked per keystroke,
  with the previous rows kept while an answer is out (its V4)
```

## Open questions

- The shape follows `B084`'s: re-ask the current token's
  `LabelsMatching` on `LabelsChanged` while a `#` is open, with
  `B084`'s rule that an older answer never draws over a newer.
- How Keep's label picker behaves under a rename elsewhere was not
  checked.

# Goal

An open `#` picker shows the labels as they are now, without a
keystroke.

# Acceptance Criteria

- With a `#token` open, a `LabelsChanged` asks for the token's
  matches again and draws the answer; a rename shows the new name, a
  deleted label leaves the rows, a new matching label joins them.
- No `#` open: a `LabelsChanged` asks nothing.
- A widget test on the fakes drives each of those three by raising
  the event, and fails at the base.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `B084`'s `30-plan.md`, Seams and risks, V4
- `mobile/lib/notes/editor/note_editor_screen.dart:338-358` and
  `:482-489`; `mobile/lib/notes/list/notes_list_screen.dart:201`, at
  5bd312a6
- `F142`: the event
