# Plan: prove the phone build chain, and choose the phone's TLS

This is a spike. The deliverable is `50-result.md` — evidence, pins,
drafted toolbox rows and a proposed decision record. No code lands.

---

# Machine facts

Established on 2026-09-20 during preparation, on this machine. They are
what the plan below rests on; re-check any that is older than the run.

```yaml
android_sdk:
  ANDROID_HOME:   ~/Android/Sdk                      present
  sdkmanager:     cmdline-tools/latest/bin/sdkmanager       present
  adb, emulator:  on PATH via platform-tools and emulator/  present
  platforms:      android-31 … android-36
  build_tools:    30.0.3, 34.0.0, 35.0.0
  ndk:            26.3.11579264 and 28.2.13676358           both installed
  ndk_wanted:     Flutter 3.41.9's Gradle plugin defaults to
                  28.2.13676358 exactly (FlutterExtension.kt) — the
                  installed one matches, so no download is needed
  sdk_cmake:      absent under the SDK; /usr/bin/cmake 3.22.1 is on PATH
                  and /usr/bin/ninja beside it
  ndk_cmake_tc:   ndk/28.2.13676358/build/cmake/android.toolchain.cmake
                  present, and per-API clang wrappers from api 21 up
device:
  adb devices:    none attached — there is no physical phone
  avd:            S23_API_36 (system-images/android-36/google_apis_ps16k,
                  x86_64) — the only image installed
  image_kind:     google_apis, not google_apis_playstore, so `adb root`
                  is available on it
  kvm:            /dev/kvm carries an ACL granting user `r` rw; 24 cores
                  report vmx/svm — the emulator runs accelerated
rust:
  rustup:         1.29.1; active rustc 1.98.1
  pin:            core/rust-toolchain.toml — channel 1.98.1, targets
                  ["wasm32-unknown-unknown"], components rustfmt+clippy
  installed:      wasm32-unknown-unknown, x86_64-unknown-linux-gnu only
  addable:        the 1.98.1 dist manifest carries rust-std for
                  aarch64-linux-android, armv7-linux-androideabi and
                  x86_64-linux-android — verified against
                  static.rust-lang.org (HTTP 200)
network:
  index.crates.io:   reachable; cargo-ndk's newest stable is 4.1.2
  static.crates.io:  reachable (a .crate download answers 200)
  static.rust-lang.org: reachable
  note:           crates.io's *web* API answers 403 to curl; the sparse
                  index and the download host, which cargo uses, do not
already_installed:
  flutter_rust_bridge_codegen, wasm-pack, cargo-expand in ~/.cargo/bin
  fvm 3.41.9 (frontend/.fvmrc); JDK 17; openssl; docker (user in group)
missing:
  cargo-ndk       not installed — installable, needs the network once
  mkcert          absent; openssl covers the CA the proof needs
  macos           none, and none reachable — see step 8
```

**Nothing needed for the Android half has to be installed by the
maintainer.** Two commands close the gap, both reaching the network once:
`rustup target add …` and `cargo install cargo-ndk --version 4.1.2
--locked`. The iOS half is the only place the maintainer is a blocker,
and only for the hosted-builder half of it (step 8).

---

# Analysis

**The Flutter binding exposes no sync.** `core/bindings/flutter/src/api.rs`
is 335 lines of crypto plus a `Storage` handle; there is no `Account`, no
`Http`, no way from Dart to make a request at all. A TLS proof therefore
needs a throwaway entry point added to `api.rs` *in the spike's worktree*
— one function that takes a URL and returns the body of `GET /server/info`
— and regenerating both halves of the bridge to call it.

**The NDK is load-bearing on every route.** `keepclone-storage` takes
`rusqlite` with the `bundled` feature natively
(`core/crates/keepclone-storage/Cargo.toml`), so SQLite's C is compiled
per ABI whichever TLS wins. `cargo-ndk` is not optional to the comparison;
it is the floor under it.

