# Plan: stand up `mobile/` and the Android build chain

# How this task is worked

```yaml
branch:    one branch, one commit, `Closes F106` in the footer. Never push.
worktree:  an isolated git worktree that is NOT beside the roadmap store.
           `.cairn/roady.yml` says `store: ../roadmap`, which resolves from
           a checkout beside the store and from none that is not. So:
             - read commands take the override:
               `roady task path F106 --roadmap {keepclone}/roadmap`
               `roady roadmap status --roadmap …`
             - the status-writing ones (`task ready`, `task review`,
               `task accept`) take no override by design. **The lead runs
               them from `agent1`.** Do not run them here, and do not
               `git -C` into another checkout — the harness refuses it.
           The store is a shared git repository and another agent is
           preparing F107 in it at the same time. Write inside this task's
           directory and nowhere else; do not commit in the store.
store:     40-log.md and 50-result.md are written in the store, by path,
           not through a status command.
parallel:  F107 executes at the same time, in `core/crates/keepclone-core`.
           The Boundaries below name every `core/` file this task may edit;
           `core/crates/keepclone-core/**` is not one of them.
disk:      about 100 GB free machine-wide and a `core/target` runs 10-25 GB
           before an Android cross build adds per-ABI output. Run `df -h /`
           before the first build and report it in 40-log.md; report
           `du -sh core/target` at the end in 50-result.md. Build only what
           the gate names: no `--all-targets --release`, no third ABI, no
           `cargo build --release` for the host.
```

# Analysis

## What is there today

```yaml
mobile/:            does not exist
frontend/packages/keepclone_core/:
                    13 tracked files. lib/keepclone_core.dart is the barrel;
                    lib/src/rust/ is the generated Dart (4 files, committed);
                    test/crypto_vectors_test.dart opens the host .so by path
                    and fails, not skips, when it is not built;
                    flutter_rust_bridge.yaml points at ../../../core/bindings/
                    flutter — three levels up is the repository root from
                    frontend/packages/<pkg>/ and from mobile/packages/<pkg>/
                    alike, so the move does not change one line of it
core/rust-toolchain.toml:
                    channel 1.98.1, targets = ["wasm32-unknown-unknown"]
core/Cargo.toml:    reqwest = { "0.13", default-features = false,
                    features = ["rustls"] }; no rustls entry. The lock
                    resolves aws-lc-rs -> aws-lc-sys -> cmake
core/crates/keepclone-sync/src/http/native.rs:
                    `#[derive(… Default)]`; `new()` is `Self::default()`,
                    so one hand-written `Default` covers both call sites —
                    `Account::open` (account.rs:109) reaches `new()`
core/bindings/flutter/:
                    Cargo.toml depends on flutter_rust_bridge =2.13.0 and
                    keepclone-core only; src/ is api.rs, frb_generated.rs,
                    lib.rs. api.rs already exposes `version()`
frontend/android/app/build.gradle (Groovy):
                    namespace and applicationId dev.keepclone.keepclone,
                    minSdk 23 with the comment saying why, release signed
                    with the debug keys. INTERNET is in the debug manifest
                    only — U009's finding
.cairn/cairn.yml:   toolchain.pins already lists frontend and mobile
                    (5caa4e3). **No edit is needed here.**
```

## What `cairn context` says about the paths

- `core/Cargo.toml` — outside every registry; bound by ADR-0038 and
  ADR-0042; no trap.
- `frontend/packages/keepclone_core/lib/**` — slice `core/bindings-flutter`,
  which may reach `application` through
  `core/crates/keepclone-core/src/lib.rs`; bound by ADR-0038; the trap
  *The generated default loader path is not the workspace's target dir*
  binds `frontend/packages/keepclone_core/**` and moves with the package.
- `core/doc/architecture/bindings.md` holds seven traps; two of them bind
  `frontend/packages/keepclone_core/…` and have to move with the path.

## Two facts checked in cairn's own source, so the plan does not gamble on them

1. **A cross-registry Dart import is not a crossing.** `arch/imports.py`
   builds the `package:` prefix map *per registry* from that registry's
   own source roots, and an import that matches no prefix and starts with
   `package:` resolves to `None`. So `mobile/lib/main.dart` writing
   `import 'package:keepclone_core/keepclone_core.dart';` — whose target
   is owned by the **core** registry — produces no finding and needs no
   `approved_exceptions` entry. The `mobile` registry's own prefix comes
   from `mobile/pubspec.yaml` beside `mobile/lib`.
2. **The `fvm` guard only reads the word that names the program**, and
   only refuses `fvm` outside a pinned directory and bare
   `flutter`/`dart` anywhere. `cargo`, `cargo ndk`, `adb`, `emulator`,
   `aapt` and `gradle` are not its business. An env assignment in front
   of a command is skipped, so
   `ANDROID_NDK_HOME=… cargo ndk …` passes.

## The machine, verified read-only on 2026-09-21

```yaml
ANDROID_HOME:   ~/Android/Sdk
NDK:            28.2.13676358 present (26.3.11579264 beside it — do not
                let cargo-ndk pick; name it through ANDROID_NDK_HOME)
AVD:            S23_API_36, and it is the only one. x86_64, API 36.
                An emulator is already running as emulator-5554
system images:  android-36 only — there is no arm64 image, so `arm64-v8a`
                is cross-built and ELF-checked, never executed (U007 did
                the same)
cargo-ndk:      4.1.2, already installed
frb codegen:    2.13.0, already installed (not needed: api.rs is untouched)
fvm:            ~/fvm/bin/fvm; frontend/.fvmrc pins 3.41.9
disk:           101 GB free of 913 G at preparation time
```

# Implementation Strategy

Three claims carry the whole task, and each is a phase.

## 1. A new tree, and the Dart package moves into it

`mobile/` is created with `fvm flutter create --platforms=android`, from
inside `frontend/` so the guard is satisfied while `mobile/` has no
`.fvmrc` yet, then given its own `.fvmrc` (3.41.9, the same pin) so every
later `fvm` line runs from `mobile/`. `linux/`, `web/` and `ios/` are
never generated: U008 measured what a `linux/` runner buys (2.5 s a turn)
against what it costs (nineteen generated files tracking the Flutter
pin, already stale in `frontend/`), and `mobile/tool/measure/` — a test
root outside `test/` that opens the host `.so` by path — is what earns
its keep instead.

`frontend/packages/keepclone_core/` moves with `git mv`, so history
follows. Nothing inside it changes: `flutter_rust_bridge.yaml`'s
`rust_root` is three levels up in both places, and the generated Dart is
byte-identical. Every recorded path pointing at the old location moves in
the same commit, because a `binds` glob or a `via` matching nothing
tracked is a finding, not a warning.

## 2. The pins, the provider, and the library on the phone

The crate features and `NativeHttp::default()` are U007's, productised
unchanged. The Android half is two things ADR-0042 says are a handshake
failure at runtime rather than a build error, so both have to be present
before anything is believed: the AAR resolved out of
`rustls-platform-verifier-android` through `cargo metadata`, and
`init_with_env(&mut env, context)` from `MainActivity.onCreate` after
`System.loadLibrary`.

The JNI symbol is `Java_dev_keepclone_keepclone_MainActivity_…`. The
namespace has no underscore in it, so the name needs none of JNI's `_1`
escaping — which is worth keeping when the package is chosen.

`jniLibs/` is build output: `cargo ndk` writes it and Gradle packs it.
It is `.gitignore`d, never tracked, and U007's toolbox row carries the
sentence that says it is stale until the row is run.

## 3. The two measurements, from a release build

Two criteria need the core's own client to open a socket from inside the
app: the user-CA TLS request, and whether a plain `http://` URL is
reachable at `targetSdkVersion=36` with the app declaring nothing.

**How the request is made, decided here.** A temporary Android-only
entry point in the binding crate, beside the verifier's, sends one `GET`
through `keepclone_sync::NativeHttp::default()` and reports the outcome
to `logcat`; `MainActivity` calls it with a URL after the verifier is
initialised. `NativeHttp::default()` and not `::new()` by name is not the
point — they are the same constructor — but the production adapter and
not a look-alike *is*: the provider install this task adds is on that
path, and the measurement proves it runs on Android.

Two shapes were rejected:

- **A `server_info` function on `api.rs`.** It is the call F111 really
  wants, and it cannot be written today: the facade re-exports no `Http`
  implementation (`NativeHttp` is `keepclone-sync`'s and is not in
  `keepclone-core`'s `pub use` list) and `Enrolment::new` needs one plus
  a `SecureStore`. Writing it means editing
  `core/crates/keepclone-core/`, which is F107's crate and is executing
  in parallel, and regenerating `frb_generated.rs` and the four
  generated Dart files, which are F110's. Both costs are larger than the
  criterion.
- **The probe in `MainActivity` over `HttpURLConnection`.** That is the
  platform's client, which is precisely the thing ADR-0042 r4 says
  behaves differently from the core's. It would measure the wrong stack.

The entry point is scaffolding and is written as such: its own module,
`#[cfg(target_os = "android")]`, a doc comment naming the two criteria it
exists for and saying it goes when the bridge carries a real
`server_info`. It is the reason `keepclone-sync` appears as an
Android-only dependency of the binding crate, which is a knowing
departure from `core/CLAUDE.md`'s "a binding sees the facade and nothing
behind it" — record it in `40-log.md` and name it in `50-result.md` so
the reviewer sees it rather than finds it. `cairn arch check` is
unaffected: it reads no `.rs` imports.

**The servers are throwaway and are not committed.** A private CA, a leaf
for `IP:10.0.2.2`, a TLS terminator and a plain-HTTP server all live in
the session's scratchpad directory, as U007's did in a branch nobody
merged. What survives is the sentence in ADR-0042 and the numbers in
`50-result.md`. No toolbox row: this is a one-off that produces a record,
not a check anybody repeats.

## 3a. The probe measures and leaves (the lead's amendment, 2026-09-21)

This overrides every line below and above that has the measurement
entry point landing in the commit. `android_reach.rs`, its Kotlin call
and the Android-only `keepclone-sync`/`tokio` dependency of the binding
crate exist on the task branch only while the two measurements are
taken. Once the numbers are in `50-result.md`:

- save the probe as a patch inside the task directory
  (`git diff -- <the probe's paths> > <task dir>/41-measurement-probe.patch`),
  which is what lets somebody take the measurement again;
- remove the module, the Kotlin call and the dependency, so the binding
  crate depends on the facade alone, as `core/CLAUDE.md` says;
- cross-build again, reinstall, confirm the app still renders
  `version()` from the release library, and run Gate 3 against that
  tree. The commit carries no probe, `Cargo.lock` carries nothing the
  probe pulled in, and there is no departure to name in `50-result.md`.

The verifier's JNI initialisation (`android.rs`) is not the probe and
stays. From F111 on, enrolment against a real server exercises the same
path, which is the standing check.

# Files to Modify

## New — `mobile/`

| Path | Why |
|---|---|
| `mobile/.fvmrc` | the Flutter pin, 3.41.9, the same as `frontend/`; what makes `fvm` work from this tree (ADR-0010) |
| `mobile/.gitignore` | `frontend/`'s, plus `android/app/src/main/jniLibs/` — build output `cargo ndk` writes |
| `mobile/.metadata`, `mobile/analysis_options.yaml`, `mobile/pubspec.yaml`, `mobile/pubspec.lock` | what `flutter create` writes; `name: keepclone`, `keepclone_core` as a path dependency |
| `mobile/CLAUDE.md` | `applyTo: "mobile/**"`; `frontend/CLAUDE.md` minus drift, AppFlowy, `build_runner`, `json_serializable`, the router note and the `golden_path_check.py` section |
| `mobile/lib/main.dart` | initialises `RustLib` over the packed library and renders `version()` |
| `mobile/test/<name>_test.dart` | at least one widget test that passes with **no** core library present |
| `mobile/tool/measure/<name>_test.dart` | opens the host `.so` by path and reads `version()` through it — the shell's contract against the real core with no device |
| `mobile/android/**` | the Gradle project: the AAR repository resolved through `cargo metadata`, the `@aar` dependency, `MainActivity.kt`, and `INTERNET` in the **main** manifest |
| `mobile/doc/architecture.md` | the index this component's pages hang under |
| `mobile/doc/architecture/android-build.md` | how the app is built, what packs the `.so`, the verifier's two halves, how it is run — and three of the traps |
| `mobile/doc/slices/README.md`, `mobile/doc/slices/app/meta.yml`, `mobile/doc/slices/app/app.md` | the fourth registry, so `cairn arch check` passes on a tree that is nearly empty |

## Moved

| From | To |
|---|---|
| `frontend/packages/keepclone_core/**` (13 tracked files) | `mobile/packages/keepclone_core/**` — `git mv`, contents unchanged |

## `core/` — the complete list, so the overlap with F107 is visible

| Path | Why |
|---|---|
| `core/rust-toolchain.toml` | `aarch64-linux-android`, `x86_64-linux-android`; no third Android target |
| `core/Cargo.toml` | `reqwest` on `rustls-no-provider`; `rustls` on `ring`, both `default-features = false` |
| `core/Cargo.lock` | falls out of the above; `aws-lc-rs`, `aws-lc-sys` and `cmake` leave it |
| `core/crates/keepclone-sync/Cargo.toml` | `rustls` under the non-wasm target, for the provider install |
| `core/crates/keepclone-sync/src/http/native.rs` | the hand-written `Default` that installs `ring`'s provider beside the client it is for |
| `core/bindings/flutter/Cargo.toml` | `jni` and `rustls-platform-verifier` under `cfg(target_os = "android")`; `keepclone-sync` and `tokio` there too, for the measurement entry point |
| `core/bindings/flutter/src/lib.rs` | the two Android-only module declarations, with the `allow(unsafe_code)` the `#[unsafe(no_mangle)]` attribute needs under edition 2024 — and the module doc comment on line 8, which names the Dart package's old path |
| `core/bindings/flutter/src/android.rs` | **new** — the JNI entry point that hands the verifier a `JNIEnv` and the app `Context` |
| `core/bindings/flutter/src/android_reach.rs` | **branch-only** — the measurement probe; removed before the commit (3a) |
| `core/doc/slices/bindings-flutter/meta.yml` | `owns` follows the package |
| `core/doc/slices/bindings-flutter/bindings-flutter.md`, `core/doc/slices/README.md`, `core/doc/architecture.md` | the same path, in prose |
| `core/doc/architecture/bindings.md` | four path references, two trap `binds`, and the two frb traps U007 drafted |
| `core/doc/architecture/sync.md` | two traps: `dart:io`'s own root bundle, and the provider panic while a client is built |

**F107's overlap is `core/Cargo.lock` and nothing else that is likely to
collide.** `core/Cargo.toml`'s `[workspace.dependencies]` block is
touched here in two lines; `core/crates/keepclone-core/**` is not touched
at all.

## Root documents

| Path | Why |
|---|---|
| `doc/adr/0010-toolchains-pinned-in-repo.md` | `binds`: the package's new path |
| `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md` | `binds`: the package's new path |
| `doc/adr/0042-the-phones-tls-is-rustls-on-ring.md` | two things: the cleartext paragraph under *What a person can connect to*, which today says the spike measured nothing; and `built`, which is `none` with a `built_note` saying the features, the provider install, the Android component and the JNI call "land together with the build-chain unit of `F100`" — this is that unit, so the field moves to `full` and the note goes, or to `partial` naming exactly what is still missing (`doc/adr/00-RULES.md`: `partial` always names the missing part) |

`ADR-0010` needs no new `revised:` entry. Its 2026-09-16 revision already
says the Rust and `cargo-ndk` pins "land pinned in the repository with the
task that introduces it, with a row in `doc/toolbox.md`" — this task is
that, not a change to the decision.
| `doc/architecture/slices/schema.yml` | the `core` registry's roots move; the `mobile` registry is added |
| `doc/architecture/slices/README.md` | the table row naming where the core registry's Dart half lives |
| `doc/toolbox.md` | U007's two rows verbatim; a row per new toolchain command; three existing `keepclone_core` rows re-pathed; the section preamble that says `fvm` runs from `frontend/` and nowhere else |
| `CLAUDE.md` (root) | the tree block at the top, and the commands list, gain `mobile/` |
| `.gitignore` (root) | line 17 ignores `frontend/packages/keepclone_core/.dart_tool/`; it follows the package |

`git grep -In 'frontend/packages' -- . ':!doc/design-notes'
':!frontend/packages'` names all of them — 32 lines across 12 files at
preparation time, plus the 13 tracked files inside the package itself.
Two of those lines write `frontend/packages` without the package's name
(`doc/toolbox.md`'s regeneration gate and the root `.gitignore`), which
is why the gate greps the shorter string. The design note is excluded
because it is a dated record of what was decided that day, and is not
edited.

# Task Checklist

Three phases. Each ends with its own gate and a handoff entry in
`40-log.md` naming what is done, what the next phase starts from, and
anything found that the plan did not say. A phase is a checkpoint, not a
commit: there is one commit, at the end.

## Phase 1 — the tree, and the package in it

Nothing here needs Rust, the NDK or a device.

1. Baseline first: `cd core && cargo test`, `cd frontend && fvm flutter
   analyze`, `cairn arch check`, `cairn adr check`, `git status
   --porcelain`. Record the result in `40-log.md`; a gate line that was
   already red is not this task's.
2. Create `mobile/` as an Android-only Flutter app, `name: keepclone`,
   namespace and `applicationId` `dev.keepclone.keepclone`, `minSdk 23`
   carrying `frontend/`'s comment about why the floor is 23. No
   `linux/`, no `web/`, no `ios/`.
3. `mobile/.fvmrc` with `3.41.9`; `.fvm/` ignored.
4. `git mv frontend/packages/keepclone_core mobile/packages/keepclone_core`.
   Change nothing inside it.
5. `mobile/pubspec.yaml` takes `keepclone_core` as a path dependency.
6. `mobile/lib/main.dart` renders `version()`; one widget test under
   `mobile/test/` that passes with no core library present; one test
   under `mobile/tool/measure/` that opens the host `.so` by path.
7. The `mobile` registry in `doc/architecture/slices/schema.yml`
   (`source_roots: [mobile/lib]`, `test_roots: [mobile/test,
   mobile/tool/measure]`), and `mobile/doc/slices/` with one slice
   owning all three. The `core` registry's two roots move.
8. Every other recorded path that named `frontend/packages/keepclone_core`
   moves with it — the two ADRs' `binds`, the two trap `binds` on
   `core/doc/architecture/bindings.md`, the slice registry files, the
   three `doc/toolbox.md` rows, and the prose in `core/doc/`.
9. `mobile/CLAUDE.md`, `mobile/doc/architecture.md`, and the root
   `CLAUDE.md`'s tree block.

**Gate 1**

```sh
cd mobile && fvm flutter analyze                       # clean
cd mobile && fvm flutter test                          # green
git grep -In 'RustLib\|ExternalLibrary' -- mobile/test | wc -l   # 0
cd frontend && fvm flutter analyze                     # still clean
cairn arch check && cairn adr check                    # no findings
git ls-files frontend/packages | wc -l                 # 0
git grep -In 'frontend/packages' -- . ':!doc/design-notes' | wc -l   # 0
ls mobile/linux mobile/web mobile/ios                  # each: No such file
```

## Phase 2 — the pins, the provider, and the app on the emulator

10. `core/rust-toolchain.toml`: the two Android targets.
11. `core/Cargo.toml` and `core/crates/keepclone-sync/Cargo.toml`: the
    features; `NativeHttp`'s hand-written `Default` installing `ring`'s
    provider, with the reason in the doc comment — a shell that forgot
    would find out at the first request, and installing twice is not an
    error.
12. `core/bindings/flutter/src/android.rs` and its Cargo entries: the
    verifier's JNI entry point, returning a code the Kotlin side logs.
13. `mobile/android`: the `cargo metadata` lookup for the AAR's maven
    directory, `metadataSources { artifact() }`, the
    `rustls:rustls-platform-verifier:0.1.1@aar` dependency, and
    `MainActivity.onCreate` calling the entry point after
    `System.loadLibrary`.
14. `INTERNET` moves into `mobile/android/app/src/main/AndroidManifest.xml`.
    No `networkSecurityConfig` and no `usesCleartextTraffic` are declared —
    ADR-0042 r4 says the verifier does not read them, and declaring
    nothing is what the TLS criterion asks to be true.
15. Cross-build both ABIs into `jniLibs/`, build the release APK, install
    it on `S23_API_36`, and read `version()` off the screen.

**Gate 2**

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test                                   # green
grep -c aws-lc core/Cargo.lock                          # 0
grep -c 'name = "cmake"' core/Cargo.lock                # 0
grep -c 'linux-android' core/rust-toolchain.toml        # 2
grep -c 'armv7-linux-androideabi' core/rust-toolchain.toml   # 0
cd core && ANDROID_NDK_HOME=$ANDROID_HOME/ndk/28.2.13676358 \
  cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter               # exit 0
file mobile/android/app/src/main/jniLibs/arm64-v8a/libkeepclone_flutter.so
file mobile/android/app/src/main/jniLibs/x86_64/libkeepclone_flutter.so
git status --porcelain mobile/android/app/src/main/jniLibs   # nothing tracked
```

Claims Gate 2 has to establish, by whatever means the run allows:

- the app on the emulator shows the core's `version()`, read through the
  **release** library, and the screen is what says so;
- the verifier's initialisation reports success before any request;
- `INTERNET` is in the **merged** manifest of the release build, which is
  what `aapt dump permissions` on `app-release.apk` answers.

## Phase 3 — the measurements, the records, and the commit

16. `core/bindings/flutter/src/android_reach.rs` and the Kotlin call.
17. In the scratchpad, outside the repository: a private CA, a leaf for
    `IP:10.0.2.2`, a TLS terminator, and a plain-HTTP server. Install the
    CA in the emulator's **user** trust store.
18. From the **release** build, establish two claims and their evidence:
    - a TLS request to the private-CA server succeeds with the app
      declaring nothing; and, so the result is not a bundled-roots
      accident, the same request fails when the CA is not installed;
    - whether a plain `http://` request from the core is reached or
      refused at `targetSdkVersion=36`, and if refused, exactly what the
      app would have to declare.
19. `ADR-0042`: replace the sentence under *What a person can connect to*
    saying the spike measured nothing about cleartext with what was
    measured, and move `built` off `none` — the `built_note` says this
    unit is where the record gets built. Rationale, alternatives and the
    argument stay as they are; this is not a revision of the decision.
20. `doc/toolbox.md`: U007's two rows verbatim, the rows for every other
    toolchain command this task introduces, and the preamble sentence
    about where `fvm` runs.
21. The traps, each a heading stating the claim, a `trap:` block, then the
    prose:

    | Claim | Page | `binds` |
    |---|---|---|
    | `dart:io` does not use the platform's trust store | `core/doc/architecture/sync.md` | `mobile/lib/**`, `core/crates/keepclone-sync/src/ports.rs` |
    | `rustls-no-provider` panics while a client is *built* | `core/doc/architecture/sync.md` | `core/crates/keepclone-sync/src/http/native.rs` |
    | `rustls-platform-verifier` needs a Kotlin component and a JNI call | `mobile/doc/architecture/android-build.md` | `mobile/android/app/build.gradle.kts`, `core/bindings/flutter/src/android.rs` |
    | `rustls-platform-verifier` ignores `network_security_config` | `mobile/doc/architecture/android-build.md` | `mobile/android/app/src/main/AndroidManifest.xml` |
    | A headless emulator boots with the user locked, and hides every app | `mobile/doc/architecture/android-build.md` | `mobile/android/app/src/main/AndroidManifest.xml` |
    | `flutter_rust_bridge` turns a failing Dart callback into a Rust panic | `core/doc/architecture/bindings.md` | `core/bindings/flutter/src/api.rs` |
    | The bridge drops a callback written as a fully-qualified path | `core/doc/architecture/bindings.md` | `core/bindings/flutter/src/api.rs` |

    U007 drafted the third one's `binds` as
    `mobile/android/app/src/main/res/xml/`, which this tree deliberately
    does not have; a glob matching nothing tracked is a finding, so it
    binds the manifest that declares nothing instead.
22. `50-result.md`, `du -sh core/target`, and the proposed commit message.

**Gate 3 — the done gate**

Run it with the change staged or committed: four lines below are
`git grep` and `git status`, and neither sees an untracked file.

**The host lines do not compile the Android-only modules.**
`#[cfg(target_os = "android")]` keeps `android.rs` and
`android_reach.rs` out of `cargo clippy --all-targets` and out of what
`cargo fmt` walks, so a warning in them survives every host line and
surfaces only in the cross build. The gate has to lint them for the
Android target as well — `cargo ndk` takes a cargo subcommand, so
`cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings` is the
shape; if it will not run, say so in `40-log.md` and settle it another
way rather than dropping the claim.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter analyze
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test                       # test/ only
git grep -In 'RustLib\|ExternalLibrary' -- mobile/test | wc -l   # 0
cd mobile && fvm flutter test tool/measure          # the host .so, by path
cd mobile && fvm dart format --output=none --set-exit-if-changed .
cairn arch check
cairn adr check
cairn context mobile/lib/main.dart      # names the dart:io trap
cairn context core/crates/keepclone-sync/src/http/native.rs
                                        # names the provider trap
grep -c aws-lc core/Cargo.lock                              # 0
grep -c 'armv7-linux-androideabi' core/rust-toolchain.toml  # 0
git grep -In 'frontend/packages' -- . ':!doc/design-notes' | wc -l   # 0
git grep -In 'isMinifyEnabled\|proguard' -- mobile | wc -l    # 0
git status --porcelain mobile/android/app/src/main/jniLibs    # empty
git status --porcelain                  # only this task's files
```

And by hand, on the running emulator, from the release build:

```sh
cd mobile && fvm flutter build apk --release
$ANDROID_HOME/build-tools/*/aapt dump permissions \
  mobile/build/app/outputs/flutter-apk/app-release.apk | grep INTERNET
