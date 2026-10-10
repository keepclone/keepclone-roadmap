# U011 — plan

## Open to veto

Prepared under a lead, so the maintainer was not asked. Each line is a
default taken to get the task this far; strike any.

```yaml
V1: Answered, not defaulted: RFC014 chose d on 2026-10-10 (see "The
    answer" below). The analysis and options A-C below are what the RFC
    was built from and stay as its reasoning.
V2: The decision is a new ADR that refines ADR-0042 and derives from
    ADR-0001, not a revision of ADR-0042. ADR-0042 is about which TLS
    stack the core uses; "may the product speak without TLS" is a
    product call with a preference claim (owner: user), and the graph
    gives ADR-0042 its pointer without editing it (00-RULES: reverse
    edges are derived).
V3: 10-description.md was corrected, not re-scoped: F111 is done and
    shipped an interim rule (warn, stop nothing), so the third criterion
    now names the connect screen and B046 instead of F111; the exposure
    list gained the API key and the wrapped keyring, which also cross
    the wire in clear.
V4: This task changes no code. The rule the answer implies is built by
    follow-up tasks this task files (named under "Files a follow-up
    touches"); the caution on the screen keeps today's text until then.
V5: Moot: it was a detail of C, which was not chosen.
```

## The answer

RFC014 added option d and the maintainer chose it (2026-10-10):

```yaml
d: http:// is allowed for any address once the person confirms;
   https:// joins with no warning. One rule for every address.
```

