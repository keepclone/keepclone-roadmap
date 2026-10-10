# U011 — plan

## Open to veto

Prepared under a lead, so the maintainer was not asked. The answer
itself is the maintainer's (RFC014, option d, 2026-10-10). Each row
below is a default taken on the way to writing it down; strike any.

| # | default taken | rejected alternative |
|---|---|---|
| V1 | The record is a new ADR, `ADR-0044`, area `auth` (it says when a credential may be sent), `refines: [ADR-0042]`, `derives_from: [ADR-0001, P001]`. P001 is in the answer: "the same rule on every platform (P001)". | Revising ADR-0042, which is about which TLS stack the core uses; area `build`; `derives_from` ADR-0001 alone. |
| V2 | The maintainer's reason ("the app explains a risk and the person decides; it does not refuse what they asked for") goes into the ADR as a `preference` claim with `owner: user`. No principle is written. | Writing it first as a principle in `doc/principles/`. RFC014's engineering review left that choice to the maintainer; nothing in this task needs a frame for other decisions. |
| V3 | The work that builds d is filed as two tasks: a core task, then a shell task that depends on it. | One task: core, bindings, shell and docs are too much for one executor and one review. Shell first: it needs the regenerated bindings. |
| V4 | The verdict on typed text (empty, unusable, https, http) moves into the core, and `mobile/lib/auth/server_address.dart` is deleted by the shell task. Under d that verdict decides whether the join is gated, which is a rule; `mobile/doc/architecture/auth.md` says the file's rule "goes to the core rather than growing here" once it needs a case. | Keeping a scheme-only verdict in Dart: a second copy of the rule the core enforces. |
| V5 | B046 keeps the completion of a bare name: it adds that case to the core's verdict, shows the completed address and the fallback sentence in the shell, gains `core` in its components and depends on both new tasks. | The core task builds the completion too, which moves B046's scope into another task. |
| V6 | The box unticks when the address changes. This is from RFC014's user review of 2026-10-10, not from its "What option d must include" list; it goes into the shell task. | Leaving it out, so a tick given for one address carries over to another. |
| V7 | This task changes no code and no component doc. Today's caution and its section in `mobile/doc/architecture/auth.md` stay until the shell task replaces them. The ADR is `built: none`; `doc/security.md`'s "Still to build" names the two tasks. | Editing `auth.md` now, so it describes a screen that is not built. |
| V8 | Both new tasks go to milestone `v2.1`: they change what the app accepts, and B046 in `v2.1` needs them. | `--milestone none`. |

No signal. V2 is the row closest to one, because it touches the
product's direction; the default writes nothing beyond the answer.

## The answer

RFC014 (`roady rfc path RFC014`), option d: `https://` joins with no
warning; `http://` joins, for any address, once the person ticks a box.
The checklist for the ADR and for the two new tasks is RFC014's
`10-body.md`, section "What option d must include". Check each against
that list, not against a copy here.

**The ADR is written for the maintainer to read at the accept.** The
answer is their word; the wording, the claims and the alternatives are
the executor's draft of it.

## Analysis

Read at `6f0ea8a6`.

```yaml
connect screen (mobile/lib/auth/):
  server_address.dart:29-43 verdictOn: empty | unusable | fine |
    cleartextElsewhere; http to a host isLocalHost() calls local is fine
  server_address.dart:50-   isLocalHost: loopback, RFC1918, link-local,
    fc00::/7, .local, localhost. Its header calls the file "a named
    exception to 'no rule in Dart'"
  connect_screen.dart:303   hint text http://192.168.1.10:8080
  connect_screen.dart:308-311 _CleartextCaution under the field; stops
    nothing
  connect_screen.dart:99-101, 397 no host -> "Enter a full address,
    including http:// or https://." (B046's)
  docs quoting it: mobile/doc/architecture/auth.md:186-219,
    mobile/doc/slices/auth/auth.md:43-46
core:
  keepclone-core/src/application/messages.rs:283-308 the commands that
    carry a base_url: ServerInfo (sends no credential), CreateAccount
    (receives the first API key), Enrol and RestoreKeysAndEnrol (send
    the API key). RFC014's "enrol, restore_keys, create_account" are
    the last three
  keepclone-core/src/enrolment.rs:88,114,139 the functions behind them;
    :698 EnrolmentError. Nothing checks a base URL's scheme
  keepclone-sync/src/http/native.rs:110-119 client_with: connect
    timeout and TCP user timeout only, reqwest 0.13.5's default redirect
    policy; its fallback reqwest::Client::new() has the default too
tests and tools that use http:// today:
  mobile/tool/golden_path_check.py:95 http://10.0.2.2:8080; after the
    shell task it has to tick the box
  core tests and live_sync use http://127.0.0.1; after the core task
    they pass the confirmation
records:
  ADR-0042, "Plain http://": it works, and "whether the product offers
    one is a separate decision this record does not take"
  doc/security.md:149 calls a token holder "an adversary this model
    does not otherwise entertain"; over http the network is one
  doc/security.md:366 "Put it behind a VPN or a private network"
```

What a listener on an http:// link reads and can do is RFC014's
"Background" block; it is the source for the ADR and `security.md`. One
item there is inferred and not run: an attacker in the path answering
"no key material" at a join. Keep it marked as inferred.

## Implementation Strategy

This task writes records and files tasks; it builds nothing.

1. `doc/adr/0044-….md` records d against RFC014's list: the rule; the
   confirmation given once, at the join, covering that saved address
   afterwards (the core does not store it); why the line is the
   person's informed choice and not the kind of network; why the
   checkbox is not ADR-0042's "trust this certificate anyway" waiver,
   and the redirect refusal that this depends on; the exposure; the
   roaming and same-LAN cases as costs accepted; that Keep offers no
   precedent. `alternatives:` are RFC014's a, b and c with their costs;
   c's reason is its `why_not`. `built: none`, with a `built_note`
   naming the two new tasks.
