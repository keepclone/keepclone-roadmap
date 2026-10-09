# May the phone talk to a server over plain http://, and when?

# Background

What the person sees today on the connect screen (checked at
b2d52235; U011's 30-plan.md has every file and line):

```text
http://notes.example.com      a caution under the field: "This address
                              is not encrypted. Someone on the same
                              network can see that this device is
                              syncing, and could use what they capture
                              to act as it. They cannot read your
                              notes ..."; nothing stops the join
http://192.168.1.10:8080      nothing; this is the field's hint text
https://...                   nothing
```

Private means loopback, 10/8, 172.16/12, 192.168/16, link-local,
fc00::/7, .local and localhost. Tailscale's 100.64/10 is not on that
list, so a Tailscale address gets the caution although the link is
already encrypted. This is F111's interim rule; U011 was filed to
settle it.

What is on the wire over plain http, and what an attacker on the same
network can do with it:

```yaml
reads:
  - the device token, on every request, every few seconds
  - the API key, at every join and in the answer that creates an
    account; a key joins any device until it is revoked
  - the account id, and the wrapped keyring at every join (the
    passphrase wrap can be guessed offline; the recovery-code wrap
    cannot)
can do with the token or the key:
  - purge every record: every note on every device, gone for good
  - delete pictures; push junk until the account is full
  - sign every device out, revoke keys, mint a key for themselves
  - replace the wrapped keyring, so the recovery code no longer
    joins a new device
can do by changing traffic:
  - withhold, roll back or reorder rows; at a join, pretend the
    account has no keys (read from enrolment.rs, not tested)
cannot:
  - read any note, label, device name, setting or picture
  - change a record unnoticed (the record id is bound into the seal)
  - learn the recovery code or the passphrase from the wire
```

Over https the request stops at the handshake, before the token is
sent. The old client accepted any http:// address with no warning;
its release build had no network permission at all, so it only ever
synced from debug builds and the browser. The default stack is plain
http on :8080 and the operator docs say "put TLS in front" before
exposing it and "put it behind a VPN".

# Discussion

The criterion that decides it: must the stack `docker compose up`
brings up work from a release phone with no TLS set up? The project's
stated target is a LAN or a WireGuard network, so the lead reads it as
yes, which rules out a; and b only adds exposure over c, since the
one case c refuses (http:// to a public host) is the one where every
credential crosses the internet in clear. If the answer is no, a is
the simpler rule.

- Under c the open hole is a private address on an untrusted network:
  the same LAN, or a phone that carries http://192.168.1.10 to a café
  whose router hands out that range. The ADR that comes out of this
  writes that down in security.md as a cost accepted, and the caution
  under the field says it in one line.
- Under any answer the caution's words change: today's say nothing
  about the API key or that a token holder can delete every note.
- Option a is the only one that takes away what the old client
  allowed. The lead's reading of the project's rule on old client
  features: the look is negotiable, the ability is not, and the
  ability here is syncing with the default stack from a phone.
- The answer becomes a new ADR that refines ADR-0042 and derives from
  ADR-0001; ADR-0042 itself is not edited (doc/adr/00-RULES.md).
  Google Keep has no server setting, so there is no precedent there.
- B046 under c: a public name completes to https://, a private
  address is offered http://, shown and never applied silently; B046
  then also depends on the core follow-up that gives the verdict.

# Reviews
