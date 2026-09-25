# Result

## Commit

Store only; the repository is unchanged. Three commits are in the
store already (see `40-log.md`). The closing commit is the lead's:

```text
chore(roadmap): triage v2 by the version-1 rule

v2.0 now holds what version 1 cannot ship without, in the
maintainer's order; the rest waits in v2.1.

Closes D023
```

## Summary

```yaml
milestones:
  v2.0: the former v2, re-id'd; what closes the transition and ships
        as version 1 of the app
  v2.1: new; what can follow version 1
  v2.2: not created - no task judged "no" is polish that has to wait
        behind other v2.1 polish, so a second cut would be invented
rule: >-
  Would a person using version 1 daily lose data, see a freeze, or hit
  it weekly? Data loss and freezes are yes at any frequency; weekly
  means someone keeping notes daily on one or two devices meets it in a
  normal week; cosmetic, dev-tooling, docs-only, test-only and rare-race
  items are no unless data is lost; when unsure, no.
judged: 108   # every open v2 task but F100, F117, D023 and the ten named
yes: 6        # stay in v2.0, before F117
no: 102       # moved to v2.1 in the relative order v2.0 held them
changed: milestone and order only - no status, scope or score
```

## v2.0 before F117

```yaml
umbrella: F100
maintainer's order:
  - B144
  - D022
  - B143
  - T027
  - F150
  - F151
  - B115
  - B138
  - B121
  - B145
passed the rule, core first:
  - B050   # core
  - T045   # core
  - U016   # core + mobile, a decision
  - B132   # mobile
  - B131   # mobile
  - B142   # mobile
then: F117
```

`roady roadmap next` offers **B115**, not B144: roady ranks status
before list position, and B115 is the one `ready` task (`40-log.md`).
It offers B144 once B144 is prepared to `ready`; no ordering field
changes that, and none was touched.

## Judgement

