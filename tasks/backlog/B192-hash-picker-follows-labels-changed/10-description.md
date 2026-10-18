# Let an open # picker show a label renamed or deleted elsewhere at once

# Abstract

With the # picker open in a note, a label renamed, deleted or added on
another device, or on the labels screen, does not change the picker's
suggestions until the person types the next letter. For example, after
"Work" is renamed "Workout" elsewhere the picker still offers "Work";
picking it labels the note correctly, but the row reads wrong.

# Context

Found in `B084`'s preparation, 2026-09-27 (its `30-plan.md`, Seams
and risks: "as today, the picker does not follow `LabelsChanged`").
`B084` is done: the picker asks the core's `LabelsMatching { query }`
each time the token under the caret changes.

```yaml
the person:
  types "#wo" in a note; on another device "Work" is renamed
  "Workout" and a pass pulls it; the picker still offers "Work" until
  they type again. Picking the stale row labels the note by the
  label's id, so nothing is lost; the row reads wrong. A label trashed
  elsewhere stays offered, and its pick is refused "label is gone"
mobile, at 488d77c4:
  mobile/lib/notes/editor/note_editor_screen.dart
    _askWhenTheTokenChanged (473-477): asks only when the token under
      the caret differs from the one last asked (_askedFor)
    _reaskForTheToken (624-628): forgets _askedFor and asks again;
      called only after a picker create and after the label sheet
  mobile/lib/notes/list/notes_list_screen.dart:216 is the one
    listener of CoreEvent_LabelsChanged in lib/; the editor has none
the core:
  LabelsChanged carries no payload: raised once per label command,
  pass step or flush where the label entries moved
  (core/doc/architecture/application-api.md, "LabelsChanged is a
  comparison, not a count of writes")
the old client (frontend/, read only):
  EditorSession watched the label index (labelService.watchIndex) and
  redrew the hashtag picker on each change, so this is a feature it
  had
```

Decided (defaults open to veto, `30-plan.md`): the screen hears
`LabelsChanged` and re-asks the token under the caret, through the
same path and the same "an older answer never draws over a newer"
rule as a keystroke; with no `#` under the caret it asks nothing but
forgets the token asked, so the next `#` opened asks afresh. Google
Keep's picker under a rename elsewhere was not checked on a device;
the old client is the reference.

# Goal

An open `#` picker shows the labels as they are now, without a
keystroke.

# Acceptance Criteria

- With a `#token` under the caret, in the body or a checklist item, a
  `LabelsChanged` draws the core's new answer for that token without a
  keystroke: a renamed label shows its new name (or leaves the rows
  when the name no longer matches), a trashed or deleted label leaves
  the rows, a new matching label joins them.
- The rows drawn after a `LabelsChanged` are never replaced by a
  late answer to an ask made before it.
- With no `#token` under the caret, a `LabelsChanged` asks the core
  nothing; the next `#token` under the caret is asked afresh, even
  one spelled as the token asked before.
- A `LabelsChanged` after the editor has closed asks nothing and
  throws nothing.
- `mobile/doc/architecture/editor.md` ("The `#` picker decides no
  name's sameness") says when the picker asks, `LabelsChanged`
  included.

# Evidence

- A widget test on the shared fake core per criterion, raising the
  event, each failing at 488d77c4
- `B084`'s `30-plan.md`, Seams and risks, V4
- `mobile/lib/notes/editor/note_editor_screen.dart:473-489` and
  `:619-628`; `mobile/lib/notes/list/notes_list_screen.dart:216`, at
  488d77c4
- `frontend/lib/notes/domain/editor_session.dart:59` and `:341`
- `F142`: the event
