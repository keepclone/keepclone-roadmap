# U011 — result

## For the maintainer

The new record is yours to read at the accept. The answer is yours
(RFC014, option d); its wording, claims and alternatives are the
executor's draft of it:

`{keepclone}/keepclone/.claude/worktrees/agent-af9d7b6ad10215f06/doc/adr/0044-a-plain-http-server-needs-the-persons-consent.md`
(branch `doc/U011-decide-on-plain-http-servers`, tip `4df3e675`).

Its one `preference` claim, r1, is your reason in your words: the app
explains a risk and the person decides. The plan's V1-V8 defaults are
all taken as written.

## Commit

Two commits on the task branch, under the lead's permission. The
first, `eb77f0ad`, carries the change and `Closes U011`; the second,
`4df3e675`, answers review round 1 (`doc(adr): say only what RFC014
says of the options ADR-0044 rejects`, naming U011 without a keyword).
The first:

```text
doc(adr): let a plain http:// server join only once the person confirms

Nothing decided whether the app may talk to a server over plain
http://. A release build reached any such address, the connect screen
showed at most one caution line, and security.md called a token
holder an adversary it does not entertain, though over http:// anyone
on the network is one: they read the API key and the token, and with
them can delete every note on every device.

ADR-0044 records the maintainer's answer to RFC014: https:// joins
silently, http:// joins once the person ticks a box beside a warning
that names that consequence. The core holds the rule and refuses a
redirect from https:// to http://. security.md now names the network
as an adversary over http://, with what it reads and can do, the weak
passphrase it can guess offline, and the roaming and same-LAN cases.

The work that builds it is filed as B226 (the core) and B227 (the
connect screen).

Closes U011
```

## Summary

RFC014's answer is now a record, `ADR-0044`, refining ADR-0042 and
derived from ADR-0001 and P001. `doc/security.md` names the network as
an adversary over plain `http://`. The work that builds the rule is
two new tasks in v2.1: `B226` for the core, `B227` for the connect
screen. `B046` depends on both and gained its core part. No source
code changed.

## Acceptance Criteria

| criterion | evidence | result |
|---|---|---|
| A new ADR records option d, `refines: [ADR-0042]`, `derives_from: [ADR-0001]`; states the rule, the threat it accepts (roaming, same LAN), why the line is the person's choice and not the kind of network, and that Keep offers no precedent | `cairn adr graph ADR-0044` shows refines ADR-0042, derives_from ADR-0001 and P001; the record's sections "The rule", "What this costs", "Why the person decides, and not the kind of network", "Keep offers no precedent". On the base, `doc/adr/` has no 0044 | pass |
| The ADR says why its checkbox is not ADR-0042's refused waiver | section "Why the checkbox is not the waiver ADR-0042 refuses", claims r4 and r5, including that it holds only while the core refuses an https-to-http redirect | pass |
| The ADR and `security.md` say what is exposed and what is not, what a token holder can do, and that a weak passphrase can be guessed offline; `security.md` no longer calls a token holder an adversary it does not entertain | ADR "What crosses an http:// link"; security.md "Over plain http://, the network is an adversary" (table and "A weak passphrase can be guessed offline"). `grep -c "does not otherwise entertain" doc/security.md`: 1 on `6f0ea8a6`, 0 on the branch; "guessed offline": 0 on the base, 1 on the branch | pass |
| The work that builds d is filed, covering every item of RFC014's list, and B046 depends on the part it needs | table below; B046's `depends_on` is U011, B226, B227 | pass |
| RFC014's `becomes_artifact` names the new ADR | `becomes_artifact: [ADR-0044]` in RFC014's `00-meta.yml`, from `[]` | pass (uncommitted, for the lead) |

Every item of RFC014's "What option d must include", and where it is:

| item | where |
|---|---|
| https: joins with no warning | ADR "The rule"; B227 |
| http: warning always visible | ADR "What the words must carry"; B227 |
| checkbox naming the consequence, gating the join | ADR; B227 |
| (i) with its five points | ADR; B227 |
| core: three commands take the confirmation, refuse http:// without it, store nothing | ADR r3 and "The rule"; B226 |
| core: refuse a redirect from https:// to http:// | ADR r4, r5; B226 (with a trap on `native.rs`) |
| B046: bare name to https://, failure suggests http:// | B046 (existing), with its core part added |
| records: the ADR, and why it is not ADR-0042's waiver | ADR-0044 |
| records: security.md, the network adversary, roaming and same LAN | `doc/security.md` |
| records: operator docs | B227 |

## Changes

In keepclone (commits `eb77f0ad` and `4df3e675`):

| file | what it now does |
|---|---|
| `doc/adr/0044-a-plain-http-server-needs-the-persons-consent.md` | the decision, `built: none`, naming B226 and B227 |
| `doc/adr/README.md` | its index row, as `cairn adr list --table` renders it |
| `doc/security.md` | the network adversary over http://; the residuals paragraph's token-holder sentence corrected; "Still to build" names B226 and B227 |

In the store, left uncommitted for the lead except where noted:

| file | change |
|---|---|
| `tasks/backlog/B226-…/00-meta.yml` | filled; committed by `roady task place` with v2.1's order |
| `tasks/backlog/B226-…/10-description.md` | filled; its abstract names it the core's half (review round 1) |
| `tasks/backlog/B227-…/00-meta.yml` | filled; committed by `roady task place` with v2.1's order |
| `tasks/backlog/B227-…/10-description.md` | filled; its abstract names the API key and the device token (review round 1) |
| `milestones/v2.1-after-version-1/meta.yml` | B226 after U011, B227 after B226; committed by `roady task place` |
| `tasks/backlog/B046-…/00-meta.yml` | `depends_on` adds B226, B227; `components` adds `core`; ease 7 to 6, ICE 245 to 210; `ai_confidence_reason` |
| `tasks/backlog/B046-…/10-description.md` | its core part and shell part; criteria and evidence follow |
| `rfcs/RFC014-plain-http-server-address/00-meta.yml` | `becomes_artifact: [ADR-0044]` |
| this task's `40-log.md`, `50-result.md` | the log and this result |

## Tests

No source changed, so no toolchain suite ran. `cairn adr check`: no
findings. `cairn arch check`: no findings. `roady task check`: no
findings. The pre-commit hook ran the same three and passed.

## Documentation

Updated: the ADR, its index row, `doc/security.md`. Left alone, as
the plan's Boundaries say: ADR-0042 (the reverse edge is derived),
`mobile/doc/`, `core/doc/`, the operator docs and the connect screen's
caution: each describes what is built, and nothing new is. B226 and
B227 change them when they build the rule. `doc/security.md`'s "For
people running this" still says to put the server behind a VPN or a
private network; the operator docs' wording is B227's.

## Steps the lead's brief took over

- No `roady task start` or `roady task review`: the status changes are
  the lead's.
- The commit in keepclone was made here, under the maintainer's
  permission passed on by the lead.
- The store files above are left for the lead to commit together.

## Follow-up

- None beyond B226 and B227.

## Noticed

- `mobile/doc/architecture/auth.md` quotes today's caution, which says
  "They cannot read your notes" with no weak-passphrase exception.
  B227 replaces the caution and that section.
