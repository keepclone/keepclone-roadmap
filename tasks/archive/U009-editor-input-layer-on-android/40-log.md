# Log

## The machine was out of disk before any of this could run

The first thing the session found was not a bridge question. `/` had
**242 MB free of 913 GB**, with three agent worktrees and the
maintainer's own data on it, and nothing could be built at all.

What was reclaimed, in the order it was tried:

| Where | How much | Why it was mine to take |
| --- | --- | --- |
| `/tmp/keepclone-core-*.sqlite`, 1135 files | 62 MB | this project's own test leftovers, from dead PIDs |
| `/tmp/flutter_tools.*`, older than an hour | 903 MB | crashed `flutter` runs' temp dirs |
| this worktree's `core/target` | 7.7 GB | rebuildable, and mine |

A second disk has 914 GB free and was tried first as a build
scratch, to avoid taking anything at all. It does not work: it is
`fuseblk`, mounted without exec, so `cargo` cannot run a build script
from it — `serde`'s died with `Permission denied (os error 13)`. Noted
because it is the obvious idea and it costs twenty minutes to find out.

**Judgement call:** `cargo clean` in this worktree, rather than touching
the maintainer's files, another agent's worktree, or the browser and IDE
caches under `~/.cache`. It cost a rebuild and nobody else's work.

The condition is not fixed and is not this task's to fix: the disk is
full of `~/Downloads` (268 GB), `~/Pictures` (102 GB) and `~/business`
(74 GB), plus 114 GB across the three agent checkouts. The next task on
this machine will hit it again.

## The Android scaffold did not exist

U008 ran the spike on Linux desktop, so `frontend/spike_bridge/android/`
was never generated. `flutter create --platforms=android` made it, which
is why the diff carries a full Gradle project nobody wrote.

## Cleartext HTTP: the spike would not reach a plain `http://` server

Read off the generated manifest rather than measured, since the spike's
server is `FakeServer` in Rust and no socket is opened:

- `android/app/src/main/AndroidManifest.xml` has **no**
  `android:usesCleartextTraffic` and **no** `networkSecurityConfig`.
- `INTERNET` is granted only in `android/app/src/debug/AndroidManifest.xml`
  — the release manifest has no network permission at all.
- `targetSdk` is `flutter.targetSdkVersion`, currently ≥ 34, well past
  API 28, where cleartext stopped being allowed by default.

So a plain `http://` sync server needs `usesCleartextTraffic="true"` or a
network-security-config naming the host, **and** a release build needs
`INTERNET` added to the main manifest. Neither is in the way of this
spike; both are in the way of the first real device build against a
self-hosted server over plain HTTP, which is a normal way to run one.

## Handoff after the spend limit

The session was cut off mid-flight by an API spend limit, not by a
failure. At the cut the Rust half, the Dart input layer and the editor
screens were written and the x86_64 core was cross-compiled; no scenario
had been run on the device yet. Everything above this line was recovered
work; everything below it is the run.

## The run

Four things had to be fixed before a single key could be pressed, none
of them the input layer:

1. **The loader named a desktop path.** `BridgeCoreClient.libraryPath()`
   returned `…/core/target/debug/libkeepclone_bridge_spike.so`, which no
   phone has. On Android the `.so` is packed into the APK and only the
   platform loader knows where it landed, so it is asked for by name.
2. **The emulator wedged itself** when the host disk filled: installs
   succeeded, but `am start` answered `Activity class … does not exist`
   and even Settings would not launch. An hour went into the APK before
   the decisive test — *can this device launch anything?* — said no.
   `-wipe-data` fixed it. The lesson is the test, not the fix.
3. **A blank note draws as an empty row**, so a list that was working
   looked broken.
4. **An open note is never pushed**, so the second device refused with
   `no note with this id on this device`.

Only (1) and (4) are findings about the design. (2) and (3) are the cost
of driving a phone blind, which is why the app now turns semantics on:
`adb` sees the semantics tree and nothing else, and every tap into an
opaque surface is a guess at a pixel.

**Judgement call:** the scenarios were driven by tapping the on-screen
keys, not by `adb shell input text`. The latter commits a string
straight through the input connection and would have proved only that
the bridge works — the keyboard's own behaviour is the thing under test.

The done gate is green: `cargo fmt --check`, `cargo clippy --all-targets
-D warnings`, `cargo test`, `fvm dart format`, `fvm flutter analyze` and
`fvm flutter test` (23 tests, of which 15 are the new mapping's).
