# Analysis

`doc/adr/` holds 33 records. Three are in play:

```yaml
ADR-0014:
  file: doc/adr/0014-attachments-as-content-addressed-blobs.md
  state: "accepted, built: none, decided 2026-08-01"
  says: >-
    Content-addressed by ciphertext hash, keyed (account_id,
    ciphertext_hash), own table, own endpoint. Storage type is left open -
    "bytea or object storage with range requests". Its "Garbage collection"
    section is one paragraph: the client identifies orphans and asks the
    server to delete them, and it does not say how that stays safe.
  binds: [backend .../sync/**, doc/architecture/records.md]

ADR-0028:
  file: doc/adr/0028-outbox-gate.md
  state: "accepted, built: full"
  says: >-
    The outbox is gated and a held row carries a typed reason. Four reasons
    today. Its own Revisions section shows the precedent for adding one
    (2026-08-13 split a reason; 2026-08-12 added a fourth).

ADR-0011:
  says: "one snapshot per note - no note/document split on the wire"
  why_here: "the new field lands inside that one payload"
```

The decisions to record are in `F015`'s archived description under
"Settled in preparation", and in
`doc/design-notes/2026-09-10-attachments-as-blobs.md`, which is committed
and carries the reasoning in full.

# Implementation Strategy

**The open question - one new record or three - resolves to one new record
plus two revisions.** The reasoning, since the executor should not have to
re-derive it:

```yaml
new_record:
  what: "the reference is a list on the note record, not document nodes"
  why_not_a_revision: >-
    ADR-0014 settles how a blob is stored and addressed on the server. Where
    the *note* points at it is a different question, it is answered on the
    client and in the payload, and it has a named rejected alternative of
    its own. It also binds paths ADR-0014 does not.

bytea_into_ADR-0014:
  why: >-
    ADR-0014 already framed the choice - "bytea or object storage with range
    requests, not base64 in a text column". Picking one narrows a fork that
    record opened. That is a revision by definition, not a new decision.

rails_into_ADR-0014:
  why: >-
    They answer ADR-0014's own "Garbage collection" section, which states
    the division of labour and stops. Split out, that paragraph becomes a
    stub pointing elsewhere and the record that owns GC no longer contains
    it. `binds` is widened instead, so `cairn adr for` finds the rails from
    the client paths that implement them.

counting_into_ADR-0014:
  why: >-
    It follows directly from that record's own r4 - only the client can see
    which hashes a document references. The attribution rule is the part
    that is a decision rather than a consequence, and it is about
    attachments, so it belongs on the attachment record.

hold_reason_into_ADR-0028:
  why: >-
    ADR-0028 owns the catch and says "the catch never widens beyond these".
    Adding a reason is an edit to that sentence, which is a revision to that
    record and nothing else.
```

Shapes rejected on the way:

- **Three new records** (reference, storage, collection). It scatters
  attachments across four files and leaves ADR-0014 a stub.
- **Everything into ADR-0014.** The reference shape is not a storage
  decision, and folding it in would make one record answer two questions -
  the thing `00-RULES.md` says a decision does not do.
- **A new record for the counting boundary.** It is mostly a restatement
  of ADR-0001 and ADR-0014 r4; only the attribution rule is a decision, and
  it is too small to stand alone.

# Files to Modify

```yaml
doc/adr/0034-<slug>.md:
  action: create
  what: >-
    The reference shape. area: system - the field is in the payload, so it
    changes what one side may assume about the other. built: none.
    Rationale claims for the three arguments; the inline-node alternative
    with its cost. Edges: refines ADR-0011 and ADR-0014, each supported by
    a sentence in the body. binds the client's notes paths and
    doc/architecture/records.md.

doc/adr/0014-attachments-as-content-addressed-blobs.md:
  action: revise
  what: >-
    bytea chosen; the four rails, the self-heal and the rejected
    seq-consuming upload; the counting boundary and the attribution rule.
    New rationale claims and alternatives for what was rejected. `binds`
    widened to the client paths the rails run on. `revised: [2026-09-10]`
    and a `## Revisions` entry saying what changed and why.
    `built` stays `none`.

