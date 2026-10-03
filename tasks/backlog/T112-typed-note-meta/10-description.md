# Give a note's pin, archive, colour, place and dates types the compiler checks

# Abstract

A note's pin, archive, colour, place in the manual order, dates and
copy origin are held in the core as a map from a key to one of three
loose value types, so nothing ties a key to its type and every key may
be missing. Every reader decides again what a missing or wrong-typed
value means, which is how a note without a place, or with a place
stored as an empty text, came to be handled in a dozen spots. For the
developer: after this task the compiler says what each field is, and
U023's "every note has a place" becomes `rank: Rank`, not a convention.

# Context

Raised by the maintainer on 2026-10-03, while settling `U021` and
`U023`: the meta registers are key-value pairs that lose the domain's
semantics, which is why a rank surfaces as optional. Agreed in the same
session: every meta key gets a type, not the rank alone, since each
would surface as a similar issue later.

```yaml
read at 4ccf9873:
  keepclone-document/src/model.rs:
    :721 Note.meta: BTreeMap<MetaKey, MetaValue>
    :642 MetaKey: a closed enum of 9 keys (Pinned, Archived, Colour,
         Rank, TrashedAt, CreatedAt, ShowCheckboxes, ForkedFrom,
         CopyCause); a stored key outside them is never read
    :692 MetaValue: Bool | Integer | Text, under any key
  keepclone-document/src/loro/document.rs:443 meta(key): the Loro map
    read by key.name(); a value of another Loro type reads as None
  writes: NoteWrite::Meta { key, value: Option<MetaValue> }, and
    Account::set_note_meta (account/notes.rs:664) - Rank -> Bool(true)
    compiles
  uses of MetaKey:: / MetaValue:: outside tests, per file:
    account/notes.rs 13, model.rs 10, note_index.rs 9, fork.rs 8,
    views.rs 8, application.rs 7, loro/document.rs 6,
    editor/content.rs 4, application/notes.rs 4, copies.rs 3,
    checklist.rs 2, attachments.rs 2, five files with 1
  keepclone-sync/src/note_index.rs:334 the device-local index stores
    each Note as serde JSON (T027): its shape changes with Note's
```

**Settled in the session (2026-10-03).**

```yaml
the edge:   the Loro meta map stays as it is (a CRDT map holds whatever
            any writer put there; the server cannot check a ciphertext).
            The note is converted once, when the document is read, into
            typed fields; writes go through a typed enum
            (SetPinned(bool), SetRank(Rank), ...), never key + value
all keys:   every register gets its type, not the rank alone
no meta:    "meta" is how the document stores its last-writer-wins
            registers, not a concept of the domain. Note carries
            pinned, archived, colour, rank, trashed_at, created_at,
            show_checkboxes and the copy origin as its own fields, with
            no meta map or struct; MetaKey, MetaValue and the register
            names are private to the document crate's Loro adapter
Rank:       a newtype only rank_between or a check of a stored value
            can make, so a rank this build would never mint (empty,
            outside a-z, ending in 'a') cannot exist past the edge
order:      this task first, no behaviour change; U023 then turns
            rank: Option<Rank> into Rank with the intake repair, and,
            if it stores the edited time, adds that field here
record:     an ADR-0039 revision lands with this task: the meta
            registers are converted into typed fields at the edge,
            each with its rule for a missing or wrong-typed value
```

The rule per field, as proposed in the session (the preparation
confirms each against what the readers do today, since this task
changes no behaviour):

```yaml
absent means the domain's default:
  pinned, archived, show_checkboxes: false
  colour: the default colour
  forked_from + copy_cause: not a copy (one Option<CopyOrigin>?)
absent has a meaning of its own:
  trashed_at: Option<Timestamp>, not in the trash
must exist:
  rank: Option<Rank> here; U023 makes it Rank
  created_at: what a note without one reads as today - to check
wrong type under a known key: read as absent, the way meta() does now
```

## Open questions

- `created_at`: is it written on every creating path today, and what
  should a note without one read as?
- `forked_from` and `copy_cause`: one `Option<CopyOrigin>`, or two
  fields, given that one can be written without the other?
- Colour: a `Colour` type (ADR-0033's hex) or `String` for now?
- Tests that write a malformed register (`set_note_meta(.., Rank,
  None)` and the like) need a raw write at the document edge, kept out
  of the core's public surface: where it lives.
- The index's JSON changes shape: confirm that a row which no longer
  decodes is re-read from the record (T027's miss path), so no
  migration is needed.

# Goal

Every reader of a note's registers gets a typed field with one meaning,
decided once at the document edge, and no writer can store a value of
the wrong type under a key.

# Acceptance Criteria

- `Note` has no `meta` field: each register is a field of its own
  type, and `MetaKey` and `MetaValue` are private to the document
  crate's Loro adapter (no use in `keepclone-sync` or
  `keepclone-core`).
- Writes name the field with a value of its type; a wrong-typed write
  does not compile.
- `Rank` can only be built by `rank_between` or by checking a stored
  value; a stored rank this build would never mint reads as `None`.
- Each field's rule for an absent or wrong-typed stored value has a
  test at the edge.
- No behaviour changes: every existing core test passes unchanged in
  what it asserts (fixtures may change how they build a note).
- ADR-0039 carries a revision stating the typed edge and the rule per
  field, its model naming "meta" as the storage of the registers; the
  `Note` description in `core/doc/architecture/document.md` lists the
  fields.
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `keepclone-document/src/model.rs:642-733`,
  `loro/document.rs:443-455`, `account/notes.rs:664-671`,
  `keepclone-sync/src/note_index.rs:334` at 4ccf9873
- `U021`'s answer and ADR-0015 r4 ("Every note has a rank"),
  2026-10-03
- `B188`'s readings of a foreign rank (archived), 2026-09-27
