# Never send a key or token to a plain http:// server the person has not confirmed

# Abstract

The app sends the API key to any plain `http://` address it is given,
and when a server redirects an `https://` address to `http://` it
follows and sends the key in clear, though the person typed `https://`.
Anyone on the network who reads the key can delete every note on every
device, for good. This task is the core's half of `ADR-0044`: the core
refuses to send a credential to an `http://` address the person has not
confirmed, and never follows a redirect from `https://` to `http://`;
the connect screen's half is `B227`.

# Context

`ADR-0044` records the maintainer's answer to `RFC014` (option d):
`https://` joins silently; `http://` joins, for any address, once the
person ticks a box. The rule is the core's, because it is the same on
every platform (`P001`); the checkbox and its words are the shell's,
and are `B227`. This task is the core's half. Its checklist is
`RFC014`'s "What option d must include", section `the core`.

What the code does at `6f0ea8a6`:

```yaml
the commands that carry a base URL:
  keepclone-core/src/application/messages.rs:283-308
    ServerInfo           sends no credential; unchanged by this task
    CreateAccount        receives the account's first API key
    Enrol                sends the API key
    RestoreKeysAndEnrol  sends the API key
  keepclone-core/src/enrolment.rs:88, 114, 139 the functions behind
    the last three; :698 EnrolmentError. Nothing checks a base URL's
    scheme anywhere in core/crates/
the client:
  keepclone-sync/src/http/native.rs:110-119 client_with sets a connect
    timeout and a TCP user timeout and nothing else, so reqwest 0.13.5
    keeps its default redirect policy (follow up to 10). Its fallback,
    reqwest::Client::new(), has the same default. It is the core's only
    reqwest::Client
  that default follows a redirect from https:// to http://, drops the
    Authorization header on the change of scheme, and replays the body
    on a 307 or 308. POST /auth/enrol carries the API key in its body
    (EnrolBody). Read in reqwest's redirect.rs by RFC014's engineering
    review, not run here
the verdict on typed text:
  mobile/lib/auth/server_address.dart:29-43 verdictOn answers empty,
    unusable, fine or cleartextElsewhere, in Dart. Its header calls it
    "a named exception to 'no rule in Dart'", and
    mobile/doc/architecture/auth.md says the rule goes to the core once
    it needs a case. Under ADR-0044 the verdict decides whether a join
    is gated, which is a rule, so the core answers it: empty, unusable,
    https, http. B227 reads it and deletes the Dart file; B046 adds the
    bare-name completion to it
the bridge:
  the Dart bindings are generated into mobile/packages/keepclone_core/
    and committed; mobile/lib/core/core_account.dart wraps the three
    commands, so a new argument reaches the shell's code
tests that use http:// today:
  core tests and the live_sync tests enrol at http://127.0.0.1; they
    pass the confirmation afterwards
```

The core does not store the confirmation. The saved base URL's scheme
already says whether the link is encrypted (`ADR-0044`).

Open questions, for preparation:

- **Which redirects the client refuses.** `RFC014`'s engineering
  review gives two shapes. Refusing only a move from `https://` to
  `http://`: a named decision function, tested directly, because the
  test support has no local TLS server (`request_bounds.rs` uses plain
  `TcpListener`). Or following no redirect at all
  (`Policy::none()`; the API never redirects): the plain-TCP harness
  can show a 307 to a second listener reaches nothing, and the cost is
  that an `http://` address a proxy moves to `https://` shows as an
  unexpected answer instead of joining.
- **What the shell passes until `B227` adds the checkbox.** Not
  confirmed: an `http://` join is refused on the phone until `B227`
  lands. Confirmed: the core's gate is in place but the screen does not
  ask yet. Both tasks are in `v2.1`.

# Goal

No credential leaves the core for an `http://` address unless the
person confirmed it, on every shell, and no `https://` request is moved
to `http://`.

# Acceptance Criteria

- `CreateAccount`, `Enrol` and `RestoreKeysAndEnrol` take the person's
  confirmation. Given an `http://` base URL without it, each answers one
  new `EnrolmentError` case, and the fake `Http` saw no request. With
  it, each proceeds. An `https://` base URL needs none. Tests show all
  three cases for each command.
- The core's client, `client_with` and its fallback alike, never
  follows a redirect from `https://` to `http://`; a test fails if it
  does.
- A command answers the verdict on typed text — empty, unusable,
  `https`, `http` — with a table test of each.
- The core stores no confirmation.
- The Flutter bindings are regenerated, and `core_account.dart` passes
  the confirmation through. `fvm flutter analyze` and `fvm flutter
  test` are clean.
- The core tests and the `live_sync` tests that enrol over `http://`
  pass the confirmation and still pass.
- A trap on `native.rs` (`doc/architecture/traps/schema.yml`) says the
  client never follows a redirect from `https://` to `http://`, because
  reqwest's default does and replays a 307's body, which holds the API
  key at enrolment.
- `core/doc/` says, where the account's commands are described, that
  the three commands take the confirmation and what the verdict answers.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `ADR-0044` — the rule, the redirect refusal and why both are the
  core's
- `RFC014` (`roady rfc path RFC014`) — "What option d must include",
  and the engineering review of 2026-10-10, points 2 to 5
- `ADR-0042` — the core opens its own sockets, so Android's cleartext
  policy never sees them
- `keepclone-sync/src/http/native.rs:110-119` — no redirect policy set
- `keepclone-core/src/enrolment.rs:88, 114, 139` — no scheme check
- `U011` — filed this task