Its conditions — the warning's and the checkbox's words, what the (i)
explains (including how to get https:// at home), the core taking the
confirmation, the redirect refusal, B046's fallback, and what the ADR
must say — are listed once, in RFC014's `10-body.md` under "What option
d must include". The ADR and the follow-up are checked against that
list, not against a copy here.

Two findings from the RFC's engineering review that the follow-up needs:

- reqwest 0.13.5 follows a redirect from https:// to http:// and resends
  the body on a 307 or 308; `POST /auth/enrol` carries the API key in
  its body. The redirect policy goes where the client is built,
  `client_with` in `core/crates/keepclone-sync/src/http/native.rs`.
- The confirmation crosses into the core as an argument on the three
  commands that send a credential (enrol, restore_keys, create_account),
  which refuse http:// without it before sending anything. The checkbox
  and its words stay in the shell; the core does not store the
  confirmation (P001).

## Analysis

### What the app does today with an http:// address

Read at `b2d52235`.

```yaml
connect screen:
  mobile/lib/auth/server_address.dart:29-43:
    verdictOn — empty; unusable (no host, or a scheme other than
    http/https); 'https' → fine; 'http' to a local host → fine;
    'http' elsewhere → cleartextElsewhere
  server_address.dart:50-108 (isLocalHost):
    local = localhost, *.localhost, *.local (mDNS), 127/8, 10/8,
    172.16/12, 192.168/16, 169.254/16, ::1, fe80::/10, fc00::/7.
    Tailscale's 100.64/10 is NOT local, so it is warned about
  mobile/lib/auth/connect_screen.dart:300-305, 434-458:
    cleartextElsewhere shows _CleartextCaution under the field and
    stops nothing; "Test connection" and every later step still run
  connect_screen.dart:296: the field's hint is http://192.168.1.10:8080
  connect_screen.dart:94-100, 386: no host → "Enter a full address,
    including http:// or https://." (what B046 changes)
  the caution's text: "This address is not encrypted. Someone on the
    same network can see that this device is syncing, and could use
    what they capture to act as it. They cannot read your notes —
    those are encrypted before they leave. For a server of your own,
    https:// with your own certificate authority is the fix."
core:
  core/crates/keepclone-sync/src/http/native.rs:110-119:
    reqwest client with a connect timeout only; no https_only, default
    redirect policy; any scheme reqwest speaks is used
  core/crates/keepclone-core/src/enrolment.rs: the base URL is trimmed
    and stored; nothing checks its scheme
Android:
  mobile/android/app/src/main/AndroidManifest.xml: INTERNET only; no
    usesCleartextTraffic, no networkSecurityConfig, on purpose — the
    comment says a declaration would be a claim the core does not
    honour. No network_security_config.xml exists
  measured (F106, recorded in ADR-0042): a release build at targetSdk
    36 reaches a plain http:// server; Android's cleartext policy binds
    only the platform's own stacks and the core opens its own sockets
operator docs:
  docker-compose.yml:1-11: the stack is plain http on :8080, "meant
    for a private network (a home LAN or a WireGuard subnet)"; "do not
    publish either port to the internet without a TLS-terminating
    reverse proxy"
  backend/README.md:28-36: before exposing it beyond your own network,
    "put TLS in front of it"; :37-66 an nginx example on 443
  doc/architecture/deployment.md: two reverse-proxy layouts; the phone
    is given https://api.example.com in the example
  doc/security.md, "For people running this": "Put it behind a VPN or
    a private network. The design assumes reachability is a gate."
    It names no network adversary anywhere
  doc/adr/0004: "on a private network, reachability is the gate"
old client (frontend/, read only):
  frontend/lib/auth/presentation/login_screen.dart:303-312: accepted
    any address with a scheme and a host, http:// included, with no
    warning; same hint http://192.168.1.10:8080 (:229)
  frontend/android/app/src/main/AndroidManifest.xml has no INTERNET
    permission, so its release build had no network at all; only the
    debug and profile builds (and the browser) ever spoke to a server
dev tooling that uses http today:
  mobile/tool/golden_path_check.py:95 http://10.0.2.2:8080 (emulator)
  core tests and live_sync/live_convergence: http://127.0.0.1, localhost
```

So today the answer in force is F111's interim D1-A: allow everything,
caution only for a non-local http:// address.

### What an attacker on the network gets over plain http

"On the network" means anyone on the path between phone and server: the
same Wi-Fi, the router, the ISP, a hotel or office network. Read from
`doc/security.md`, `doc/encryption.md`, `backend/doc/architecture/api.md`,
`ADR-0003`, `ADR-0019`, `core/crates/keepclone-core/src/enrolment.rs`.

```yaml
reads by listening:
  device token:   in the Authorization header of every request — every
                  few seconds while the app is open
  API key:        in the body of every join (POST /auth/enrol) and in
                  the answer that creates an account (POST /accounts).
                  The key is not one device's: it joins any device to
                  the account until someone revokes it
  account id:     in the enrol and create-account answers; links a
                  device's traffic to an account across sessions
  wrapped keyring: GET /account/key-material at every join. The
                  recovery-code wrap is full entropy, so useless. The
                  passphrase wrap can be guessed offline (Argon2id,
                  m=64 MiB, t=2, p=1) — over TLS only the operator
                  holds it
  metadata:       what the host already sees — record ids, row sizes to
                  a bucket, kind, sequence, timing, device count and
                  last-seen, storage use, API version — plus that this
                  phone uses keepclone, and its server address
does with the token or the key, no further listening needed:
  - downloads every encrypted row and picture (unreadable)
  - purges every record: DELETE /sync/records/{id} with a high
    applied_seq; each device applies the tombstone and the note is
    gone on every device, for good
  - deletes pictures (DELETE /attachment/blobs/{hash})
  - signs every device out; revokes keys; mints a key for itself
  - replaces the wrapped keyring (PUT /account/key-material), so the
    recovery code no longer joins a new device
  - pushes junk until the account is full; other devices quarantine it
does by changing traffic (active, on the path):
  - what the hostile-host column of security.md already lists:
    withhold, roll back, reorder rows
  - at a join, answer "no key material", so the joining device makes a
    fresh keyring and believes the account empty (inferred from
    enrolment.rs:221-300, not run): content stays sealed, but what that
    device then writes is unreadable on the person's other devices
cannot:
  - read any note, label, device name, setting or picture (aead-1;
    ADR-0001, ADR-0005)
  - change a record without the change being refused on the device
    (aead-1 binds the record id as additional data)
  - learn the recovery code or the passphrase from the wire; open the
    keyring without guessing the passphrase
```

Two facts the current caution and threat model do not say:

- **A token holder can delete every note on every device.** security.md
  writes the token holder off as "an adversary this model does not
  otherwise entertain". Over plain http the network becomes one.
- **A private address is not a trusted network.** The phone keeps the
  base URL and syncs from whatever network it is on. With
  `http://192.168.1.10:8080` saved, a phone on a café or office Wi-Fi
  sends its token, in clear, to whatever machine holds 192.168.1.10
  there. Over https that request ends at the handshake, before the
  token is sent. Any http rule, private-only included, keeps this.

### What others do

```yaml
Google Keep:  no server setting; every request goes to Google over TLS.
              No precedent for the choice — only for the outcome: a Keep
              user's credentials never cross a network in clear
Android:      since API 28 the platform's stacks refuse cleartext unless
              the app declares it (known). It does not bind this core
              (F106)
iOS:          App Transport Security refuses plain http for URLSession,
              with NSAllowsLocalNetworking as the carve-out for local
              names and addresses — the same line as option C
              (unverified detail; and like Android it would not bind
              the core's own sockets on iOS, F037 — unverified)
Nextcloud Android:  accepts http://, shows that the connection is not
              secure; no refusal (unverified)
Joplin:       accepts http:// sync targets (WebDAV, Nextcloud, Joplin
              Server) without refusal; E2EE optional (unverified)
Bitwarden (closest: E2EE vault, bearer token, self-hostable):
              accepts an http:// self-hosted URL; a name without a
              scheme is taken as https:// (unverified)
Immich (ADR-0003 copies its token model): accepts http:// on the LAN,
              no refusal (unverified)
Home Assistant companion: separate internal and external URLs, the
              internal one used only on named home Wi-Fi networks
              (unverified)
```

The self-hosted apps mostly allow http. None of them is a reason on its
own: the question is what this project's threat model accepts.

## Options

What the person sees when they type an address, and what can then
happen to them.

### A — https:// only

```yaml
sees:     http://192.168.1.10:8080 is refused under the field:
          "keepclone connects over https:// only." with where to read
          how to put TLS in front of the server. No way past
can happen: nothing new; no credential crosses any network in clear,
          and a phone on a strange Wi-Fi stops at the handshake
gains:
  - one rule, nothing to explain, nothing to scroll past
  - the token-holder harms (delete everything, mint keys) cannot be
    reached from the network
  - B046 is trivial: complete to https://
costs:
  - the stack `docker compose up` brings up (plain :8080) cannot be
    used from a release phone until the operator adds a TLS proxy and
    installs its CA on the phone, or uses a public name; that is the
    first hour of every self-hoster
  - takes away what the old client allowed (http on the LAN)
  - a WireGuard or Tailscale user, whose traffic is already encrypted,
    must add TLS anyway
  - needs a debug-build exception in the core for the emulator
    (golden_path_check.py, 10.0.2.2) and enforcement in the core, not
    the screen, so a redirect cannot downgrade
```

### B — allow, with an honest warning (today's rule)

```yaml
sees:     an http:// address to a public host shows the caution and
          lets them continue; a local one shows nothing
can happen: on any network between phone and server, someone can lift
          the API key at the join and the token on every request, and
          with them delete every note on every device
gains:
  - no new code beyond the caution's wording; the default stack works
  - matches the old client and most self-hosted apps
costs:
  - the caution is the only defence, and a line under a field is
    passed in seconds; the harm it guards is permanent
  - today's wording undersells it: "act as it" does not say "delete
    your notes", and the API key is not mentioned
  - the internet-path case — http to a VPS, every request in clear
    across the ISP — stays open
```

### C — http:// only to the person's own network (recommended)

```yaml
sees:     http://notes.example.com or http://203.0.113.4 is refused:
          "Plain http:// works only for a server on your own network.
          Use https:// for this address." http://192.168.1.10:8080 is
          accepted, with one short line that it is not encrypted
can happen: someone on the same LAN can lift the token and key (the
          home network, a shared flat, an office); and a phone taken
          to another network sends its token to whatever holds the
          same address there
gains:
  - closes the case most likely to be listened to: a credential
    crossing the internet in clear
  - the default stack, a home LAN and a WireGuard subnet keep working
  - draws the line Apple's ATS draws (unverified detail)
costs:
  - more rule than A or B: the core must decide it on every request,
    on the resolved address, so a name like nas.lan or a public name
    pointing at a LAN address is judged by where it goes, and a DNS
    answer cannot move it onto the internet; Tailscale's 100.64/10
    must count as private
  - the roaming case above is accepted, not closed, and the record
    must say so
  - a server on a public address with no TLS is refused; its owner
    needs a certificate (Let's Encrypt works for a public name)
```

### Recommendation

**C.** The one criterion that decides it: **must the stack `docker
compose up` brings up work from a release phone with no TLS set up?**

```yaml
if yes: C — it keeps that and B adds only exposure over C: the same
        LAN behaviour plus every credential crossing the internet in
        clear
if no:  A — once TLS is required anyway, C's extra rule buys nothing
```

The project's stated deployment target is a home LAN or WireGuard
subnet with reachability as the gate (ADR-0004, docker-compose.yml,
security.md), and the old client worked there; so the recommendation
reads that as yes.

## Implementation Strategy

This task's output is the decision, not code.

1. The lead writes the RFC from "Options" above and the two blocks in
   "Analysis"; the maintainer answers.
2. The executor records the answer as a new ADR (V2): the rule, the
   threat it accepts and the one it rejects, the exposure list above,
   what a token holder can do, the roaming case, and that Keep offers
   no precedent.
3. In the same pass, `doc/security.md` gains what a network adversary
   gets, so the threat model names it.
4. The executor files the follow-up that builds the rule, and re-points
   `B046` at the answer (below).

Rejected on the way:

- **Deciding it in the screen alone.** The screen sees the address
  once; the core sends the token on every request, follows redirects
  and resolves names. A rule that is not in the core is a caution.
- **Asking the platform.** A `network_security_config` would not bind
  the core (ADR-0042 r4, F106), so declaring one is a claim the core
  does not honour.

## Files to Modify

This task, after the answer:

| file | why |
|---|---|
| `doc/adr/00NN-….md` (next free number) | the decision; `refines: [ADR-0042]`, `derives_from: [ADR-0001]`, area `auth` or `build` |
| `doc/adr/README.md` | its index row |
| `doc/security.md` | a network adversary: what it reads, what a token holder can do, what it cannot |

Files a follow-up touches (named, not changed here). Under d, the
answer chosen (the RFC's engineering review, 2026-10-10):

```yaml
d:
  core/crates/keepclone-sync/src/http/native.rs: a redirect policy in
    client_with that refuses a move from https:// to http://
  core/crates/keepclone-core/src/enrolment.rs, account.rs, api.rs: the
    person's confirmation as an argument on enrol, restore_keys and
    create_account; refuse http:// without it, before sending; one new
    EnrolmentError case
  core/bindings/flutter: the new argument and error case
  mobile/lib/auth/server_address.dart (+ its test): isLocalHost and the
    cleartextElsewhere verdict go; the verdict is the scheme only
  mobile/lib/auth/connect_screen.dart: _CleartextCaution becomes the
    always-visible warning, the checkbox that gates the join, and the
    (i); mobile/doc/architecture/auth.md's quote of it follows
  backend/README.md, docker-compose.yml, doc/architecture/deployment.md:
    what the app accepts, and the way to https:// at home
```

What the other answers would have touched, kept as the reasoning the
RFC was built from:

```yaml
A or C:
  core/crates/keepclone-sync/src/http/native.rs: refuse http (A:
    https_only, with a debug-build exception; C: a resolver or connect
    check that refuses a non-private address for http)
  core/crates/keepclone-core/src/enrolment.rs, account.rs, api.rs: a
    typed refusal for a base URL the rule forbids, and a verdict
    command the shell can ask before sending
  mobile/lib/auth/server_address.dart (+ its test): shrinks to what
    the core does not answer, or goes
  mobile/lib/auth/connect_screen.dart, widgets/refusal_text.dart: the
    refusal sentence; the hint text (A: https://)
  backend/README.md, docker-compose.yml, doc/architecture/deployment.md:
    tell the operator what the app accepts
  mobile/tool/golden_path_check.py (A only): the emulator exception
B or C:
  connect_screen.dart _CleartextCaution and mobile/doc/architecture/
    auth.md's quote of it: say the token and key, and that a holder can
    delete notes; C adds the line for a private address
  server_address.dart: 100.64.0.0/10 counts as local (C; also a fix
    under B, where Tailscale traffic is already encrypted)
```

## Task Checklist

1. The lead's RFC is answered: RFC014, option d, 2026-10-10.
2. Write the ADR and its index row; run `cairn adr check`.
3. Update `doc/security.md` with the network adversary.
4. File the follow-up that builds d, `--milestone v2.1` (it changes
   what the app accepts), covering every item of RFC014's "What option d
   must include". One task or a core and a shell task, as its size says.
5. Write the new ADR's id into RFC014's `becomes_artifact` and commit it
   with `roady rfc state RFC014 accepted`.
6. Add the follow-up that builds the connect screen's http:// warning to
   `B046`'s `depends_on`; re-score it.

## What the answer means for B046

Under d: complete a bare name to https://, shown before anything is
sent; when that fails (the default stack is http:// on :8080), the
message suggests http://, which then goes through the warning and the
checkbox. B046 needs the follow-up that builds them, not the core part.

What each other answer would have meant, kept as reasoning:

`B046` completes a name typed without a scheme and shows it before
anything is sent.

```yaml
A: complete to https:// always; never offer http://. B046 can be
   prepared at once and needs no core change of its own
B: complete to https://, shown; offer http:// as the second choice,
   with the caution when the host is not local
C: complete to https:// for a public name; for a private address
   (IP literal, .local, localhost) offer http:// — the default stack
   is http — shown, not applied; for a name whose kind is only known
   once resolved, https:// first. B046 then also depends on the core
   follow-up that gives the verdict, not on U011 alone
all: B046's line references are stale — the refusal is now
   connect_screen.dart:94-100 and the sentence :386
```

## Boundaries

- No source file changes in this task: not `server_address.dart`, not
  the caution, not the core's client. The rule is a follow-up's, so the
  decision is recorded before anything implements it.
- Do not edit ADR-0042's body or frontmatter to point at the new
  record: reverse edges are derived (`doc/adr/00-RULES.md`).
- Do not touch `frontend/`: frozen reference.
- Do not write a network_security_config or `usesCleartextTraffic`:
  the core does not read them (ADR-0042 r4).
- B061 (in progress) works in `mobile/lib/auth/`; a follow-up that
  edits `connect_screen.dart` waits for it or rebases on it.

## Definition of done

Product checks the paths imply: `cairn adr check` and
`cairn arch check` for the ADR and doc edits. No toolchain suite: no
code changes.

Assumptions about the tree, to check before the first edit:

- `verdictOn` and `isLocalHost` are the only scheme or host rule in
  `mobile/lib/`, and nothing in `core/crates/` checks a base URL's
  scheme.
- The core's only `reqwest::Client` is built in
  `keepclone-sync/src/http/native.rs`.
- The next free ADR number is 0044.

## Risks

| risk | what would show it |
|---|---|
| The record states the exposure as "the token and metadata" and leaves out the API key and the delete-everything power, as the caution does today | the ADR or security.md lacks either line |
| C is chosen and built on the typed text, so a name that resolves to a public address passes as private | a follow-up's verdict reads `Uri.host` and never a resolved address |
| A is chosen without a debug exception, and the emulator golden path stops working | `golden_path_check.py` can no longer reach 10.0.2.2 |
| The roaming case is left out of the record under B or C, so a later reader takes "private" for "safe" | the ADR does not name it |
| Under d, the confirmation is built in the shell only, so another shell, or a code path that skips the screen, sends a credential over http:// unconfirmed | the follow-up's core commands take no confirmation argument |
| Under d, the redirect policy is left out, so an https:// address that redirects to http:// sends the API key in clear with no warning | `client_with` keeps reqwest's default redirect policy |
| Under d, the (i) says "they cannot read your notes" without the weak-passphrase exception | the ADR, security.md or the follow-up's text lacks it |
