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
- Gaps the agent reviews named, for the ADR and the follow-up under c:
  a saved name the core later refuses (it now resolves to a public
  address) must show as refused, not as offline, so the refusal needs
  its own failure type; the check runs where the connection is made,
  on every address the name resolves to (a name with both private and
  public addresses is filtered, not judged by its first answer), and
  not as a separate lookup that a second resolution can undo; the
  browser client (F099) cannot see the resolved address, so the ADR
  says what it does; whether the phone resolves .local names at all
  is unmeasured.
- B046 under c: a public name completes to https://, a private
  address is offered http://, shown and never applied silently; B046
  then also depends on the core follow-up that gives the verdict.

## Option d: explain the risk, let the person decide

The criterion above asks what the app must make work. A second one
asks what the app may refuse. The app's aim is sovereignty over one's
own notes: it explains a risk and leaves the decision to the person,
and does not refuse what they asked for. This is an argument, not yet
a recorded principle; doc/principles/ has only P001.

Read against it, c fails twice:

- A person cannot predict it. The same http:// address joins on one
  network and is refused on another, by a line ("private") that is
  hard to draw even for those who build it. To someone who does not
  know networking, it works sometimes and not other times, for
  reasons they cannot see.
- It refuses instead of explaining. The roaming and same-LAN cases
  stay open anyway, under a rule that looks like it protects.

d keeps one rule anyone can hold: https:// joins silently, and
http:// asks first. The warning, the checkbox and the (i) explanation
must carry what c's refusal would have: what a listener can do,
including deleting every note for good, and when http:// is still
safe. The claim that d is the cheapest to build is unverified. A
review should check it, and also whether the core must know that
the person confirmed or whether only the shell does.

Under d, B046 completes a bare name to https://.

## What option d must include

The reviews of d named what it holds only with. The option's summary
carries each of these; this list is what the ADR, the follow-up tasks
and B046 are checked against.

```yaml
the connect screen:
  https: joins with no warning
  http:
    warning: >-
      always visible, not only in the (i): the link is not encrypted,
      and someone on the network could delete every note on every
      device, for good
    checkbox: >-
      names that consequence; the join stays disabled until it is
      ticked. "I accept the risk" is not enough
    info_button: >-
      plain words, the big picture, no technical detail:
      - what a listener reads: the device token and the API key
      - what they can do: delete every note, sign every device out,
        stop the recovery code from joining a new device
      - what they cannot do: read a note, unless they guess a weak
        passphrase from the wrapped keyring (doc/encryption.md)
      - when http:// is still reasonable: inside WireGuard or
        Tailscale, on a network only you control; not over the
        internet, not on café, office or hotel Wi-Fi
      - how to get https:// at home: a certificate you make yourself,
        with its CA installed on the phone once (ADR-0042); or a
        Let's Encrypt certificate by DNS challenge for a name under a
        domain you own, which need not be on public DNS
the core:
  confirmation: >-
    enrol, restore_keys and create_account take the person's
    confirmation and refuse http:// without it, before any credential
    is sent. The same rule on every platform (P001); the checkbox and
    its words stay in the shell; the core does not store it
  redirect: >-
    the client refuses a redirect from https:// to http://. Today
    reqwest follows one and resends the body on a 307 or 308, and
    POST /auth/enrol carries the API key in its body
B046: >-
  a bare name completes to https://; when that fails (the default
  stack is http:// on :8080), the message suggests http://
records:
  adr: >-
    a new ADR refining ADR-0042 and derived from ADR-0001. It says why
    this checkbox is not the "trust this certificate anyway" waiver
    ADR-0042 refuses: that warning fires exactly when an attacker
    stands in the middle and cannot be told apart from one's own
    certificate; this one fires on a choice the person made, with a
    risk that is the same every time and written beside the box
  security_md: >-
    the network as an adversary; the roaming and same-LAN cases as
    costs accepted
  operator_docs: what the app accepts, and the way to https:// at home
```

# Reviews

### user (agent) 2026-10-09

1. What the person sees.
   - a: `http://192.168.1.10:8080` is refused with a sentence and no way
     past. To use the default stack they must set up a TLS proxy and
     install its certificate authority on the phone first. A Tailscale
     or WireGuard user must do the same, although their link is
     already encrypted.
   - b: every http:// address joins. A public host shows the caution
     with new words (the key and token go in clear; a holder can
     delete every note); a private one shows a shorter form.
   - c: `http://notes.example.com` is refused with "use https:// for
     this address"; `http://192.168.1.10:8080` joins with one line
     that the link is not encrypted. A bare public name is completed
     to https://, a private address is offered http://, shown first.
