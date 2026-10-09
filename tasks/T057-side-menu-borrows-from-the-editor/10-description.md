# Stop the side menu and the trash borrowing words from inside the editor

# Abstract

The notes list imports `say_why_disabled.dart`, a file inside the
editor's code, for two things that are not the editor's: the dialog the
side menu's `Help & feedback` answers with, and the sentence the trash
says when a delete forever is refused. The list's declared dependencies
were widened to allow that import, while the rule written below the
entry says the editor is reached through its screen and nothing under
it, so the architecture check passes with the rule broken. Both pieces
are said by more than one slice, which is what the `shared` slice holds.

# Context

Read on main at b2bd3f89. A slice is one directory of the app with a
`meta.yml` under `mobile/doc/slices/`; its `may_depend_on` names each
other slice it may import and, under `via`, the files it may import
from it. `cairn arch check` compares those entries with the imports.

```yaml
the imports, from the list into the editor's say_why_disabled.dart:
  mobile/lib/notes/list/widgets/notes_drawer.dart:6
    uses sayItIsNotBuiltYet (:251), the "This is not built yet." dialog
  mobile/lib/notes/list/trash_actions.dart:7-8
    show notDeletedOverAnUnreadChange (:114), a String constant
the widened entry:
  mobile/doc/slices/list/meta.yml:55   via say_why_disabled.dart
  mobile/doc/slices/list/meta.yml:59-60
    "the port is the screen and nothing under it", followed by the
    reasons for three more ports
the other users of the two pieces:
  sayItIsNotBuiltYet: editor/widgets/editor_bottom_bar.dart:199, :278
  notDeletedOverAnUnreadChange: say_why_disabled.dart:122-123 (the
    editor's own snackbar)
the slice they fit:
  mobile/doc/slices/shared/shared.md - "the sentences more than one
    slice says"; it reaches nothing, and every slice reaches it through
    mobile/lib/shared/**
```

The task was filed as a widget being borrowed. It is a dialog function
and a constant; `SayWhyDisabled`, the widget the file is named after,
is used by the editor alone.

Since filing, T063 (the `shared` slice, 2026-10-09) added two more
editor ports to the same entry: `confirm_trash.dart` and
`confirm_delete_forever.dart`, the questions the list and the editor
both ask. Its `shared.md` says a question's words stay with the slice
that asks it, and the files say they live in the editor because the
list already reaches the editor.

Removing the `via` entry makes the check fail on both imports: a probe
on a copy of the tree at b2bd3f89 reported one finding per file. The
check reads no import under `mobile/test/`; T110 is that gap.

# Open questions

- Does this task also move the two questions out of the editor, so the
  list reaches the editor through its screen alone? Recommended: no.
  They were placed by T063 a day before this preparation, with the
  reason written in the slice files; this task corrects the rule's
  wording to name them instead. The plan is written on that answer.

# Goal

The list imports nothing from the editor but the screen and the two
questions, and the list's slice file says exactly that.

# Acceptance Criteria

- `sayItIsNotBuiltYet` and `notDeletedOverAnUnreadChange` live under
  `mobile/lib/shared/`, and the list and the editor both reach them
  there.
- `mobile/doc/slices/list/meta.yml` names no `say_why_disabled.dart`,
  and its reason for the editor edge names every file the edge allows.
- An import of `say_why_disabled.dart` from `mobile/lib/notes/list/`
  is a finding of `cairn arch check`, and the check on the tree has no
  finding.
- `Help & feedback` in the side menu and the editor's not-built
  controls still answer with the dialog, and the trash and the editor
  still say the unread-change sentence, word for word.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — the editor's `say_why_disabled` is reached across
  slices
- `mobile/lib/notes/list/widgets/notes_drawer.dart:6`,
  `mobile/lib/notes/list/trash_actions.dart:7-8`
- `mobile/doc/slices/list/meta.yml:52-68`
- `mobile/doc/slices/shared/shared.md`
