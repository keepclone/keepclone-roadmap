# Say why the account left this device

# Abstract

`PhaseChanged` carries only the phase, so a shell dropped to
`NoAccount` cannot tell a sign-out it asked for from a server that
revoked or expired this device, and has nothing to say to the person.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs
  CoreEvent::PhaseChanged { phase: Phase }
  Phase { NoAccount, Enrolled, Open } - no payload
T026: a server saying this device is signed out drops the session to
  NoAccount
```

Revoke a phone from another device's Devices screen: the phone lands
on the connect screen with no word of why (`F111`'s device check 6),
and there is nothing in logcat either. `B060` is that screen's half;
this is the wire's, because a shell that guessed "no sign-out was in
flight, so the server did it" would be deciding in Dart what the core
already knows (`ADR-0038`). Keep says so when an account is removed
from the phone.

Changes a message, so the bindings regenerate: runs alone, beside
`F125`, `F128` and `F130`. `T035` is the neighbouring core work on the
paths that reach `NoAccount` without the drop.

Open: the reason on `PhaseChanged`, on `Phase::NoAccount`, or a
`Notice`; and which reasons the core can tell apart — revoked, signed
out for inactivity (`ADR-0003`'s 90 days), signed out here.

# Goal

A shell learns, with the drop to `NoAccount`, whether this device
signed itself out or the server signed it out.

# Acceptance Criteria

- A drop to `NoAccount` caused by the server carries a reason a shell
  can render; one caused by this device's own sign-out says so.
- The reason survives an app restart until the person has seen it, or
  the page says why it need not.
- Tests pin each reason, including the bootstrap path `T035` names.
- The bindings and `FakeCoreClient`'s fixture are regenerated.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F111`'s `50-result.md`, by-hand check 6
- `core/crates/keepclone-core/src/application/messages.rs` —
  `PhaseChanged`, `Phase`
- `T026`, `T035`
