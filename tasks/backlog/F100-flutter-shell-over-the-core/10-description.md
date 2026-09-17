# Re-plumb the Flutter shell onto the core: Android, then iOS

# Abstract

The Flutter app keeps its screens and loses its underside: the core
through `flutter_rust_bridge`, iOS for the first time, the Dart domain
deleted.

# Context

ADR-0038 r7 puts this first of the two shells, ahead of the web client
(F099): the Dart client does not speak the core's wire, so the phone
shell is the shortest way back to an app that runs, and it exercises the
core through use rather than through tests. The core is proven without a
shell — F101 and F098 ran live against a backend, including every row of
the convergence table — and what the Dart client specified is written
down in `core/doc/architecture/document.md` and `sync.md` and in F097's
and F098's tests, so the tree is cut down to a shell here. The phone
build chain is the least proven part of the plan, and this task is where
its problems are found.

The Dart client stops syncing when F101 changes the wire, and
`frontend/test_live/` is deleted there; the Dart sync goes here.

What stays: the screens' knowledge of Keep's phone UX, the theme, the
lifecycle observers, the keychain and the pickers, all as ports the shell
fills. What goes: `notes/domain`, `notes/data`, `sync/`, `auth/domain`,
`auth/data`, `core/crypto`, `database/`, drift, AppFlowy, the cubits'
state logic that ADR-0038 r4 moves into the core. Presentation talks to a
hand-written Dart interface in front of the generated bindings, so widget
tests fake that interface and stay fakes. The editor becomes one text field over
the note's body while checkboxes are hidden, and one field per line
while they are shown, as Keep's is (ADR-0039 r7, r12, revised
2026-09-16: the body is one text with per-line attributes, not a list of
blocks).

Flutter web and Flutter Linux are dropped (ADR-0038). iOS is added: the
core as an `.xcframework`, the keychain through the secure-storage port,
the same foreground-sync limits ADR-0021 describes for Android.

`frontend/CLAUDE.md`, `frontend/doc/`, the slice registry and
`tool/golden_path_check.py` describe the tree being replaced and are
rewritten here; the golden-path check keeps its role and reads the core's
SQLite file instead of drift's.

## Open questions

- Whether `frontend/` is renamed `mobile/` (F096's layout question,
  settled by then).
- How much of the notes list's masonry (ADR-0031, superseded) is kept: the
  packing over windows of a projection, fed in order, or a simpler grid.
- iOS specifics nobody has met yet: the App Store's expectations of an
  open-source client, background fetch, the share sheet as a way in.
- What the sync indicator (ADR-0032) and the conflict review (ADR-0027 as
  a fallback) look like once forks are rare.

## Left by F101 and F098

- **The copy notice needs a screen.** A device back after the ninety-day
  horizon keeps its unsynced note edits as a copy and raises a notice;
  no shell renders it yet.
- **`bootstrap` is the call a freshly enrolled device makes**: it finds
  the labels and devices records through the settings before it pulls.
- **The facade may be reshaped** for this shell; F101 and F098 built it
  for tests, not for a UI. This shell shapes it first, and F099 may
  move it.
- **Android's TLS pulls in C.** `reqwest` brings `aws-lc-rs` into the
  native builds; the Android cross build either switches TLS to `ring`
  or proves `aws-lc-rs` builds with `cargo-ndk`.

# Goal

The Android app and a new iOS app run over the core with no Dart domain
left, pass the golden path against a stack of this branch, and show a
second device's edits land live in an open editor.

# Acceptance Criteria

- No Dart file outside `presentation/`, the theme, the lifecycle
  observers and the ports remains; `fvm flutter analyze` is clean.
- The golden path passes on an Android device and an iOS simulator against
  a backend of this branch, checked twice over as today: what the screen
  publishes, and the on-device SQLite file.
- A note edited on a second device appears in the phone's open editor
  without closing it.
- Widget tests fake the Dart interface in front of the bindings; no test
  reaches the core.
- `frontend/doc/architecture.md` describes a shell; the slice registry
  matches; ADR-0038's `built_note` names the DOM shell (F099) as what
  remains.

# Evidence

- ADR-0038 r3, r4, r7; ADR-0039 r7; ADR-0022 and ADR-0031 as superseded
- `doc/design-notes/2026-09-16-one-core-thin-shells.md`, forks 1 and 2
- `frontend/doc/architecture.md` and `frontend/CLAUDE.md`, the tree this
  replaces