adb install -r mobile/build/app/outputs/flutter-apk/app-release.apk
adb logcat -d | grep keepclone       # version, verifier code, both reaches
```

# Boundaries

**`frontend/` is a read-only reference.** The only change to it is
`git mv frontend/packages/keepclone_core …` moving a directory out.
Nothing under `frontend/lib/`, `frontend/test/`, `frontend/android/`,
`frontend/doc/`, `frontend/pubspec.yaml`, `frontend/.fvmrc` or
`frontend/tool/` is edited, and `frontend/doc/slices/` keeps its
registry — F117 removes it, not this task.

**`core/crates/keepclone-core/**` is F107's and is not touched**, nor is
any other crate under `core/crates/` except
`keepclone-sync/Cargo.toml` and `keepclone-sync/src/http/native.rs`.
If something in this task appears to need a change in the facade, that
is the signal to stop and report, not to make it.

**`core/bindings/flutter/src/api.rs` and `frb_generated.rs` are not
edited, and nothing is regenerated.** The bridge's shape is F110's, and
the four generated Dart files move with `git mv` byte for byte. If
`flutter_rust_bridge_codegen generate` is ever run here, its output must
be identical to what was moved.

**No R8, no ProGuard.** `isMinifyEnabled` keeps its default and no
`proguard-rules.pro` is written. The keep rule for
`org.rustls.platformverifier.**` belongs to the separate task that turns
R8 on.

**No third ABI.** `armv7-linux-androideabi` is not added to
`rust-toolchain.toml` and `armeabi-v7a` is not passed to `cargo ndk`.

**No `linux/`, `web/` or `ios/` under `mobile/`**, and no platform is
added to `mobile/` "while we are here". `fvm flutter create
--platforms=linux .` regenerates a runner in one command when somebody
wants to look at the app on a desktop, and it is ignored rather than
tracked.

**`jniLibs/` is never tracked.** It is `cargo ndk`'s output; a committed
`.so` is a 6 MB binary in the history that the next build contradicts.

**No screen beyond what renders `version()`.** No `flutter_bloc`, no
`freezed`, no theme, no router, no second route, no `core_client`
interface. Those are F110 and the units after it; a screen written here
is a screen F112 deletes.

**`.cairn/cairn.yml` is not edited.** `mobile` is already pinned
(`5caa4e3`).

**`doc/design-notes/` is not edited.** A note is a dated record of the
thinking on the day it was written, and one of them says the package
lives under `frontend/packages/`. That was true when it was written; a
note corrected after the fact stops being evidence of anything.

**ADR-0042 gains one measured paragraph and loses one sentence.** Its
`rationale`, `alternatives`, `binds` and *Why*/*What this costs* sections
are not revised, and no new ADR is written. If the cleartext measurement
contradicts the record rather than filling its gap, stop and report.

