# F121 — log

Branch `feat/F121-mobile-settings-screen-and-kit-nudge`, cut at
`72033c8` (the lead's instruction: the worktree's own `main` was stale).
Open-to-veto defaults #1-#8 taken as written, on the lead's word; the
ground (A) and the hairline stay swappable as two named constants.

## Baseline, before the first edit

```yaml
fvm flutter analyze: No issues found
fvm flutter test:    +964, All tests passed
cairn arch check:    10 findings (unused), none under mobile/
```

## Red first: the breaking change that turned each load-bearing test red

Each mutation was applied to the finished code, the test run, the
failure seen, the mutation reverted.

```yaml
1 the mode survives a sign-out, onto the connect screen
  (test/theme_mode_test.dart):
  theme_mode_store.dart `_name = 'keyring'` -> Expected ThemeMode.dark,
  Actual ThemeMode.system. The plan's second mutation (notifier in
  _PhaseRouteState) was not run separately.
2 the first frame paints the stored mode (test/theme_mode_test.dart):
  ThemeChoice.read returns ThemeChoice(system) and sets the value from
  an unawaited store.read() -> first pump Brightness.light.
3 a mode chosen on the settings screen re-themes the app
  (test/theme_mode_test.dart):
  ThemeChoice.choose writes the store and skips `value = mode` ->
  SettingsScreen's Brightness.light.
4 a read that finds no usable mode answers system
  (test/settings/theme_mode_store_test.dart):
  ThemeModeStore.read catches only TimeoutException and answers light
  both there and for a failed entry -> red: "a failed read", "a read
  that throws", and "a keystore that never answers" (re-run after the
  review, same result). That last case goes red only because this
  mutation also turns the timeout's own answer to light. Under a
  mutation that leaves the timeout answering system it stays green,
  which is what the reviewer saw. "nothing stored" and "an unknown
  value" stay green under either: they go through the name lookup,
  not the fallback. The 1 s default itself is pinned by review test R5
  below, not by this one.
5 the kit row goes when the core answers saved after its tap
  (test/settings/settings_screen_test.dart):
  dropped `await _read()` after onRecoveryKit -> the row still found.
6 a new trash window that costs nothing is written at once
  (test/settings/settings_screen_test.dart):
  `if (days > current) return setTrashWindowDays(days)` before the ask
  -> windowsAsked Actual [] Expected [30].
7 a value the core will not take is said with its bounds
  (test/settings/settings_screen_test.dart):
  `setSnapshotCadenceSeconds(seconds.clamp(5, 3600))` -> the sentence
  with both bounds not found.
```

## Tests the review asked for, each seen red

```yaml
R1 an uncoloured note in light is not outlined
  (test/notes/list/note_card_hairline_test.dart; with dark outlined and
  a coloured dark note not outlined): NoteCard._side draws the hairline
  for `fill == null` in both brightnesses -> the light case red.
R2 a theme the keystore refused still re-themes, and says so
  (test/settings/settings_screen_test.dart):
  a) `if (!kept) return;` in place of the sentence -> red;
  b) ThemeChoice.choose sets the value only when the write was kept ->
     Brightness.light, red.
R3 the kit row has no dismissal: it stands through a back and a re-open
  (test/settings/settings_screen_test.dart): a `Not now` TextButton as
  the row's trailing -> red.
R4 Settings closes the drawer and asks for its screen, over Notes,
  Archive and a label (test/notes/list/notes_drawer_test.dart; the loop
  over the screen tiles, run from all three contexts): the tile is
  `_NotBuiltYet` unless Notes is showing -> red over Archive and Work.
R5 the first frame waits a second for the keystore, no more; a keystore
  that never answers gives system after a second, under the widget
  tester's fake clock (test/settings/theme_mode_store_test.dart):
  default timeout 30 s -> both red.
```

`mobile/doc/architecture/settings.md`: the dark theme's trap heading is
the claim ("An uncoloured note disappears into a dark ground"), and
three sentences opening on a bare "It" name their subject.

## Where the work left the plan's letter

- `test/auth/no_secret_is_rendered_test.dart` is more than a
  construction site: its drawer walk tapped Settings and closed the
  not-built dialog with `OK`. It now pages back from the real screen,
  so the walk covers the settings screen answered and refused.
- Tests 1-3 are in `test/theme_mode_test.dart` (the `app` slice), not
  `test/settings/`: they pump `KeepcloneApp`, which is the app's.
- Docs beyond the plan's list, each to stay true:
  `mobile/doc/architecture/notes-list.md` (the drawer's slots; the
  standing row), `mobile/doc/architecture/auth.md` and
  `doc/slices/auth/auth.md` (the extracted kit path),
  `doc/slices/list/list.md` (settings is its own slice). The drawer's
  own doc comment lost its "`F121` Settings" tail.
- The extracted kit path is `showRecoveryKit(...) -> Future<bool>` with
  an `onMinted` callback: the account screen lets go of its busy rows
  there and reloads only when a dialog was shown, which is the old
  `_showTheKit` exactly; `account_screen_test.dart` is unedited and
  green.
- The hairline is drawn for a note whose fill resolves to none
  (`NotePalette.surfaceOf` is null), which includes a colour that does
  not parse, rather than for `card.colour == null` alone: both draw the
  same uncoloured card.
- `AppTheme.dark` lays `darkGround` and `darkHairline` over the seed's
  dark scheme as `surface` and `outlineVariant`. Checked once against
  the pinned SDK: `fromSeed(amber, dark)` gives surface `#17130B` and
  outlineVariant `#4D4639`, so A changes no pixel of the derivation.
