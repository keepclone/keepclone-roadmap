# Decide whether the app may connect to a plain http:// server

# Abstract

A release build connects to a server over plain `http://`, because the
core opens its own connections and Android's cleartext rules never see
them, and nobody has decided whether it should. Over plain `http://` the
notes stay encrypted, but the device's access token and the metadata the
sync sends can be read by someone on a hostile network. Without a
decision the connect screen has no rule for such an address: refuse it,
allow it with a warning, or allow it only on a private network.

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
`_CleartextCaution` in `connect_screen.dart`). This decision confirms or
replaces it. `B046`, which completes a server name typed without a
scheme, waits on it for which scheme it may offer.

# Open questions

- Which of the three answers in *The fork* below. `30-plan.md` carries
  the analysis, the options and a recommendation for the RFC.

## The fork

```yaml
refuse:            no http:// address is accepted at all
allow with a warning: accepted, with what is exposed said plainly
private ranges only:  http:// accepted for private address ranges,
                      refused elsewhere
```

# Goal

One recorded decision on cleartext, so the enrolment screen implements a
rule rather than inventing one.

# Acceptance Criteria

- The decision is recorded where `ADR-0042` can point at it — refuse,
  allow with a warning, or allow for private address ranges only — with
  the threat it accepts or rejects stated, and it says that Keep offers
  no precedent because it has no self-hosted server.
- The record says what is exposed on a cleartext connection and what is
  not: the device token, the API key, the wrapped keyring and the
  metadata are, note content is not (`ADR-0001`); and what a holder of
  the token can do with it.
- The connect screen and `B046` have the rule they need: what happens to
  an `http://` address, how hard it is to pass, and which scheme a bare
  server name may be completed to.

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
