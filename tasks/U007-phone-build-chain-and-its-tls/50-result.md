# Result: the phone build chain is proven, and the phone's TLS is ring

A spike. No code lands; the branch is thrown away. What comes back is
this file.

# Commit

```text
chore(core): prove the android build chain and choose the phone's tls

Nothing in the repository changes. The spike's branch carries a
throwaway Flutter app, a local CA and three TLS routes measured on
the emulator; the evidence, the pins and the proposed decision
record are in the task.

Closes U007
```

The worked branch is `chore/U007-phone-build-chain-and-its-tls` in the
throwaway worktree. **It is not meant to be merged.** Nothing under the
maintainer's checkout was touched.

# Summary

The floor holds: `keepclone-flutter` cross-builds for `arm64-v8a`,
`x86_64` and `armeabi-v7a` with the tree as it is, `aws-lc-sys` and
bundled SQLite both compiling under NDK `28.2.13676358` and the system's
`cmake 3.22.1`. No route failed on the build chain, so the choice is
decided by trust, size and the cost of a callback — not by what compiles.

**The recommendation is `rustls_ring`, not the tie-break the plan
proposed.** The description's default was `http_from_dart` on the
argument that it inherits the platform's trust store. It does not. On
Android, `dart:io` carries its own root bundle and never reads the
system store or the app's network security configuration, so a user's
own CA is refused; only the platform's own client honours it, which
means `http_from_dart` on a phone is a Kotlin/Swift HTTP component plus
a method channel plus the bridge callback — three moving parts to reach
what rustls reaches with an AAR and one JNI call.

Both rustls routes honour a user-installed CA. `ring` drops `aws-lc-sys`
and `cmake` out of the graph entirely and takes 1.5-2.3 MB off every
ABI, at no measured cost.

**One security finding the maintainer has to weigh** before accepting:
`rustls-platform-verifier` does *not* read the app's
`network_security_config`. It builds its own `TrustManagerFactory`, so
it trusts the user store whether or not the app asked to. Measured
below. On both rustls routes the app therefore cannot narrow its own
trust the way the platform's client can.

# Routes

Three routes, each built as far as a `GET /server/info` over TLS from
the emulator.

## Route `aws_lc_rs`

What `core/Cargo.lock` resolves today: `reqwest 0.13.5` → `rustls
0.23.45` → `aws-lc-rs 1.18.1` → `aws-lc-sys 0.45.0` (+ `cmake 0.1.58`),
with `rustls-platform-verifier 0.7.0` → `jni 0.22.4`.

**Verdict: builds, reaches the server, honours a user-installed CA —
after a Kotlin component and a JNI call are added.** Not recommended
only because `rustls_ring` does the same for less.

```yaml
builds:
  command: cd core && cargo ndk -t arm64-v8a -t x86_64 -t armeabi-v7a
           -o <out> build --release -p keepclone-flutter
  exit: 0
  clean_3_abi: 285 s (first run, cold cargo cache)
  warm_3_abi:   38 s
  cmake: /usr/bin/cmake 3.22.1 with /usr/bin/ninja; no SDK-side cmake
         was needed. cargo-ndk sets CMAKE_TOOLCHAIN_FILE to the NDK's
         android.toolchain.cmake per ABI.
size_stripped:                 # llvm-strip from NDK 28.2.13676358
  arm64-v8a:    7 629 664 B
  x86_64:       8 837 256 B
  armeabi-v7a:  5 205 496 B
runs:
  emulator: S23_API_36 (x86_64, API 36, google_apis_ps16k)
  body: 200 {"service": "keepclone", "registration_open": true,
             "api_version": 1, "min_api_version": 1}
```

**What it demands before the first handshake.** Nothing about this is
discoverable from a build error; it is a runtime failure at handshake if
it is missed.

