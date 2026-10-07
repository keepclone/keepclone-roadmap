# Log — D034

Executed 2026-10-07 under the v2.1 lead, on branch
`doc/D034-emulator-check-names-real-screens` cut from main `80e25787`
(D021 landed). The lead's brief took over: the status changes (no
`roady task start` or `review`), the commit (permission passed on by the
lead), and the decision on the plan's four veto rows (the defaults, read
by the lead on 2026-10-07).

## Assumptions

- "probe", `ServerInfo` and `enrolled, not open` appear in
  `doc/toolbox.md` only inside this row: held. A case-blind grep finds
  them at 1089, 1090 and 1097 only, all inside the row (now at
  1083-1128, moved by D021).
- No page links the row's anchor: held. A grep for
  `the-shell-on-the-emulator` over `.md`, `.yml`, `.py` and `.dart`
  finds nothing.
- `OpeningScreen` opens the account on arrival, with no button: held.
  `mobile/lib/auth/opening_screen.dart` calls `_open()` in `initState`;
  its only buttons, Try again and Sign out, are drawn after a failure.

## A premise of the plan that did not hold

The description and the plan keep the row separate because "R8 shrinks
only the release build". In this tree R8 shrinks no build:
`mobile/android/app/build.gradle.kts` sets `isMinifyEnabled = false` on
`release` (`mobile/doc/architecture/android-build.md`, "A Flutter
release build turns R8 on, and R8 deletes the verifier"). The decision
(veto row 1, taken by the lead) does not rest on R8 alone, so it stands;
the row gives the reason that is true: the golden path relaunches a
debug build, and this is the same relaunch on the build that ships,
with its compiled Dart and its own manifest. R8 is not named in the row.

## The content hash, from the lead

Mid-run the lead passed on that a stale library does not always stop
the app: the hash last moved at `d14fa4ff` (confirmed with
`git log -G rustContentHash` on `frb_generated.dart`), and `9b6f86b7`
changed `Reply::Edited` without moving it (T114 is filed for the
tooling). The old row said a library older than `api.rs` stops the
app; the row now says it stops only when the hashes differ, and an
older library whose hash matches runs unnoticed, pointing at the debug
row's case.

## The run

Release APK of `80e25787`, library cross-built in this worktree
(`jniLibs/` was absent: a new worktree has none), installed with
`install -r` over the emulator's debug build, then `pm clear`. Frames
are in the task's `artifacts-80e25787/`.

- First launch: the connect screen (frame 1). "Starting…" never showed
  in a frame: `am start -W` returns after the connect screen is drawn.
- Test connection: "Connected. This server can create new accounts."
  (frame 2).
- Create a new account instead: the "Create a new account?" question
  (frame 3); Create account: the empty Notes list under "Save your
  recovery kit?" (frame 4). Not now closed it.
- A note with the body "D034 relaunch check": the list shows it, as
  "Untitled note" (frame 5).
- Force-stop, launch: the same list and note, no tap, and the kit
  question again (frame 6). `offerRecoveryKitOnce` asks once per
  process while the kit is unsaved, so this is designed, and the row
  says so.
- A frame 0.6 s after a launch shows only the Android launch screen
  with the Flutter logo (frame 7); the start and opening screens were
  never seen.
- `logcat` has no `content hash` line; the library is current.

The stale-library screen was not seen, so the row describes none
(veto row 4).

## The sh block

Each `adb` line names the device (`-s <serial>`), as the debug row
does. A `pm clear` line was added: `install -r` keeps the account, and
the first-launch screen needs it gone. The screenshot names follow the
screens.

## The emulator afterwards

`pm clear` again, then joined the golden-path account at
`http://10.0.2.2:8080` with its API key and recovery code through the
connect screen; the list filled with its notes. The release build of
`80e25787` stays installed. Reverse `tcp:8080` in place, airplane mode
off. The account D034 made stays on the shared stack, unjoined.
D034 executor signal logged by the lead at review: the veto row 1 reason (R8 shrinks only release) is false (build.gradle.kts turns R8 off for release too); the row keeps its separation for the true reason (it relaunches the build that ships). Not an RFC.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer read every quoted string in the code and relaunched the app on the emulator. Nits: "nothing between the launch and the list stays long enough to catch" is not literal (frame 7 caught the launch screen); line 1148 is 83 columns like the debug row. Both noticed items confirmed (libdartjni.so missing from the release row list; the Flutter logo at launch).
