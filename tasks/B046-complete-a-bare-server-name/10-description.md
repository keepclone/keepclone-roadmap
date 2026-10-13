# Complete a server name typed without http:// or https://

# Abstract

A person who types their server's name without `http://` or `https://`,
such as `notes.example.com`, is told to type an address, which is what
they just did. Self-hosters often read that bare name off their own
router, so the connect screen should add `https://` and show it before
anything is sent. When that fails, as it does against the default stack
on plain `http://`, the message suggests `http://`, which then asks for
the person's confirmation like any `http://` address (`RFC014`).

# Context

```yaml
core/crates/keepclone-core/src/server_address.rs:16-32
  verdict_on: url::Url::parse('notes.example.com') fails (no scheme),
  and 'nas.lan:8080' parses with the scheme 'nas.lan' and no host, so
  a bare name is Unusable. verdict_on is also the gate's reading
  (may_carry_a_credential, ADR-0044)
core/crates/keepclone-core/tests/plain_http.rs:312-313
  'notes.test' and 'localhost:8080' are table rows that read Unusable
mobile/lib/auth/connect_screen.dart:115-137, 478
  Test connection asks Command.addressVerdict; empty and unusable both
  answer _typeAnAddress ("Enter a full address, including http:// or
  https://.") and stop before ServerInfo
mobile/lib/auth/widgets/refusal_text.dart:27-29
  Failure_Offline: "Could not reach that server. ..." — what ServerInfo
  answers for any transport failure, a TLS handshake against a plain
  http:// server included
```

`F111` left this deliberately: guessing a scheme for a person about to
type an API key into it was a choice to make on purpose. `U011` put it
to the maintainer.

Decided (`RFC014`, option d, 2026-10-10, recorded as `ADR-0044`):
`https://` joins silently, `http://` joins for any address once the
person ticks the box beside the warning, and a bare name completes to
`https://`; when that fails, the message suggests `http://`. RFC014's
"What option d must include" names this task's part.

What is built since: `B226` gave the core `Command::AddressVerdict`
(empty, unusable, https, http) and the gate on the three commands that
carry a credential. `B227` made the connect screen ask that verdict
first, added the warning, the (i) and the box, and deleted
`server_address.dart`. This task adds the bare-name case to B226's
verdict and draws it on B227's screen:

```yaml
core:  a name with no scheme, with or without a port, a path or a
       trailing slash, completes to https://; the verdict's answer
       carries the completed address. The gate's own reading does
       not complete: a credential command given a bare name still
       refuses it without the confirmation
shell: the completed address is put in the field before ServerInfo
       is sent; when it cannot be reached, the refusal adds a
       sentence suggesting http://
```

Self-hosting is the whole audience here. Keep has no server setting, so
it offers no precedent (ADR-0044, "Keep offers no precedent").

# Goal

Typing a hostname gets a person onto their server, with the scheme
shown rather than assumed silently.

# Acceptance Criteria

- A bare hostname is completed to `https://`, shown in the address field
  before anything is sent to the server, and every command after it
  goes to the address the field shows.
- When the completed `https://` address cannot be reached, the message
  suggests `http://`. Choosing it goes through the same warning and
  checkbox as an `http://` address typed in full; the suggestion never
  skips them.
- A hostname with a port, a path or a trailing slash, and an IP address
  with a port, is handled the same way.
- An address that is genuinely unusable still says so, in words that no
  longer demand a scheme.
- The completion is the core's answer, not a rule in Dart. Core tests
  cover the hostname, the host and port, the path and trailing slash,
  and the unusable cases; the core's gate on the credential commands
  reads a bare name as it did before.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` in `core/`, and `fvm flutter analyze` and
  `fvm flutter test` in `mobile/`, are clean.

# Evidence

- `F111`'s `50-result.md`, *What is left for a sibling unit*
- `core/crates/keepclone-core/src/server_address.rs` — the verdict
- `mobile/lib/auth/connect_screen.dart` — Test connection and the
  sentence
- `RFC014` — the answer: option d, and B046's part in it
- `ADR-0044` — the answer as a record
- `B226` — the core's verdict on typed text, which this extends
- `B227` — the warning and checkbox the suggested `http://` goes
  through
