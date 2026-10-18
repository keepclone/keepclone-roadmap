# Plan: T112, typed note fields

Re-prepared 2026-10-18 under the v2.1 lead, against `agent1` at
`89a03e26` (level with `main`), after RFC025 was answered with option
e. No maintainer in the session: every open choice is a default below,
open to veto. Line numbers are at `89a03e26`.

RFC025 e, as this plan carries it:

```yaml
typed:    pin, archive, show_checkboxes, rank, created_at, trashed_at,
          the copy origin; the key-value map goes from the model
colour:   Option<String>; absent is Default; any text kept verbatim; no
          #RRGGBB check in the core; a write from the shell over 64
          bytes refused; a pulled one kept as it arrived (ADR-0033 r5)
rename:   the copy's registers are stored as copy_of and copy_cause
records:  ADR-0039, ADR-0015 and ADR-0040 change in this task, drafted
          by the executor and named in 50-result.md for the maintainer
          to read at the accept. ADR-0033 and P001 do not change
later:    the colour rules move to the core in T122; nothing here
          prepares for it beyond leaving the colour a string
```

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | Every skip compares typed values: the editor's set and clear, the trash stamp, and `write_content` (keep the copy's content). A write the note already reads as writes nothing; an absent flag and a stored `false` are one reading. A write still stores `false` as `Bool(false)` | One rule, the domain's; the trait needs no "is this stored form already there" method. Effect a person can see: an unpin (or un-archive) of a note that never was pinned writes nothing, so a batch unpin no longer moves such notes to the top of Last edited | keep the raw compare for the editor's skips: such an unpin writes `false` and moves the edited time, as today; costs a `holds(write)` method on the trait |
| V2 | A broken pulled note is held under the existing `malformed-payload` reason. Its quarantine entry (record, `seq`, reason, never a byte; ADR-0024 §8-9) is what ADR-0015 r4 calls "logged as an error". No new `error_types` string, no `CoreEvent::Logged` line | no shell or `messages.rs` change; the hold is already readable state the shell words (`sync_words.dart:335`) | an error-level `Logged` line for each pass that held a note; new wiring from the sync crate's apply to `pass_log.rs`, for every hold kind or for this one |
| V3 | The edge check runs in `apply.rs` `import` after the document imports and before `save_record` (both `Applied` and `Waiting { applied: true }`), and in `fork.rs` `behind_horizon` after the checkpoint opens and before any copy is made | the only two places a pulled note document is stored; a retry of a held row replays through `import` | check on every read; a whole-note read per row, and it still has to refuse at the store |
| V4 | Per-field rules are unit tests inside `src/loro/`, the one module that may name `loro`. The sync crate's hold tests build their broken note from `LoroDocument::blank`, which carries no `created_at` and no rank. `loro` stays out of keepclone-sync | `core/doc/slices/sync/sync.md:57-60` says `loro` is named nowhere in that crate; the first preparation's dev-dependency would break it | a `test-support` cargo feature on keepclone-document that writes a raw register |
| V5 | A colour register holding a value that is not text reads as `None` (Default) and is never held | ADR-0033 r5: colour never holds a record; today it reads as no colour | hold it, which ADR-0033 r5 forbids |
| V6 | The 64-byte limit counts UTF-8 bytes and is checked where `Command::SetColour` lands in the facade (`application.rs:572-576`; `ActOnNotes` goes through it, `application/notes.rs:215-216`). Over it: `Failure::Internal`, the message naming the length and the limit, never the text | a shell writes only `#RRGGBB` or `None`, so a longer one is a shell defect, which is what `Internal` is for; the limit must not reach `write_content`, a copy or a pull | `Failure::OutOfRange { value: length, least: 0, most: 64 }`; its doc in `messages.rs` speaks of a setting, and changing that doc regenerates the bindings |
| V7 | `CopyOrigin.of` is a `String`; no format check | no `NoteId` type exists in the core; one used here alone is a second name for a record id | a `NoteId` newtype across the core (its own task) |
| V8 | No migration step empties `note_index`; no `#[serde(default)]` on any `Note` field | the maintainer's "no data" point names the index's JSON. An old entry lacks `pinned`, `rank` and `created_at`, so it fails to parse and is a miss (`note_index.rs:167`), never a note with a default | the step `storage.md:444-485` asks for on a change of `Note`'s shape |
| V9 | `updated_at` stays derived and `Option`, as today | U023 decides how the edited time is kept | type it here |
| V10 | `LoroDocument::new(peer, at, rank)` replaces `new(peer, at)`: the body's `\n` committed before the undo stack exists, as today, then `created_at` and `rank` in one commit, as `create_note` does today (`account/notes.rs:273-285`). No public constructor makes a note without both; `blank` stays the import target | ADR-0015: a path that creates a note without a rank does not compile; the same calls in the same order | a second constructor beside `new(peer, at)`, which keeps a public way to make a note with no rank |
| V11 | `NoteOperation::SetMeta` (`account/notes.rs:126-129`) becomes a typed variant carrying one field write; its two test callers keep their path through the session | the smallest change for `view_log.rs:404` and the tests | remove it and move the two callers to the account's field write |
| V12 | ADR-0040: `forked_from` at `:244` becomes `copy_of`, the date goes into `revised:`, and a one-line dated entry says the copy's register is `copy_of` | `schema.yml` keeps `revised:` and the `## Revisions` section in step | the body word alone |
| V13 | Dated design notes keep `forked_from` (`doc/design-notes/2026-09-07-crdt-assessment.md:30`); `doc/adr/00-RULES.md` says a note is dated and not edited | the record of what was thought then | rename there too |
| V14 | The device-local notice row keeps its cause strings and `HORIZON_CAUSE` / `DELETED_ELSEWHERE_CAUSE` (`fork.rs:45-50`, read at `application/rows.rs:256-257`); the stored `copy_cause` keeps the same two strings, now spelled by `CopyCause` | no change to a local table; one spelling per cause | type the notice row's cause too |

