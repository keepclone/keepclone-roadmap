# Redeem a blind-signed entitlement, and create an account with one

# Abstract

The plane signs what it cannot read; this side verifies what it never saw

# Context

A hosted deployment has a control plane that sells one plan and holds
email and payment. ADR-0036 decides that the plane must never be able to
join either to an account id, so the limit reaches this server as a
blind-signed entitlement (RFC 9474, `RSABSSA-SHA384-PSS-Deterministic`):
the plane signs a blinded nonce under a key that names the plan and its
duration; one enrolled device unblinds and redeems it here; this side
verifies with the plane's public key, refuses a nonce it has seen, and
sets the limit and its expiry on the account row that `F035` adds.

`F035` builds the ceiling and the two columns and leaves them with no
setter but an operator's hand. This task is the setter, plus the
registration route a hosted box needs so that nobody mints an empty
account for free.

It waits for `F077` as well. Setting a limit is what makes an account
full, and today's client cannot answer one: it reports a push refused as
`account_full` as a permanent refusal to file a bug about, and leaves a
note whose attachment was refused waiting without a word. A hosted
deployment built on this task would hit that on its first full account.

```yaml
slice: >-
  a new `entitlement/` slice owning `account_entitlements`
  (key_id, nonce_hash, account_id, until), the configured key set and
  the verification. It reaches `account/` through one port that grants a
  limit, and nothing reaches it but `config/` (ADR-0025).
keys: >-
  `keepclone.entitlement.issuers`, a list of {key_id, plan_bytes,
  duration, public_key}. None configured is the self-hosted case: the
  redemption endpoint answers 404 `entitlements_not_offered` and
  `/server/info` says entitlements are not offered.
registration: >-
  `keepclone.account.registration.mode` replaces the boolean: `open`,
  `closed`, `entitlement`. In the third, `POST /accounts` carries
  {key_id, nonce, signature} and the account and its first limit are one
  transaction through the same verifier. `/server/info` names the mode
  beside `registration_open`, which stays true only for `open`
  (ADR-0004, revised 2026-09-12).
```

# Goal

Let a client turn a signature from the plane into a storage limit on its
account, and let a hosted deployment create accounts only that way, while
this server learns one integer per account and never a person.

# Acceptance Criteria

- `POST /account/entitlements {key_id, nonce, signature}` under a device
  token verifies the signature under the named key and sets
  `storage_limit_bytes` to the key's plan and `storage_limit_until` to
  `max(until, now) + duration`; the response carries both.
- A replay of the same nonce by the same account answers 200 with the
  same state; the same nonce from another account answers 409
  `entitlement_spent`; a bad signature 400 `entitlement_invalid`; an
  unknown key id 400 `entitlement_key_unknown`; no key configured 404
  `entitlements_not_offered`.
- A second entitlement extends `until` rather than replacing it, and the
  larger plan wins when two plans differ.
- In `entitlement` registration mode `POST /accounts` refuses without a
  valid entitlement and, with one, creates the account with its limit set
  in the same transaction; `open` and `closed` behave as today.
- `GET /server/info` names the registration mode and whether
  entitlements are offered; `registration_open` is unchanged for existing
  clients.
- The test suite verifies against a key pair the tests generate, and a
  redemption vector from RFC 9474 verifies under the JDK's PSS.
- Nothing in the slice logs a nonce or a signature; the spent table
  stores a hash of the nonce, never the nonce.
- `cairn arch check` reports no findings with the new slice registered
  and its one outgoing edge.
- `backend/doc/architecture/api.md` documents the endpoint, the mode and
  the plane's contract - what it signs, how it publishes keys, what it
  must never be asked for - since the plane is closed source and is
  written against this page. `doc/security.md` gains the integer and the
  timing residual. ADR-0036 moves to `built: partial` naming the client
  half; `tool/smoke_test.py` covers the endpoint where a key is configured.

# Evidence

- `doc/adr/0036-a-hosted-plan-is-a-blind-signed-entitlement.md` - the
  decision, the flow, the error codes
- `doc/adr/0035-an-accounts-storage-is-bounded.md` - the columns this sets
- `doc/design-notes/2026-09-12-blind-signed-entitlements.md` - the session,
  the rejected integrations and what stayed open
- `F035` - the ceiling and the columns this depends on
- `F077` - the client's answer to a full account, which has to exist
  before anything sets a limit
- `F082` - the client half