**What the TLS choice actually decides.** `core/Cargo.toml` pins
`reqwest = { version = "0.13", default-features = false, features =
["rustls"] }`, and `core/Cargo.lock` resolves that to `rustls 0.23.45` →
`aws-lc-rs 1.18.1` → `aws-lc-sys 0.45.0` (which pulls `cmake 0.1.58`) with
`rustls-platform-verifier 0.7.0` → `jni 0.22.4`. `ring 0.17.14` is already
in the lock, reached through `rustls-webpki` and `quinn-proto`, so the ring
route is a feature question rather than a new dependency. The choice is
between three costs: C plus cmake per ABI and a JNI start-up
(`aws_lc_rs`); less C and the same JNI start-up (`rustls_ring`); no TLS in
the core at all on phones, at the price of every request crossing the
bridge (`http_from_dart`).

**The port the third route fills.** `core/crates/keepclone-sync/src/ports.rs`
declares `trait Http { fn send(&self, request: Request) -> impl
Future<Output = Result<Response, Unreachable>>; }` — an RPITIT, used
through generics (`Account<H: Http = NativeHttp, C>` in
`core/crates/keepclone-core/src/account.rs`). `Request` and `Response` are
plain data: method, url, headers, `Vec<u8>` body, `u16` status. That shape
carries across a bridge unchanged, which is the point of the route — but
`impl Future` returned from a trait implemented over a Dart callback is the
part nobody has written, and it is the first thing the spike has to make
compile.

**There is no TLS anywhere in the stack today.** `docker-compose.yml`
publishes the API on plain `:8080` and says outright that a TLS-terminating
reverse proxy is what a real deployment puts in front. The spike has to
bring its own terminator and its own CA.

**A user-installed CA is not automatically trusted.** Since Android 7 an
app trusts the user store only when its network security configuration says
so, and since API 34 the system store lives in the Conscrypt APEX rather
than `/system/etc/security/cacerts`. Both halves of criterion 3 turn on
this, and the answer is the same for all three routes because all three end
up at the platform's trust decision — which is exactly what makes the
answer worth writing down rather than assuming.

---

# Implementation strategy

Build the floor once, then run the three routes over it, then write the
iOS paper. The order is chosen so that the expensive, failure-prone part
(`aws_lc_rs`, step 4) comes *after* the cheapest route has already proven
the emulator, the CA and the app plumbing — so a failure there is a
finding about that route and not about the harness.

**Shapes rejected while planning:**

- *Run the real backend behind the terminator.* Rejected as the default:
  the claim under test is "this TLS stack reaches this server", and a
  static `/server/info` body of the documented shape (`backend/README.md`)
  settles it with no stack to bring up. The shared compose stack is
  machine-wide and must not be rebuilt for a spike. Bring the real backend
  up only if a route's failure looks like a server-shape problem.
- *Make `mobile/` now.* Rejected: U008 and F100's unit 1 own that tree's
  layout, and a spike that creates it pre-commits them. The throwaway app
  lives at `spike/u007-app/` in the worktree.
- *Prove `aarch64` by running it.* Rejected: there is no arm device and no
  arm64 system image installed. Cross-compile and link it, check the ELF's
  architecture, and say plainly in the result that arm64 was not executed.
- *Regenerate the bridge into `frontend/packages/keepclone_core/`.*
  Happens in the worktree because the generator writes there, and is
  discarded with the branch. It never comes back.

---

# Files

Nothing in this repository is modified. What the spike writes lives in
two places:

| Where | What | Fate |
| --- | --- | --- |
| the task directory | `30-plan.md` (this), `40-log.md`, `50-result.md` | kept |
| the throwaway worktree | everything below | discarded with the branch |

In the worktree, the spike touches:

| Path | Why it changes there |
| --- | --- |
| `core/rust-toolchain.toml` | add the Android targets, to prove the pin's shape |
| `core/bindings/flutter/src/api.rs` | one throwaway `server_info(url)` entry point |
| `core/bindings/flutter/src/frb_generated.rs` | regenerated to match |
| `frontend/packages/keepclone_core/lib/src/rust/` | the Dart half, regenerated |
| `core/Cargo.toml`, `core/Cargo.lock` | the `reqwest` feature set, per route |
| `core/crates/keepclone-sync/src/ports.rs` and a new adapter | only for the `http_from_dart` route |
| `spike/u007-app/` | the throwaway Flutter app, its Gradle config and its `jniLibs` |
| `spike/u007-tls/` | the CA, the leaf, the terminator's config |

---

# Task checklist