## Does it reach the core's messages or the binding

No. `core/crates/keepclone-core/src/application/messages.rs` does not
change, its doc comments included: the generated Dart carries them
(`mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart:447`).
The shell keeps `pinned: bool`, `archived: bool`, `colour:
Option<String>` and sees no rank. `keepclone-core`'s root loses the
`MetaKey`, `MetaValue` re-export (`src/lib.rs:86-92`); the generator
reads only `crate::api` and `application::messages`
(`mobile/packages/keepclone_core/flutter_rust_bridge.yaml`) and does
not follow root re-exports. New document types are reached through
`keepclone_core::document_api`, never the root (the bare-name trap,
`core/doc/architecture/bindings.md:237`; `tests/root_names.rs`).
Nothing under `core/bindings/` names a register. No regeneration, no
one-at-a-time slot.

## Analysis

```yaml
keepclone-document:
  src/model.rs:629-697     MetaKey (9 keys, name() = stored name),
                           MetaValue Bool | Integer | Text
  src/model.rs:712-733     Note.meta: BTreeMap<MetaKey, MetaValue>;
                           serde for the note index
  src/model.rs:753-755, 770-777  shows_checkboxes(), rank() off the map
  src/document.rs:141      trait Document: meta(key) -> Option<MetaValue>
  src/document.rs:150-165  note(): every key read, absent ones left out
  src/document.rs:177-190  is_trashed(), rank()
  src/document.rs:206-219  set_meta(key, value), remove_meta(key)
  src/loro/document.rs:26, 273-275  META = "meta", the Loro map
  src/loro/document.rs:399-408, 453-465, 517-529
                           the raw value conversion; any Loro value but
                           Bool, I64, String reads as None
  src/loro/document.rs:64-77  new(peer, at): the body's "\n" committed
                           before the undo manager exists
  src/copy.rs:19-35        mark_as_copy: forked_from, copy_cause, rank
                           when Some, one commit, raw trait calls
  src/editor/text.rs:478-501  set_meta skips the same raw value,
                           clear_meta an absent key
  src/editor/text.rs:558-574  write_trash_stamp, the same raw compare
  src/editor/content.rs:41-47, 218-235  write_content: the four content
                           registers copied raw
  src/editor/checklist.rs:34, 125  show_checkboxes Bool(true)/(false),
                           already skipped on the typed reading
  src/editor.rs:226-228    Body::shows_checkboxes
  src/session.rs:82-84, 398-408, 463-473  note(), set_meta, clear_meta,
                           write_trash_stamp
  src/rank.rs              rank_between(&str) -> String, also the
                           checklist lines' (editor/ranks.rs);
                           is_insertable
  tests/support/mod.rs:474, tests/hide_untick_paste_in_one_read.rs:175,
  :267                     three test Documents that wrap the trait;
                           the fixtures under
                           tests/hide_untick_paste_in_one_read/ spell
                           their calls ("set_meta ShowCheckboxes
                           Bool(false)")
  tests/same_bytes.rs:67   writes Pinned through set_meta
keepclone-sync:
  src/checked.rs:168-177   note_meta(note_id, key)
  src/fork.rs:45-50        cause strings "horizon", "deleted_elsewhere"
  src/fork.rs:58-95        behind_horizon: the reset is stored unread
  src/fork.rs:175-206      keep_as_copy -> mark_as_copy(.., Option rank)
  src/fork.rs:280-319      rank_above_every_note ... .ok() (:305): a
                           refused lowest leaves the copy's own rank
  src/apply.rs:570-640     import: the merged document is stored
                           without being read
  src/note_index.rs:159-172  an entry that does not parse is a miss
keepclone-core:
  src/lib.rs:86-92         MetaKey, MetaValue re-exported at the root
  src/account/notes.rs:126-129, 198   NoteOperation::SetMeta
  src/account/notes.rs:208-258        NoteWrite::Meta, on_session/on_stored
  src/account/notes.rs:273-285        create_note
  src/account/notes.rs:366-389        note_meta: one register without
                           building the note (the trash stamp before
                           every keystroke)
  src/account/notes.rs:762-780        set_note_meta
  src/account/notes.rs:922-926, 1058-1059  trash stamp reads
  src/account/notes.rs:1131-1204      move_between, place_among_unplaced,
                           unplaced_run: B085's run
  src/account/notes.rs:1310-1336      write_rank (U023's stamping)
  src/account/notes.rs:1338-1387      rank_of, Neighbour::Unplaced
  src/account/notes.rs:1426-1450      rank_above_every_note ... .ok()
                           (:1440), rank_in
  src/application.rs:559-586          SetPinned/SetArchived/SetColour/
                           Restore as MetaKey writes
  src/application/notes.rs:46-54, 72-79, 108-115  write_meta, trash,
                           stands_in_the_trash
  src/application/views.rs:230-248    Standing, rank: Option<String>
  src/application/views.rs:319-325    Axis::Rank(Option<String>): a note
                           with no rank stands first
  src/application/views.rs:338        created_at read with unwrap_or(0)
  src/application/views.rs:399-415    flag, integer, text helpers
  src/application/cards.rs:42, application/editor.rs:1031  colour
  src/application/rows.rs:101 (doc comment names forked_from), :175
  src/account/copies.rs:163, 215-219, 360; account/attachments.rs:762
                           the trash stamp
core/playground/src/lib.rs:100-114, 128-135  meta_json; a seed with no
                           created_at and no rank
```

