# Stand up the mobile app tree and its Android build chain

# Abstract

There is no Flutter tree that can build the core for a phone: `mobile/`
does not exist, no Android target is pinned, and the TLS route ADR-0042
decided is not in the tree.

# Context

Unit 1 of `F100`. It is the floor every other unit stands on: an Android
app, built from a tree of its own, that loads the core's release `.so`
and answers from it. Nothing about the application API, the bridge or a
screen is in scope — `version()` through the real library is the whole of
the proof.

`F100`'s cut note settles that the shell is built in a **new tree**,
`mobile/`, with a clean analyzer and a clean slice registry from its
first commit, and that `frontend/` stays a read-only reference until
`F117` deletes it. Android only: there is no Mac, and iOS is `F037`.

`U007` proved the chain end to end on an API 36 emulator and measured the
three TLS routes; `ADR-0042` took `rustls` on `ring` with
`rustls-platform-verifier` out of it. Everything below is that result
turned into the tree, not re-derived: `U007`'s `50-result.md` carries the
pins, the two drafted `doc/toolbox.md` rows in the page's own shape, six
drafted traps, and the `NativeHttp::default()` fix that keeps
`rustls-no-provider` from panicking while `reqwest` *builds* a client.

## What has to land

```yaml
the tree:
  mobile/                      a Flutter app, Android only. No linux/,
                               no web/, no ios/ (U008: the Linux runner
                               does not earn its keep; F037 owns ios/)
  mobile/CLAUDE.md             the skeleton, applyTo: "mobile/**";
                               frontend/CLAUDE.md is its model, minus
                               drift, AppFlowy and build_runner
  mobile/tool/measure/         a test root outside test/ that opens the
                               host .so by path — what U008 says earns
                               its keep in place of a desktop runner
the dart package:
  frontend/packages/keepclone_core/  moves to mobile/packages/
                               keepclone_core/ (decided below)
the pins (ADR-0010):
  rust-toolchain.toml          + aarch64-linux-android, x86_64-linux-
                               android (armeabi-v7a measured, not shipped)
  cargo-ndk                    4.1.2, --locked
  NDK                          28.2.13676358, named through
                               ANDROID_NDK_HOME rather than discovered
  ABIs shipped                 arm64-v8a, x86_64
the TLS (ADR-0042):
  core/Cargo.toml              reqwest default-features = false,
                               features = ["rustls-no-provider"];
                               rustls default-features = false,
                               features = ["ring"]
  NativeHttp::default()        installs ring's provider beside the client
                               it is for (U007: without it two existing
                               keepclone-core tests fail with "No rustls
                               crypto provider is configured", thrown
                               while building the client)
  the verifier                 rustls:rustls-platform-verifier:0.1.1@aar,
                               resolved out of the crate through
                               `cargo metadata`, with metadataSources
                               { artifact() }; @aar is load-bearing
  the JNI call                 init_with_env(&mut env, context) from
                               MainActivity.onCreate after
                               System.loadLibrary, answered by an
                               extern "system" fn in the Flutter binding
the docs:
  doc/toolbox.md               U007's two drafted rows, verbatim
  the six traps                each onto the page its subject already
                               has, not into a new file
```

## Decided here: the `keepclone_core` package moves

`frontend/packages/keepclone_core/` becomes
`mobile/packages/keepclone_core/`. Referencing it across the trees is not
an option that survives: `F117` deletes `frontend/`, and the `fvm` guard
refuses `fvm` anywhere whose effective directory is not under
`frontend/`, so a package that stays there cannot be analysed once the
shell is the thing being worked on. Two records move with it, in this
task's commit:

- `ADR-0038`'s `binds` entry `frontend/packages/keepclone_core/**`
- `doc/architecture/slices/schema.yml`, whose `core` registry lists
  `frontend/packages/keepclone_core/lib` as a source root and
  `frontend/packages/keepclone_core/test` as a test root, with a comment
  explaining that the Dart half lives under `frontend/` "because `fvm`
  runs only there"

The same file gains a **fourth registry**, `mobile:`, with
`source_roots: [mobile/lib]` and `test_roots: [mobile/test]`, and
`mobile/doc/slices/` gets enough of a registry for `cairn arch check` to
pass on a tree that is still nearly empty. `frontend`'s registry is left
alone; `F117` removes it.

## Open questions

