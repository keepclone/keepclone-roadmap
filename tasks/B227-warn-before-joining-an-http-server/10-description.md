# Warn before joining a plain http:// server, and join only once the person ticks the box

# Abstract

A person who types a plain `http://` server address sees at most one
line under the field and joins with no further step, though anyone on
the network can then take the account's API key and the device's token,
and with either delete every note on every device, for good. `ADR-0044`
says `http://` joins only once the
person ticks a box beside an always-visible warning that names that
consequence, with an (i) that explains the risk, when `http://` is
still reasonable and how to get `https://` at home; `https://` keeps
joining with no warning.

# Context

`ADR-0044` records the maintainer's answer to `RFC014` (option d). The
core's half — the three commands that carry a credential take the
person's confirmation and refuse `http://` without it, and a command
answers the verdict on typed text — is `B226`. This task is the
connect screen's half. Its checklist is `RFC014`'s "What option d must
include", sections `the connect screen` and `records.operator_docs`.

What the screen does at `6f0ea8a6` (checked again at `86f316a7`):

```yaml
mobile/lib/auth/server_address.dart:29-43
  verdictOn: empty | unusable | fine | cleartextElsewhere; http:// to
  a host isLocalHost() calls local is fine
mobile/lib/auth/server_address.dart:50-
  isLocalHost: loopback, RFC1918, link-local, fc00::/7, .local,
  localhost. A second definition of "private", which ADR-0044 has no
  use for
mobile/lib/auth/connect_screen.dart:303
  the field's hint text is http://192.168.1.10:8080
mobile/lib/auth/connect_screen.dart:308-311, 439-
  _CleartextCaution under the field for http:// to a host that is not
  local; it stops nothing, and says "They cannot read your notes"
  without the weak-passphrase exception
docs that describe it:
  mobile/doc/architecture/auth.md, "The cleartext caution, and where
  its verdict is decided"; mobile/doc/slices/auth/auth.md, the named
  exception to "no rule in Dart"
mobile/tool/golden_path_check.py:95
  joins http://10.0.2.2:8080; afterwards it has to tick the box
operator docs:
  backend/README.md, docker-compose.yml and
  doc/architecture/deployment.md say "put TLS in front" before
  exposing the stack, and nothing about what the app accepts
```

What the words must carry, from `RFC014` and `ADR-0044`:

```yaml
warning:  always visible, never only behind the (i): the link is not
          encrypted, and someone on the network could delete every note
          on every device, for good
checkbox: names that consequence, e.g. "I understand someone on the
          network could delete all my notes"; "I accept the risk" is
          not enough. The join stays disabled until it is ticked
(i):      plain words, the big picture, no technical detail
  - what a listener reads: the device token and the API key
  - what they can do: delete every note, sign every device out, stop
    the recovery code from joining a new device
  - what they cannot do: read a note, unless they guess a weak
    passphrase; a long passphrase, or none, keeps them out
  - when http:// is still reasonable: inside WireGuard or Tailscale,
    or on a network only you control; not over the internet, not on
    café, office or hotel Wi-Fi
  - how to get https:// at home: a certificate you make yourself, with
    its CA installed on the phone once; or a Let's Encrypt certificate
    by DNS challenge for a name under a domain you own, which need not
    be on public DNS
```

Google Keep offers no precedent: it has no server setting, every
request goes to Google over TLS, and a Keep user is never asked about
a server (`ADR-0044`, "Keep offers no precedent").

`RFC014`'s user review of 2026-10-10 adds one condition for the choice
to stay the person's: the box unticks when the address changes, so a
tick given for one address never carries over to another.

Decided in preparation, each open to the lead's veto (`30-plan.md`,
"Open to veto", which also holds every sentence the screen shows):

- **The verdict is asked once, at Test connection**, and the warning,
  the box and the (i) are drawn with the join form, above the key
  fields. Nothing joins before Test connection has answered, and
  editing the address already takes the join form away, so the box
  goes with it and comes back unticked.
- **Every control that sends a credential waits for the box**:
  "Connect this device", "Create a new account instead", "Join the
  account just created" and the keys-back repair. Each passes the
  box's state to the core as it stands.
- **The field's hint becomes `https://notes.example.com`.** An
  `http://` example would be the one address that always asks.
- **`B046` is not here.** A name typed without a scheme still gets
  today's "Enter a full address ..." sentence; completing it and
  suggesting `http://` stay `B046`'s.

The backend part is words only: `backend/README.md` says what the app
accepts; no Kotlin changes.

# Goal

A person joins an `http://` server only after reading what it exposes
and saying yes, and an `https://` server with nothing in the way.

# Acceptance Criteria

- An `https://` address joins with no warning and no checkbox.
- An `http://` address, whatever its host, shows the warning, always
  visible, and a checkbox that names the consequence, once the server
  has answered Test connection. Every control that sends a credential
  stays disabled until it is ticked.
- An (i) beside the warning opens an explanation carrying the five
  points above, in plain words.
- The box unticks when the address changes.
- The confirmation crosses to the core with the command (`B226`'s
  argument), and nothing in Dart decides it on the core's behalf.
- The core's refusal for a missing confirmation has a sentence of its
  own on the screen.
- The field's hint text is an `https://` address.
- `server_address.dart` and its test are deleted, the verdict is read
  from the core, and no doc under `mobile/` names the file afterwards.
- `mobile/doc/architecture/auth.md` and `mobile/doc/slices/auth/auth.md`
  describe the warning, the checkbox and where the verdict comes from.
- `ADR-0044` reads `built: full`; `doc/security.md` lists nothing of
  it under "Still to build"; no doc names `B227` as work to come.
- Widget tests with `FakeCoreClient` show: the join disabled until the
  box is ticked, the box unticked when the address changes, the
  confirmation crossing with the command, and no warning for
  `https://`.
- `golden_path_check.py` ticks the box; run on a device by hand.
- `backend/README.md`, `docker-compose.yml` and
  `doc/architecture/deployment.md` say what the app accepts (`https://`
  silently, `http://` after the person confirms) and the way to
  `https://` at home.
- `fvm dart format .`, `fvm flutter analyze` and `fvm flutter test`
  are clean.

# Evidence

- `ADR-0044` — the rule, the words it requires and why
- `RFC014` (`roady rfc path RFC014`) — "What option d must include",
  and the user review of 2026-10-10
- `mobile/lib/auth/connect_screen.dart`,
  `mobile/lib/auth/server_address.dart` — today's caution and verdict
- `doc/security.md`, "Over plain http://, the network is an adversary"
- `B226` — the core's half, which this depends on
- `U011` — filed this task
