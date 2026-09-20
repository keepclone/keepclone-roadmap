# Result: the shell has a tree, and the phone has the core in it

# Commit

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

One commit on `feat/F106-mobile-app-tree-and-build-chain`, not pushed.

# Summary

`mobile/` is an Android-only Flutter app that cross-builds the core,
packs both shipped ABIs, initialises the TLS verifier before anything
opens a socket, and renders `version()` read through the **release**
library on an API 36 emulator. The Dart binding package moved in with
it, and every record that named its old path moved in the same commit.

Three things the reviewer should look at first, because none of them is
what the plan expected:

- **The product's Android floor is now 24, not 23.** Flutter's own tool
  rewrites any `minSdk` literal below 24 in `android/app/build.gradle`,
  on every build, in the file. Android 6 is out. Nobody asked for that
  and it cannot be avoided in that file.
- **R8 is turned off explicitly.** Flutter's Gradle plugin turns it on
  for every release build, and R8 deletes the TLS verifier's Kotlin
  class, which is only ever reached from JNI. The symptom is not a build
  failure; it is every handshake failing.
- **`--target-platform android-arm64,android-x64` is load-bearing** on
  the APK build. Without it Flutter adds an `armeabi-v7a` slice with its
  engine and no core library in it.

`40-log.md` has the reasoning for each.

# What was measured, on the emulator, from the release build

`S23_API_36` (x86_64, API 36), a private CA and a leaf for `IP:10.0.2.2`
in a scratch directory outside the repository, a Python TLS terminator
on 8443 and a plain-HTTP server on 8081. The request goes through
`keepclone_sync::NativeHttp` — the production adapter, so the provider
install this task adds is on the measured path. The probe that made it
is `41-measurement-probe.patch`; it is not in the commit.

```yaml
a CA the person installed themselves, app declaring nothing:
  CA in the user store:      probe tls=200
  CA removed, same build:    probe tls=-1, and the reason logged by
                             rustls-platform-verifier:
                               certificate was not trusted:
                               CertPathValidatorException: Trust anchor
                               for certification path not found
                               → InvalidCertificate(UnknownIssuer)
  verdict: ADR-0042 r4 holds. The app declares no <trust-anchors>, no
           networkSecurityConfig, no usesCleartextTraffic, and the
           person's own CA is honoured; remove it and the handshake
           fails. It is the user store that is read, not a bundled one.

a plain http:// URL at targetSdkVersion=36, app declaring nothing:
  probe cleartext=200, in both trust states
  verdict: reachable. Android's cleartext policy binds the platform's
           own stacks — HttpURLConnection, OkHttp, WebView, anything
           reading the network security configuration — and the core is
           not one of them: it opens its own sockets from Rust. The same
           independence that gives ADR-0042 its trust behaviour puts the
           core outside the cleartext rule too. Nothing has to be
           declared, and nothing prevents it.
```

That second answer fills the gap in `ADR-0042`'s *What a person can
connect to*, which said the spike measured nothing about cleartext. It
does not contradict the record.

The certificate was installed at
`/data/misc/user/0/cacerts-added/<subject_hash_old>.0`. The legacy
`/data/misc/keychain/cacerts-added/` is read by nothing on API 36 — the
same file there, correctly owned, moded and labelled, with no SELinux
denial, produced `UnknownIssuer`. Both were removed and `adb unroot` run
afterwards; the emulator carries no leftover trust.

# Changes

## New — `mobile/`

| Path | What it now does |
|---|---|
| `mobile/.fvmrc`, `pubspec.yaml`, `pubspec.lock`, `analysis_options.yaml`, `.metadata`, `.gitignore` | an Android-only Flutter app pinned to 3.41.9, with `keepclone_core` as a path dependency; `jniLibs/` and `.fvm/` ignored |
| `mobile/CLAUDE.md` | `frontend/CLAUDE.md` minus drift, AppFlowy, `build_runner`, `json_serializable` and the golden-path section, plus what is true only here: Android only, `frontend/` is read-only, the core is reached through one package, and `fvm flutter test` must pass with no core library |
| `mobile/README.md` | what the tree is and the four commands |
| `mobile/lib/main.dart` | opens `libkeepclone_flutter.so` from the APK and renders `core <version>`; the version is injected so the tree can be tested without the library |
| `mobile/test/core_version_screen_test.dart` | the screen with the core faked — two behaviours, no library |
| `mobile/tool/measure/core_version_test.dart` | the same question through the real host library, by path; fails, not skips, when it is not built |
| `mobile/android/**` | the Gradle project: the AAR repository resolved through `cargo metadata`, the `@aar` dependency, `MainActivity` loading the library and calling the verifier, `INTERNET` in the **main** manifest, R8 off, ABIs filtered |
| `mobile/doc/architecture.md`, `architecture/android-build.md` | the index, and how the app is built and run — with six traps |
| `mobile/doc/slices/**` | the fourth registry: one slice, `app`, owning `lib/`, `test/` and `tool/measure/` |

## Moved