`MetaKey` / `MetaValue` outside tests, per file: `account/notes.rs` 24,
`model.rs` 17, `loro/document.rs` 12, `views.rs` 12, `note_index.rs`
10, `document.rs` 9, `application.rs` 8, `editor/text.rs` 7,
`application/notes.rs` 7, `editor/content.rs` 6, `copies.rs` 6,
`session.rs` 5, `copy.rs` 4, `checked.rs` 3, `checklist.rs` 3,
`attachments.rs` 3, and 1-2 in `editor.rs`, `keepclone-core/src/lib.rs`,
`rows.rs`, `application/editor.rs`, `cards.rs`,
`keepclone-document/src/lib.rs`; plus the playground.

**Why `rank_between(None, lowest)` cannot fail once every rank is a
`Rank`.** With `previous` `None`, `require_ascending` passes;
`require_insertable(next)` refuses only a rank outside `a`-`z` or
ending in `a`, which a `Rank` cannot hold. So the two `.ok()`s
(`account/notes.rs:1440`, `fork.rs:305`) go, and the error, now
unreachable, propagates.

**Can two valid notes merge into a broken one?** No: every register is
last-writer-wins on its own; `rank` and `created_at` are written in the
note's creating commit and never cleared; `copy_of` and `copy_cause`
are written together, once, by the device that makes the copy, and
`write_content` does not touch them (`content.rs:28-32`).

## Implementation Strategy