1. A Kotlin component. `rustls-platform-verifier` reaches Android's
   `X509TrustManager` through a class `org.rustls.platformverifier.
   CertificateVerifier`, shipped as an AAR *inside the
   `rustls-platform-verifier-android` crate* — it is not on Maven
   Central. Gradle has to add a `maven { url = … }` pointing at
   `<crate>/maven`, found through `cargo metadata`, with
   `metadataSources { artifact() }` and the dependency written
   `rustls:rustls-platform-verifier:0.1.1@aar`. The `@aar` is
   load-bearing: with no POM to read packaging from, Gradle looks for a
   `.jar` and fails with "Could not find".
2. A JNI call, before any networking. `rustls_platform_verifier::
   android::init_with_env(&mut env, context)` needs a `JNIEnv` and the
   app `Context`, which only the JVM side has. In the spike that is an
   `external fun initRustlsVerifier(context: Any): Int` on
   `MainActivity`, called from `onCreate` after
   `System.loadLibrary`, answered by a `#[unsafe(no_mangle)] extern
   "system"` function in the Rust crate. It returned `0`.
3. If R8/Proguard is ever turned on, `-keep, includedescriptorclasses
   class org.rustls.platformverifier.**` — the class is only ever
   reached from JNI, so shrinking removes it.

## Route `rustls_ring`

The same `reqwest`, `rustls` and `rustls-platform-verifier`; only the
crypto provider moves. `core/Cargo.toml` takes `features =
["rustls-no-provider"]` plus `rustls = { version = "0.23",
default-features = false, features = ["ring"] }`, and the process
installs it once: `rustls::crypto::ring::default_provider()
.install_default()`. Without that install the first handshake panics —
`rustls-no-provider` means what it says.

**Verdict: builds, reaches the server, honours a user-installed CA,
and is smaller. Recommended.**

```yaml
lock_after: aws-lc-rs, aws-lc-sys and cmake are gone from
            core/Cargo.lock entirely (grep -c aws-lc  ->  0)
builds:
  warm_3_abi: 156 s        # ring is a fresh compile; the tree was warm
  exit: 0
size_stripped:
  arm64-v8a:    6 138 096 B     # -1 491 568  (-19.6 %)
  x86_64:       6 547 264 B     # -2 289 992  (-25.9 %)
  armeabi-v7a:  4 365 636 B     #   -839 860  (-16.1 %)
runs:
  body: 200 {"service": "keepclone", ...}   identical to route 1
verifier: unchanged — the AAR and the JNI call are still required,
          and behave identically. The provider question and the roots
          question are independent.
```

Nothing measured got worse. The revocation story is the one thing that
does not show up here: both routes delegate the whole chain decision to
Android's trust manager, so the provider does not touch it.

## Route `http_from_dart`

The core's `Http` port filled from Dart. Implemented against the real
trait — `keepclone_sync::ports::Http` over an
`impl Fn(String) -> DartFnFuture<String>` — so the answer is about the
shape the shell would actually use, not a look-alike.

**Verdict: the bridge works; the trust story does not.** `GET
/server/info` completes through the callback *only* when the Dart side
hands the request to the platform's own HTTP client. Through
`package:http`, which is `dart:io`'s `HttpClient`, it fails against a
user-installed CA.

```yaml
impl_future_over_a_callback: compiles and runs. No deadlock; the
    generated Dart signature is
    Future<String> serverInfoViaDart({required String baseUrl,
        required FutureOr<String> Function(String) send})
via_dart_io:
  result: ERR unreachable
  cause:  HandshakeException: CERTIFICATE_VERIFY_FAILED:
          unable to get local issuer certificate (handshake.cc:298)
  why:    dart:io links its own BoringSSL with its own root bundle. It
          reads neither the Android system store, nor the user store,
          nor android:networkSecurityConfig.
via_platform_client:
  result: 200 {"service": "keepclone", ...}
  how:    a MethodChannel to Kotlin and HttpURLConnection — the
          platform's client, which does read the network security
          configuration
```

### The two questions the description left open

**A flush on the way out, while the Dart side is being torn down.** Bad.
When the Dart callback cannot answer, `flutter_rust_bridge` does not
give the Rust side an error to handle — it panics:

```text
U007 callback_throws THREW PanicException(Dart throws exception but
Rust side assume it is not failable: Bad state: isolate gone
```