1. **Open the worktree and record the baseline.** A throwaway branch off
   this one, in its own worktree. Before any edit, run the core's three
   gate lines and record that they pass, so a later failure is attributable.

2. **Close the toolchain gap.** Add `aarch64-linux-android` and
   `x86_64-linux-android` as rustup targets and to `core/rust-toolchain.toml`;
   install `cargo-ndk 4.1.2` with `--locked`. Add `armv7-linux-androideabi`
   too — it is needed for the size measurement in step 7 and for nothing
   else. Record every version that lands, because these become ADR-0010's
   pins.

3. **Prove the floor.** `keepclone-flutter` cross-builds for both shipped
   ABIs with the tree exactly as it is — that is, with `aws-lc-rs` still
   in the lock. Two claims: the build exits 0, and each produced `.so` is
   the architecture it claims. If this fails, it fails on `aws-lc-sys` or
   on bundled SQLite, and which one it is, is the first real finding.

4. **Stand up the TLS server and the two trust cases.** A local CA and a
   leaf valid for the address the emulator reaches the host at, a
   terminator answering `/server/info` with the documented JSON shape, and
   the emulator prepared two ways: the CA in the system store, and the CA
   in the user store only. The claim to settle and write down is what each
   case requires of the app before the connection is trusted — not the
   commands that got there.

5. **The throwaway app, and route 1 (`aws_lc_rs`).** A minimal Flutter app
   at `spike/u007-app/` that loads the `.so`, prints `version()` (closing
   the first acceptance criterion) and calls the throwaway
   `server_info(url)`. It prints the version as the literal
   `U007 version=<value>`, because the done gate reads it out of
   `logcat`. Run it against both trust cases. The claim:
   whether `rustls-platform-verifier` reaches the platform's trust
   decision at all on Android without a JNI context and a bundled
   component being supplied first, and if not, exactly what it demands.

6. **Route 2 (`rustls_ring`) and route 3 (`http_from_dart`).** For route
   2, move `reqwest` onto the ring provider and repeat step 5's two runs;
   the claim is whether cmake and `aws-lc-sys` leave the build, and
   whether the verifier question is unchanged. For route 3, implement
   `Http` over a Dart callback across the bridge and repeat; the claims
   are three: a `GET /server/info` completes, a user-installed CA is
   honoured with whatever the platform honours it with, and the two
   questions the description left open — what a flush on the way out does
   while the Dart isolate is being torn down, and whether a
   blob-sized body crosses the bridge without a copy that hurts.

7. **Measure what each route costs.** Per route and per ABI: the stripped
   `.so` size, a clean build time and an incremental one after a
   one-line Rust edit, and whether a Rust change reaches the running app
   without a manual step. The last of these is the evidence that would
   overturn "a toolbox row drives `cargo ndk`, Gradle only packs".

8. **iOS, on paper.** The targets, the `.xcframework` step, and what each
   of the three routes means there — `rustls-platform-verifier` on iOS,
   and what `http_from_dart` inherits from the platform instead. Then the
   hosted builder: whether a free tier exists that would compile this
   crate, what it would need in the repository, and whether signing up
   needs an account only the maintainer can open. If it does, say so and
   stop there — the paper answer is still the deliverable.

9. **Write `50-result.md`.** Beside the sections `instructions.md`
   recommends, it carries one `## Route <name>` heading per route —
   exactly three, because the done gate counts them — each with its
   verdict, its two trust-case runs and its measured cost. Then the
   pins, the drafted `doc/toolbox.md` rows for the commands that worked,
   the proposed decision record as a complete ADR body marked proposed,
   the iOS paper, and a named list of what F037's open questions should
   become. Anything that took real effort to work out and is a fact
   about how the platform behaves is drafted here as a `trap:` block for
   whoever lands it, since this task lands nothing.

10. **Leave the repository as it was found.** Discard the worktree's
    branch. Verify the checkout is clean.

---

# Boundaries

- **Nothing in `{keepclone}/agent1` is edited.** The spike
  runs in its own worktree on a throwaway branch. The only files this task
  writes that survive are its own, in the store.
- **`core/bindings/flutter/src/api.rs` is not designed here.** The
  throwaway `server_info(url)` exists to make a request; it is not a
  proposal for the binding's shape. F100's unit 4 owns `api.rs`, and the
  result must not read as having settled it.
