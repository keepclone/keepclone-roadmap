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

iOS cannot be built here: the machine is Linux and there is no Mac yet.
What can be done is a paper answer — the targets, the `.xcframework`
step, what each TLS route means there — and whether a hosted macOS
builder's free tier can compile the crate, so F037 starts from facts.

## Open questions

- Which ABIs ship (`arm64-v8a`, `armeabi-v7a`, `x86_64` for the
  emulator), and what each adds to the APK.
- Whether Gradle drives `cargo ndk` or a toolbox row does and Gradle
  only packs the result.
- With `http_from_dart`: what the exit flush does when the Dart side is
  being torn down, and whether blob-sized bodies cross the bridge without
  a copy that hurts.

# Goal

The maintainer can choose the phone's TLS route from a comparison built
on this machine, and the task that productises the build chain starts
from pins and commands that are known to work.

# Acceptance Criteria

- `keepclone-flutter` cross-builds for Android from `cd core && …` and an
  app on an emulator or device prints the core's `version()`.
- Each of the three routes reaches a backend over TLS from Android, or
  the result says exactly where it stopped; a server certificate from a
  user-installed CA is tried on each.
- The result holds a proposed decision record for the route (not
  accepted; that is the maintainer's), the pins ADR-0010 wants
  (`cargo-ndk`, the NDK, the Rust targets) and the drafted
  `doc/toolbox.md` rows.
- The result states what iOS needs and whether a hosted macOS builder
  compiled the crate; F037's open questions are updated from it.
- The code is a branch or a scratch directory; nothing lands in `core/`
  or `mobile/` beyond what the result names as ready to keep.

# Evidence

- ADR-0038 r7; ADR-0010; ADR-0021
- `core/doc/architecture/sync.md`, the native adapter and its runtime
- `core/doc/architecture/bindings.md`; `doc/toolbox.md`, the Flutter
  binding's rows
- F101's result, Follow-up: "an Android cross build was not run"
- `doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`