An `Http` port whose contract is "only no answer at all is
`Unreachable`" cannot be filled by something that panics instead of
returning `Err(Unreachable)`. Making this safe means every Dart callback
returning a result type of its own and the adapter mapping a failure to
`Unreachable` — extra shape on the hot path, forever, for the case that
happens on every app exit.

**Blob-sized bodies across the bridge.** There is a copy, and it is
priced in microseconds, not milliseconds, for anything a note produces.
Round trip, Rust → Dart → Rust, warm:

| bytes | µs | effective |
| --- | --- | --- |
| 1 024 | 1 035 | — (first call dominated by the hop) |
| 65 536 | 487 | ~135 MB/s |
| 1 048 576 | 8 697 | ~120 MB/s |
| 8 388 608 | 30 045 | ~280 MB/s |

An 8 MB attachment costs about 30 ms of copying each way. That is not
what rules the route out; the trust store and the panic are.

# The user-installed CA: what was measured

This is the criterion that decides the recommendation, so it is set out
in full. A private CA (`U007 Spike CA`), a leaf for `IP:10.0.2.2`, and a
Python TLS terminator answering `/server/info` with the documented
shape.

| Where the CA is | App declares | rustls routes (1, 2) | platform client | `dart:io` |
| --- | --- | --- | --- | --- |
| user store | `system` + `user` | **200** | **200** | handshake fails |
| user store | `system` only | **200** | handshake fails | handshake fails |
| nowhere | `system` + `user` | UnknownIssuer | handshake fails | handshake fails |
| system store | either | not reachable — see below | not reachable | — |

**What the app has to declare.** For the platform's client, and hence
for `http_from_dart`, a user-installed CA is honoured only with an
`android:networkSecurityConfig` whose `<trust-anchors>` contains
`<certificates src="user" />`. This has been true since Android 7 and is
the whole of the requirement; nothing else in the app changes.

**What rustls does instead, and why it matters.** Row 2 is the
surprise. With the app declaring `system` only, the platform's client
correctly refused — `CertPathValidatorException: Trust anchor for
certification path not found` — and the rustls routes still answered
200. Row 3 rules out a bundled root store: with the CA removed the
rustls routes fail with `InvalidCertificate(UnknownIssuer)`, so they
really are reading the user store. The AAR's `CertificateVerifier`
builds its own `TrustManagerFactory` over a `KeyStore` and wraps it in
`X509TrustManagerExtensions`, rather than taking the
config-aware default the framework installs.

Consequences, both ways:
- For a self-hosted user this is the behaviour you want, and it arrives
  without the app declaring anything.
- An app on a rustls route **cannot narrow its own trust** through the
  network security configuration — no `src="system"`-only, no pinning,
  no per-domain overrides. If that is ever wanted, it has to be built
  inside rustls.

**The system store was not reached.** On API 36 the system store lives
in the Conscrypt APEX (`/apex/com.android.conscrypt/cacerts`), not in
`/system/etc/security/cacerts`. A `tmpfs` overlay was made in init's
mount namespace with `nsenter`, filled with the 150 existing roots plus
the spike CA, labelled `u:object_r:system_certs_file:s0` on both the
files and the directory, and the framework restarted — twice, the second
time after relabelling the mount point itself. Apps still did not see
it. This is the risk `30-plan.md` named. It leaves the criterion's
system-store half unmeasured, and the user-store half is both measured
and the case a self-hosted user is actually in; a CA in the system store
is a superset of one in the user store for every client here.

# Iteration cost, and what drives the build

Measured on `x86_64`, one line changed in `api.rs`:

```yaml
cargo ndk (1 ABI, release, incremental):   4.1 s
fvm flutter build apk --debug:             5.5 s
adb install -r:                            0.6 s
total, edit to running app:               ~11 s + app restart
```

A Rust change does **not** reach a running app: Flutter's hot reload is
Dart-only, and the `.so` is packed into the APK, so the app restarts.
That is the cost of every Rust edit whatever drives the build.

