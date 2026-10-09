# T063 result

## Commit

Committed on `refactor/T063-write-repeated-dialogs-and-sentences-once`
as `1c6f8629`, cut from `3d04d23a` (main):
`refactor(mobile): ask, show a failed read and say shared sentences once`,
with the footer `Closes T063`.

Steps the lead's brief took over from the skill:

- Status changes: the lead ran `roady task start T063`. This session
  ran no `roady task` command and committed nothing in the store.
  The lead commits this file and `40-log.md`, and runs `roady task review`.
- Commit: the lead gave permission, so the executor committed on the
  task branch instead of proposing a message. Nothing was pushed.
- Escalation: anything for the maintainer went to the lead.

## Summary

A new slice, `shared`, reaches nothing. It holds three things:

- `confirmStep`, the one yes/no question (V1, V8)
- `TroublePanel`, the one panel for a read that failed (V4)
- `shared_words.dart`, the core-gone and signed-out sentences (V5, V6)

The changes to screens:

- Every question in the inventory asks through `confirmStep`,
  including "Remove the passphrase?" (V9).
- The editor's delete forever now asks the trash's question (S1-S3).
  `confirmDeleteForever` moved into the editor, and the list keeps
  `confirm_empty_trash.dart` (V7).
- All five panels use `TroublePanel`.
- The labels' refusals are spelled once, in
  `lib/notes/labels/label_words.dart`. The editor's `#` picker says
  them from there too (see 40-log).

The look changes only as L1-L3 say. Nothing else changes, and no test
fake was touched.

Where to look first:

- `mobile/lib/shared/`
- `note_editor_screen.dart`, `_confirmDeleteForever`
- `mobile/doc/slices/shared/`

## Acceptance Criteria

| Criterion | Evidence | What it showed (base 3d04d23a → tip) |
|---|---|---|
| Every question asks through one function. The editor's delete forever asks the list's question. Each question scrolls, and dismissing it is no | `git grep -n "AlertDialog(" <rev> -- mobile/lib`. `test/shared/confirm_step_test.dart` (6 tests: yes only on the action; Cancel, a tap outside and back each answer no; scrolls at text scale 3). New editor test "Delete forever asks the trash's question, in its words, and Cancel deletes nothing" | 14 → 8 AlertDialogs. The 8 left are the shapes the plan marks out: delete_checked_items, offer_recovery_kit ×2, recovery_kit_dialog ×2, devices' name field, sayItIsNotBuiltYet, and `confirm_step.dart`. On the base, the editor test fails: the body text and the 'Delete forever' TextButton are missing (Keep / Delete) |
| One panel on list, labels, editor, devices and passphrase, each with the same sentence | `_Trouble`, `_CouldNotOpen` and `_CouldNotRead` are gone, except account's and settings' ListTile, which the plan marks out. `TroublePanel` has 6 call sites. `FilledButton.tonal` count in `mobile/lib`. `test/shared/trouble_panel_test.dart`. The existing screen tests that spell each sentence pass unedited | tonal: 5 → 3 (the 3 left are not panels). The sentences sit at the call sites, word for word |
| The two sentences are each spelled once, with the same words | `git grep -c` in `mobile/lib`: "could not reach its own core", "no longer signed in to the account" | 10 → 1 and 8 → 1. The editor's four "…, so …" sentences are `'$coreUnreachable, so …'`. The tests that spell the full sentences pass |
| The labels' create refusals are spelled once | `git grep -c` of "A label needs a name", `already exists'`, "Your labels could not be changed" | 3/2/3 → 1/1/1 |
| A slice every asking slice may reach. `cairn arch check` and `cairn adr check` are clean | Both at the tip | "no findings" from each. Before the edges and imports matched up, `arch check` had reported the moved trap bind and unused vias, so the check can fail |
| `analyze` and `test` are clean | Below | Clean, +1968 |

## Changes

```yaml
mobile/lib/shared/confirm_step.dart:    moved from auth/widgets; both buttons TextButton (L1)
mobile/lib/shared/trouble_panel.dart:   new; FilledButton Try again (L2)
mobile/lib/shared/shared_words.dart:    new; coreUnreachable, coreIsGone, signedOut
mobile/lib/notes/labels/label_words.dart:  new; labelNeedsName, labelNameInUse,
                                        labelIsGone, labelsNotChanged
mobile/lib/notes/editor/widgets/confirm_delete_forever.dart:  moved from list
mobile/lib/notes/list/widgets/confirm_empty_trash.dart:  renamed; empty trash only
callers: auth (account, connect, devices, passphrase, refusal_text),
  editor (screen, confirm_trash, say_why_disabled), labels (screen,
  sheet actions, confirm_label_delete), list (screen, trash_actions),
  pictures (attachment_viewer), sync (words, screen, copy review,
  set-aside card)
tests: test/shared/ (new, 8 tests); note_editor_screen_test (three taps to
  'Delete forever', one new test); note_purged_elsewhere_test (one tap);
  copy_notice_test (coreIsGone's import)
docs: mobile/doc/slices/shared/ (new), README row, edges in auth, editor,
  labels, list, pictures and sync (meta.yml and page);
  mobile/doc/architecture/auth.md (the question is shared's);
  ADR-0013 and ADR-0027 binds: only; core/doc/architecture/sync.md (one
  trap's binds: path)
```

## Tests

```text
fvm dart format .         0 changed
fvm flutter analyze       No issues found!
fvm flutter test          +1968: All tests passed!
cairn arch check          no findings
cairn adr check           no findings
```

The first full run failed once, before the fix of
`note_purged_elsewhere_test`. That failure is quoted in 40-log.

`mobile/tool/golden_path_check.py` was not run: there is no device.
It taps "Create account" by its label, which is unchanged, but L1
changes how that button looks.

Frames for L1 and L2: `artifacts-1c6f862/` in this task's directory.

- They show the account screen's Sign out question and the devices
  screen offline, at phone width, light and dark.
- Each has a `-before-3d04d23` twin drawn from the base.
- They come from the scratch test `T063-frames_test.dart` beside them.
  It was copied into `mobile/test` only to run, then removed.

## Documentation

Updated:

- the slice pages and registry
- auth's architecture paragraph on the question
- doc comments that named the removed private widgets
- the ADR and trap `binds:` lines

Left alone:

- `mobile/doc/architecture/editor.md`. It names
  `_confirmDeleteForever`, which keeps its name.
- The rest of ADR-0013 and ADR-0027.

## Follow-up

None filed.

Noticed:

- "This account is full. Empty the trash, or remove some pictures." is
  spelled four times: list, sync_words, label_sheet_actions and the
  editor. This is the same kind of copy, but outside V6, so it was left.
- The plan's Risk still stands: `coreIsGone` says "Try again" to a
  stopped core. It is now a one-line change in `shared_words.dart`.

# Noticed
- mobile/doc/slices/sync/sync.md line 67: the added sentence was not reflowed, 103 characters (reviewer, nit; left as is).
- Tip after the lead's rebase onto 42c76bb0: `b2d52235` (the same change; the frames were drawn at `1c6f8629`).