doc/adr/0028-outbox-gate.md:
  action: revise
  what: >-
    One new hold reason for a note whose blobs are not yet stored, added to
    the catch list, with a `## Revisions` entry and `revised` date.

doc/adr/README.md:
  action: update
  what: "the ADR-0034 row, in id order, matching `cairn adr list --table`"

doc/architecture/records.md:
  action: update
  what: >-
    The attachments field on the note record, naming ADR-0034. It says what
    is decided, not what is built - nothing is.

doc/architecture/wire-contract.md:
  action: update
  what: >-
    Its "Attachments" section names the new record beside ADR-0014 and
    keeps saying "Designed, not built", which is still true.
```

# Task Checklist

1. Run the mechanical gate lines and record the baseline in `40-log.md`.
2. Write ADR-0034: frontmatter to `doc/adr/schema.yml`, the argument in
   prose, the two reverse-edge comment lines above `binds:`.
3. Revise ADR-0014: claims, alternatives, `binds`, prose sections for
   storage, collection and counting, and the `## Revisions` entry.
4. Revise ADR-0028: the reason, and its `## Revisions` entry.
5. Update `doc/adr/README.md` against `cairn adr list --table`.
6. Update `doc/architecture/records.md` and
   `doc/architecture/wire-contract.md`.
7. Run the done gate; write `50-result.md`.

# Boundaries

- **`built:` on ADR-0014 stays `none`.** This task records a design; no
  code exists. The same holds for every architecture page it touches -
  `scope-and-limits.md`'s "Attachments, per ADR-0014" line stays where it
  is, and `wire-contract.md` goes on saying "Designed, not built". `F071`
  is what changes those, later.
- **Do not touch ADR-0028's §3 failure classification.** Its list of
  temporary failures naming "quota" is wrong for a storage quota, and
  correcting it is `F077`'s decision to make. Taking it here removes the
  reason that task exists. Only the *catch* - the list of hold reasons -
  is edited.
- **No reverse edges.** `refined_by`, `superseded_by` and `derives` never
  appear as data. Every touched record keeps the two comment lines above
  `binds:`.
- **Do not add an `area` value.** `system` fits; if it did not, the rule is
  to take the closest and say so, never to invent one.
- **No source code, and no task files but D011's own.** The decisions cite
  `F068`-`F077` but do not edit them; where a task's description and a
  record disagree, report it rather than editing the task.
- **`F015` stays as it is**, archived, with its description intact. It is
  the session record, and moving decisions out of a record does not mean
  deleting them from the account of how they were reached.
- **No new edge kind**, and no edge without a sentence in the record that
  shows it. An edge that would need new reasoning is left out and reported.

# Definition of done

```sh
cairn adr check                                  # no findings
cairn arch check                                 # no findings
cairn adr graph ADR-0034                         # every edge resolves
cairn adr for frontend/lib/notes/domain/note_record_handler.dart
                                                 # names ADR-0034
grep -c "ADR-0034" doc/adr/README.md             # 1 or more: indexed
grep -n "^built: none" doc/adr/0014-attachments-as-content-addressed-blobs.md
                                                 # still there: nothing claimed built
grep -n "Temporary . unreachable" doc/adr/0028-outbox-gate.md
                                                 # untouched: F077's to fix
```

`cairn adr list --table` must match the table in `doc/adr/README.md`; the
command prints to stdout and the file is hand-kept, so this is a read and a
compare rather than a generated file.

# Risks

- **A `binds` glob that matches nothing is an error, not a plan** - the
  schema says so. ADR-0034 binds client paths, and the attachment code does
  not exist yet, so every glob has to name a directory that is already
  there.
- **Widening ADR-0014's `binds` changes what `cairn context` hands to
  unrelated client work.** Too wide and every notes task gets an
  attachments record it does not need. Prefer the narrowest directory that
  will still exist.
- **A revision that argues a *new* thing is a new decision wearing a
  revision's clothes.** The test for each addition: was it settled on
  2026-09-10 with the maintainer, and is it recorded in `F015` or the
  design note? If not, it does not go in.