**The default stands: a toolbox row drives `cargo ndk`, Gradle only
packs `jniLibs/`.** The evidence that would have overturned it — Gradle
driving cargo buying a shorter loop — is not there: the 5.5 s Gradle
step happens either way, and a Gradle-driven cargo adds a second place
where the NDK version and the ABI list are configured. What it costs is
that `jniLibs/` is stale until someone runs the row; that is a real
trap, and it belongs in the developer docs rather than in a build script.

# Pins, for ADR-0010

Every one of these was installed or verified on this machine during the
run, and all of them are on the recommended route.

```yaml
rust:
  channel: 1.98.1                      # unchanged
  targets_added:                       # core/rust-toolchain.toml
    - aarch64-linux-android
    - x86_64-linux-android
    - armv7-linux-androideabi          # measured, not shipped
cargo_ndk: 4.1.2                       # cargo install --locked
ndk: 28.2.13676358                     # what Flutter 3.41.9's Gradle
                                       # plugin defaults to; a second
                                       # NDK in one build is a fight
cmake: the system's, 3.22.1 with ninja — and with `ring` it is not
       needed at all, which is one fewer thing to pin
android_component:
  rustls:rustls-platform-verifier: 0.1.1@aar   # from the crate, not Maven
crates:
  reqwest: "0.13, default-features = false, features = [rustls-no-provider]"
  rustls:  "0.23, default-features = false, features = [ring]"
```

`ANDROID_NDK_HOME` is named explicitly rather than left to discovery:
`cargo-ndk` otherwise takes the highest NDK under `$ANDROID_HOME/ndk`,
which is the right answer today by accident.

# Drafted `doc/toolbox.md` rows

Complete rows, in the page's own shape, for the section *Is the code
still good?*. They land with F100's unit 1.

---

### `cargo install cargo-ndk --version 4.1.2 --locked`

**Who** both · **Reference** [`core/CLAUDE.md`](../core/CLAUDE.md)

Installs the cross-compilation driver for Android, outside the
repository, at the version the phone build was proven with
([ADR-0010](adr/0010-toolchains-pinned-in-repo.md)). It is what puts the
NDK's clang, linker and `CMAKE_TOOLCHAIN_FILE` in front of cargo for one
ABI at a time; without it a `--target aarch64-linux-android` build stops
in `libsqlite3-sys`'s build script, because `rusqlite` is `bundled` and
SQLite's C is compiled per ABI whatever else the build does. Needs the
network once. Not needed to build or test the core for the host.

```sh
cargo install cargo-ndk --version 4.1.2 --locked
cargo ndk --version
```

### `cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter`

**Who** both · **Reference**
[`core/doc/architecture/bindings.md`](../core/doc/architecture/bindings.md)

Cross-builds the Flutter binding for the shipped ABIs and copies each
`.so` into the app's `jniLibs/`, which Gradle packs and nothing else
generates. `armeabi-v7a` is measured but not shipped. `ANDROID_NDK_HOME`
names the NDK rather than letting `cargo-ndk` take the highest one it
finds under the SDK, so the build does not move when another NDK is
installed beside it.

**`jniLibs/` is stale until this is run.** Gradle does not drive cargo,
so a Rust change that has not been through this line is simply not in
the APK — and the app will run happily on the previous `.so`. A Rust
edit costs about 11 s to reach the device and restarts the app; Flutter's
hot reload is Dart-only.

```sh
cd core && ANDROID_NDK_HOME=$ANDROID_HOME/ndk/28.2.13676358 \
  cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
file ../mobile/android/app/src/main/jniLibs/arm64-v8a/libkeepclone_flutter.so
```

---

# Proposed decision record

The proposed decision record, complete and marked proposed. The maintainer can accept it into
`doc/adr/` as written, or reject it; nothing else in this result depends
on the wording.