**Nothing is done to the machine-wide stack.** No `docker compose`
anything, no rebuild, no new AVD, no deleting or re-creating
`S23_API_36`, and no attempt at the system trust store — U007 spent a
day proving the Conscrypt APEX overlay does not reach apps, and the
user store is the case a self-hoster is actually in.

**The store is shared.** Write only inside F106's task directory. Do not
commit in the store, do not run `roady task ready`, and do not touch
another task's files — F107 is being prepared and executed in the same
store at the same time.

# Definition of done

The gate is Gate 3 above, run in one pass with the change in the index,
plus:

- `40-log.md` carries the baseline, the three handoffs, and anything the
  plan got wrong;
- `50-result.md` carries the proposed commit message, the two
  measurements with their numbers, `du -sh core/target`, and the
  Android-only `keepclone-sync` dependency named as the knowing
  departure it is;
- one commit on the task branch, proposed to the maintainer, never
  pushed:

```text
feat(mobile): give the shell a tree of its own, and a phone build

mobile/ is a Flutter app that loads the core's release library and
answers from it, on the pins U007 measured and the TLS ADR-0042
chose: rustls on ring, with the platform verifier's Android half
packed and initialised before the first request. The Dart binding
package moves in with it, because frontend/ goes away and fvm runs
only where the toolchain is pinned.

Closes F106
```

