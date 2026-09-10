# Result

## Commit

```
doc(adr): record where a note's attachments live, and how blobs are reclaimed

The attachment design was settled with the maintainer and written into
F015, which is now deprecated and archived - the situation 00-RULES names
as the way a decision goes missing. Six tasks rest on it.

ADR-0034 is new: the reference is a list on the note record rather than
nodes in its document, because that is how Keep draws it, because it
leaves AppFlowy alone, and because orphan collection reads the reference
set of every note in the account.

ADR-0014 grows the parts it had left open - bytea over a blob directory,
and garbage collection from a division of labour into four rails, each
against the race that produced it. A blob upload consumes no seq, which is
why the fourth rail is an age window and why making uploads consume one
was rejected. What the server may count is new and follows from its own
r4.

ADR-0028's catch gains blobs-not-yet-stored. Its failure classification is
deliberately untouched: quota under "temporary" is wrong for a full
account and right for a rate limit, and F077 owns that.

Nothing is claimed built.

Closes D011
```

## Summary

The attachment design moves out of an archived task description and into
the records that bind the code. One new decision, two revisions, and the
architecture pages that describe them.

The reviewer's question is whether each addition was actually settled on
2026-09-10 rather than invented here. Every one is traceable to `F015`'s
archived description or to
`doc/design-notes/2026-09-10-attachments-as-blobs.md`, both committed
before this branch.

## Changes

```yaml
doc/adr/0034-attachments-are-a-list-on-the-note-record.md:
  new: >-
    The reference shape. Five rationale claims - Keep's rendering
    (empirical, evidenced by the design note), AppFlowy left alone, the
    cost of the reference set, that an attachment is content, and that a
    card's height is predicted before any blob is fetched. Three
    alternatives rejected: inline nodes, a separate attachments record,
    and metadata carried inside the blob. Two prose sections answer the
    review question directly - what the wire actually carries, and why
    the metadata is not inside the blob. refines ADR-0011 and ADR-0014,
    each shown by a sentence in the body. built: none.

doc/adr/0014-attachments-as-content-addressed-blobs.md:
  revised: >-
    Four claims (r5-r8) and four alternatives added. Three new prose
    sections: where the bytes live, the four rails with the residual race
    that heals by re-upload, and what the server may count. `binds`
    widened to frontend/lib/sync/domain/** and wire-contract.md. A
    Revisions entry. built stays none.

doc/adr/0028-outbox-gate.md:
  revised: >-
    A sixth hold reason, blobs-not-yet-stored, and a Revisions entry
    saying why it is its own reason and what the alternatives were.
    Decision 3 is untouched.

doc/adr/README.md:
  updated: "the ADR-0034 row, plus a pre-existing drift in ADR-0015's row"

doc/architecture/records.md:
  updated: >-
    an Attachments section, next to Colour, saying designed-not-built, and
    that the dimensions are sealed like every other field

doc/architecture/wire-contract.md:
  updated: "its Attachments paragraph names ADR-0034, bytea and the rails"
```

## Tests

No code changed, so no suite applies. The gate is the record checks:

```
cairn adr check                                  no findings
cairn arch check                                 no findings
cairn adr graph ADR-0034                         refines ADR-0011, ADR-0014; both resolve
cairn adr graph ADR-0014                         refined by ADR-0034 (computed, not written)
cairn adr for .../notes/domain/note_record_handler.dart
                                                 ADR-0034 present (was absent at baseline)
cairn adr for .../sync/domain/sync_engine.dart   ADR-0014 present (binds widened)
cairn adr list --table vs doc/adr/README.md      34 rows, 0 mismatches
grep "^built:" 0014                              built: none
grep "Temporary . unreachable" 0028              line 123, unchanged
```

Baseline for each is in `40-log.md`; two gate problems were found by
running it before editing and are recorded there.

## Documentation

Updated: `doc/adr/README.md`, `doc/architecture/records.md`,
`doc/architecture/wire-contract.md`.

Deliberately left alone:

- **`doc/architecture/scope-and-limits.md`** still lists "Attachments, per
  ADR-0014" as not built, which is true.
- **`built:` on ADR-0014** stays `none`. `F071` turns it into a
  description of what was built.
- **ADR-0028 decision 3.** `F077`'s.
- **`F015`**, archived and intact. It is the account of how the decisions
  were reached; the records are what binds the code, and both are wanted.
- **The six tasks' descriptions.** Checked against the records; none
  contradicts one.

## Review

One finding, from the maintainer, and it was the record's fault:

**ADR-0034 read as a wire format.** It printed the note payload as JSON
without saying which side of the envelope that JSON is on, so `mime`,
`width` and `height` looked like plaintext on the wire. They are sealed
whole into `data` like every other field (`sync_codec.dart:122-150`) and
authenticated by the note's own tag with the record id bound as AAD.

The question also proposed an alternative the record had not listed —
carrying the metadata inside the blob so one hash covers it. It loses to
ADR-0031: a card's height is predicted before any blob is fetched and the
test allows no tolerance, so the dimensions have to be readable without the
bytes. Now a claim and a rejected alternative, with that reason.

Both are fixed in place. Details in `40-log.md`.

## Follow-up

- **ADR-0028 has no `revised:` field** despite two prior revisions in its
  prose and a third added here. The schema calls that a record that never
  listed them rather than an error, so backfilling all three dates was out
  of scope for this task. Worth a sweep across the corpus rather than a
  one-record fix.
- **`doc/adr/README.md` drifts silently.** The ADR-0015 row had lost three
  words of its `built_note`; nothing failed. `cairn adr list --table`
  renders the truth and the comparison is a human read. A check that
  diffs the two would have caught it at the moment it happened.
- **Whether the `attachments` field bumps the payload generation** is left
  to `F070`, and ADR-0034 says so explicitly rather than leaving it
  unasked.