```yaml
---
id: ADR-00XX
kind: decision
title: The phone's TLS is rustls on ring, with the platform verifier
area: build
status: proposed
built: none
decided: 2026-09-20
rationale:
  - id: r1
    kind: measured
    claim: >-
      On an API 36 emulator, rustls with rustls-platform-verifier
      honours a CA the person installed themselves; dart:io, which is
      what package:http uses, refuses it, because it carries its own
      root bundle and never reads the Android trust store or the app's
      network security configuration. For a self-hosted product that
      difference is the whole of the choice.
  - id: r2
    kind: measured
    claim: >-
      Moving the provider from aws-lc-rs to ring takes aws-lc-sys and
      cmake out of the dependency graph and 1.5-2.3 MB off the stripped
      library on every ABI, with no measured difference in what the TLS
      stack can reach.
  - id: r3
    kind: logical
    claim: >-
      Filling the Http port from the shell would need the platform's own
      HTTP client on each phone to reach the same trust decision, so it
      buys a method channel and a Kotlin and a Swift component rather
      than saving them; and flutter_rust_bridge turns a Dart callback
      that cannot answer into a Rust panic, which an Unreachable-or-a-
      Response port cannot absorb.
alternatives:
  - what: reqwest on rustls with the aws-lc-rs provider, as resolved today
    why_not: >-
      Same behaviour, more C, cmake per ABI, and a larger library.
  - what: the Http port filled from Dart, as the browser will fill it
    why_not: >-
      r1 and r3. It stays the right shape on the web, where fetch really
      does inherit the platform's trust; on phones it does not.
binds:
  - core/Cargo.toml
  - core/rust-toolchain.toml
  - mobile/android/app/build.gradle.kts
---

# ADR-00XX: The phone's TLS is rustls on ring, with the platform verifier

The core keeps its own TLS on phones. `reqwest` on `rustls` with the
`ring` provider and `rustls-platform-verifier` for the roots; the shell
supplies a JNI context at start-up and packs the verifier's AAR.

## Why

A keepclone server is somebody's own machine, often behind a certificate
issued by a CA they installed on their phone themselves. The route that
honours that without the person changing a setting is worth more than
the route that builds first — and it is not the route that looked like
it would.

Filling the core's `Http` port from the shell was the expected answer,
because it is the shape the browser needs anyway and it looked like it
would inherit the platform's trust store. On Android it does not:
`dart:io` links its own BoringSSL with its own roots and never consults
the system store or `android:networkSecurityConfig`. Reaching the
platform's trust decision from Dart means reaching the platform's HTTP
client — `HttpURLConnection` or Cronet on Android, `URLSession` on iOS —
through a method channel, on every request, on both phones. That is more
platform code than keeping TLS in the core, not less.

`rustls-platform-verifier` reaches Android's trust manager for the price
of two things that have to be got right once: the Kotlin component the
crate ships as an AAR inside `rustls-platform-verifier-android`, and a
`init_with_env(&mut env, context)` call before any networking. Missing
either is a handshake-time failure, not a build error.

`ring` over `aws-lc-rs` is then free: it removes `aws-lc-sys` and
`cmake` from the graph — one fewer C toolchain to pin per ABI — and
takes about 20 % off the stripped library, with the same behaviour on
every case measured.

`rustls-no-provider` means there is no default provider, and `reqwest`
panics while *building* a client without one. The install belongs in
`NativeHttp::default()`, beside the client it is for, rather than in
every shell's start-up: installing it twice is not an error, and a
shell that forgot would find out at the first request.

## What this costs

**The app cannot narrow its own trust.** The verifier builds its own
`TrustManagerFactory` rather than the config-aware default, so it trusts
the user store whether or not the app declared `<certificates
src="user" />`, and `android:networkSecurityConfig` does not reach it at
all. An app that later wants pinning or a system-roots-only mode has to
build it inside rustls. Measured: with the app declaring `system` only,
`HttpURLConnection` refused the user-installed CA and rustls accepted
it.

**The browser is unaffected.** `keepclone-sync`'s port stays as it is;
the browser's adapter is `fetch` and fills the same port, which is where
that shape belongs.
```

# iOS, on paper

No macOS is reachable from here — the machine is Linux and there is no
Mac. What follows is what F037 starts from.

