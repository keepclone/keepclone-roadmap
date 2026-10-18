# Give a note's pin, archive, place, dates and copy origin types the compiler checks

# Abstract

A note's pin, archive, colour, place in the manual order, dates and
copy origin are held in the core as a map from a key to one of three
loose value types, so nothing ties a key to its type and every key may
be missing. Every reader decides again what a missing or wrong-typed
value means, which is how a note without a place in the manual order
came to stand above everything the person arranged, and to be handled
in a dozen spots. For the developer: after this task each is a field of
the note with its own type, a note always has a place and a creation
date, and a stored note that breaks that is a bug the device logs and
holds, not a case every reader handles.

# Context

Raised by the maintainer on 2026-10-03, while settling `U021` and
`U023`: the meta registers are key-value pairs that lose the domain's
semantics, which is why a rank surfaces as optional. Settled in the
same session, in several rounds (below).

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
  created_at: written by CreateNote alone (account/notes.rs:262); a
    conflict copy inherits it; the list reads a missing one as 0
    (views.rs:216)
  forked_from + copy_cause: written together, by fork.rs:189-193 alone;
    copy_cause is "horizon" or "deleted_elsewhere"
  uses of MetaKey:: / MetaValue:: outside tests, per file:
    account/notes.rs 13, model.rs 10, note_index.rs 9, fork.rs 8,
    views.rs 8, application.rs 7, loro/document.rs 6,
    editor/content.rs 4, application/notes.rs 4, copies.rs 3,
    checklist.rs 2, attachments.rs 2, five files with 1
```

## Settled with the maintainer, 2026-10-03

```yaml
no meta:    "meta" is how the document stores its last-writer-wins
            registers, not a concept of the domain. Note has no meta
            map or struct; each register is a field of its own. MetaKey,
            MetaValue and the register names are private to the document
            crate's Loro adapter
the edge:   the Loro map stays (a CRDT map holds whatever a writer put
            there; the server cannot check a ciphertext). The stored
            document is converted once, when it is read, into the typed
            Note; writes go through a typed enum (SetPinned(bool),
            SetRank(Rank), ...), never a key and a value
one rule:   a stored note that breaks its types is a bug: logged as an
            error and the record held (ADR-0024), never repaired or
            read as a default. Colour alone is excepted (ADR-0033 r5)
no data:    nothing has shipped; a device or emulator wipes its app
            data. No migration, no reading of older shapes, the
            note index's JSON included
order:      this task before U023; a stored edited time, if U023
            chooses one, is a field added here
```

```yaml
the fields:
  pinned, archived, show_checkboxes: bool, always present in the model;
    the stored form may encode false by leaving the register out, and
    reads an absent one as false. Any other value: held
  colour: Option<String> (RFC025) - absent is Default; any text is
    kept and re-sent verbatim, and the shell paints what it can read
    (ADR-0033). The core does not check #RRGGBB. A write from the
    shell longer than 64 bytes is refused; a pulled one is kept as it
    arrived. Never held
  rank: Rank, required (ADR-0015 r4) - a newtype only rank_between or
    a check of a stored value makes; absent, empty, outside a-z or
    ending in 'a': held
  created_at: Timestamp, required; absent or not an integer: held
  trashed_at: Option<Timestamp>; absent is "not in the trash"; not an
    integer: held
  copy: Option<CopyOrigin { of: NoteId, cause: CopyCause }>, CopyCause
    = Horizon | DeletedElsewhere; stored as two registers renamed
    copy_of and copy_cause (from forked_from); absent both is "not a
    copy"; one without the other, or an unknown cause: held
```

## Taken over from U023 (U021's answer, B188)

`U021` decided that every note has a rank (ADR-0015 r4); with the rank
required here, the rest follows from the type, and `U023` keeps only
its own change. What the type removes, read at eb105d44:

```yaml
views.rs:196-200        a note with no rank stands first, by id
account/notes.rs:1021   rank_above_every_note: rank_between(None,
                        lowest).ok() - a refused lowest leaves the new
                        note unranked