**The edge is the Loro adapter.** `MetaKey`, `MetaValue` and the
stored names move into a private module of `src/loro/` (`pub(super)`
at most). The adapter converts the map into typed fields when it is
read, and a typed write into the map entry it stores. Nothing outside
`src/loro/` names a register. A stored key outside the known ones is
never read, as today.

**The trait speaks fields.** `Document` loses `meta`, `set_meta` and
`remove_meta`, and gains:

```yaml
reads:   one typed read per field, each Result<_, BrokenNote>, so a hot
         path reads one field without building the note (the trash
         stamp before a keystroke, a neighbour's rank); note() assembles
         them and returns Result; a check that reads every field and no
         body, for the edge
writes:  one write of a typed field write, which always writes, as
         set_meta does today (mark_as_copy relies on that). The editor
         skips by comparing the typed read with the wanted value (V1)
```

The field write: `SetPinned(bool)`, `SetArchived(bool)`,
`SetColour(Option<String>)`, `SetRank(Rank)`, `SetCreatedAt(Timestamp)`,
`SetTrashedAt(Option<Timestamp>)`, `SetShowCheckboxes(bool)`,
`SetCopy(CopyOrigin)` (writes `copy_of`, then `copy_cause`).
`SetColour(None)` and `SetTrashedAt(None)` store a removal. Names are
the executor's.

`BrokenNote` names the field and the rule, never the value
(ADR-0024 §9). It reaches callers as a `DocumentError` variant, or
beside it, the executor's choice, so a local read of a broken note is
the `LocalDocument` fault it already is (`sync/src/error.rs`).

**The model.** `Note` loses `meta` and gains `pinned`, `archived`,
`show_checkboxes: bool`, `colour: Option<String>`, `rank: Rank`,
`created_at: Timestamp`, `trashed_at: Option<Timestamp>`,
`copy: Option<CopyOrigin>`, with `CopyOrigin { of: String, cause:
CopyCause }` and `CopyCause = Horizon | DeletedElsewhere`. `Rank` lives
in `rank.rs`: made only by `rank_between`-backed constructors and a
check of a stored value, its `Deserialize` going through that check,
ordered as its string is. `rank_between(&str)` stays for checklist
lines.

**The rules per field**, which the adapter applies on every read:

| Field | Stored as | Absent | Broken (held) |
|---|---|---|---|
| `pinned`, `archived`, `show_checkboxes` | `Bool` | `false` | any other value |
| `colour` | text, kept verbatim | `None` | never; a value that is not text reads `None` (V5) |
| `rank` | text | broken | empty, outside `a`-`z`, ending in `a`, not text |
| `created_at` | `I64` | broken | not an integer |
| `trashed_at` | `I64` | `None` | not an integer |
| `copy_of` + `copy_cause` | two texts; cause `horizon` or `deleted_elsewhere` | both absent: `None` | one without the other, not text, an unknown cause |

**The edge in the sync crate.** `RecordDocument` (`records.rs`) asks a
note document for its check; `apply.rs` `import` and `fork.rs`
`behind_horizon` hold a note that fails it (V2, V3). The sync crate
names no field (ADR-0023's 2026-10-09 entry); fork's rank and copy go
through the document crate's types and `mark_as_copy(document,
CopyOrigin, Rank)`.

**The core** writes field writes where it wrote `MetaKey`s, reads
fields where it read the map, loses every unranked branch, and
`rank_above_every_note` returns a `Rank`. The account's public
`set_note_meta` becomes a typed field write (name the executor's); it
stays off the binding. The facade checks the colour's length before
its write (V6).

**Records.** The executor drafts, in the same change:

```yaml
ADR-0039: a dated entry in "## Revisions" and the date in revised:.
          It states the target: a note has no meta concept; "meta" is
          how the document stores its last-writer-wins registers; each
          register is a field with one type and one rule (the table
          above); a pulled note that breaks a rule is held (ADR-0024),
          colour excepted (ADR-0033 r5). If the entry needs a claim to
          cite, a rationale entry of kind preference, owner user, for
          the maintainer's 2026-10-03 call (T112's "Settled with the
          maintainer"). The "## The model" block (:270-294): the meta
          row becomes the typed fields, copy_of and copy_cause among
          them; its updated_at sentence is U023's and stays