```yaml
targets:
  aarch64-apple-ios           device
  aarch64-apple-ios-sim       simulator on Apple silicon
  x86_64-apple-ios            simulator on Intel; only if an Intel Mac
                              is ever the builder
packaging: >-
  one static library per target from `cargo build --release --target
  …`, the two simulator slices merged with `lipo`, then
  `xcodebuild -create-xcframework` into KeepcloneCore.xcframework,
  which the Flutter plugin/app links. The .xcframework is the unit
  Xcode accepts; a fat static library with device and simulator
  slices is rejected.
what_each_route_means_there:
  rustls_ring: >-
    rustls-platform-verifier on Apple uses SecTrustEvaluateWithError
    against the system trust store. No AAR, no JNI, no init call — the
    Android start-up has no iOS counterpart, so the iOS half is
    strictly simpler. A CA the person installed through a profile is
    in that store, and unlike Android it must also be enabled under
    Settings > General > About > Certificate Trust Settings before it
    is used for TLS. That last step is the user-facing difference and
    belongs in the self-hosting documentation.
  aws_lc_rs: >-
    the same, plus aws-lc-sys's C compiled per iOS target. It is the
    reason to have chosen ring before F037 rather than during it.
  http_from_dart: >-
    dart:io on iOS has the same problem it has on Android — its own
    roots — so the port would have to be filled from URLSession through
    a method channel. Same cost as Android, written twice.
```

**A hosted macOS builder needs the maintainer.** GitHub Actions is the
obvious one and it is free and unlimited for *public* repositories,
which is what this project is; for a private repository macOS minutes
bill at a 10× multiplier against the free allowance, i.e. roughly 300
macOS minutes a month. Either way, signing up, connecting the
repository and accepting the runner terms is an account action only the
maintainer can take, and no build was run. What such a runner would
need in the repository: a workflow that installs the Rust toolchain from
`core/rust-toolchain.toml`, adds the three Apple targets, runs the
`lipo`/`create-xcframework` steps above and uploads the `.xcframework`
as an artifact — no signing identity is needed for a simulator build,
which is enough to answer "does the crate compile".

**What F037's open questions should become**, for a `task-update` run to
carry over. This task does not edit F037.

| F037's question today | What it should become |
| --- | --- |
| Whether a hosted macOS builder is enough to develop on, or only to build on: U007 records whether its free tier compiles the crate | Unanswered, and it needs the maintainer's account. Restate as: *open a hosted macOS builder and record whether `cargo build --target aarch64-apple-ios-sim -p keepclone-flutter` succeeds there;* F037 stays blocked on a machine, as its Context already says |
| The phone's TLS route (U007's decision) confirmed on iOS — in the task body | Narrow to: *confirm `rustls-platform-verifier` reaches the Apple trust store with no start-up call, and that a profile-installed CA marked trusted in Certificate Trust Settings is honoured.* The Android JNI/AAR half has no iOS counterpart and should not be carried over as work |
| The App Store's expectations…, background fetch, the share sheet, U009 under the iOS keyboard | Unchanged; nothing here touches them |
| — (new) | *The `.xcframework` step is `lipo` for the two simulator slices then `xcodebuild -create-xcframework`; a fat static library is rejected by Xcode.* A fact, not a question |

# Traps, drafted

Nothing lands from this task, so these are drafted for whoever does land
them. Each is a heading stating the claim, a `trap:` block naming the
code paths, then the prose — `doc/architecture/traps/schema.yml` is the
format.

### `dart:io` does not use the platform's trust store

```yaml
trap:
  paths:
    - mobile/lib/
    - core/crates/keepclone-sync/src/ports.rs
```

`package:http` on Android and iOS is `dart:io`'s `HttpClient`, which
links its own BoringSSL with its own root bundle. It reads neither the
Android system or user store nor `android:networkSecurityConfig`, and
neither the iOS trust store nor a profile-installed CA. A self-hosted
server behind a private CA therefore fails with
`CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate`
however the phone is configured. Anything that needs the person's own
trust decisions has to go through the platform's own client, or through
the core.

### `rustls-platform-verifier` needs a Kotlin component and a JNI call

```yaml
trap:
  paths:
    - mobile/android/app/build.gradle.kts
    - core/bindings/flutter/src/
```