2. No option loses or brings back a note by itself. The loss comes
   through a stolen token or key: a listener can purge every record,
   so every note is gone on every device for good, delete pictures,
   and replace the keyring so the recovery code no longer joins a new
   device. Under b anyone on the path to the server can do this,
   internet included. Under c only someone on the same LAN, or on a
   network the phone is carried to that answers at the same private
   address. Under a nobody can. Offline does not protect: a device
   applies the purge the next time it syncs.
3. Under c the state is shown once, at the connect screen; after that
   nothing on the sync status says the link is unencrypted. A refusal
   at join says what to do (use https://). One case is not covered by
   the RFC: a saved name that later resolves to a public address is
   refused by the core on a request. If that comes back as an
   ordinary `Unreachable`, the app shows it as offline, which is a
   normal state here, and the person never learns why sync stopped.
   The follow-up has to show it as a refusal with its sentence.
4. Keep never asks a person anything about servers. a asks the most,
   and the work is outside the app (a proxy, a certificate, a CA on
   the phone). b asks the person to weigh a permanent loss from one
   line of text. c asks the least: it decides for them on the
   internet and leaves one line on their own network. Nothing in c is
   done behind their back, as long as the completion is shown and not
   applied silently, which the RFC says.
5. Keep has no server setting; every request goes to Google over TLS,
   so a Keep user's credentials never cross any network in clear.
   Option a matches that outcome; c does not on the LAN. A self-hoster
   on the default stack would want c's difference: their notes sync
   today rather than after a TLS setup, and the exposure is limited to
   their own network and the roaming case, which the line under the
   field must name.

### engineering (agent) 2026-10-09

1. Records, all options: a new ADR that refines ADR-0042 and derives
   from ADR-0001; `doc/security.md` gains a network adversary. The
   server wire contract changes under none.
   - a: core `sync` slice (`http/native.rs`: `https_only` plus a
     debug-build exception), mobile `auth` (refusal, hint),
     `golden_path_check.py`.
   - b: mobile `auth` only (the caution's words; 100.64/10 as local).
   - c: core `sync` (the check where the connection is made, and the
     redirect policy), the `Http` port's failure type (`Unreachable`
     has only `BeforeHeaders`/`AfterHeaders`, so a refusal by rule
     needs its own variant, and every match on it changes), core
     `application` (a typed refusal at enrolment, a verdict command),
     `bindings-flutter`, mobile `auth`. The check lands in
     `core/crates/keepclone-sync/**`, which ADR-0042 binds; ADR-0042
     is not edited.
2. Yes for the phone: c puts the rule in the core (P001) and leaves the
   shell the sentence and the field. Two gaps. The browser's adapter
   (F099) will fill the `Http` port from `fetch`, which never exposes
   the resolved address, so "the core judges the resolved address"
   cannot hold there; the ADR has to say what the browser does instead
   (the typed text, or the browser's own mixed-content refusal). And
   `server_address.dart`'s `isLocalHost` is a second definition of
   "private" in Dart; under c it should give way to the core's verdict
   so there is one.
3. c ripples through four layers (adapter, port type, application
   commands, shell), each change small; a is one builder call and a
   debug exception. No new crate should be needed. Two traps in
   building c, both unstated in the RFC: `reqwest`'s resolver hook
   sees neither the scheme nor an IP literal (unverified against
   reqwest 0.13), so the likely shape is a second client for http://
   with a filtering resolver, a literal check and a redirect policy
   that refuses a move to http://; and a check that resolves the name
   separately before sending is not enough, because the client
   resolves again and the second answer can differ. A name with both
   private and public addresses must be filtered, not judged by its
   first answer.
4. On the host, no device: a table test of the classifier (each range,
   100.64/10, IPv6 `fc00::/7` and `fe80::/10`, a public address); an
   adapter test with a fake resolver mapping a name to `203.0.113.4`
   that is refused with no connection made; a name mapped to
   `127.0.0.1` that reaches the fake server; a local server answering
   302 to `http://203.0.113.4`, refused. Not on the host: whether the
   phone's resolver answers a `.local` name at all, which nobody has
   measured; if it does not, `.local` never reaches the check.
5. To document: the ADR says why the line is the kind of network and
   not the scheme, and names the roaming case as a cost accepted;
   `security.md` the network adversary; a trap on `native.rs` that the
   check runs on the connected address, never the typed host or a
   separate lookup; the operator docs what the app accepts. Going back
   is cheap: c to a tightens one rule, c to b removes the check, and
   nothing has shipped, so no saved address needs migrating.

### user (agent) 2026-10-10

1. What the person sees under d, against the others.
   - d: `https://notes.example.com` joins with nothing shown.
     `http://192.168.1.10:8080` and `http://notes.example.com` both
     show the same warning, and "Connect this device" stays disabled
     until the box is ticked; the (i) beside it opens the full
     explanation. A bare `192.168.1.10:8080` completes to
     `https://192.168.1.10:8080`. Against the default stack, which
     speaks only http, that fails with today's sentence "Could not
     reach that server. Check the address, and that you are ..." —
     nothing says to try http://. Under c that address would have
     been offered http://. So under d a refused https:// on an
     address B046 completed must say: "If your server uses http://,
     type http:// in front."
   - a, b and c: as in the 2026-10-09 review above. The difference
     that matters: c refuses `http://notes.example.com` outright, d
     lets the person through after the warning.
2. No option loses or brings back a note by itself; the loss comes
   through a captured token or key, as the earlier review says. Under
   d the exposure is b's: every network between the phone and the
   server, internet included, once the box is ticked. c refuses the
   public case; a refuses every case. So on this question d is worse
   than c for one person: the one who points the phone at a public
   http:// server. What d adds over b is that this person has read
   what is at stake and said yes. One thing d's (i) text gets wrong:
   "what they cannot (read a note)". A listener with the token can
   fetch the wrapped keyring, and the passphrase wrap can be guessed
   offline (`doc/encryption.md`: "a passphrase is guessable"). With a
   weak passphrase they read every note. The (i) must say so.
3. Under d the state is shown once, at the connect screen, as under c.
   After the join nothing says the link is unencrypted; the account
   screen does not show the server address at all today. d removes
   c's worst failure: no address is ever refused later by the core,
   so there is no refusal that can look like being offline. The one
   failure d adds is the https:// completion above, and it needs the
   sentence named there.
4. d asks the person to decide something Keep never asks: whether
   to accept a risk on the network. c decided it for them on a public
   host and still asked nothing on a private one. d is more
   predictable: http:// always asks, https:// never does. Under c the
   same http:// name (nas.lan, a split-DNS name) can join at home and
   be refused elsewhere, for a reason the person cannot see. Nothing
   in d happens behind their back, provided the completion to
   https:// is shown in the field and the box unticks when the
   address changes.
5. Keep has no server setting, so there is no direct precedent. The
   nearest thing a Keep user knows is Chrome on an http:// page: a
   "Not secure" warning they can click through (from memory,
   unverified). d works the same way; c does not. A self-hoster on
   the default stack would want d's difference over a: their notes
   sync today. Over c the difference is a choice they get to make on
   a public host, and they would want it only if the warning tells
   them the worst case before they tick.

What the words must carry for the confirmation to be informed:

```yaml
warning, always shown, never only behind (i):
  - this link is not encrypted
  - someone on a network between this phone and the server can take
    what this device sends, and with it delete every note on every
    device, for good
checkbox label:
  - names that consequence, e.g. "I understand someone on the network
    could delete all my notes"; not "I accept the risk"
(i) text:
  - reads: the device token on every sync, the API key at every join
  - can do: delete every note on every device, sign every device out,
    stop the recovery code from joining a new device
  - cannot: read a note, unless they guess your passphrase; a long
    passphrase, or none, keeps them out
  - safe enough: inside WireGuard or Tailscale, or on a network only
    you control; not on a server reached over the internet, and not
    on café, office or hotel Wi-Fi
the field:
  - a bare name completed to https:// is shown, never applied
    silently; if it fails, the sentence names http:// as the other
    thing to try
```

### engineering (agent) 2026-10-10

1. Records, all options: a new ADR that refines ADR-0042 (whose
   "Plain http://" section says whether the product offers http://
   "is a separate decision this record does not take") and derives
   from ADR-0001; `doc/security.md` gains a network adversary. No wire
   or schema contract changes under any option.
   - d: core `application` (`enrolment.rs`: `enrol`, `restore_keys`,
     `create_account` take the person's confirmation; see 2), core
     `sync` (`http/native.rs`: the redirect policy, below),
     `bindings-flutter`, mobile `auth` (`connect_screen.dart`: the
     warning, the checkbox, the (i); `server_address.dart` goes away).
     No `Http` port change, no resolver check.
   - The ADR must say why d's checkbox is not the in-app waiver
     ADR-0042 forbids ("no in-app 'trust this certificate anyway'"):
     that waiver lets an attacker downgrade a person who typed
     https://; d's checkbox applies only to an address the person
     typed as http:// themselves, and never to an https:// one. That
     holds only if the core never moves an https:// request to
     http://. Today it can: `client_with` in `native.rs` leaves
     reqwest 0.13.5 on its default `Policy::limited(10)`, which
     follows a redirect from https:// to http://. reqwest drops the
     `Authorization` header on a change of scheme, but replays the
     body on a 307 or 308, and `POST /auth/enrol` carries the API key
     in its body (`EnrolBody`). Checked in reqwest's `redirect.rs`.
   - The sovereignty argument d rests on ("explain, do not refuse")
     is not a recorded principle. The ADR either carries it as its own
     rationale or a principle is written first; that is the
     maintainer's call, not this review's.
2. Is d's rule the core's? P001's test: would it be the same on every
   platform? "A credential goes to an http:// address only after the
   person confirmed" is the same everywhere, so the rule is the
   core's; the checkbox, its words and the (i) are the shell's. As
   the RFC words it ("mostly shell work"), d would leave the rule in
   Dart: the shell disables the button and the core sends whatever
   it is given, as it does today. That is a rule in a shell. The
   cheap core half:
   - the commands that send a credential or receive one (`enrol`,
     `restore_keys`, `create_account`) take an explicit confirmation
     value, and refuse an http:// address without it before any
     request is made, with one typed `EnrolmentError` case. A shell
     built right never sees that case; a shell that forgets the
     checkbox fails its first test instead of sending a key in clear.
   - the verdict on typed text (empty, unusable, https, http) and
     B046's completion of a bare name to https:// sit in the core,
     so `server_address.dart`, today "a named exception to 'no rule
     in Dart'", is deleted rather than reduced.
   - the core does not store the confirmation. The saved base URL's
     scheme already says whether the link is encrypted, if a later
     screen wants to show it.
   d also closes c's browser gap: the rule reads only the typed
   scheme, which every shell has, and a browser served over https://
   refuses http:// requests by itself (mixed content).
3. Is d the cheapest? No: b is (words only). d is about a's size and
   well under c's.
   - d adds one `EnrolmentError` case, one argument on three
     commands and the bridge regeneration they force, one redirect
     policy in `client_with`, and in the shell a checkbox, an (i)
     sheet and new words. It removes `isLocalHost` and its v4/v6
     helpers, and the second definition of "private" with them: d
     has no "private" concept at all.
   - c's ripple through the `Http` port (a new `Unreachable`
     variant, every match on it, a filtering resolver, a second
     client) does not happen. The RFC's "no new core failure type"
     holds for the port; it does not hold for enrolment if the rule
     is placed as in 2, and it should be.
   - No new dependency, no new crate, no large file.
4. Tests that fail if d is built wrong, all on the host:
   - core, with the fake `Http`: `enrol`, `restore_keys` and
     `create_account` on an http:// address with no confirmation
     are refused and the fake saw no request; with it they proceed;
     an https:// address needs none.
   - core: a table test of the address verdict and the completion
     (bare name, IP literal with port, https, http, unusable).
   - `native.rs`: a redirect from https:// to http:// is not
     followed. A local TLS server is not in the test support today
     (`request_bounds.rs` uses plain `TcpListener`), so the decision
     is a named function tested directly; or the client follows no
     redirect at all (`Policy::none()`, the API never redirects),
     which the existing plain-TCP harness can show: a 307 to a second
     listener reaches nothing there. The second is simpler; its cost
     is that an http:// address a proxy moves to https:// shows as an
     unexpected answer instead of joining.
   - mobile widget tests with `FakeCoreClient`: the join stays
     disabled until the box is ticked, the box unticks when the
     address changes, and the confirmation crosses with the command.
   - Not on the host: nothing d-specific. The `.local` question c
     raised does not arise, since d never resolves.
5. To document:
   - the ADR: why the line is the scheme and the person's
     confirmation rather than the kind of network, why this is not
     ADR-0042's forbidden waiver, and the roaming and same-LAN cases
     as costs accepted.
   - `doc/security.md`: the network adversary, and that a token
     holder can fetch the wrapped keyring and guess a weak passphrase
     offline, so "cannot read a note" holds only for a strong
     passphrase or none.
   - a trap on `native.rs`: the client never follows a redirect from
     https:// to http://, because reqwest's default does and replays
     a 307's body, which holds the API key at enrolment.
   - `server_address.dart` and its "named exception" header go; no
     doc points at it afterwards (grep the mobile docs).
   Going back is cheap, and nothing has shipped: d to a refuses
   http:// where the confirmation is checked; d to c adds c's whole
   resolver half; d to b drops the checkbox and the argument.
