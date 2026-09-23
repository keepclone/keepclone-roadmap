# F130 — log

## Baseline (9cb4bf5, before the first edit)

```yaml
core:   cargo fmt --check 0; clippy -D warnings 0; cargo test all green
mobile: flutter analyze "No issues found"; flutter test +1114 all passed
```

## Where the plan's facts moved

- Branch cut from 9cb4bf5, not the plan's d9e5509. B068, F125, F128 and
  F131 had landed in messages.rs; none touched `DeviceSettings`,
  `SetNoteSort` or `settings.rs`, so no step changed.
- The plan counts six test files with a `DeviceSettings(` literal. The
  analyzer named 15 literals in 11 files: the six, plus
  `notes_list_drag_test`, `notes_list_label_test`, `trash_view_test`,
  `settings_screen_test` and `theme_mode_test`. Each gained
  `noteLayout: NoteLayout.grid`.
- The sort's write and read were folded into two generic helpers
  (`set_device_setting`, `device_setting`) that both settings use, rather
  than copying the sort's body a second time.

## Review, fix first

The review found `SetNoteLayout` routed through `moves_the_account`
into `write_and_follow`. That path reprojects every open view and
restates the status, so with time moved (a trash expiry due) a toggle
answered `ViewChanged` and `StatusChanged` under its own command id.
The first no-event test did not catch it because no time had moved.
Changes made for the review:

- `SetNoteLayout` is answered beside the reads in `dispatch`, off the
  write half, so it raises no events by construction. The sort keeps
  its write path because it feeds a projection.
- The two keys are typed `DeviceSettingKey<T>` constants (`NOTE_SORT`,
  `NOTE_LAYOUT`), and both helpers take one. Reading or writing a row as
  the other setting's type does not compile. The module doc's "No
  setting is reached by a string key here" became "No shell reaches a
  setting by a string key", followed by what the keys are inside.
- `application-api.md`'s ragged paragraph was rewritten. It now says
  why the sort follows the views and the layout does not.
- Rebased onto 42181a1 (F136 in Dart; B089's `refresh_after`, pass arm
  and `pulled()`) with no conflicts. Generated output after regeneration
  matched what was committed.
- The sign-out test re-enrols the same account with its recovery code:
  a second `CreateAccount` on the same fake server is refused with
  `SecretRequired`. It is also the stronger claim.

## The mutations, each seen red and reverted

| test | mutation | red |
|---|---|---|
| `the_layout_survives_closing_and_reopening_the_account` | a `layout_held: Option<NoteLayout>` field on `Application`, written by `set_note_layout` and read by `note_layout` in place of the meta row | left `Grid`, right `List` |
| `the_settings_say_which_half_is_the_accounts_and_which_this_devices` (nothing written) | `DEFAULT_NOTE_LAYOUT = NoteLayout::List` | left `List`, right `Grid`; the unreadable-value and other-device tests went red too |
| `a_stored_layout_this_build_cannot_read_counts_as_the_grid` | `settings()` answers `Refused { Internal }` when the `note_layout` row does not parse | the `settings` helper panicked on the refusal |
| `an_account_setting_reaches_the_other_device_and_a_device_setting_does_not` | `set_note_layout` writes `Text(json)` through `Account::settings_set` into the account's settings record, and `note_layout` reads it back through `settings_get` | the other device answered `List` at the layout assertion |
| `setting_the_layout_moves_no_view_and_raises_no_event` | a `SetNoteLayout` arm in `dispatch` answering `(reply, vec![CoreEvent::StatusChanged])` | left `[StatusChanged]`, right `[]` |
| `a_layout_toggle_leaves_an_expiry_that_time_brought_to_the_next_pass` | `SetNoteLayout` put back in `moves_the_account`, with its arm in `write` | left `[ViewChanged { view_id: "view-1", from: 0, to: 1, origin: Local { command_id: 2 } }, StatusChanged]`, right `[]` |
| `a_layout_does_not_outlive_a_sign_out` (tests/session.rs) | `Storage::clear_account_data` reads the `note_layout` row first and writes it back after the rebuild | left `List`, right `Grid` |

The unreadable-value test stores `{"type":"masonry"}` in the meta row
through `Storage::meta_set` on the installation's file before the
account opens. The no-event test sends `Start` first: without it the
first write states the status for the first time and raises
`StatusChanged` whatever the command.

## Generator

The first core gate after the Rust edit failed in `keepclone-flutter`
(the stale `frb_generated.rs` has no arm for the new variant), as
expected before regeneration. After the first `generate`, git status
was recorded; the second run with the collision filter printed nothing
and left status and diff stat identical. `mobile/.fvmrc` was not
touched.