keepclone-sync/src/fork.rs:302-330  the conflict copy: the same .ok()
a pulled note           admitted with its rank absent or not text
B085 (done)             a drop beside unranked notes ranks the whole
                        unranked run: unreachable once every rank is
                        valid, so it goes
B188 (deprecated)       a foreign rank sorted as text, a move beside it
                        answering Internal, "" read as no bound: none
                        can reach a reader past the edge
```

With every stored rank one the core can mint against,
`rank_between(None, lowest)` should not fail; preparation shows it, and
an `.ok()` that swallows a refusal goes.

## Decided in preparation, 2026-10-18 (open to veto, `30-plan.md`)

```yaml
the hold:     the document crate declares a broken note with a typed
              error (ADR-0024 §5); the sync crate's apply, and the
              reset of a note behind the horizon, hold that row under
              the existing `malformed-payload` reason. The quarantine
              entry (record, seq, reason, never a byte) is the error
              record ADR-0015 calls "logged". The stored note is left
              as it was: the person sees the note's last state on this
              device, or nothing for a note never held here. No new
              error type, no new log line
test notes:   the per-field rules are tested inside the Loro adapter,
              the only module that may name `loro`; the sync crate's
              hold tests build their broken note from
              `LoroDocument::blank`, which has no rank and no creation
              date. `loro` stays out of keepclone-sync
skips:        a write the note already reads as writes nothing, compared
              as typed values; an absent flag and a stored `false` are
              one reading
colour limit: checked where a shell's SetColour lands, answered
              `Internal`; a pulled colour, a copy's and the one "keep
              the copy's content" carries are never limited
creating:     no keep-one creates a note in this core; the paths that
              create one are `create_note` and the two copies `fork.rs`
              makes
```

# Goal

A note's registers are fields with one type and one meaning each, every
note has a rank and a creation date, and a stored note that breaks
those types is logged and held, never read as a guess.

# Acceptance Criteria

- `Note` has no `meta` field: each register is a field of its own
  type, and `MetaKey` and `MetaValue` are private to the document
  crate's Loro adapter (no use in `keepclone-sync` or
  `keepclone-core`).
- Writes name the field with a value of its type; a wrong-typed write
  does not compile, and no test writes a broken register through the
  core's API.
- `rank: Rank` and `created_at: Timestamp` are required; every path
  that creates a note (a new note and both copies `fork.rs` makes)
  supplies both, and the unranked branches in the views, a move and
  B085's run are gone.
- At the edge, per field: a pulled note with that field broken (the
  rules above) is held, its quarantine entry naming the error; an
  absent `pinned` reads `false`; any colour text is kept verbatim and
  never held.
- A colour write from the shell longer than 64 bytes is refused with a
  failure the shell already words; `messages.rs` and the binding do
  not change.
- ADR-0039 carries a revision: the typed note, "meta" as the storage of
  the registers only, the rule per field and the one rule for a broken
  note. ADR-0015's `built_note` loses the "every note has a rank"
  part; ADR-0040's body names `copy_of`. ADR-0033 does not change
  (RFC025). `core/doc/architecture/document.md` lists the fields; the
  paragraph on notes nobody placed in `application-api.md` goes.
- `forked_from` appears nowhere outside `frontend/`, dated ADR
  revision entries and dated design notes (a grep shows it).
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `keepclone-document/src/model.rs:642-733`,
  `loro/document.rs:443-455`, `account/notes.rs:262` and `:664-671`,
  `views.rs:216`, `keepclone-sync/src/fork.rs:189-193` at 4ccf9873
- ADR-0015 r4 and "Every note has a rank" (2026-10-03); ADR-0024 r5;
  ADR-0033 r5
- `U021`'s answer (archived); `B188`'s readings of a foreign rank
  (archived), 2026-09-27