`frontend/packages/keepclone_core/` → `mobile/packages/keepclone_core/`,
13 files, `git mv`, contents unchanged but for one false paragraph in its
`README.md`. `git diff main` reports every file as a 100 %-similarity
rename. `flutter_rust_bridge.yaml`'s `rust_root` is three levels up in
both places, so nothing in it moved.

## `core/`

| Path | What changed |
|---|---|
| `rust-toolchain.toml` | `aarch64-linux-android` and `x86_64-linux-android`; no third Android target |
| `Cargo.toml` | `reqwest` on `rustls-no-provider`; `rustls` on `ring`, both without default features |
| `Cargo.lock` | `aws-lc-rs`, `aws-lc-sys` and `cmake` are gone; `ring` is in |
| `crates/keepclone-sync/Cargo.toml` | `rustls` under the non-wasm target |
| `crates/keepclone-sync/src/http/native.rs` | a hand-written `Default` that installs `ring`'s provider beside the client it is for; `new()` is still `default()`, so one implementation covers both call sites |
| `bindings/flutter/Cargo.toml` | `jni` and `rustls-platform-verifier` under `cfg(target_os = "android")` — the only things this crate names that are not the facade |
| `bindings/flutter/src/android.rs` | **new** — the JNI entry point that hands the verifier a `JNIEnv` and the app `Context`, answering 0, 1 or 2 |
| `bindings/flutter/src/lib.rs` | the Android module, with the `allow(unsafe_code)` `#[unsafe(no_mangle)]` needs |
| `doc/architecture/bindings.md` | the package's new path, the Android half and the line that lints it, and two `flutter_rust_bridge` traps |
| `doc/architecture/sync.md` | two traps: the provider panic while a client is *built*, and `dart:io`'s own root bundle |
| `doc/slices/**`, `doc/architecture.md` | the package's new path, in data and in prose |

**No departure from `core/CLAUDE.md` is left in the tree.** The binding
crate depends on the facade, plus two Android-only crates that exist to
hand the platform a context. The measurement probe's `keepclone-sync`
and `tokio` dependencies are gone with it.

## Root documents

| Path | What changed |
|---|---|
| `doc/adr/0042-…` | the cleartext paragraph replaced with the measurement; `built: none` → `built: full`, `built_note` removed. Rationale, alternatives, `binds` and the *Why* / *What this costs* sections untouched |
| `doc/adr/0010-…` | `binds`: the package's new path, plus `mobile/.fvmrc` and `mobile/pubspec.yaml` |
| `doc/adr/0038-…` | `binds`: the package's new path, plus `mobile/lib/**` and `mobile/doc/architecture.md` |
| `doc/architecture/slices/schema.yml`, `README.md` | the `core` registry's roots move; a fourth registry, `mobile`, with two test roots |
| `doc/architecture/traps/schema.yml` | `mobile/doc/` is a scanned root |
| `doc/toolbox.md` | U007's two rows verbatim; six new rows (`mobile` analyze, test, `tool/measure`, format, the Android clippy line, the release APK); three `keepclone_core` rows re-pathed; the preamble now says `fvm` runs in `frontend/` **and** `mobile/` |
| `CLAUDE.md` | the tree block, the commands list, the component rule files, the doc index, the slice registries, and `mobile` in the commit scopes |
| `.gitignore` | the package's `.dart_tool/` follows it |

# Tests

Gate 3, in one pass with the change staged.

```yaml
cd core && cargo fmt --check:                               clean
cd core && cargo clippy --all-targets -- -D warnings:       clean
cd core && cargo test:                                      green
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter
     -- -D warnings:                                        clean
     # the only line that compiles src/android.rs at all
cd core && cargo build -p keepclone-flutter:                ok
cd mobile/packages/keepclone_core && fvm flutter analyze:   clean
cd mobile/packages/keepclone_core && fvm flutter test:      15 pass, 1 FAIL
     # pre-existing on main, see below
cd mobile && fvm flutter analyze:                           clean
cd mobile && fvm flutter test:                              2 pass
cd mobile && fvm flutter test tool/measure:                 1 pass
cd mobile && fvm dart format --output=none
     --set-exit-if-changed .:                               clean
cairn arch check:   exit 0, the same 10 pre-existing notices as baseline
cairn adr check:    no findings
cairn context mobile/lib/main.dart:
     names `dart:io` does not use the platform's trust store
cairn context core/crates/keepclone-sync/src/http/native.rs:
     names `rustls-no-provider` panics while a client is *built*
grep -c aws-lc core/Cargo.lock:                             0
grep -c 'name = "cmake"' core/Cargo.lock:                   0
grep -c linux-android core/rust-toolchain.toml:             2
grep -c armv7-linux-androideabi core/rust-toolchain.toml:   0
git grep 'RustLib\|ExternalLibrary' -- mobile/test | wc -l: 0
git grep 'frontend/packages' -- . ':!doc/design-notes':     0
git grep 'isMinifyEnabled\|proguard' -- mobile | wc -l:     4  ← not 0
git status --porcelain mobile/…/jniLibs:                    empty
ls mobile/linux mobile/web mobile/ios:                      none exists
ls mobile/android/app/proguard-rules.pro:                   does not exist
```

