# Keep the binding and reqwest on one rustls-platform-verifier

# Abstract

The JNI init and the verifier `reqwest` reads share a crate global, so
two resolved majors of `rustls-platform-verifier` give a green build and
a handshake failure on the phone, and nothing checks for it.

# Context

`core/bindings/flutter/Cargo.toml` names
`rustls-platform-verifier = "0.7"` for one reason: the Android
initialisation the binding performs over JNI fills a global that lives
in that crate, and the verifier `reqwest` constructs reads the same
global. They have to be the same crate instance for the handshake to
find a trust store.

Cargo unifies a single major, so today `core/Cargo.lock` holds exactly
one `rustls-platform-verifier 0.7.0`. If a future bump leaves two majors
in the graph — one reached by the binding, one by `reqwest` — cargo
resolves both, the init fills one, and the other stays empty. The build
is green, `cargo test` is green, and every TLS request from a phone
fails at run time. That is the same failure mode `T025` guards against
from the R8 side, by a different route.

Nothing in the repository notices the duplicate. It is the kind of
regression a version bump introduces silently, months after the person
who understood the coupling has moved on.

## Open question

Where the check belongs: a gate line beside the other core checks, a
test that parses `core/Cargo.lock`, or a step inside a command that
already runs. If it is a command, `doc/toolbox.md` needs a row for it.

# Goal

A duplicate `rustls-platform-verifier` in the core's dependency graph
fails something, loudly, with the reason attached — rather than shipping
as a green build that cannot complete a handshake.

# Acceptance Criteria

- A check fails when `core/Cargo.lock` holds more than one
  `rustls-platform-verifier` entry, and its failure message says why one
  instance is required: the JNI init and `reqwest`'s verifier read the
  same crate global.
- The check runs in the same pass as the core's existing gates, not only
  by hand; if it is a command of its own it has a row in
  `doc/toolbox.md`.
- The check is green on the tree as it stands, and a deliberately
  duplicated graph makes it red.

# Evidence

- `core/bindings/flutter/Cargo.toml:34-41` — the comment on why the
  version is pinned, and `rustls-platform-verifier = "0.7"`
- `core/Cargo.lock` — one `rustls-platform-verifier 0.7.0` today
- `ADR-0042` — the phone's TLS is rustls on ring, and the platform
  verifier is how a private CA is reached
- `mobile/doc/architecture/android-build.md`,
  "`rustls-platform-verifier` needs a Kotlin component and a JNI call"
- `F106`'s `40-log.md` and `50-result.md` — where the JNI init was built
  and measured
