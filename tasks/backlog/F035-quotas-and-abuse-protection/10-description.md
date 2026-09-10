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