**The one line that reads differently from the gate's expectation** is
`git grep 'isMinifyEnabled\|proguard' -- mobile`, which is 4: the two
lines that turn R8 *off* in `build.gradle.kts`, and two mentions in the
trap explaining why. What the line was asking — no R8, no ProGuard
configuration — is true, and `ls proguard-rules.pro` says so directly.
`40-log.md` has the argument.

**The one red line** is the moved package's vector test:

```text
00:06 +13 -1: storage a meta row survives closing and reopening the file [E]
  Expected: a int that:
    equals <2>
  Actual: <5>
  Which: are not equal
  test/crypto_vectors_test.dart 237:38
```

`_schemaVersion` is pinned at 2 in that test and the storage crate's
`LATEST_VERSION` is 5 — `ed85f0b` added migrations and did not move the
constant. **It is not this branch's.** The test file is byte-identical
to `main`'s (a 100 %-similarity rename) and
`git diff main -- core/crates/keepclone-storage` is empty. Left for
somebody's one-line task rather than fixed here.

Three claims established by hand on the running emulator, from the
release build:

```yaml
version on screen:  the app renders "core 0.1.0", read through
                    lib/x86_64/libkeepclone_flutter.so packed from the
                    release cross build. Screenshot taken.
verifier:           logcat, tag keepclone: "rustls verifier init=0",
                    logged before Flutter has drawn anything
INTERNET:           aapt dump permissions app-release.apk →
                    uses-permission: name='android.permission.INTERNET'
                    — the merged manifest of the release build
```

The two network measurements are above, under *What was measured*.
`arm64-v8a` was cross-built and its ELF checked (`ELF 64-bit LSB shared
object, ARM aarch64`); it was never executed, as there is no arm64
system image on this machine.

# Documentation

Written: `mobile/CLAUDE.md`, `mobile/README.md`,
`mobile/doc/architecture.md`, `mobile/doc/architecture/android-build.md`,
`mobile/doc/slices/README.md` and the `app` slice's two files.

Updated: `doc/toolbox.md` (eight rows added, three re-pathed, the
preamble), `doc/architecture/slices/{schema.yml,README.md}`,
`doc/architecture/traps/schema.yml`, the three ADRs, the root
`CLAUDE.md`, `core/doc/architecture.md`,
`core/doc/architecture/{bindings.md,sync.md}` and `core/doc/slices/**`.

Ten traps are now in the tree where their subject is:

| Claim | Page |
|---|---|
| `rustls-no-provider` panics while a client is *built* | `core/doc/architecture/sync.md` |
| `dart:io` does not use the platform's trust store | `core/doc/architecture/sync.md` |
| `flutter_rust_bridge` turns a failing Dart callback into a Rust panic | `core/doc/architecture/bindings.md` |
| The bridge drops a callback written as a fully-qualified path | `core/doc/architecture/bindings.md` |
| A Flutter release build turns R8 on, and R8 deletes the verifier | `mobile/doc/architecture/android-build.md` |
| The Flutter tool rewrites a `minSdk` below 24 in this file | `mobile/doc/architecture/android-build.md` |
| `--target-platform`, not `abiFilters`, decides what the APK carries | `mobile/doc/architecture/android-build.md` |
| `rustls-platform-verifier` needs a Kotlin component and a JNI call | `mobile/doc/architecture/android-build.md` |
| `rustls-platform-verifier` ignores `network_security_config` | `mobile/doc/architecture/android-build.md` |
| A headless emulator boots with the user locked, and hides every app | `mobile/doc/architecture/android-build.md` |

The last three are U007's, re-bound: its draft bound
`mobile/android/app/src/main/res/xml/`, which this tree deliberately does
not have, so the trap binds the manifest that declares nothing instead.

Deliberately left alone: `doc/design-notes/` (a dated record of what was
thought that day), `frontend/doc/slices/` (`F117`'s), and ADR-0042's
`rationale`, `alternatives` and `binds`.

# Disk

```yaml
worktree:      {keepclone}/keepclone/.claude/worktrees
               agent-a54993eb3a4036e4d
core/target:   17G      # host debug + release, plus two Android ABIs
mobile/build:  674M
free on /:     105 GB
```

Left in place, as asked. `core/target` is this worktree's own; no other
worktree was touched.

# Follow-up

- **The moved package's vector test is red on `main`** — `_schemaVersion`
  2 against `LATEST_VERSION` 5. One line, somebody's task.
- **Turning R8 on is still a task**, and it now has a known failure mode
  and a check that catches it: the user-CA measurement, plus
  `-keep, includedescriptorclasses class org.rustls.platformverifier.**`.
- **`frontend/android/app/build.gradle`'s `minSdk = 23` will be rewritten
  by the next `flutter build` there**, for the same reason `mobile/`'s
  was. Harmless until somebody builds it; `F117` deletes the tree.
- **`cargo ndk` writes unstripped `.so` files.** AGP strips them into the
  APK, so nothing ships oversized, but `jniLibs/` reads 45 % larger than
  what ships.
- **A cleartext base URL now demonstrably works**, which makes "should
  the product offer one, and how loudly should it warn?" a real product
  question. ADR-0042 records the measurement and takes no position.
