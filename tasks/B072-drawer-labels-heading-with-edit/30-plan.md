# B072 — plan

## Analysis (main 72033c8)

- `notes_drawer.dart:125-149`: Notes, divider, one `_DestinationTile`
  per untrashed label, the "could not be read" row, then `Labels` and
  `Create new label` as `_ScreenTile`s. `onLabels` is wired in
  `notes_list_screen.dart:740` to `_theLabels(LabelsScreen.edit(...))`,
  which re-reads `Labels` on return.
- The old client: `app_drawer.dart:59` puts `_LabelsHeader` right
  after the divider, unconditionally; `:130-159` draws it.
- F121 (review) edits the same file: the class comment's first
  paragraph (`:60-63`), an `onSettings` parameter and the Settings
  tile. This task's comment edit (`:65-67`) is adjacent: on rebase keep
  both. F119 does not touch the drawer.

## Strategy — open to veto

| Fork | Default | Alternative |
| --- | --- | --- |
| Where the heading sits | after the divider, above the label rows (the old client, Keep) | where the tile is now, below them |
| With no labels | shown, with Create new label under it (the old client, `:59` unconditional) | hidden when there are none — Keep's drawer may show only Create new label then; to confirm on the phone |
| What Edit opens | F120's `LabelsScreen.edit` through the existing `onLabels` and `_theLabels` (re-read on return) | a new callback — nothing gained |
| Its name to a screen reader | the heading is a semantics header; the button's label is `Edit labels`, its text `Edit` | bare `Edit`, which says nothing out of context |

The drawer all three tasks leave is drawn in B071's plan (SC).

## Checklist and files

1. `notes_drawer.dart`: a private `_LabelsHeading` (title in
   `titleSmall`, `TextButton` `Edit` that closes the drawer, then calls
   `onLabels`) above the label rows; the `Labels` `_ScreenTile` goes;
   the class comment says Edit and Create new label push the labels
   screen.
2. Tests: `notes_drawer_test.dart` (below) and the list tests that tap
   `Labels` (`notes_list_screen_test.dart:376`, `:404`) tap `Edit`.
3. Docs that name the drawer's `Labels` entry say its heading's Edit:
   `mobile/doc/architecture/notes-list.md` ("What is reserved"),
   `mobile/doc/architecture/labels.md:5`,
   `mobile/doc/slices/list/meta.yml:47` (the `why`, no edge change),
   `mobile/doc/slices/labels/labels.md:3`, and the doc comment on
   `LabelsScreen.edit` (`labels_screen.dart:29`, the comment only).

## Load-bearing tests (each seen red first; the mutation to repeat)

- "Labels heads the label rows and is no tile": the heading is above
  the first label row and no `ListTile` says `Labels` — put the
  `_ScreenTile` back.
- "Edit closes the drawer and asks for the labels screen" (the loop's
  `Labels` entry becomes `Edit`) — drop the drawer's `pop` from Edit.
- "the heading shows with no labels, and when they could not be read"
  — wrap the heading in `if (labels.isNotEmpty)`.
- list: "Edit lands on an idle labels screen" and the rename-on-return
  test, through `Edit` — unchanged claims.

## Boundaries

- `notes_drawer.dart`, its test, the two list tests named, and the doc
  lines named; in `labels_screen.dart` one doc comment and no code.
- The drawer's other tiles, their order and `onLabels`'s wiring stay;
  the label rows still drop a `trashed` label and keep `Labels`' order.
- Nothing in the editor, settings, core or `frontend/`; the slice
  registry's edges do not change.

## Definition of done

```sh
cd mobile && fvm dart format .      # no changes
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test       # all green
grep -c "_LabelsHeading" mobile/lib/notes/list/widgets/notes_drawer.dart   # >= 2
grep -n "label: 'Labels'" mobile/lib/notes/list/widgets/notes_drawer.dart  # nothing
grep -rn "drawer's \`Labels\`" mobile/doc mobile/lib  # nothing
```

## Risks

- Lands first of B072 → B073 → B071; its only overlap is F121's comment
  paragraph beside its own. A long label list pushes the heading's
  button off the first screen of the drawer, as in Keep: accepted.
