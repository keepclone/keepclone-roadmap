# B061 — result

## Commit

Tip `1f65aa71` on `fix/B061-auth-buttons-under-the-navigation-bar`, cut
from `b2d52235` (main), two commits:

```text
3f0405c7 fix(mobile): keep the account and sync screens clear of the navigation bar
1f65aa71 doc(mobile): say what a ListView with padding passes on to its children
```

The second commit is review round 1. It names B061 in its body and has
no footer; `Closes B061` is on the first.

## Taken over by the lead's brief

```yaml
status changes:  the lead ran `roady task start`; no `roady task` command
                 ran here, and nothing was committed in the store
roady task review:  the lead's; the log and this result are left for the
                 lead to commit
commit:          made on the task branch with the lead's permission; no
                 message proposed, no push
escalation:      to the lead, in the report
```

## Summary

Since Android 15 the app is drawn edge to edge and Flutter hands the
system bars to the page as padding. The passphrase, devices, kept-copy
review and sync screens let their scroll views end under the navigation
bar and, sideways, run under a side bar. Each screen's whole `body:`
now sits in a `SafeArea`; nothing inside the bodies changed. Each
screen has inset tests (a bottom bar upright, a right-hand bar
sideways), and `mobile/doc/architecture.md` carries a trap bound to
every `*_screen.dart`, which `cairn context` hands out.

Where to look: the four `body:` lines (`git diff -w b2d52235` shows
only the `SafeArea` lines and two lines `dart format` re-wrapped in
`sync_screen.dart`), the `the system bars` group at the end of each of
the four test files, and the trap section at the end of
`mobile/doc/architecture.md`.

## Acceptance Criteria

```yaml
passphrase, scrolled to its end, upright:
  test: passphrase_screen_test "the system bars", three cases (no
        passphrase; one set; the refusal sentence showing). Every line,
        field and button ends at or above 843.43 dp
  base: red, "Set passphrase" 853.43, "Remove passphrase" 853.43, the
        refusal sentence 867.43 (limit 843.43)
  note: in the frames (Roboto, scale 1.0) both forms fit the S23 screen
        and the before and after look the same; the tests' wider test
        font makes the form taller than the screen. The device check
        is what shows it at the phone's own settings (40-log.md)

devices, sideways:
  test: devices_screen_test "the system bars": every line and button,
        and the column the API keys heading writes in, end left of
        843.43 dp; "a row keeps its own margin beside a side bar, and
        gains no second one" checks each row moves left by exactly the
        bar's 48 dp
  base: red, the API keys heading's column 875.43; each row's action
        843.43 against an expected 819.43 (flush against the bar, no
        margin)
  frame: before-devices-sideways shows the button under the bar

kept-copy review at 2.0, scrolled to its end, three bodies; sideways:
  test: copy_notice_test "the system bars", six cases
  base: red in five: compared and lone at 2.0 (875.43 > 843.43, bottom),
        compared, lone and copy-is-gone sideways (875.43 > 843.43,
        right). Green: copy-is-gone at 2.0, whose one sentence and one
        button are shorter than the screen — checked, clear; the test
        holds it
  frame: before-review-largest-font-end shows "…stops coming back."
         under the bar (B145 step 10)

sync, scrolled to its end; sideways:
  test: sync_screen_test "the system bars", 12 held rows
  base: red, the last RowCard 867.43 > 843.43 upright; "Retry" 851.43 >
        843.43 sideways. The gap read in preparation is real
  frame: before-sync-portrait-end shows the last row under the bar

each of the four held by a bottom and a side test, red before:
  ten of the twelve went red on the base. Green on the base, by
  geometry, and kept: passphrase sideways (a 420 dp form centred on an
  891 dp screen ends 190 dp short of the bar); devices upright (a
  ListView with no padding pads its end). Plus copy-is-gone at 2.0 above

the clear screens, named with what showed them:
  account:   ListView, padding null; every row, the failed read
             included, is a ListTile (account_screen.dart:238)
  settings:  ListView, padding null; rows are ListTiles; the section
             headers are one short word or two (settings_screen.dart:147)
  labels:    ListView.builder, padding null; rows are ListTiles, the
             trash heading two words (label_rows.dart)
  connect, start:  body already in a SafeArea (connect_screen.dart:268,
             start_screen.dart:97)
  opening:   a short centred column; its fit at the largest font is B058's

the trap:
  `cairn context mobile/lib/auth/account_screen.dart` lists "A scroll
  view can end under the navigation bar" (it listed only the dart:io
  trap on the base)

analyze and test clean: see Tests
on a phone: not run here — the lead's phone batch
```

## Changes

```yaml
mobile/lib/auth/passphrase_screen.dart:   body in a SafeArea
mobile/lib/auth/devices_screen.dart:      body in a SafeArea
mobile/lib/sync/copy_review_screen.dart:  body in a SafeArea
mobile/lib/sync/sync_screen.dart:         body in a SafeArea
mobile/test/auth/passphrase_screen_test.dart:  four inset cases
mobile/test/auth/devices_screen_test.dart:     three inset cases, one of
                                               them the row margin
mobile/test/sync/copy_notice_test.dart:   six inset cases, three bodies
mobile/test/sync/sync_screen_test.dart:   two inset cases
mobile/doc/architecture.md:               the trap, bound to
                                          mobile/lib/**/*_screen.dart
```

Each test file has its own `_phone` (an S23 with its bars),
`_scrollToTheEnd` and `_checkClearOfTheBars`, as the plan allows.

## Tests

At 1f65aa71:

```yaml
fvm dart format .:     0 changed (231 files)
fvm flutter analyze:   No issues found!
fvm flutter test:      +1984, All tests passed!
cairn arch check:      no findings
the four screens' existing tests: pass with no edit to what they assert
by hand / device:      none here; the lead's phone batch (passphrase
                       upright to its end, devices sideways, B145 step 10,
                       the Sync screen to its end)
```

Frames: `artifacts-3f0405c/` in this task's directory, six before and
six after (light), with `B061-frames_test.dart` beside them.

## Documentation

- Added: the trap "A scroll view can end under the navigation bar" on
  `mobile/doc/architecture.md`.
- Left alone: `mobile/CLAUDE.md` (veto row 5); `architecture/auth.md`,
  whose connect-screen `SafeArea` paragraph stays true.

## Follow-up

- The notes list, the trash and the editor: already filed by the lead
  (B220).

## Noticed

- Sideways, a `ListTile` row's action ends flush against a side bar on
  screens without a `SafeArea` (account, settings, labels): `ListTile`
  takes the larger of its 24 dp margin and the inset, not both. Clear
  of the bar, with no margin.
- Sideways, a ListTile row's button sits flush against a side bar on the account, settings and labels screens: not under the bar, but no margin (executor, nit).
- Two mint tests on the account and devices screens pass whether or not the mint is held (from T117's review, noted here because the screens are these; nit).