ADR-0015: built_note loses "'Every note has a rank' is not built
          either: ... (T112)"; the rest of built_note, the body and
          the revisions stay
ADR-0040: V12
ADR-0033: not touched
```

No sentence in a record says what the code did before, or names a
task's progress. `50-result.md` names the three records for the
maintainer to read at the accept.

Rejected on the way:

- A `Fields` struct on `Note`: the maintainer's "no meta concept".
- A `Colour` type in the core: RFC025 e; T122 holds the colour rules.
- Moving `created_at` and `rank` into the first commit of
  `LoroDocument::new`: they would land before the undo stack exists,
  an undo change not proven harmless; V10 keeps today's two commits.
- `loro` as a dev-dependency of keepclone-sync: V4.

## Files to Modify

```yaml
keepclone-document:
  src/model.rs:            Note's fields; CopyOrigin, CopyCause, the
                           field write, BrokenNote; MetaKey/MetaValue out
  src/rank.rs:             Rank
  src/document.rs:         typed reads, the field write, the check
  src/loro/document.rs:    the trait impl over the private registers;
                           new(peer, at, rank) (V10)
  src/loro/<registers>.rs: new: MetaKey, MetaValue, names, conversion,
                           the per-field unit tests (V4)
  src/loro/mod.rs:         the module
  src/copy.rs:             mark_as_copy(document, CopyOrigin, Rank)
  src/editor.rs, editor/text.rs, editor/checklist.rs, editor/content.rs:
                           field writes; typed skips (V1)
  src/session.rs:          note() -> Result; field writes
  src/lib.rs:              exports
  tests/*, tests/support/mod.rs, the fixtures under
  tests/hide_untick_paste_in_one_read/, examples/state_size.rs
keepclone-sync:
  src/records.rs:          the check on a note document
  src/apply.rs:            the hold after import (V3)
  src/fork.rs:             the check on the reset; Rank; CopyOrigin
  src/checked.rs:          note_meta -> typed reads
  src/note_index.rs, src/engine.rs, src/changed_records.rs: test notes
  tests/holds.rs:          the hold claims (V4)
  tests/*:                 notes made with new(peer, at, rank)
keepclone-core:
  src/lib.rs:              root re-exports; new types via document_api
  src/account/notes.rs:    NoteOperation, NoteWrite, create_note,
                           note_meta, set_note_meta, Placing without the
                           unplaced run and Neighbour::Unplaced,
                           rank_above_every_note -> Result<Rank>
  src/account/copies.rs, src/account/attachments.rs
  src/application.rs:      typed writes; the colour limit (V6)
  src/application/notes.rs, views.rs, cards.rs, editor.rs, rows.rs,
  view_log.rs
  tests/*:                 the churn; the B085/B188 unranked tests and
                           helpers (unplaced_notes, application.rs:1596)
                           go; application_checked.rs's "beside a note
                           nobody placed" count goes
playground/src/lib.rs:     seed through new(peer, at, rank); fields in
                           place of meta_json's map
docs:                      Task Checklist step 6
```

## Task Checklist

1. Check the assumptions below against the tree.
2. **Baseline first, on the unchanged tree**: capture what each write
   path stores (create_note; pin, archive, colour set and clear; trash
   and restore, stored and open; a move between ranked notes and
   between twins; show and hide checkboxes; both copy causes; keep the
   copy's content), in a form a test compares after the change.
   `LoroDocument::operations_since` spells operations; since T109 the
   bytes are stable too (`tests/same_bytes.rs`).
3. Document crate: types, the private register module, the trait, the
   adapter, editor, session, copy, content; its tests green.
4. Sync crate: the check, the two holds, fork's rank and marks,
   `checked.rs`; its tests green.
5. Core: account, application, views, the colour limit; the unranked
   branches and their tests go; its tests green.
6. Docs, in the same change:
   - the three records (Implementation Strategy, "Records")
   - `core/doc/architecture/document.md`: the CD block (`:21-38`),
     "The model, as built" (`:50-70`), the register paragraphs
     (`:112-121`), "How a note sits in Loro" (`:149-165`, the
     register names), "Title, registers, sets" (`:1304-1344`, and V1's
     skip), "What the sync crate reads of a note" (`:1346-1377`,
     `mark_as_copy` at `:1362`)
   - `core/doc/architecture/application-api.md`: `:160-167`
     (SetArchived(false) under V1; SetColour's 64-byte limit and its
     `Internal`); the paragraph on a note nobody placed (`:195-217`)
     goes. Its sentence "A placement counts as an edit, for the run as
     for re-ranked twins" (`:212-214`) keeps its twins half, moved
     into the twins paragraph (`:171-193`), for U023 to rewrite;
     `:473` and `:2432` rename; `:533` loses "(a note with no rank
     leads)"; `:3404-3410` counts two MoveNote paths, not three
   - the rename: `core/doc/architecture/sync.md:1088, 1152, 1167,
     1200`; `doc/architecture/records.md:12`;
     `doc/architecture/sync-loop.md:305, 335`;
     `keepclone-core/src/application/rows.rs:101`; `copy.rs`'s docs
   - `core/doc/slices/document/document.md:7`,
     `core/doc/slices/application/application.md:130`,
     `core/doc/slices/sync/sync.md:72`
   - `doc/toolbox.md:236-264`: the second `awk` line and the sentence
     after it name what can still be named in the sync crate once the
     compiler forbids `MetaKey` there, and what the facade's reads are
     called now
7. Before the result: the grep for `forked_from` (the criterion), the
   gates, and `50-result.md` naming the three records.

## Claims the tests must prove

- Each write path in step 2 stores what it stored at `89a03e26`,
  except: the copy's registers are spelled `copy_of` / `copy_cause`;
  and under V1 a flag write the note already reads as (absent read as
  `false`) writes nothing. A test names each difference.
- The fixtures under `tests/hide_untick_paste_in_one_read/` change
  only in how a register write is spelled, never in which calls are
  made or their order.
- Per field, at the adapter, every row of the rules table: each broken
  case is broken, each absent case reads as the table says, and a
  broken read names the field and carries no value.
- Any colour text reads back verbatim, a non-hex one and one over 64
  bytes included, and `write_content` from such a copy stores the same
  string.
- A colour write from the shell over 64 bytes, through `SetColour` and
  through `ActOnNotes`, is refused with `Internal` and writes nothing;
  one of exactly 64 bytes is stored.
- An unpin of a note that reads unpinned writes nothing and leaves its
  edited time; a pin of it moves the edited time (V1).
- A pulled row that leaves a note broken is held as
  `malformed-payload`; the stored note reads as before; a later row of
  that note is held behind it.
- A broken checkpoint of a note behind the horizon is held and makes
  no copy.
- `create_note` and both copy causes yield a note that reads, ranked
  above every note.
- A `note_index` entry without a required field is a miss and is
  decoded again, never a note read with a default.
- The manual order over ranked notes is the order it was (the existing
  order tests, unchanged in what they assert).
- No test writes a broken register through a public API; raw registers
  appear only in `src/loro/`'s unit tests.

## Boundaries

- `application/messages.rs` (its doc comments too), `core/bindings/**`,
  `mobile/**`, `frontend/**`: untouched.
- ADR-0033 and P001: untouched; they are T122's. No `#RRGGBB` check and
  no colour type anywhere in the core.
- The 64-byte limit lives only at the facade's colour command; the
  document's write, `write_content`, the copies and a pull store any
  length.
- U023's: how a rank write is stamped and whether it is an undo step
  (`Placing::write_rank`, `account/notes.rs:1310-1336`, keeps
  `stamp_commits_at` and the session path); `updated_at` and
  `Document::updated_at` (V9); a `MoveNote` naming neither neighbour
  (`rank_of` with two `End`s minting `"n"`). Keep every note rank write
  in `write_rank`, so U023 changes one place, and leave the field
  write open to a field U023 may add.
- T109's: `loro/body.rs`'s map value order; `tests/same_bytes.rs`
  stays green.
- Checklist line ranks (`editor/ranks.rs`, `rank_between(&str)`, the
  line placement): ADR-0015's rule is for notes only.
- The trash stamp before a keystroke is still read without building
  the note (`account/notes.rs:366-389`'s claim).
- `create_note`'s two commits and `mark_as_copy`'s order (`copy_of`,
  `copy_cause`, `rank`, one commit): unchanged in sequence (V10).
- No migration step, no `#[serde(default)]` on `Note`, and the trap at
  `storage.md:444` keeps its text (V8).
- No new `error_types` string, no new `CoreEvent::Logged` line (V2).
- No `loro` in keepclone-sync's manifest or source (V4).
- Account records (`MapRecord`): untouched.
- The notice row's cause strings: unchanged (V14).
- Dated ADR revision entries and dated design notes: not edited for
  the rename (V13).

## What the next tasks get

```yaml
U023: a required Rank on every note, no unranked branch left; every
      note rank write in Placing::write_rank; the field write open to a
      stored edited time; the twins half of application-api.md's
      "a placement counts as an edit" sentence, in the twins paragraph
T122: Note.colour, Card.colour and the editor's colour are still
      Option<String>, verbatim; the core parses no colour; the 64-byte
      check sits at the facade's SetColour, where T122's reader lands
```

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
# the three awk lines of "awk … core/crates/keepclone-sync/src/*.rs"
cd core && cargo build -p keepclone-flutter
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd core && wasm-pack test --node crates/keepclone-document --test text_changes
(cd core && wasm-pack build playground --release --target web --out-dir www/pkg)
python3 -m http.server 8765 --bind 127.0.0.1 --directory core/playground/www
node core/playground/driver/scenarios.mjs http://127.0.0.1:8765/
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
```

The live line runs against a backend of one's own
(`backend/README.md`), never the machine-wide stack.

Assumptions about the tree, to check before the first edit:

- `MetaKey::` / `MetaValue::` appear outside tests only in the files
  the Analysis counts, in the playground, and nowhere under
  `core/bindings/` or `mobile/`.
- No pulled note document is stored except through `apply.rs`
  `import` (`:570-640`) and `fork.rs` `behind_horizon` (`:58-95`);
  `fetch.rs`, `rebuild.rs`, `compact.rs` and `seal.rs` store flags,
  account records or this device's own documents.
- A retry of a held row (`apply.rs` `retry_quarantine`, `:324`) goes
  back through `import`, so the check runs again on a retry.
- Every note this core writes has `created_at` and a valid rank:
  `create_note` writes both; a copy inherits `created_at` from the
  document it is made of and gets a rank in `mark_as_copy`.
- Loro applies a change only once its dependencies are in, so a
  partly applied note always holds its creating commit.
- `rank_between(None, Some(r))` refuses no `r` a `Rank` can hold.
- `NoteOperation::SetMeta` is built only in
  `keepclone-core/tests/support/two_devices.rs:531` and
  `tests/live_convergence.rs:167`, and matched in
  `application/view_log.rs:404`.
- The generator's `rust_input` is `crate::api,
  keepclone-core::application::messages`; nothing it reads names a
  type this task changes.
- A shell sends only `#RRGGBB` or `None` as a colour
  (`mobile/lib/notes/colour/note_palette.dart`), and words
  `malformed-payload` (`mobile/lib/sync/sync_words.dart:335, 354`).
- No existing test asserts that an unpin of a never-pinned note moves
  its edited time.

## Risks

- **Test churn hides a regression.** Hundreds of `.note()` calls, and
  every sync or core test that pulls a note made with today's
  `LoroDocument::new`, fail once the edge holds notes without
  `created_at` and a rank. Shows as: a test edited to pass where its
  assertion changed. Keep each assertion; change only how the note is
  made (V10).
- **A skip changes what is stored.** V1 changes one case on purpose;
  any other skip that moves changes stored operations and the edited
  time. Shows as: the baseline claim failing on a path V1 does not
  name.
- **The edge check on a partial import.** A row applied while part of
  the note's history waits could read as broken if a change applied
  without the creating commit. Shows as: a hold of a note that later
  reads whole.
- **A bare name at the core's root** colliding with a `messages.rs`
  type once new types are exported. Shows as: `tests/root_names.rs`
  failing. Reach them through `document_api`.
- **The playground** reading a session over a seed with no rank or
  creation date. Shows as: the scenarios driver logging an error.
- **Other tasks in the same files.** B240, B239 and B237 are ready and
  touch `document.rs`, `session.rs`, `account/notes.rs`, `apply.rs`
  and `document.md`. Shows as: a conflict on rebase; take theirs and
  redo the field changes over it.
- **Size.** About 45 source files and most test files of three crates.
  Shows as: one phase dragging; each phase ends green, so the work can
  stop between phases.
