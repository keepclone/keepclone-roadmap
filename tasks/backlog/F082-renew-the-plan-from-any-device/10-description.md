# Connect the app to the control plane, and renew the plan from any device

# Abstract

Sign in to the plane once; every device can renew, and none can be linked

# Context

ADR-0036 makes a hosted plan a blind-signed entitlement: the plane signs
a blinded nonce, the app unblinds it and redeems it against the account
(`F081`), and the plane never learns which account paid. The client is
the only bridge between the two, and this task is that bridge.

```yaml
plane_session: >-
  The user signs in to the plane once, from the app. The session token
  the plane hands back is stored as a settings-class record under the
  account key, the way device names already are, so every device holds
  it and any of them can renew; the plane scopes it to listing codes and
  signing one. A lost phone is answered by revoking the session on the
  plane, which makes every device sign in again.
renewal: >-
  Inside the sync loop: list unspent codes, draw a nonce and persist it,
  blind it, ask the plane to sign, unblind, wait a random while, redeem.
  The first device to sign a code spends it on the plane; the others find
  nothing to do. Redemption is idempotent by nonce, so a lost ack retries.
crypto: >-
  RFC 9474 `RSABSSA-SHA384-PSS-Deterministic`: EMSA-PSS encoding of the
  nonce, blinding with r^e mod n, unblinding with r^-1. BigInt arithmetic
  is Dart's; the PSS encoder is hand-rolled against the RFC's test vectors
  or comes from a dependency, and preparation argues which.
create_flow: >-
  `/server/info` names the registration mode. In `entitlement` mode the
  gate branches: sign in to the plane, pay, obtain a code, blind and sign,
  then `POST /accounts` with the entitlement, then the recovery kit and
  enrolment as today. Manual entry of a code stays as the fallback for a
  session that is gone.
surface: >-
  A plan screen showing the account's figures against its limit and
  `until`, from `GET /account/storage`; it is hidden on a server that
  offers no entitlements.
```

# Goal

Make renewing a paid plan something that happens without the user, on
whichever device is running, and creating a paid account something the
gate can do - while no request the app sends to the plane carries
anything the notes server could recognise, and vice versa.

# Acceptance Criteria

- Signing in to the plane from the app stores the session as an
  encrypted record; a second device sees it after its next sync and can
  renew without signing in.
- The renewal cycle runs inside the flush: an unspent code becomes a
  redeemed entitlement with no user action, the nonce is persisted before
  the plane is asked to sign, and a lost redemption ack is retried with
  the same nonce.
- Two devices holding the session do not double-spend: the second finds
  the code spent and stops, and the account ends with one entitlement.
- Blinding and unblinding verify against the RFC 9474 test vectors in a
  unit test, and a signature the client unblinds verifies on the server.
- On a server in `entitlement` registration mode the gate offers the
  paid flow and creates the account with the entitlement; on `open` and
  `closed` servers nothing about the gate changes.
- Manual entry of a code redeems without a plane session.
- The plan screen shows bytes used against the limit and the expiry, and
  does not exist on a server that offers no entitlements.
- No request to the plane carries the account id, a device token, a nonce
  or a signature; no request to the notes server carries a code or the
  plane session. Checked at the transport boundary by test.
- Redemption waits a random delay after signing, and
  `doc/security.md`'s timing residual describes what that buys.

# Evidence

- `doc/adr/0036-a-hosted-plan-is-a-blind-signed-entitlement.md`
- `doc/design-notes/2026-09-12-blind-signed-entitlements.md` - the
  multi-device argument, and the store-billing question left open
- `F081` - the server half this redeems against
- `frontend/lib/auth/domain/devices_record_handler.dart` - the
  settings-class record pattern the plane session reuses
- RFC 9474 - the scheme and its test vectors
