# Record that a plain http:// server needs the person's informed consent

# Abstract

A release build connects to a server over plain `http://`, and nothing
tells the person that someone on the network could then take the
device's access token and the API key, and with them delete every note
on every device. The maintainer decided in `RFC014` (option d):
`https://` joins silently; `http://` joins only after the person ticks
a box beside a warning that says this, with an explanation of when
`http://` is still reasonable and how to get `https://` at home. This
task writes that down as an ADR and in the threat model, and files the
work that builds it.

# Context

`F106` measured it: from a release build at `targetSdk` 36, with the app
declaring nothing about cleartext, the core reaches a plain `http://`
server. The core opens its own sockets, so Android's cleartext policy —
`usesCleartextTraffic`, `network_security_config` — never sees the
request. Declaring nothing does not close the door; it only means the
platform is not asked.

`ADR-0042` records that measurement and deliberately takes no position
on whether the product should allow it.

What is and is not exposed over a cleartext connection:

```yaml
sealed either way: note content, by ADR-0001 — the server never reads it
not sealed:        the device token (every request), the API key (every
                   join, and the answer that creates an account), the
                   wrapped keyring (every join), and the metadata the
                   wire carries
```

So this is not a question about note confidentiality. It is about
whether a person on a hostile network can lift a device token or an API
key off the wire — with which they can delete every note on every
device — and whether the app should let them get into that position at
all.

Keep is no reference here: Keep has no self-hosted server, so there is
nothing to mirror. The behaviour has to be argued from this project's
own threat model rather than copied.

`F111` shipped an interim rule without deciding this: a plain `http://`
address to a host that is not local raises a caution under the field
and stops nothing (`mobile/lib/auth/server_address.dart`,
`_CleartextCaution` in `connect_screen.dart`). Option d below replaces
it. `B046`, which completes a server name typed without a scheme, needs
the warning and checkbox d adds.

Decided: the question this task was filed for — refuse, allow with a
warning, or allow only on a private network — went to the maintainer as
`RFC014`, which added a fourth answer and chose it on 2026-10-10:

```yaml
chosen: d, http:// allowed for any address once the person confirms
https: joins with no warning
http:  an always-visible warning that the link is not encrypted and
       that someone on the network could delete every note on every
       device, for good; a checkbox naming that consequence; an (i)
       that explains the risk, when http:// is still reasonable, and
       in broad terms how to get https:// at home
core:  the commands that send a credential take the confirmation and
       refuse http:// without it; the client refuses a redirect from
       https:// to http://
why:   the app explains a risk and the person decides; it does not
       refuse what they asked for. One rule anyone can predict, where
       "private only" (the earlier recommendation) works on one
       network and not on another, for reasons a person cannot see
```

The full list of what d must include is in `RFC014`'s `10-body.md`,
under "What option d must include"; `roady rfc path RFC014` finds it.
It is the checklist for the ADR and for the follow-up tasks this task
files.

# Goal

One recorded decision on cleartext, so the connect screen and the core
implement a rule rather than inventing one, and the work that builds it
is on the board.

# Acceptance Criteria

- A new ADR records option d: `refines: [ADR-0042]`,
  `derives_from: [ADR-0001]`. It states the rule, the threat it accepts
  (a person who confirms sends every credential in clear; the roaming
  and same-LAN cases), why the line is the person's informed choice and
  not the kind of network, and that Keep offers no precedent because it
  has no self-hosted server.
- The ADR says why its checkbox is not the "trust this certificate
  anyway" waiver ADR-0042 refuses.
- The ADR and `doc/security.md` say what is exposed on a cleartext
  connection and what is not: the device token, the API key, the
  wrapped keyring and the metadata are, note content is not
  (`ADR-0001`); what a holder of the token can do with it; and that a
  weak passphrase can be guessed offline from the wrapped keyring.
  `doc/security.md` no longer calls a token holder an adversary it does
  not entertain.
- The work that builds d is filed, covering every item of RFC014's
  "What option d must include", and `B046` depends on the part it needs.
- `RFC014`'s `becomes_artifact` names the new ADR.

# Evidence

- `ADR-0042` — the measurement, and its explicit refusal to take a
  position
- `ADR-0001` — the server never reads note content
- `F106`'s `40-log.md` and `50-result.md` — the release-build
  measurement at `targetSdk` 36
- `mobile/doc/architecture/android-build.md`,
  "`rustls-platform-verifier` ignores `network_security_config`"
- `doc/security.md` — the threat model the decision is argued against
- `F111` — the enrolment screen and its interim caution (D1-A)
- `B046` — the bare-name completion that consumes the answer
- `RFC014` — the question, its four options, the reviews and the answer
