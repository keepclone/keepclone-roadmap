# Make the device checks notice an app built with an old core library

# Abstract

A device check (the golden path script, or a task's walk on the
emulator) packs whatever core library the checkout's ignored `jniLibs/`
folder holds, and nothing rebuilds it. The only guard is a content hash
compared at launch, and it does not move on every change to the
bridge's encoding: it stayed the same when the editor's answer gained a
field (`9b6f86b7`). So a developer can walk the app on a core older
than the code under test, and the check says nothing.

# Context

Found in `D021`'s execution (its `40-log.md`, "What the runs showed
that the plan did not expect", and `50-result.md`, Follow-up) and
confirmed by its review (the lead's line in `40-log.md`, review
round 1).

Terms: the core library is `libkeepclone_flutter.so`, the Rust core
built for Android by the toolbox's `cargo ndk` row into
`mobile/android/app/src/main/jniLibs/`. The bridge is
`flutter_rust_bridge`, which generates the Dart and Rust halves of
every call; its content hash is a number baked into both halves and
compared when the app loads the library.

```yaml
at 99862a2d:
  mobile/.gitignore:53: /android/app/src/main/jniLibs/
    per checkout; a new worktree has none, an old one keeps its last
  mobile/tool/golden_path_check.py:556-571 require_packed_core:
    refuses only when the file is missing ("no core library at ...")
  content hash: 1037706019 in both halves
    core/bindings/flutter/src/frb_generated.rs:48
    mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart:69
  git log -G rustContentHash on the Dart half: last moved at d14fa4ff
    (2026-09-22); not since
  9b6f86b7 (2026-10-07): Reply::Edited gained a field; both halves of
    the bindings regenerated (frb_generated.rs +8,
    frb_generated.dart +9 -); the hash did not move
D021's log: the hash has three values across 26 regenerations of
  frb_generated.rs
```

What a walk on such a library does was not observed: the Dart half
reads the editor's answer (`Reply::Edited`) with a field the Rust half
does not write. It may fail in a way that reads as a fault in the code
under test, or pass on a core that is not the branch's. Either way
the walk's result is not about the tree it claims to check.

Two docs say a stale library always shows, which is now known false:

- `doc/toolbox.md`, the emulator row ("The shell on the emulator,
  against the packed release library", line 1099 at main `80e25787`):
  "a library older than the branch's `api.rs` **stops** the app".
  `D034` (in progress) rewrites that row and keeps the claim (its
  plan's veto row 4).
- `doc/design-notes/2026-09-20-working-over-the-bridge.md:320`: "frb's
  content hash, which is what a stale library ...".

`D021`'s new debug-build row already says the hash missed `9b6f86b7`.

## Neighbours, and why this is not theirs

- `T076` (keep a core build from using another checkout's compiled
  code): the shared cargo target directory, where a host test run picks
  up another checkout's build. This finding is the library already
  packed into the app, which is per checkout and never rebuilt by the
  APK build. Fixing `T076` does not make a stale `jniLibs/` show.
- `T100` (the golden path names an overloaded host): a starved
  emulator failing the walk; a different cause, the same script.
- `D034`: rewrites the emulator row's screens, not its stale-library
  claim.

# Open questions

- Which check. Candidates, not yet weighed:

  | Candidate | What it buys | Cost |
  |---|---|---|
  | The script compares the library's file time with the last commit that touched `core/` or the bindings | small, in the script only | a fresh clone or a rebase moves file times; a false "fresh" is possible |
  | The `cargo ndk` row leaves a stamp beside the library (the tree's state of `core/` when it was built), and the script compares | exact for the script | a step a by-hand build can skip; the stamp is another ignored file |
  | The core reports an identity of its own sources, and the app (or the script, through `logcat`) compares it with the Dart side's | catches every walk, by hand or scripted | changes the core and the bindings; a release build carries it too |

- Whether by-hand walks (the debug and emulator rows) get the same
  check, or only a line that says how to run it.

# Goal

A device check run on a core library older than the checkout's core
says so before it reports on the app.

# Acceptance Criteria

- `golden_path_check.py` refuses, or warns before its first step, when
  the packed library was not built from the checkout's current core,
  naming the `cargo ndk` row; shown by a run against a library built
  before `9b6f86b7` (or a deliberately older one).
- The toolbox's debug and emulator rows say how a by-hand walk tells a
  stale library, and no row of `doc/toolbox.md` says the content hash
  always stops one. The design note is left as written: it records the
  reasoning of its day.
- A run with a freshly built library still passes the new check.

# Evidence

- `D021`'s `40-log.md` ("The content hash does not move on every
  regeneration") and `50-result.md` (Follow-up, first item); its
  review round 1 in `40-log.md`, which confirmed it.
- `mobile/tool/golden_path_check.py:556-571` at `99862a2d`.
- `git log -G rustContentHash --
  mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart`:
  `d14fa4ff`, `be400e58`, `64e60306`; `git show --stat 9b6f86b7`.
- `doc/toolbox.md:1099` at `80e25787`;
  `doc/design-notes/2026-09-20-working-over-the-bridge.md:320`.

## Placement

None for now. It belongs in v2.1 beside `T100` and `T076`, the other
two faults in the device and build checks that v2.1's tasks run, if
the maintainer admits it; it loses no one's data, so entry is the
maintainer's call.
