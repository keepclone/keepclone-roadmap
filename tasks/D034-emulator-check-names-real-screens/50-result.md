# Result — D034

## Commit

Committed on `doc/D034-emulator-check-names-real-screens` as
`22ac5e0a`, from base `80e25787`, with the lead's passed-on permission:

```text
doc(mobile): make the emulator check name the screens the app draws

The emulator row still asked for a probe that showed ServerInfo and a
phase reading "enrolled, not open"; since F111 the app draws its real
screens, so a reader looked for screens that no longer exist. The row
now says what each step shows, written from a run of the release APK
on the emulator: the connect screen, the "Connected" line, the notes
list under the kit question, and the same note after a force-stop.

It also said a stale library always stops the app. The content hash
stops it only when the two halves differ; an older library whose hash
still matches runs unnoticed.

Closes D034
```

Steps the lead's brief took over: the status changes (no `roady task
start` or `roady task review`), the commit, and the four veto rows
(the plan's defaults, read by the lead on 2026-10-07).

## Summary

`doc/toolbox.md`, "The shell on the emulator, against the packed
release library": the prose and the `sh` block now describe the screens
the app draws, from one run of the release APK on `emulator-5554`. The
three claims and the hot-restart paragraph stay. The content-hash claim
was corrected: the app stops only when the hashes differ.

## Acceptance Criteria

- **No probe, `ServerInfo` or `enrolled, not open`; says what a person
  sees on first launch, after making an account, after a force-stop.**
  `grep -n -i -e probe -e ServerInfo -e "enrolled, not open"
  doc/toolbox.md` finds 3 lines (1089, 1090, 1097) at `80e25787` and
  none at `22ac5e0a`. The row's bullet list "What each step shows when
  the core answered" names the connect screen, the "Connected" line,
  the Notes list under "Save your recovery kit?", and the same list
  and note after the force-stop. Each matches a frame in
  `artifacts-80e25787/` (1, 2, 4-6).
- **The content-hash check and the release library's claim are kept.**
  "Three things it is the only check for" still names the packed
  release library and the content hash, and the `sh` block keeps the
  `logcat | grep -i "content hash"` line. The hash claim now says the
  app stops only when the hashes differ (the lead's correction, checked
  with `git log -G rustContentHash`: last moved at `d14fa4ff`).
- **The overlap with the golden path is settled, and which way.** Kept
  separate, with all three claims (veto row 1). The row says the golden
  path relaunches a debug build and this one relaunches the build that
  ships. The plan's reason (R8 shrinks only release) is false in this
  tree, where R8 is off for every build; the row does not use it
  (`40-log.md`).
- **No other row changes.** `git diff -U0 80e25787 22ac5e0a` has three
  hunks, at 1089, 1095 and 1114 of the base, all between the row's
  heading (1083) and the hot-restart paragraph (1121).

## Changes

- `doc/toolbox.md`: the emulator row. A bullet list of what each step
  shows, the keystore claim stated as the list reached after a
  relaunch, one sentence on the golden path, the corrected hash claim,
  and an `sh` block with `-s <serial>`, a `pm clear` line and the
  relaunch steps.

## Tests

- The row, run once on `emulator-5554` (release APK of `80e25787`,
  library cross-built here): the screens in `40-log.md`, "The run";
  frames 1-7 in `artifacts-80e25787/`. `logcat` had no `content hash`
  line.
- `cairn arch check`: "no findings", exit 0.
- `cairn context doc/toolbox.md`: exit 0; no slice, record or trap binds
  the page.
- No product check covers `doc/toolbox.md`.

## Documentation

Only the row. Left alone: the release and debug rows, "Driving the
emulator by hand" (D037), the golden path row.

## Follow-up

None filed.

Noticed:
- The release row says each ABI holds `libapp.so`, `libflutter.so` and
  `libkeepclone_flutter.so`; the release APK also packs
  `libdartjni.so` (the `unzip` line, this run).
- The launch screen shows the Flutter logo (frame 7), and the app's
  launcher icon is `@mipmap/ic_launcher`, likely the template's.
