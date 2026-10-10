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
mobile/lib/auth/server_address.dart:29-43
  verdictOn: address == null || address.host.isEmpty -> unusable.
  Uri.tryParse('notes.example.com') has no authority, so host is empty
  and a bare hostname is always unusable
mobile/lib/auth/connect_screen.dart:100-101, 397
  unusable and empty both answer _typeAnAddress ("Enter a full
  address, including http:// or https://.") and stop
mobile/lib/auth/widgets/refusal_text.dart:27
  "Could not reach that server. ..." — what a completed https:// to an
  http:// server answers today
frontend/lib/auth/presentation/login_screen.dart:303-312
  the same refusal: "Enter a full address, including http:// or https://"
```

`F111` left this deliberately: "guessing a scheme for a person who is
about to type an API key into it is a choice worth making deliberately,
not in a follow-up patch". The choice is `U011`'s — whether the app
offers a cleartext `http://` server at all — and once that is settled
the screen can offer the scheme rather than refuse the address.

`RFC014` answered it (option d, 2026-10-10): `http://` is allowed for
any address once the person confirms the risk, `https://` joins
silently, and a bare name completes to `https://`; when that fails, the
message suggests `http://`. Its "What option d must include" lists
this among the answer's conditions.

Self-hosting is the whole audience here, and a hostname without a
scheme is what a person reads off their own router.

`ADR-0044` records that answer. Under it the verdict on typed text
moves into the core, because it now decides whether a join is gated:
`B226` gives the command that answers it (empty, unusable, `https`,
`http`), and `B227` reads it on the connect screen and deletes
`server_address.dart`. So this task has a core part and a shell part:

```yaml
core:  the verdict gains the bare-name case: a name with no scheme,
       with or without a port, a path or a trailing slash, completes
       to https:// and the verdict carries the completed address
shell: the completed address is shown in the field before anything is
       sent; when it cannot be reached, the refusal adds the sentence
       suggesting http:// (RFC014's user review: "If your server uses
       http://, type http:// in front.")
```

# Goal

Typing a hostname gets a person onto their server, with the scheme
shown rather than assumed silently.

# Acceptance Criteria

- A bare hostname is completed to `https://`, shown to the person
  before anything is sent, and not applied behind their back.
- When the completed `https://` address cannot be reached, the message
  suggests `http://`. Choosing it goes through the same warning and
  checkbox as an `http://` address typed in full; the suggestion never
  skips them.
- A hostname with a port, a path or a trailing slash is handled the
  same way.
- An address that is genuinely unusable still says so.
- The completion is the core's verdict, not a rule in Dart. Core tests
  cover the hostname, the host and port, the path and trailing slash,
  and the unusable cases.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` in `core/`, and `fvm flutter analyze` and
  `fvm flutter test` in `mobile/`, are clean.

# Evidence

- `F111`'s `50-result.md`, *What is left for a sibling unit*
- `mobile/lib/auth/server_address.dart:29-43` — the verdict
- `mobile/lib/auth/connect_screen.dart:100-101, 397` — the message
- `RFC014` — the answer: option d, and B046's part in it
- `ADR-0044` — the answer as a record
- `B226` — the core's verdict on typed text, which this extends
- `B227` — the warning and checkbox the suggested `http://` goes
  through