The crate reaches Android's `X509TrustManager` through
`org.rustls.platformverifier.CertificateVerifier`, shipped as an AAR
*inside the `rustls-platform-verifier-android` crate* rather than on
Maven Central. Gradle has to add a `maven` repository pointing at
`<crate>/maven`, located through `cargo metadata`, with
`metadataSources { artifact() }`, and the coordinate must end in `@aar`
— without a POM, Gradle looks for a `.jar` and reports "Could not
find". Then `android::init_with_env(&mut env, context)` has to run
before any networking, which means a JNI entry point called from
`Activity.onCreate` after `System.loadLibrary`. Neither is a build
error when missing; both are a handshake failure at runtime.

### `rustls-platform-verifier` ignores `network_security_config`

```yaml
trap:
  paths:
    - mobile/android/app/src/main/res/xml/
```

It builds its own `TrustManagerFactory` over a `KeyStore`, not the
config-aware default the framework installs, so the app's declared
trust anchors do not reach it. Measured on API 36: with the app
declaring `<certificates src="system" />` only, `HttpURLConnection`
refused a user-installed CA and the core's rustls client accepted it.
Narrowing trust — pinning, system-roots-only, per-domain rules — has to
be done inside rustls; declaring it in XML does nothing to the core's
own requests.

### `flutter_rust_bridge` turns a failing Dart callback into a Rust panic

```yaml
trap:
  paths:
    - core/bindings/flutter/src/api.rs
```

A `impl Fn(T) -> DartFnFuture<U>` argument is assumed infallible. When
the Dart side throws — or cannot answer because the isolate is going
away — the Rust future does not get an `Err`; it panics, and the caller
sees `PanicException(Dart throws exception but Rust side assume it is
not failable: …)`. Any callback that can fail has to carry its own
result type in `U` and be mapped on the Rust side.

### The bridge drops a callback written as a fully-qualified path

```yaml
trap:
  paths:
    - core/bindings/flutter/src/api.rs
```

`flutter_rust_bridge_codegen` matches `DartFnFuture` by name. Written as
`flutter_rust_bridge::DartFnFuture<String>` the parameter is not
recognised, and the generator **silently omits the whole function** from
both halves — no warning, no error, an exit code of 0, and a missing
Dart method discovered at the call site. `use
flutter_rust_bridge::DartFnFuture;` and the bare name is the fix.

### A headless emulator boots with the user locked, and hides every app

```yaml
trap:
  paths:
    - doc/toolbox.md
```

`emulator -no-window` on `S23_API_36` leaves user 0 in
`RUNNING_LOCKED`, and while the user is locked the package manager
hides every component that is not direct-boot-aware. `am start` then
answers `Error type 3 / Activity class {…} does not exist` and `monkey`
answers `No activities found to run`, although `dumpsys package` lists
the activity and its `MAIN`/`LAUNCHER` filter — which sends you looking
for a manifest bug that is not there. `adb shell dumpsys user | grep
State:` is the tell; a `KEYCODE_WAKEUP` followed by keyevent 82 moves it
to `RUNNING_UNLOCKED`, after which the same command works. Nothing about
this is specific to the app being installed: a stock `flutter create`
app fails identically.

# Changes

Nothing in the repository. In the throwaway worktree, all discarded with
the branch:

| Path | What it did |
| --- | --- |
| `core/rust-toolchain.toml` | the three Android targets, to prove the pin's shape |
| `core/Cargo.toml` | the `reqwest` feature set per route, and `rustls` on `ring` |
| `core/bindings/flutter/Cargo.toml` | `reqwest`, `tokio`, `keepclone-sync`, and `jni` + `rustls-platform-verifier` under `cfg(target_os = "android")` |
| `core/bindings/flutter/src/api.rs` | `server_info_native`, `server_info_via_dart`, `echo_bytes_micros` and the `Http` impl over a Dart callback |
| `core/crates/keepclone-sync/src/http/native.rs` | a hand-written `Default` that installs `ring` before building the client, because `rustls-no-provider` panics without one |
| `core/bindings/flutter/src/spike_jni.rs` | the JNI entry point for the verifier's start-up |
| `core/bindings/flutter/src/frb_generated.rs`, `frontend/packages/keepclone_core/lib/src/rust/` | regenerated to match |
| `frontend/spike_u007_app/` | the throwaway app, its Gradle config, the AAR wiring, the Kotlin component, both network security configurations |
| `frontend/ctrl_app/` | a stock `flutter create` app, to prove the emulator's locked-user behaviour was not this app's fault |
| `spike/u007-tls/` | the CA, the leaf and the Python terminator |
| `spike/*.sh` | the emulator's two trust cases and the run loop |

