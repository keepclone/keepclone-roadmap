# F121 — plan

Prepared at `72033c8`. Dart in `mobile/` only: no core change, no new
message on the bridge, no new dependency.

## Analysis

```yaml
lib/main.dart: one light ThemeData (amber seed), no darkTheme or themeMode
  (F111 check 8). PhaseRoute is MaterialApp's `home:`; it offers the kit
  once per process and pushes AccountScreen for the list's `onAccount`.
lib/notes/list/widgets/notes_drawer.dart: Settings is `_NotBuiltYet`.
lib/notes/list/notes_list_screen.dart: `onAccount` runs under
  `_view.pausedDuring` (_theAccount) - the shape `onSettings` copies.
lib/notes/list/theme/note_palette.dart: Keep's light and dark per swatch;
  cards and the colour sheet read `colorScheme.brightness` already.
lib/notes/list/widgets/note_card.dart: an uncoloured card is M3's
  `surfaceContainerLow`, borderless unless selected - near-invisible in dark.
lib/core/secure_store_adapter.dart: ShellSecureStore; never throws, never
  hangs, answers failure as a value. The core names only `keyring` and
  `device_token` (core/crates/keepclone-core/src/ports.rs).
lib/core/core_sync.dart: settings, setTrashWindowDays,
  setSnapshotCadenceSeconds, trashDueUnder; CoreRefused carries
  Failure.outOfRange { value, least, most }.
lib/auth/account_screen.dart `_showTheKit`: RecoveryKit then
  showRecoveryKitDialog - the one on-request kit path; private.
frontend/lib/settings/presentation/: Theme, Trash window (7/14/30 d),
  Version snapshots (2/5/10/30 s), one bottom choice sheet for all three.
```

## Implementation strategy

A new slice `settings` (`mobile/lib/settings/**`, `mobile/test/settings/**`)
reaching only `core`: the screen, the choice sheet, and the theme mode -
a store over `ShellSecureStore` under a key the core never names, and a
`ValueNotifier<ThemeMode>` whose one writer is the screen. `main()`
reads the mode before `runApp`; `KeepcloneApp` holds the notifier
**above** `PhaseRoute`, so no phase change resets it, and rebuilds
`MaterialApp.themeMode` from it. `lib/app_theme.dart` (`app` slice) is
the one place the app's light and dark are decided.

The kit row takes a callback. `PhaseRoute` pushes the settings screen
for the list's new `onSettings` as it pushes the account, handing it
`onRecoveryKit`, bound to an `auth` entry point extracted from
`_showTheKit` so both surfaces run one path. New edge `app -> settings`;
`app -> auth` gains one `via`; no `settings -> auth`, no `notes -> auth`.

Rejected: the theme in `DeviceSettings` (gone at sign-out, unread before
Open - maintainer, 2026-09-23); the list pushing settings (a
`list -> settings` edge plus a `settings -> auth` edge for the kit); a
cubit for one value; the adapter's 5 s timeout before `runApp`.

## Open to veto

Every default below was taken by preparation, not by the maintainer.

| # | Default | Alternative |
|---|---|---|
| 1 | Key `shell.theme_mode`, values `system`/`light`/`dark`. A failed or timed-out read, nothing stored, or an unknown value answer **system**; no entry is logged | a plain file; `shared_preferences` (rejected in the description) |
| 2 | The read sits in `main()` after `ensureInitialized`, awaited beside `getApplicationSupportDirectory`, before `runApp`; its own timeout **1 s** | the adapter's 5 s |
| 3 | A **bottom sheet**, three radio rows System default / Light / Dark: the old `choice_sheet`, shared by all three rows | Keep's own "Choose theme" radio dialog |
| 4 | A failed write still re-themes this process and says "Your theme could not be kept on this device" | refuse the change |
| 5 | Kit row **first** on the screen while `recoveryKitSaved` is false. Tap mints and shows F111's dialog, then `Settings` is re-read. No "not now", no timer: it goes when the core says saved | inside a section; a card on the notes list |
| 6 | Headers **Display options** (Theme) and **Notes** (Trash window, Version snapshots), as Keep heads its settings | no headers, as the old client |
| 7 | **Dark ground A: the amber seed's own dark** (surface `#17130B`, what the old client shipped); note darks unchanged; an **uncoloured note gets a 1 px `outlineVariant` hairline, in dark only** | B: Keep's `#202124`, where Default and Chalk melt into the ground; A with no hairline |
| 8 | The Android **launch window keeps following the phone's mode**; "first frame" is Flutter's. Reported as a finding | set the night mode natively (API 31+ `setApplicationNightMode`), touching `android/` |

#7 is vetoed from the picture
`/tmp/claude-1000/{keepclone}-agent1/4869794d-a8ac-4f11-b0c4-022ebeafe7ba/scratchpad/f121-dark-palette.png`
(PNG, Pillow, `f121_palette.py` beside it; a session scratchpad, so keep
a copy with the verdict): light, dark A and dark B side by side, each
with the search bar, the uncoloured note with and without the hairline,
the eleven swatches and the theme sheet, at the scheme values the pinned
SDK's `fromSeed(amber)` prints.

## Files to modify (all under `mobile/`)

