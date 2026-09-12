# Quotas, rate limits and abuse protection

# Abstract

A blind server cannot see what it is storing

# Context

The server never validates content, so a hosted deployment can be used as a
general JSON store.

**The 2026-08-09 decision below is about a rate limit, not about storage.**
`F015`'s split on 2026-09-10 found that a full account does not behave like
a 429: it does not free itself by waiting, so "pause and resume, no row
blamed" would retry forever and tell the user nothing they could act on.
`F077` owns that correction and the ADR-0028 revision behind it. What stays
here is the enforcement - the ceiling, and refusing against it - and the
rate-limit reading, which is right for what it was written about.

## What preparation settled on 2026-09-12

```yaml
rate_limit: >-
  Not code. A publicly reachable deployment already needs a
  TLS-terminating reverse proxy in front (`backend/README.md`); the
  request-rate bound is that proxy's `limit_req` equivalent, documented
  there. The 429 contract the client honours (ADR-0028 §3) is unchanged.
push_refusal: >-
  Per record, in `rejected`, reason `account_full`, status 200 -
  ADR-0028 §4's shape, so a batch with room for part of it stores that
  part. An upload answers 507 `account_full`. The check runs under the
  account lock beside the version check, and never counts a replayed
  `client_change_id` against the ceiling.
never_refused: >-
  `records:purge`, `snapshots:purge`, `blobs:collect` and key material.
  The ways out of a full account stay open whatever the figure says.
where_the_limit_comes_from: >-
  Not an admin API the control plane calls. The plane must never be able
  to join an email or a payment to an account id, so the limit reaches
  the server as a blind-signed entitlement (Chaum; RFC 9474's shape): the
  plane signs a blinded token per paid (plan, period) under a key for
  that pair; one enrolled device unblinds and redeems it against the
  account; the server verifies with the plane's public key, refuses a
  replayed nonce, and sets the limit and its expiry on the account. Every
  other device reads it from `GET /account/storage`. A config default
  stays for self-hosting, and that default is unlimited.
traffic_tiers_terms: >-
  Out. Bytes-per-month is metering this server does not do; the tier is
  the entitlement's plan; the terms are the plane's.
recorded: >-
  The design session ran the same day. ADR-0035 is this task's record -
  the ceiling, the two columns, what it never refuses, the wire - and
  ADR-0036 with `F081` and `F082` carry the entitlement half, which is
  not this task's. Moved to v2 ahead of `F077`, which needs a server that
  can actually answer account_full. The Goal and Acceptance Criteria
  below are rewritten against ADR-0035 at the next preparation.
```

# Goal

The size cap from T003 bounds one record; this bounds an account - total
storage, request rate, traffic - with a free tier and a paid tier above it,
plus the terms that make the legal side answerable. Only matters if the
server is ever hosted for other people; irrelevant for self-hosting inside
WireGuard.

# Acceptance Criteria

- An account is bounded on total storage, request rate and traffic.
- A free tier and a paid tier above it are defined, with the terms that make
  the legal side answerable.
- Self-hosting inside WireGuard is unaffected.
- The client treats a limit response (429 / quota exceeded) as temporary:
  sync pauses and resumes when the window frees; queued rows stay queued
  and no row is blamed. (Decided 2026-08-09; the classification axis
  lands with `F043` in v1, so this task only supplies the server side
  and the resume timing.)

# Evidence

- security.md
- `F077` - what the client does with a refusal, and why storage differs
  from a rate limit
- `F027` - the account figure a ceiling would be enforced against