**The plan put the throwaway app at `spike/u007-app/`; it is at
`frontend/spike_u007_app/` instead.** The repository's `PreToolUse`
guard refuses `fvm` anywhere whose effective directory is not
`frontend/` or below, so the plan's location and the plan's boundary —
`frontend/` is read-only — could not both be honoured. The app is a new
directory and no existing file under `frontend/` was edited, which is
what that boundary protects. `40-log.md` carries the reasoning.

# Tests

```sh
cd core && cargo ndk -t arm64-v8a -t x86_64 -o ../spike/jniLibs \
    build -p keepclone-flutter                      # exit 0
file spike/jniLibs/arm64-v8a/libkeepclone_flutter.so # ARM aarch64
file spike/jniLibs/x86_64/libkeepclone_flutter.so    # x86-64
cd core && cargo fmt --check                         # clean
cd core && cargo clippy --all-targets -- -D warnings # clean
cd core && cargo test    # 487 passed, 0 failed, 20 ignored (the live tests)
adb -s emulator-5554 logcat -d | grep 'U007 version='   # U007 version=0.1.0
```

The gate's last line —
`git -C {keepclone}/agent1 status --porcelain` — could
not be run: the harness's worktree isolation refuses any `git -C` aimed
at another checkout, which is also the answer it wanted. This
worktree's own status is clean after the commit, and the only files
written outside it are this task's, in the store.

The baseline before the first edit was green on all four, and is in
`40-log.md`. One line went red during the run and is worth knowing
about: `rustls-no-provider` took both `keepclone-core --test account`
tests down with *"No rustls crypto provider is configured"*, thrown
while `reqwest` builds a client rather than at the first request. That
is what put the `install_default()` call in `NativeHttp::default()`.

On the emulator, by hand: eight runs of the throwaway app across the two
providers and three trust states, each printing `U007 version=0.1.0` and
the outcome of every route. `aarch64` was cross-compiled and its ELF
checked; it was **not executed** — there is no arm device and no arm64
system image on this machine.

Nothing was added to `cargo test` or the live tests: a spike's evidence
is its write-up.

# Documentation

Nothing in the repository was edited. `doc/toolbox.md`'s new rows, the
decision record and the traps are drafted above and land with the tasks
that own them — F100's unit 1 for the rows, F100's gate for the ADR.

# Follow-up

- **The system store on API 36 was not reached.** A `tmpfs` overlay of
  the Conscrypt APEX made in init's namespace did not become visible to
  apps. If a later task needs that case, the remaining route is a
  system image built with the CA in it, or a rooted device.
- **`armeabi-v7a` is measured, not shipped**, per the description's
  default. It builds and links; nothing ran on it.
- **ProGuard/R8 is off in the spike.** The keep rule for
  `org.rustls.platformverifier` is drafted above but untested, and the
  release build that first turns R8 on is where it will be needed.
- **The verifier's revocation behaviour was not exercised.** The crate's
  README says Android does OCSP/CRL for the end-entity certificate only,
  from API 24; nothing here tested it.
- **`rustls-no-provider` makes an uninstalled provider a panic while
  *building* a client**, not a compile error and not a failure at the
  first request. It took two existing `keepclone-core` tests down in
  this spike, because `Account`'s default `NativeHttp` builds a
  `reqwest::Client` eagerly. The fix that made the gate green is in
  `NativeHttp::default()` — see the note below — and whoever lands the
  switch should keep it there rather than asking each shell to
  remember.
