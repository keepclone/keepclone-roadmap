# Offer a scheme instead of refusing a bare hostname

# Abstract

A bare hostname parses with an empty host, so the connect screen calls
it unusable and answers "type an address" — the one thing a person who
typed their server's name has already done.

# Context

```yaml
mobile/lib/auth/server_address.dart:29-43
  verdictOn: address == null || address.host.isEmpty -> unusable.
  Uri.tryParse('notes.example.com') has no authority, so host is empty
  and a bare hostname is always unusable
mobile/lib/auth/connect_screen.dart:77-83
  unusable and empty both answer _typeAnAddress and stop
frontend/lib/auth/presentation/login_screen.dart:303-312
  the same refusal: "Enter a full address, including http:// or https://"
```

`F111` left this deliberately: "guessing a scheme for a person who is
about to type an API key into it is a choice worth making deliberately,
not in a follow-up patch". The choice is `U011`'s — whether the app
offers a cleartext `http://` server at all — and once that is settled
the screen can offer the scheme rather than refuse the address.

Self-hosting is the whole audience here, and a hostname without a
scheme is what a person reads off their own router.

# Goal

Typing a hostname gets a person onto their server, with the scheme
shown rather than assumed silently.

# Acceptance Criteria

- A bare hostname is completed to a scheme `U011` permits, shown to the
  person before anything is sent, and not applied behind their back.
- A hostname with a port, a path or a trailing slash is handled the
  same way.
- An address that is genuinely unusable still says so.
- Unit tests cover the hostname, the host and port, and the unusable
  cases.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F111`'s `50-result.md`, *What is left for a sibling unit*
- `mobile/lib/auth/server_address.dart:29-43` — the verdict
- `mobile/lib/auth/connect_screen.dart:77-83` — the message
- `U011` — whether a cleartext server is offered at all
