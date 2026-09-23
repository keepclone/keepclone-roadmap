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

## The mutations, each seen red and reverted

| test | mutation | red |
|---|---|---|
| `the_layout_survives_closing_and_reopening_the_account` | a `layout_held: Option<NoteLayout>` field on `Application`, written by `set_note_layout` and read by `note_layout` in place of the meta row | left `Grid`, right `List` |
| `the_settings_say_which_half_is_the_accounts_and_which_this_devices` (nothing written) | `DEFAULT_NOTE_LAYOUT = NoteLayout::List` | left `List`, right `Grid`; the unreadable-value and other-device tests went red too |
| `a_stored_layout_this_build_cannot_read_counts_as_the_grid` | `settings()` answers `Refused { Internal }` when the `note_layout` row does not parse | the `settings` helper panicked on the refusal |
| `an_account_setting_reaches_the_other_device_and_a_device_setting_does_not` | `set_note_layout` writes `Text(json)` through `Account::settings_set` into the account's settings record, and `note_layout` reads it back through `settings_get` | the other device answered `List` at the layout assertion |
| `setting_the_layout_moves_no_view_and_raises_no_event` | a `SetNoteLayout` arm in `dispatch` ahead of the write half, answering `(reply, vec![CoreEvent::StatusChanged])` | left `[StatusChanged]`, right `[]` |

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
