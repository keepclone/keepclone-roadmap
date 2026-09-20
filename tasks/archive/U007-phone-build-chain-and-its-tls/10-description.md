# Prove the phone build chain for the core, and choose its TLS

# Abstract

The Flutter binding cross-built for Android for the first time, TLS
compared three ways including the Http port filled from Dart, and what
iOS needs written down before anybody owns a Mac.

# Context

One of the spikes ahead of F100's gate; F100 carries the map. ADR-0038 r7
calls the phone build chain the least proven part of the plan, and it is
unproven entirely: `core/rust-toolchain.toml` pins `wasm32` and nothing
else, `cargo-ndk` is not installed, `doc/toolbox.md` says the Android and
iOS builds "come with the platform glue that is not here yet", and the
only build of `keepclone-flutter` there has been is the host `.so`.

The native HTTP adapter is `reqwest` on `rustls`, which resolves to
`aws-lc-rs` as the provider (C, cmake, once per ABI) with
`rustls-platform-verifier` for the roots. On Android that verifier wants
a JNI context handed to it at start-up and a Kotlin component beside it;
nothing here has met that yet.

Three routes, compared by building each as far as a `GET /server/info`
over TLS from an Android emulator or device:

```yaml
aws_lc_rs:      what Cargo.lock has today; needs the NDK's clang and cmake
                per ABI, and the verifier's JNI start-up
rustls_ring:    the ring provider; less C, the same verifier question
http_from_dart: the shell fills the core's Http port, as the browser will
                with fetch: the platform's TLS and trust store, a user's
                own CA and proxy honoured, no TLS in the core on phones;
                every request crosses the bridge as a callback
```

This is a self-hosted product, so a server behind a private CA the user
installed on the phone is an ordinary case, and the route that honours it
without a setting is worth more than the one that builds first.

**The NDK is needed whatever TLS wins.** `keepclone-storage` takes
`rusqlite` with `bundled`, so SQLite's C is compiled per ABI on every
route. What the TLS choice decides is only whether `aws-lc-sys` and
`cmake` and the verifier's JNI start-up come with it.

iOS cannot be built here: the machine is Linux and there is no Mac yet.
What can be done is a paper answer — the targets, the `.xcframework`
step, what each TLS route means there — and whether a hosted macOS
builder's free tier can compile the crate, so F037 starts from facts.

## Settled for this spike, open to the maintainer's veto

The maintainer was away at preparation; each of these is a default
taken so the spike has one shape, and any of them can be overruled
without re-planning the rest. `30-plan.md` carries the reasoning.

- **The proof runs on the emulator `S23_API_36`** (x86_64, API 36),
  the only Android there is on this machine; `aarch64` is proven by
  cross-compiling and linking, not by running.
- **Ship `arm64-v8a` and `x86_64`; `armeabi-v7a` is measured, not
  shipped.** Each ABI is a second copy of SQLite and of whatever TLS
  wins.
- **A toolbox row drives `cargo ndk`; Gradle only packs the `.so`.**
  The spike records the iteration cost that would overturn this.
- **NDK 28.2.13676358**, because Flutter 3.41.9's Gradle plugin
  defaults to exactly that version and a second NDK in the same build
  is a fight.
- **A tie between the routes is proposed as `http_from_dart`**: it is
  the shape F099 needs anyway, and it is the one that inherits the
  platform's trust store.

What the spike still answers rather than assumes: with `http_from_dart`,
what a flush on the way out does while the Dart side is being torn down,
and whether blob-sized bodies cross the bridge without a copy that hurts.

# Goal

The maintainer can choose the phone's TLS route from a comparison built
on this machine, and the task that productises the build chain starts
from pins and commands that are known to work.

# Acceptance Criteria

- `keepclone-flutter` cross-builds for `x86_64-linux-android` and
  `aarch64-linux-android` from a `cd core && …` line, and an app on the
  emulator prints the string the core's `version()` returns.
- Each of the three routes either reaches a TLS server from the
  emulator and prints the body of `GET /server/info`, or the result
  names the exact step it stopped at and the error it stopped with.
- Each route is tried twice against that server: once with the issuing
  CA in the system store, once with it installed as a user CA only. The
  result says for each whether it was honoured, and what the app had to
  declare for it to be.
- The result holds a proposed decision record for the route — a
  complete ADR body, marked proposed, that the maintainer can accept or
  reject without rewriting it — plus the pins ADR-0010 wants
  (`cargo-ndk`, the NDK, the Rust targets) and the drafted
  `doc/toolbox.md` rows.
- The result states what iOS needs and whether a hosted macOS builder
  compiled the crate — or, if that needs an account the maintainer
  holds, says so and answers the rest on paper — and names what each of
  F037's open questions should become, for a `task-update` run to carry
  over. This task does not edit F037.
- Nothing lands in this repository: the work is a throwaway branch in
  an isolated worktree, and what comes back is the task's own files.

# Evidence

- ADR-0038 r7; ADR-0010; ADR-0021
- `core/doc/architecture/sync.md`, the native adapter and its runtime
- `core/doc/architecture/bindings.md`; `doc/toolbox.md`, the Flutter
  binding's rows
- F101's result, Follow-up: "an Android cross build was not run"
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
