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

What the code does at `7a590648` (filed at `6f0ea8a6`; the lines
below were checked again):

```yaml
the commands that carry a base URL:
  keepclone-core/src/application/messages.rs:283-308
    ServerInfo           sends no credential; unchanged by this task
    CreateAccount        receives the account's first API key
    Enrol                sends the API key
    RestoreKeysAndEnrol  sends the API key
  keepclone-core/src/enrolment.rs:88, 114, 139 the functions behind
    the last three, and :623 create_account_over, which the session
    calls for CreateAccount; :748 EnrolmentError. Nothing checks a
    base URL's scheme anywhere in core/crates/
  keepclone-core/src/api.rs:143 the request URL is
    format!("{base_url}{path}"), parsed by reqwest's own URL parser
the client:
  keepclone-sync/src/http/native.rs:110-118 client_with sets a connect
    timeout and a TCP user timeout and nothing else, so reqwest 0.13.5
    keeps its default redirect policy (follow up to 10). Its fallback,
    reqwest::Client::new(), has the same default. It is the core's only
    reqwest::Client
  that default follows a redirect from https:// to http://, drops the
    Authorization header on the change of scheme, and replays the body
    on a 307 or 308. POST /auth/enrol carries the API key in its body
    (EnrolBody). Read in reqwest's redirect.rs by RFC014's engineering
    review, not run here
  the backend never answers with a redirect (no redirect status or
    Location header under backend/src/main)
the verdict on typed text:
  mobile/lib/auth/server_address.dart:29-43 verdictOn answers empty,
    unusable, fine or cleartextElsewhere, in Dart. Its header calls it
    "a named exception to 'no rule in Dart'". Under ADR-0044 the
    verdict decides whether a join is gated, which is a rule, so the
    core answers it: empty, unusable, https, http. B227 reads it and
    deletes the Dart file; B046 adds the bare-name completion to it
the bridge:
  the Dart bindings are generated into mobile/packages/keepclone_core/
    and committed; mobile/lib/core/core_account.dart wraps the three
    commands, and connect_screen.dart calls them at four places
tests that use http:// today:
  the live tests enrol at KEEPCLONE_SERVER_URL, a plain http:// stack;
    every other enrolment test uses https://notes.test
```

The core does not store the confirmation. The saved base URL's scheme
already says whether the link is encrypted (`ADR-0044`).

Decided in preparation, each open to the lead's veto (`30-plan.md`,
"Open to veto"):

- **The client follows no redirect at all** (`Policy::none()`). The API
  never redirects, the existing plain-TCP test harness can show it, and
  a redirect from `http://` to `https://` would otherwise hide that
  every request first crosses in clear. A server that answers with a
  redirect shows as an unexpected answer.
- **Until `B227` adds the checkbox, the connect screen passes "yes".**
  The phone behaves as today until then; `B227` replaces the four
  `true`s with the checkbox's state. The core's gate, its refusal and
  its tests are complete in this task.
- **Without the confirmation, a credential goes only to an address the
  verdict reads as `https`.** Text that is not a usable address is
  refused too, because it can still become an `http://` request once a
  path is joined to it (`http:` + `/auth/enrol` is
  `http://auth/enrol`).
- **The verdict reads the address with the `url` crate**, the parser
  reqwest sends with, so no text is judged one way and sent another.

# Goal

No credential leaves the core for an address that is not `https://`
unless the shell passes the person's confirmation with the command, on
every shell, and the core's client never moves a request to another
address.

# Acceptance Criteria

- `CreateAccount`, `Enrol` and `RestoreKeysAndEnrol` take
  `plain_http_confirmed`. Without it, an address the verdict does not
  read as `https` is refused with one new case,
  `Failure::PlainHttpNotConfirmed`; the fake server saw no request and
  nothing on the device changed. With it, each proceeds. An `https://`
  address needs none. Tests show the three cases for each command.
- The core's client, `client_with` and its fallback alike, follows no
  redirect, so none from `https://` to `http://`; a test fails if it
  does.
- A command answers the verdict on typed text (empty, unusable,
  `https`, `http`) in every phase, with a table test of each.
- The core stores no confirmation.
- The Flutter bindings are regenerated. `core_account.dart` takes the
  confirmation as a required argument and passes it through; the
  connect screen passes yes until `B227`, so nothing on the screen
  changes. `fvm flutter analyze` and `fvm flutter test` are clean.
- The live tests, which enrol over `http://`, pass the confirmation and
  still pass.
- A trap on `native.rs` (`doc/architecture/traps/schema.yml`) says the
  client follows no redirect, because reqwest's default follows one
  from `https://` to `http://` and replays a 307's body, which holds
  the API key at enrolment.
- `core/doc/architecture/account.md` says that the three commands take
  the confirmation, what they refuse without it, and what the verdict
  answers. `doc/security.md` and `ADR-0044`'s `built` say the core's
  half is built and the screen's is `B227`.
- `D036`'s two comments on `messages.rs` ride with this regeneration.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `cargo test` and the browser build are clean.

# Evidence

- `ADR-0044` — the rule, the redirect refusal and why both are the
  core's
- `RFC014` (`roady rfc path RFC014`) — "What option d must include",
  and the engineering review of 2026-10-10, points 2 to 5
- `ADR-0042` — the core opens its own sockets, so Android's cleartext
  policy never sees them
- `keepclone-sync/src/http/native.rs:110-118` — no redirect policy set
- `keepclone-core/src/enrolment.rs:88, 114, 139, 623` — no scheme check
- `U011` — filed this task
