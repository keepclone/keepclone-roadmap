# Record what the attachment design settled, before it is built

# Abstract

Six tasks rest on decisions that live only in an archived task's description

# Context

`F015` was split on 2026-09-10 after a session that settled the whole
attachment design with the maintainer. The decisions were written into
`F015`'s description, and `F015` is now **deprecated and archived**.

`doc/adr/00-RULES.md` names that exact situation:

> A decision argued inside a task and left in its description is invisible
> the moment the task is archived. If it outlives the task, it becomes a
> record here.

The condition is already true. Six tasks - `F068`, `F027`, `F069`, `F070`,
`F071`, `F072` - each rest on the same handful of decisions, and each will
be prepared by a separate session. Without records, every one of those
sessions either re-reads an archived task or re-argues a settled question,
and `cairn adr for <path>` will not hand any of it to an executor.

**This is deliberately ahead of the code.** ADR-0014 is already
`built: none`, so recording a decision before it ships is this project's
own pattern rather than an exception. `F071` still carries the *other*
revision - turning the design into a description of what was built - once
the foundation lands.

## What has to be recorded

```yaml
new_record:
  claim: >-
    A note's attachments are a list on its record, not nodes in its
    document.
  why: >-
    It is how Keep renders - a grid above the title, never interleaved with
    body text - it leaves AppFlowy untouched, and it makes "which hashes
    does this note reference" one field read rather than a document walk,
    which is what F071 stands on.
  rejected: >-
    Inline AppFlowy image nodes: more expressive than the app being matched,
    needs a custom node builder, and changes what `holdsContent` and
    `NotePreview` mean.
  touches: [ADR-0011, ADR-0014, ADR-0026]

adr_0014_revision:
  - "`bytea` in Postgres, with the heap and backup costs named"
  - >-
    Garbage collection in full: the four rails - caught-up pull, no
    unreadable records, observed account `seq`, and a grace window on blob
    age - each against the race it closes, plus the re-upload that heals
    the residual one. Its "Garbage collection" section is one paragraph
    today.
  - >-
    Why making a blob upload consume a `seq` was rejected: `pull`'s cursor
    would chase a head no row reaches, and `KeyMaterialService` reads
    `lastSeq > 0` as "this account has records".
  - >-
    What the server may count and what it may not. Per account and per
    record are blind byte sums; per note *including its blobs* is not, and
    no column may be added to make it so. The client charges a
    deduplicated blob to every note referencing it, so per-note figures do
    not sum to the account total, deliberately.

adr_0028_revision:
  - >-
    A new hold reason: a note whose blobs are not yet stored server-side is
    held until they are, so no sibling pulls a note referencing a hash that
    404s.
```

**ADR-0028's other revision is not this task's.** Its §3 files quota under
"temporary", which a storage quota is not; correcting that belongs with
`F077`, which owns the behaviour.

**Link previews are deliberately not recorded here.** That decision binds
one feature in v4, and `doc/security.md` is its home when `F076` builds it.

# Goal

Move the attachment design out of an archived task description and into the
records that bind the code, so the six tasks that implement it inherit a
settled decision instead of re-arguing one.

# Acceptance Criteria

- The decisions listed above exist as records under `doc/adr/`, each with
  its rationale claims typed and its rejected alternatives named, per
  `doc/adr/schema.yml`.
- `cairn adr for <path>` names them for the backend sync paths and the
  client's notes and sync paths that the attachment work will touch.
- Edges use only the four `doc/adr/00-RULES.md` allows, and no reverse edge
  is written.
- `doc/adr/README.md`'s table and `doc/architecture.md` are updated in the
  same pass, as `00-RULES.md` requires.
- ADR-0014 keeps `built: none` - this records the design, it does not claim
  the code exists.
- `cairn adr list --table` and `cairn arch check` both pass.
- Nothing in the six tasks' descriptions contradicts what the records say;
  where one does, the record wins and the task is corrected.

# Open Questions

- **One new record or three.** The claim above is one decision; `bytea` and
  the collection rails could each be their own record rather than an
  ADR-0014 revision. The single-record-plus-revisions shape is what this
  task assumes and preparation should confirm it against `00-RULES.md`'s
  guidance on when a revision becomes a new record.

# Evidence

- `doc/adr/00-RULES.md:178-190` - "what goes here, and what does not", and
  the sentence about archived tasks that this task exists for
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - `built: none`,
  and the one-paragraph collection section
- `doc/adr/0028-outbox-gate.md` - the gate a new hold reason joins
- `F015` (archived) - the session record, under "Settled in preparation"
- `F071` - which carries the built revision, later
- `F077` - which carries ADR-0028's other correction