| id | verdict | why |
| --- | --- | --- |
| F126 | no (unsure) | trash never swept; invisible to the person, storage grows; old-client parity |
| B042 | no (unsure) | composing underline missing on every word typed; read as cosmetic, the maintainer may pull it forward |
| B085 | no | drop beside an unranked note; unranked notes are a failure edge |
| T048 | no | only when server and core limits disagree |
| F144 | no | only while the account is full; waits up to a minute |
| T071 | no | slower, correct |
| D013 | no | docs, ADR binds |
| D012 | no | docs |
| B084 | no | accent folding in the # picker; a nicety for accented labels |
| T072 | no | cost on showing checkboxes on a long note; rare, not a freeze |
| B110 | no | cosmetic tile colour |
| F148 | no | missing Undo after trash from the editor; the note is in the trash |
| B111 | no | caret off in a rare race window |
| B113 | no | dead Undo press after rare paths |
| B114 | no | only after a transfer-only failure |
| D021 | no | dev tooling |
| B122 | no | double tap on +, found by reading, not reproduced |
| B123 | no | copy review edge; copies are rare |
| B124 | no | copy review edge; trash is recoverable |
| B125 | no | wording |
| B134 | no | purge while opened from the sync screen; rare |
| B136 | no | extra decode after a no-op write; cost, not a freeze |
| B137 | no | re-subscribe race; rare |
| B139 | no | sheet over a locked editor; rare |
| B140 | no | Delete before the first read; rare |
| B141 | no | empty card after a refused first read; rare |
| T085 | no | per-keystroke microseconds |
| T087 | no | double parse; cost only |
| U017 | no (unsure) | reopen slows with a note's history; bounded by B118, a storage decision |
| T088 | no | test gate on a loaded host |
| B096 | no | refusal hidden under the colour sheet; rare |
| B097 | no | long press in the trash opens the note; harmless |
| B099 | no | odd storage-read answer; rare |
| T074 | no | doc and test gap |
| T075 | no | tidy and a test |
| T076 | no | dev tooling |
| U015 | no | escalation of a failure that never ends; rare, unverified |
| B069 | no | revoked with the sync screen open; rare |
| T064 | no | binding safety, nothing visible |
| B057 | no | three rare timings on the list |
| F134 | no | # picker in checklist rows; parity, labels settable otherwise |
| F133 | no | nested item last; a workaround exists |
| T062 | no | code health |
| T063 | no | code health |
| T079 | no | test fakes |
| B058 | no | largest font in landscape |
| B059 | no (unsure) | recovery kit not marked sensitive on the clipboard; a security leak the rule does not cover, met once |
| B061 | no | passphrase button under the bar; set once |
| B062 | no | raw timestamps; cosmetic |
| B063 | no | orphan account on a mis-tap at setup; once |
| B064 | no | four nits |
| U011 | no | cleartext decision |
| T030 | no | a failed projection is rare |
| T031 | no | tidy |
| T032 | no | an open note misses one pass; delayed, not lost |
| T033 | no | refused Start; rare |
| T034 | no | test |
| T035 | no | signed-out edge; rare |
| T036 | no | test |
| T038 | no | hardening |
| T039 | no | test |
| T042 | no | web only |
| B043 | no (unsure) | B/I/U never shown as on; met by whoever formats, read as cosmetic |
| B044 | no | picker placement on long notes |
| T043 | no | anchors accumulate in a session; memory, not a freeze |
| B045 | no | transient field/core mismatch until the reconcile |
| T044 | no | a tick refused after a remote change; seen and retried, rare on one person's devices |
| T046 | no | web only |
| B046 | no | bare hostname at setup |
| T047 | no | test |
| F124 | no | copy marker on the card; feature |
| D014 | no | docs |
| T050 | no | latent only |
| T052 | no | hot restart; dev |
| B047 | no (unsure) | two start() after the actor dies; rare, not a freeze on screen |
| T053 | no | measurement |
| T054 | no | error kind |
| T055 | no | a frame or two every five seconds; jank, not a freeze |
| T057 | no | code health |
| D015 | no | docs |
| D016 | no | docs |
| B052 | no | first-draw race; rare |
| T059 | no | guarded race |
| B053 | no | flash to empty on a refused refresh; rare |
| B054 | no (unsure) | list missing its tail after a count/window race until the next change; rare window |
| B055 | no | cosmetic |
| B056 | no | cosmetic |
| T060 | no | test |
| T061 | no | batch command; architecture |
| F099 | no | the web client; after version 1 by the maintainer's decision |
| B040 | no (unsure) | a failed Open strands the session until restart; rare |
| B048 | no | only a database from an earlier build; nothing has shipped |
| B049 | no | diagnostics |
| B126 | no | selection stays after archive in a label's view |
| B127 | no | cosmetic |
| B128 | no | late snackbar |
| T080 | no | test |
| T082 | no | test |
| T083 | no | test |
| T081 | no | test |
| B129 | no | paste against a remote insert; rare |
| B135 | no | a push over 65,535 records; the v3 import is where it lands |
| B050 | **yes** | a pending local import lets a row be checkpointed or compacted; loses a change other devices hold |
| T045 | **yes** | a pull landing over 64 changes under an open editor drops the word being typed |
| U016 | **yes** (unsure) | keystrokes queued behind a purging pass are in neither note; rare, but data; F150/F151 may narrow it |
| B132 | **yes** | back part-way through a multi-picture pick leaves the rest off the note, unsaid |
| B131 | **yes** (unsure) | an attach refused after back is lost unsaid; may fold into B132 |
| B142 | **yes** | trouble after the first draw is never drawn; keystrokes may not reach the core, unsaid |

## Follow-up

- **v2.0's title and goal** still read "the note model catches up with
  Keep's"; the re-id changed the id only. Whether it now says
  "version 1" is the maintainer's wording.
- **F099** sits in v2.1 in its old relative place, not at the top: the
  maintainer's phase 3 names its first unit after F117, and placing it
  first would make it `next` once v2.0 is empty.
- The `(unsure)` rows are the ones to pull forward if the maintainer
  reads them differently: B042 and B043 (met daily, read as cosmetic),
  B059 (security, outside the rule), F126, U017, B040, B047, B054.
- No task's scope looked wrong; B131 says itself it may fold into B132.