- **`mobile/` is not created.** Neither is any file under it. The
  throwaway app is `spike/u007-app/`, and the result may recommend a
  layout without building it.
- **`frontend/` is read-only reference.** Its Gradle config may be read
  and copied from; it is not edited, and its analyzer state is not this
  task's business.
- **The shared compose stack is not rebuilt.** `docker compose up --build`
  at the repository root replaces every worktree's stack. If the spike
  needs a backend, it brings up one of its own on its own ports
  (`backend/README.md`).
- **No ADR is written into `doc/adr/`.** The decision record is a proposal
  inside `50-result.md`; accepting it is the maintainer's, at F100's gate.
- **`doc/toolbox.md` is not edited.** Its new rows are drafted in the
  result, and land with F100's unit 1.
- **The defaults in `10-description.md`'s "Settled for this spike" are
  vetoable, not re-negotiable mid-run.** If evidence contradicts one,
  record the contradiction in `40-log.md` and carry on under it; do not
  silently re-plan around it.
- **`cargo test` and the live tests are not extended.** A spike's evidence
  is its write-up. Do not leave a test behind that nothing will run.

---

# Definition of done

Run in the spike's worktree unless the line says otherwise.

```sh
# the floor: the binding cross-builds for both shipped ABIs
cd core && cargo ndk -t arm64-v8a -t x86_64 -o ../spike/jniLibs \
    build -p keepclone-flutter                       # exits 0
file spike/jniLibs/arm64-v8a/libkeepclone_flutter.so | grep -q 'ARM aarch64'
file spike/jniLibs/x86_64/libkeepclone_flutter.so    | grep -q 'x86-64'

# the core is still the core after the spike's edits, on each route
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test

# the app on the emulator printed what the core returned
adb -s emulator-5554 logcat -d | grep -q 'U007 version='

# the result answers each acceptance criterion by name
grep -c '^## Route' "$(roady task path U007)/50-result.md"     # 3
grep -q 'proposed decision record' "$(roady task path U007)/50-result.md"
grep -q 'user-installed CA' "$(roady task path U007)/50-result.md"
grep -q 'iOS' "$(roady task path U007)/50-result.md"

# nothing landed
git -C {keepclone}/agent1 status --porcelain    # empty
```

And these, which no command settles — each is a claim the result must
either assert with its evidence or record as not reached:

- each of the three routes reached `GET /server/info` over TLS from the
  emulator, or the result names the step and the error it stopped at
- each route was tried against a system-store CA and a user-store CA,
  and the result says what the app had to declare for each
- the pins ADR-0010 wants are named with exact versions: `cargo-ndk`,
  the NDK, the rustup targets
- the drafted `doc/toolbox.md` rows are complete rows, not sketches
- the proposed decision record is acceptable or rejectable as written
- what iOS needs is stated, and the hosted builder is either measured or
  named as needing the maintainer

---

# Risks

| What could go wrong | What would show it |
| --- | --- |
| `aws-lc-sys` will not cross-compile under NDK 28 and cmake 3.22 | step 3 fails in the `aws-lc-sys` build script; the finding is the route's cost, not a blocker — routes 2 and 3 still run |
| `rustls-platform-verifier` needs a bundled Android component and a JNI context before it can read anything | route 1 and route 2 both fail identically at the first handshake, with a message about an uninitialised context |
| `impl Future` from a trait implemented over a Dart callback does not compile, or deadlocks the isolate | route 3 stops at step 6 before any request is sent; the result says so and the recommendation moves |
| the system CA store on API 36 lives in the Conscrypt APEX and the usual remount does not take | the system-store half of step 4 cannot be set up; the user-store half still answers the question that matters for a self-hosted user |
| the emulator cannot reach the host's terminator | every route fails identically, which is the tell that it is the harness and not the TLS |
| regenerating the bridge takes minutes and needs the network on first run | step 5 stalls; `flutter_rust_bridge_codegen` is already installed, so this is a one-time cost, not a blocker |
| the spike sprawls into designing the binding | the result starts recommending an API shape; the boundary above is what it is checked against |
| a hosted macOS builder needs an account the maintainer holds | step 8 stops at sign-up; the paper answer is delivered without it and F037 keeps the question |