# Risks

| Risk | What would show it | What to do |
|---|---|---|
| The verifier's AAR declares a `minSdk` above 23, and the manifest merger refuses the build | a merger error naming `rustls-platform-verifier` and `minSdkVersion` | raise `minSdk` to what the AAR requires, record it in `40-log.md` and call it out in `50-result.md` as a product-floor change the maintainer did not ask for. ADR-0042's verifier is not the thing that gives way |
| `cargo metadata` in `build.gradle.kts` resolves nothing, because the crate is only a dependency under `cfg(target_os = "android")` | `rustls-platform-verifier-android not found` from the Gradle function | U007 passed `--filter-platform aarch64-linux-android` and `--manifest-path <repo>/core/Cargo.toml`; the path from `mobile/android/app/` to `core/` is a different number of levels than from the spike's location |
| Gradle looks for a `.jar` and reports "Could not find" | exactly that message | the coordinate has to end in `@aar` and the repository needs `metadataSources { artifact() }` — there is no POM to read packaging from |
| The app installs and starts but shows nothing, and `am start` says the activity does not exist | `adb shell dumpsys user` reports `RUNNING_LOCKED` | it is the locked-user trap, not a manifest bug: `KEYCODE_WAKEUP` then keyevent 82. It has a trap of its own in this task |
| `cargo test` goes red with *"No rustls crypto provider is configured"* | two `keepclone-core --test account` tests | the provider install is missing or is not on the path `Account::open` takes — `new()` is `default()`, so one `Default` covers both |
| Disk runs out mid-build and another agent's worktree is the casualty | `df -h /` below a few GB, or a linker failure | check before starting, build only the gate's targets, and `cargo clean -p` rather than a full clean if space has to be found |
| `fvm` is refused because the shell's working directory is not what the payload reports | the guard's refusal, carrying the command that works | send the suggested command back unchanged; each gate line already carries its own `cd` |
| The move leaves a dangling reference nobody greps for | `cairn arch check` or `cairn adr check` reports a `binds` matching nothing | the gate's `git grep` line for the old path is what catches the prose; the two checks catch the records |
| The cleartext answer turns out to be "refused", and the criterion then asks what the app must declare | a `Unreachable` from the plain-HTTP probe | record what would be needed (`usesCleartextTraffic` or a `networkSecurityConfig` naming the host) as the measured answer in ADR-0042. **Do not add either declaration to `mobile/` in this task** — the TLS criterion requires the app to declare nothing |