- **The `fvm` guard does not know about `mobile/`, and it is not in this
  repository.** `.claude/settings.json` wires a `PreToolUse` hook to
  `cairn guard bash`, which refuses `fvm` outside `frontend/`; the
  directory is the constant `FRONTEND = "frontend"` in cairn's own
  `bin/cairn_lib/guard/command.py`, outside every keepclone checkout.
  Until that admits `mobile/`, no `fvm flutter analyze` and no
  `fvm flutter test` can run in the new tree, and this task cannot
  finish. Whether it becomes a list read from `.cairn/cairn.yml`, or a
  second hardcoded name, is the maintainer's call in the cairn
  repository. **This blocks preparation, not just execution.**
- Whether `armeabi-v7a` is dropped from the pin entirely or kept as a
  measured-not-shipped target. `U007` built it; nothing ran on it.
- Whether R8 is turned on for the release build in this task. It is off
  in `U007`'s spike, and the keep rule for
  `org.rustls.platformverifier.**` is drafted but untested.

# Goal

`mobile/` builds and installs an Android app that loads the core's
**release** `.so` through the existing Flutter binding and shows the
core's `version()` on screen, with `rustls` on `ring` and the platform
verifier in the graph, on pins recorded where `ADR-0010` says pins live.

# Acceptance Criteria

- `cd core && ANDROID_NDK_HOME=$ANDROID_HOME/ndk/28.2.13676358 cargo ndk
  -t arm64-v8a -t x86_64 -o ../mobile/android/app/src/main/jniLibs build
  --release -p keepclone-flutter` exits 0 and writes both `.so` files;
  `file` reports the right architecture for each.
- The app starts on an emulator and renders the core's `version()` read
  through the release library. A debug library is not the proof — `U008`
  measured it ten times slower and nineteen times larger.
- `cd mobile && fvm flutter analyze` is clean, and `fvm flutter test`
  passes with **no core library present** (the tree has at least one
  widget test that proves it).
- `core/Cargo.lock` contains no `aws-lc` and no `cmake`
  (`grep -c aws-lc` answers 0), and `cd core && cargo test` is green —
  the `NativeHttp::default()` provider install is what keeps the two
  `keepclone-core --test account` tests up.
- **The release manifest declares `INTERNET`.** `U009` found the
  permission only in the debug manifest, so a release build has no
  network at all. Checked by reading the merged manifest of a release
  build, not the source one.
- **Whether the core reaches a plain `http://` server from a release
  build on Android is measured, and the answer is written into
  `ADR-0042`'s "What a person can connect to" section**, which today
  says the spike measured nothing about it. Two readings disagree and
  only a run settles it: the platform's cleartext policy binds Java HTTP
  stacks and WebView, while the core opens its own sockets from Rust
  through `reqwest` and may not be bound by it; `U009` read the merged
  manifest and found neither `usesCleartextTraffic` nor a
  `networkSecurityConfig`, at `targetSdkVersion=36`. Measure against a
  cleartext server from the release build; if it is refused, record what
  the app must declare.
- A TLS request from the app reaches a server whose certificate chains
  to a CA installed in the phone's **user** trust store, with the app
  declaring nothing (`ADR-0042` r4). If it fails, the AAR or the JNI call
  is missing — neither is a build error.
- `doc/toolbox.md` carries `U007`'s two rows, including the sentence that
  `jniLibs/` is stale until the row is run, and every toolchain command
  this task introduces has a row.
- `U007`'s six traps are on the pages their subjects have, in
  `doc/architecture/traps/schema.yml`'s shape, and `cairn context
  mobile/lib/main.dart` hands them back.
- `cairn arch check` and `cairn adr check` pass; `mobile/` is a registry
  and no file in it is unowned. `ADR-0038`'s `binds` names
  `mobile/packages/keepclone_core/**`.
- `mobile/CLAUDE.md` exists and says what `frontend/CLAUDE.md` says minus
  what this tree does not have.

# Evidence

- `U007`'s `50-result.md` — the three routes, the trust table, the pins,
  the two drafted `doc/toolbox.md` rows, the six drafted traps, the
  iteration numbers (~11 s from a Rust edit to a running app)
- `ADR-0042` (r1, r2, r4, r5) and `ADR-0010`; `ADR-0038` r3, r7
- `U008`'s `50-result.md` and
  `doc/design-notes/2026-09-20-working-over-the-bridge.md` — why there is
  no `linux/` runner and what `tool/measure/` is for
- `U009`'s `50-result.md` — the `INTERNET` permission and the cleartext
  reading
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`,
  fork 3 — why a new tree
