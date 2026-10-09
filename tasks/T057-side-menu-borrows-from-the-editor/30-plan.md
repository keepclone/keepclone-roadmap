# Plan: T057

The description's Context says what the code does at b2bd3f89, file by
file. Read it first.

## Open to veto

Defaults taken while preparing under a lead. Each is open to veto.

| # | Default | Rejected alternative |
| --- | --- | --- |
| 1 | **Signal.** The two questions (`confirm_trash.dart`, `confirm_delete_forever.dart`) stay in the editor; the list's editor entry keeps three ports: the screen and the two questions | Move them to `shared` too, so the screen is the one port: overrides T063's written rule that a question's words stay with the slice that asks it (Phase 4 is the cost) |
| 2 | Both pieces go to the `shared` slice | A copy in the list: the same words spelled twice, which T063 just removed |
| 3 | `sayItIsNotBuiltYet` moves, unchanged, to a new `mobile/lib/shared/not_built_yet.dart` | Into `shared_words.dart`: that file holds only `const` strings and imports nothing |
| 4 | `notDeletedOverAnUnreadChange` moves, unchanged, to `mobile/lib/shared/shared_words.dart` | A file of its own: one constant |
| 5 | Names, words and dialog stay exactly as they are | Rename on the move: one concept keeps one name |
| 6 | Title changed from "a widget" to "words": it is a dialog and a sentence | Keep the old title |
| 7 | The check's failure on the old import is shown by a probe the executor reverts, not by a committed test | A cairn test: the check is cairn's, and cairn already tests a missing `via` |
| 8 | Test imports are left to T110 | Teach the check to read `mobile/test/` here: cairn's change, and T110's scope |

## Boundaries

- Do not touch `SayWhyDisabled` or any other function in
  `say_why_disabled.dart`, and do not rename the file: B200, B201 and
  B208 point into it.
- Do not touch `confirm_trash.dart`, `confirm_delete_forever.dart` or
  their callers (row 1).
- No change to the drawer's tiles, the trash's refusal handling or any
  sentence's words; `trash_view_test.dart` and
  `note_editor_screen_test.dart` pin them.
- `mobile/lib/shared/` imports nothing of the app (`may_depend_on: []`).
- No change to `mobile/doc/slices/app/meta.yml`: its one port is true.
- Nothing under `frontend/`.

## Definition of done

Product checks, from the repository root:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree at b2bd3f89, to check before the first edit:

- `say_why_disabled.dart` is imported from the list only at
  `notes_drawer.dart:6` and `trash_actions.dart:7`, and from no test.
- `sayItIsNotBuiltYet` is called only at `notes_drawer.dart:251` and
  `editor_bottom_bar.dart:199` and `:278`.
- `notDeletedOverAnUnreadChange` is read only in
  `say_why_disabled.dart` and at `trash_actions.dart:114`.
- The editor's `may_depend_on` already has `shared` through
  `mobile/lib/shared/**`, and the list's too.
- Nothing tests the drawer's `Help & feedback` tile today.

## Phase 1: move the two pieces

- New `mobile/lib/shared/not_built_yet.dart` with `sayItIsNotBuiltYet`,
  its doc comment carried over.
- `notDeletedOverAnUnreadChange` into `shared_words.dart`, its doc
  comment carried over.
- `say_why_disabled.dart` keeps the rest; its doc references to the
  constant still resolve through its `shared_words.dart` import.
- Repoint the imports in `notes_drawer.dart`, `trash_actions.dart` and
  `editor_bottom_bar.dart`.

## Phase 2: the slice files and their pages

- `mobile/doc/slices/list/meta.yml`: drop the `say_why_disabled.dart`
  `via`; rewrite the editor `why` so it names the screen and the two
  questions as the ports, without "nothing under it" and without the
  drawer's sentence.
- `mobile/doc/slices/list/list.md` (Its edges): it says `editor` is
  reached through one screen; say the screen and the two questions.
  Name the not-built dialog under `shared`.
- `mobile/doc/slices/shared/shared.md`: add `not_built_yet.dart` to the
  file list; add the unread-change sentence to `shared_words.dart`'s
  line.
- `mobile/doc/slices/editor/editor.md`: name the not-built dialog in
  its `shared` paragraph, beside the one question and the panel.

## Phase 3: tests

Claims to prove; the executor picks the mutation that breaks each:

- `mobile/test/shared/not_built_yet_test.dart`: the dialog is titled
  with what was tapped, says "This is not built yet.", and OK closes
  it.
- `mobile/test/notes/list/notes_drawer_test.dart`: `Help & feedback`
  closes the drawer and the dialog is shown over the list.
- The check: with the old `via` gone, putting the old import back in a
  file under `mobile/lib/notes/list/` is a finding of `cairn arch
  check`. A probe, reverted; its command and output go in the result.
- The existing tests of the unread-change sentence in
  `trash_view_test.dart` and `note_editor_screen_test.dart` pass
  unchanged.

## Phase 4: only if row 1 is vetoed

Move both questions to `mobile/lib/shared/`, drop their two `via`
entries, and rewrite `shared.md`'s rule that a question's words stay
with the slice that asks it, with T063's reason for it. The editor's
`why` then says "the screen and nothing under it" and is true.

## Risks

- A doc comment's `[name]` reference stops resolving after the move:
  `comment_references` is not among the lints `fvm flutter analyze`
  runs here; read the moved comments.
- B200, B201 and B208 cite line ranges in `say_why_disabled.dart` that
  shift. Name it under "Noticed" in the result; do not edit those
  tasks.