2. `doc/security.md` names the network as an adversary over `http://`,
   and corrects the sentence at line 149.
3. Two tasks are filed, then RFC014 and B046 are updated.

The relationship to ADR-0042 is written once, in the new record's
`refines:` and its `## Relations` paragraph.

## Files to Modify

| file | why |
|---|---|
| `doc/adr/0044-<slug>.md` | the decision |
| `doc/adr/README.md` | its index row (`Auth`, `Accepted, not built; …`) |
| `doc/security.md` | the network adversary; line 149; "Still to build" |
| store: two new task directories | the work that builds d |
| store: RFC014 `00-meta.yml` | `becomes_artifact: [ADR-0044]` |
| store: B046 `00-meta.yml`, `10-description.md` | `depends_on`, `components`, its core part (V5) |

What the two new tasks must cover, between them and B046 every item of
RFC014's list:

```yaml
core task:
  - CreateAccount, Enrol and RestoreKeysAndEnrol take the person's
    confirmation and refuse an http:// base URL without it, before any
    request; one new EnrolmentError case; https:// needs none
  - client_with, and its fallback, never follow a redirect from
    https:// to http:// (a trap on native.rs: reqwest's default does,
    and replays a 307's body, which holds the API key at enrolment).
    Refusing only that move, or following no redirect at all, is for
    that task's own preparation; RFC014's engineering review gives the
    cost of each
  - a command that answers the verdict on typed text (V4)
  - the Flutter bindings regenerated; core tests that enrol over http
    pass the confirmation
  - core/doc: the confirmation and the verdict where the account's
    commands are described
shell task (depends on the core task):
  - the always-visible warning, the checkbox that names the
    consequence and gates the join, the (i) with RFC014's five points
  - the box unticks when the address changes (V6)
  - the confirmation sent with the command
  - server_address.dart and its test deleted; the verdict read from the
    core; mobile/doc/architecture/auth.md and slices/auth/auth.md follow
  - golden_path_check.py ticks the box (a step only a phone can run)
  - operator docs: backend/README.md, docker-compose.yml,
    doc/architecture/deployment.md say what the app accepts and the
    way to https:// at home
B046 (exists): a bare name completes to https://, shown; on failure
  the sentence suggests http://, which goes through the box
```

## Task Checklist

1. Read `doc/adr/00-RULES.md`, `doc/adr/schema.yml` and the ADR index.
   Name every record whose reasoning the new one touches (at least
   ADR-0042, ADR-0019, ADR-0004, ADR-0001). If one of them would need
   editing beyond what RFC014's answer says, stop and report it as a
   signal.
2. Write the ADR and its index row; `cairn adr check`.
3. Update `doc/security.md`.
4. File the core task and the shell task with the `task-create` skill,
   milestone `v2.1`, the shell task depending on the core task. Each
   title says the effect for the person.
5. Write `ADR-0044` into RFC014's `becomes_artifact`.
6. Update B046: `depends_on` both new tasks, add `core` to
   `components`, say its core part in the description, re-score.
7. `cairn arch check`.

## Boundaries

- No source file changes: not `server_address.dart`, not the caution,
  not the core. The rule is built by the tasks this one files.
- No component doc changes (`mobile/doc/`, `core/doc/`,
  `backend/README.md`, `docker-compose.yml`,
  `doc/architecture/deployment.md`): each describes what is built, and
  nothing new is.
- Do not edit ADR-0042, nor any other record, to point at the new one:
  reverse edges are derived (`doc/adr/00-RULES.md`).
- Nothing in the ADR beyond RFC014's answer and its list; anything more
  is a signal (checklist step 1).
- Do not touch `frontend/`: frozen reference.
- Do not add a `network_security_config` or `usesCleartextTraffic`:
  the core does not read them (ADR-0042 r4).

## Definition of done

Product checks the paths imply: `cairn adr check`, `cairn arch check`.
No toolchain suite: no code changes.

The claims the records must carry, each checkable by reading:

- The ADR says a credential goes to an http:// address only after the
  person confirmed, and that the core enforces it.
- The ADR says why its checkbox differs from ADR-0042's refused waiver,
  and that this holds only while the core refuses an https-to-http
  redirect.
- The ADR and `security.md` say what a listener reads, what a token
  holder can do (delete every note on every device, for good), what
  they cannot, and that a weak passphrase can be guessed offline.
- `security.md` no longer says a token holder is an adversary the model
  does not entertain.
- Every item of RFC014's list is in the ADR, in one of the two new
  tasks, or in B046.

Assumptions about the tree, to check before the first edit:

- The next free ADR number is 0044; no branch or task claims it.
- Nothing in `core/crates/` checks a base URL's scheme.
- `client_with` in `native.rs` is the core's only `reqwest::Client`.
- `verdictOn` and `isLocalHost` are the only address rule in
  `mobile/lib/`.

## Risks

| risk | what would show it |
|---|---|
| The record names "the token and metadata" and leaves out the API key and the power to delete every note | the ADR or `security.md` lacks either |
| The confirmation is built in the shell only, so another shell or a path past the screen sends a credential over http:// unconfirmed | the core task does not put the confirmation on the three commands |
| The redirect refusal is left out, so an https:// address that redirects sends the API key in clear | the core task does not name `client_with` and its fallback |
| The (i) says "they cannot read your notes" without the weak-passphrase exception | the ADR, `security.md` or the shell task lacks it |