```yaml
new:
  lib/settings/settings_screen.dart          the rows, the kit row, the reads
  lib/settings/theme_mode_store.dart         read/write over ShellSecureStore
  lib/settings/theme_choice.dart             the notifier and its write
  lib/settings/widgets/choice_sheet.dart     port of the old sheet
  lib/app_theme.dart                         AppTheme.light / .dark
  lib/auth/show_recovery_kit.dart            extracted from _showTheKit
  test/settings/                             the tests below
  doc/slices/settings/{meta.yml,settings.md}, doc/architecture/settings.md
changed:
  lib/main.dart                  read, themes, _theSettings, kit callback
  lib/auth/account_screen.dart   calls the extracted entry point
  lib/notes/list/widgets/notes_drawer.dart   the tile, onSettings
  lib/notes/list/notes_list_screen.dart      onSettings, paused
  lib/notes/list/widgets/note_card.dart      #7's hairline
  test/phase_route_test.dart, test/auth/no_secret_is_rendered_test.dart,
  test/notes/list/{notes_drawer,notes_list_screen,
    notes_list_selection}_test.dart          construction sites only
  doc/slices/app/*, doc/slices/README.md, doc/architecture.md, CLAUDE.md
    (Theming: themeMode follows the stored choice)
```

## Task checklist

- [ ] Baseline `fvm flutter test` / `fvm flutter analyze` into `40-log.md`
- [ ] Registry: `settings` slice; `app`'s new edge and `via`
- [ ] Theme store and choice, test-first (tests 1, 4)
- [ ] `AppTheme`; the root reads before `runApp` and holds the notifier
      above `PhaseRoute` (tests 2, 3)
- [ ] Extract the kit entry point; `account_screen_test.dart` unedited
- [ ] Settings screen: kit row, Theme, Trash window over `TrashDueUnder`,
      Version snapshots; `OutOfRange` and a failed read said in words
      (tests 5-7)
- [ ] Drawer tile and the list's `onSettings` under `pausedDuring`
- [ ] #7's hairline, if it stands
- [ ] Docs true: architecture page, slice pages, `mobile/CLAUDE.md`
- [ ] Done gate, then the phone check

## Load-bearing tests (each seen red first)

The claim, then the mutation a reviewer repeats to see it fail.

1. **The mode survives a sign-out.** Over one fake `ShellSecureStore`
   from which a sign-out removes every name the core names, dark is
   still read after it, and the connect screen the new phase draws is
   dark. Mutation: key the mode `keyring`, or hold the notifier in
   `_PhaseRouteState`.
2. **The first frame paints the stored mode.** With dark stored, the
   first pump of the app built from the read is dark; no frame is
   light. Mutation: start at system and load the value after build.
3. **A change on the settings screen re-themes the root**, with no
   restart, and writes `dark`. Mutation: write the store, skip the
   notifier.
4. **A failed read gives system**: failed, timed out, empty, `sepia`.
   Mutation: fall back to light, or let a failure throw.
5. **The kit row appears and goes as specified**: shown on false,
   absent on true; a tap calls `onRecoveryKit`, the screen re-reads, the
   row is gone once the fake answers saved. Mutation: drop the re-read.
6. **The trash window asks the core**: count > 0 asks before
   `SetTrashWindowDays`, zero sends at once, cancel sends nothing.
   Mutation: skip the ask in Dart when the window grows.
7. **`OutOfRange` is drawn, not re-decided**: its `least` and `most`
   are in the words. Mutation: clamp in Dart.

## Boundaries

- **`mobile/` only.** Nothing under `core/`, `backend/`, `frontend/`
  (read, never edited or imported), `mobile/packages/`, `android/`, or
  `pubspec.yaml`. No new `Command`, field or event.
- **`mobile/lib/notes/` only where named**: F119 (dragging a card) and
  B070 (the editor) are working there now. The touches are the drawer
  tile, `onSettings` beside `onAccount`, and #7's hairline in
  `note_card.dart`'s `shape:` for a null colour in dark. Nothing in
  `layout/`, `preview/`, `selection.dart`, `act_on_selection.dart`,
  `note_palette.dart` or `lib/notes/editor/`.
- **No column count, no layout toggle** (`F137`); nothing in
  `DeviceSettings` (`F130`).
- **`offerRecoveryKitOnce` is not changed** (when it fires is T059's).
- **The theme store logs, prints and `toString()`s no `StoreEntry`**
  (`mobile/doc/slices/core/core.md`, the store's values print).
- Opening the screen sends no `RecoveryKit`; only a tap on the row does.

## Definition of done

```sh
cd mobile && fvm dart format .
cd mobile && fvm dart format --output=none --set-exit-if-changed .  # exit 0
cd mobile && fvm flutter analyze             # No issues found
cd mobile && fvm flutter test                # all green, no core library
cairn arch check | grep mobile/              # nothing
grep -n "label: 'Settings'" -B2 mobile/lib/notes/list/widgets/notes_drawer.dart \
  | grep -c _NotBuiltYet                     # 0
grep -rln "flutter_secure_storage" mobile/lib   # secure_store_adapter.dart only
grep -rn "shell.theme_mode" mobile/lib | wc -l   # 1
```

Phone check, by hand on an Android phone, in `50-result.md`:
1. Dark chosen, phone light, app killed, cold start: the first Flutter
   frame (probe, then list) is dark; a dialog and a sheet are dark.
2. Sign out: the connect screen is dark. System: follows the phone.
3. Kit unsaved: the row is first on Settings; save it; it is gone.

## Risks

- The launch window before a dark first frame is light on a light
  phone (#8); phone check 1 shows it, and no gate here can.
- F119 edits the same list files and tests; the touch is additive.
- The extraction could change the account screen's busy state; its
  unedited tests are the witness.
- #7's hairline must be gated on brightness: the light list is F112's.
