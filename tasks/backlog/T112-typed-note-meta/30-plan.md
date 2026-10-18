# Plan: T112, typed note fields

Prepared 2026-10-18 under the v2.1 lead, against `agent1` at
`d1cc4349` (level with `main`). No maintainer in the session: every
open choice is a default below, open to veto.

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | Stored register names stay as they are, `forked_from` included; the model's field is `copy: Option<CopyOrigin>` | v2.1 admits no change to what is stored; the description's rename to `copy_of` would change every copy's bytes | rename, and accept that copies store other bytes than at `d1cc4349` |
| V2 | `write_content` (keep the copy's content) compares typed values: a field the note already reads as the copy writes nothing; a flag that differs is written as the copy reads it, `false` as a clear | the typed `Note` no longer says whether `false` was stored or absent. This is the one write whose stored operations can differ from `d1cc4349` (table below); what the note reads is the same | keep the stored form exact with an opaque "content registers" value the Loro adapter reads from the copy's document and writes raw; more code for a difference nobody reads |
| V3 | The hold uses the existing `malformed-payload` reason; no new error type string, no new `CoreEvent::Logged` line. The quarantine ledger (record id, seq, reason, never the payload) is the "logged as an error" | no shell or `messages.rs` change; ADR-0024 §8-9 already make a hold observable and sanitized | a reason of its own (`broken-note`), and a log line per hold; both reach the shell's words |
| V4 | Where the hold is raised: after a pulled row is imported and before the row is stored (`apply.rs` `import`), and on the reset of a note behind the horizon (`fork.rs` `behind_horizon`), before any copy is made | these are the only two places a pulled note document is stored | a check on every read; costs a whole-note read per row and still has to refuse at the store |
| V5 | The broken-note test document is built with `loro` as a dev-dependency of `keepclone-sync` (`=1.16.0`, the document crate's pin), in `keepclone-sync/tests/support/broken_note.rs`; the per-field rules are unit tests inside the Loro adapter | no new public surface in any crate; the crate is already in the graph at that version, so nothing new is compiled | a `test-support` cargo feature on `keepclone-document` |
| V6 | A colour register holding a value that is not text reads as `Colour::Default` and is never held | it reads as no colour today; ADR-0033 r5 says colour never holds a record | read it as `Unreadable` of some spelling of the value; that is not "verbatim" |
| V7 | `Colour::Hex` accepts `#RRGGBB` in any case and keeps the string as stored; a non-hex string a shell sends is stored verbatim as `Unreadable`, not refused | the same bytes, and ADR-0033's table reads hex "in any case" | refuse a non-hex `SetColour`; a behaviour change |
| V8 | `CopyOrigin.of` is a `String`, not a `NoteId` type; no format check | no `NoteId` type exists anywhere in the core; one used here alone would be a second name for a record id | a `NoteId` newtype across the core (its own task) |
| V9 | No migration step empties `note_index`; `Note` gets no `#[serde(default)]` on any field | the maintainer's "no data" point: devices wipe; and with required fields an entry of the old shape fails to parse, which the index already treats as a miss | the step `storage.md` asks for on a shape change ("A derived table is invalidated by the database") |
| V10 | `updated_at` stays derived and `Option`, exactly as today | U023 decides how the edited time is kept; a stored edited time, if it chooses one, is a field it adds | type it here |
| V11 | ADR-0033 gets a dated revision in the same pass: the core's `Colour` keeps the raw string, so its rejected alternative "A NoteColour value type parsed at the data boundary" no longer costs what it was rejected for; r5 unchanged | 00-RULES "never change a record in isolation": the task builds what ADR-0033 rejected | leave ADR-0033 as it is and name it only in ADR-0039's revision |
| V12 | One constructor, `LoroDocument::new_note(peer, at, rank)` (name the executor's), makes a note exactly as `create_note` does today; `create_note`, the playground seed and every test that needs a readable note use it | one creation path; the same calls in the same order, so the same bytes | each caller writes `created_at` and `rank` itself |

## Signal for the lead

**Lead, 2026-10-18:** the same-bytes rule was the lead's own addition to
the preparer's brief, not the milestone's; nothing has shipped. It is
withdrawn: V1 follows the maintainer's line (the registers are renamed
`copy_of` and `copy_cause`), and V2's exactness question falls with it
(typed comparison is fine). The decision-record revisions (V11,
ADR-0039, ADR-0015) are RFC025's, which blocks this task.

- **V1 overrides a line the maintainer settled** ("stored as two
  registers renamed copy_of and copy_cause"). The milestone's
  same-bytes rule and that line cannot both hold.
- **V2 is the one place the same-bytes claim does not hold exactly.**
  Exact preservation is possible (the other way in V2) but adds a
  type that exists only to keep a stored form nobody reads.

**RFC025, accepted e (2026-10-18).** What changes in this plan; the
re-preparation folds it into the rows and steps below:

```yaml
colour:   Option<String>, no Colour type; the core does not check
          #RRGGBB. V7 goes: any text a shell sends is stored verbatim,
          except a write longer than 64 bytes, refused with a failure
          the shell already words. V6 stands (not text reads absent).
          The claim "a non-hex colour reads Unreadable" becomes "any
          colour text reads back verbatim"
V1:       the rename is made: copy_of and copy_cause; the "stored
          names unchanged" boundary and the same-bytes claims go
V11:      goes; ADR-0033 does not change
step 7:   ADR-0039 and ADR-0015 as listed; ADR-0040's body (it names
          forked_from) joins; ADR-0033 leaves. The rename also
          reaches doc/architecture/records.md, sync-loop.md,
          core/doc/architecture/sync.md, application-api.md and the
          doc comment at keepclone-core/src/application/rows.rs:101
          (RFC025's first engineering review has the lines); a grep
          for forked_from before the result
later:    the colour rules move to the core in a task of their own;
          nothing here prepares for it
```

## Does it reach the binding

No. `core/crates/keepclone-core/src/application/messages.rs` does not
change: the shell sees `pinned: bool`, `archived: bool`,
`colour: Option<String>` (`messages.rs:64-74`, `:703-710`,
`:1406-1414`, `:2000-2011`) and no rank. Nothing under
`core/bindings/flutter/` names `MetaKey`, `MetaValue`, `set_note_meta`
or `NoteOperation`. No regeneration, no core slot.

## Analysis

What the code does today, at `d1cc4349`:

```yaml
keepclone-document:
  src/model.rs:629-696     MetaKey (9 keys, name() = stored name),
                           MetaValue Bool | Integer | Text
  src/model.rs:720-733     Note.meta: BTreeMap<MetaKey, MetaValue>;
                           Serialize/Deserialize for the note index
  src/model.rs:753-777     shows_checkboxes(), rank() off the map
  src/document.rs:141      trait Document: meta(key) -> Option<MetaValue>
  src/document.rs:151-165  note(): every key read, absent ones left out
  src/document.rs:177-190  is_trashed(), rank()
  src/document.rs:206-219  set_meta(key, value), remove_meta(key)
  src/loro/document.rs:26  META = "meta", the Loro map
  src/loro/document.rs:394-400, 443-455, 507-519
                           the raw value conversion; any Loro value but
                           Bool, I64, String reads as None
  src/copy.rs:19-35        mark_as_copy: forked_from, copy_cause, rank
                           when Some, one commit, raw trait calls
  src/editor/text.rs:443-466  set_meta skips a value already stored,
                           clear_meta skips an absent key (raw compare)
  src/editor/text.rs:527-540  write_trash_stamp, the same raw compare
  src/editor/content.rs:41-47, 218-235  write_content copies the four
                           content registers raw: absent -> remove
  src/editor/checklist.rs:34, 127  show_checkboxes Bool(true)/(false)
  src/editor.rs:224-226    Body::shows_checkboxes
  src/session.rs:82, 398-407, 463-469  note(), set_meta, clear_meta,
                           write_trash_stamp
  src/rank.rs              rank_between(&str) -> String; also the
                           checklist lines' ranks (editor/ranks.rs)
keepclone-sync:
  src/checked.rs:171-176   note_meta(note_id, key)
  src/fork.rs:45-50        cause strings "horizon", "deleted_elsewhere"
  src/fork.rs:186-187, 286-306  rank_above_every_note ... .ok():
                           a refused lowest leaves the copy's own rank
  src/apply.rs:570-640     import: the merged document is stored
                           without being read
  src/fork.rs:65-93        behind_horizon: the reset is stored unread
  src/note_index.rs        Note as JSON per closed note
keepclone-core:
  src/lib.rs:89-92         MetaKey, MetaValue re-exported at the root
  src/account/notes.rs:125-129, 198   NoteOperation::SetMeta
  src/account/notes.rs:213-258        NoteWrite::Meta
  src/account/notes.rs:273-285        create_note: new(), created_at,
                           rank if Some, one commit
  src/account/notes.rs:380-389        note_meta: one register without
                           building the note (the trash stamp before
                           every keystroke)
  src/account/notes.rs:770-777        set_note_meta
  src/account/notes.rs:1119-1192      move_between, place_among_unplaced,
                           unplaced_run: B085's run
  src/account/notes.rs:1332-1375      rank_of, Neighbour::Unplaced
  src/account/notes.rs:1417-1438      rank_above_every_note ... .ok(),
                           rank_in
  src/application.rs:559-583          SetPinned/SetArchived/SetColour/
                           Restore as MetaKey writes
  src/application/notes.rs:47-51, 69-70, 104-105
  src/application/views.rs:230-248    Standing, rank: Option<String>
  src/application/views.rs:320-322    Axis::Rank(Option<String>): a note
                           with no rank stands first
  src/application/views.rs:337-338    created_at read with unwrap_or(0)
  src/application/views.rs:399-414    flag, integer, text helpers
  src/application/cards.rs:42, src/application/editor.rs:1025  colour
  src/application/rows.rs:175, src/account/attachments.rs:762,
  src/account/copies.rs:163, 215-219, 360  the trash stamp
core/playground/src/lib.rs:100-113, 131  meta_json; a seed with no
                           created_at and no rank
```

**Why `rank_between(None, lowest)` cannot fail once every rank is
valid.** `rank.rs`: with `previous` `None`, `require_ascending` passes;
`require_insertable(next)` refuses only a rank outside `a`-`z` or
ending in `a`, which a `Rank` cannot hold. So the two `.ok()`s that
swallow a refusal (`account/notes.rs:1428`, `fork.rs:305`) go, and the
error, now unreachable, propagates.

### What is stored, before and after

The claim the milestone needs: for each write a person or a pass
makes, the operations stored are the ones stored at `d1cc4349`.

| Path | Stored at `d1cc4349` | After |
|---|---|---|
| `create_note` | `new()`'s body commit; then `created_at` I64, `rank` Str (only when the lowest rank was mintable-below: always, for notes this core wrote), one commit | same calls, same order (V12) |
| SetPinned / SetArchived (stored or open) | `Bool(b)`, skipped when the raw stored value is `Bool(b)` | same: the skip compares the stored form, inside the adapter |
| SetColour `Some(s)` / `None` | `Str(s)` verbatim / key removed; skipped when equal / absent | same (V7) |
| Trash / Restore / the copy trashed | `trashed_at` I64 / removed; outside undo through a session | same |
| MoveNote (ranked neighbours, twins) | `rank` Str | same |
| MoveNote beside an unranked note | B085's run | unreachable: no note lacks a rank |
| Show / hide checkboxes | `show_checkboxes` `Bool(true)` / `Bool(false)` | same |
| A copy behind the horizon / of a note deleted elsewhere | `forked_from`, `copy_cause`, `rank`, one commit | same names, same order (V1) |
| Keep the copy's content | per content register, raw: absent -> remove, value -> set, equal raw -> nothing | typed (V2): differs only (a) where the note is pinned/archived/shows checkboxes and the copy stored `false` (today `false`, after a clear), and (b) where the two store one reading in two forms, absent and `false` (today a write, after none; if nothing else differs, no commit and the edited time does not move) |
| A device-local notice row's cause | `"horizon"` / `"deleted_elsewhere"` | same strings |

The device's `note_index` JSON changes shape (V9); it is derived,
local and never synced.

## Implementation Strategy

**The edge is the Loro adapter.** `MetaKey`, `MetaValue` and the
stored names move into a private module of `src/loro/` (`pub(super)`
at most). The adapter converts the map into typed fields when it is
read and a typed write into the map entry it stores. Nothing outside
`src/loro/` names a register.

**The trait speaks fields.** `Document` loses `meta`, `set_meta` and
`remove_meta`, and gains:

```yaml
reads:   one typed read per field, each Result<_, BrokenNote>, so a
         hot path reads one field without building the note (the
         trash stamp before a keystroke, the rank of a neighbour);
         note() assembles them; a check that reads every field and no
         body, for the edge
writes:  write_field(FieldWrite) always writes, as set_meta does today
         (copy.rs needs that); holds(&FieldWrite) says whether the
         stored form is already what that write stores, comparing as
         today's meta() reads (Bool, I64, String; anything else as
         absent), so every editor skip is today's skip
```

`FieldWrite`: `SetPinned(bool)`, `SetArchived(bool)`,
`SetColour(Colour)`, `SetRank(Rank)`, `SetCreatedAt(Timestamp)`,
`SetTrashedAt(Option<Timestamp>)`, `SetShowCheckboxes(bool)`,
`SetCopy(CopyOrigin)` (writes `forked_from` then `copy_cause`).
`Colour::Default` and `SetTrashedAt(None)` store a removal. Names
other than these are the executor's.

`BrokenNote` names the field and the rule, never the value
(ADR-0024 §9); it reaches the sync crate as a `DocumentError` variant
or beside it, the executor's choice, so a local read of a broken note
is the `LocalDocument` fault it already is (`sync/src/error.rs:20-22`).

**The model.** `Note` loses `meta` and gains `pinned`, `archived`,
`show_checkboxes: bool`, `colour: Colour`, `rank: Rank`,
`created_at: Timestamp`, `trashed_at: Option<Timestamp>`,
`copy: Option<CopyOrigin>`. `Rank` lives in `rank.rs`: made only by
`rank_between`-backed constructors and a check of a stored value, its
`Deserialize` going through that check, ordered as its string is.
`rank_between(&str)` stays for checklist lines.

**The rules per field** are the description's "the fields" block,
with V6-V8.

**The edge in the sync crate.** `RecordDocument` (`records.rs`) asks
the note document its check; `apply.rs` `import` and `fork.rs`
`behind_horizon` hold a note that fails it (V3, V4). The sync crate
names no field (ADR-0023's 2026-10-09 entry).

**The core** writes `FieldWrite`s where it wrote `MetaKey`s, reads
fields where it read the map, and loses every unranked branch.

Rejected on the way:

- A `Fields` struct on `Note`: the maintainer's "no meta concept".
- A typed `holds` that compares typed values: an unpin of a note never
  pinned would write nothing where it writes `false` today, so the Last
  edited sort would change.
- Moving `created_at` and `rank` into `LoroDocument::new`: the new
  note's register commit would then precede the undo stack, an undo
  change not proven harmless; V12 keeps today's sequence.

## Files to Modify

```yaml
keepclone-document:
  src/model.rs:            Note's fields; Colour, CopyOrigin, CopyCause,
                           FieldWrite, BrokenNote; MetaKey/MetaValue out
  src/rank.rs:             Rank
  src/document.rs:         typed reads, write_field, holds, the check
  src/loro/document.rs:    the trait impl over the private registers
  src/loro/<registers>.rs: new: MetaKey, MetaValue, names, conversion,
                           the per-field unit tests
  src/loro/mod.rs:         the module
  src/copy.rs:             mark_as_copy(document, CopyOrigin, Rank)
  src/editor.rs, editor/text.rs, editor/checklist.rs, editor/content.rs:
                           field writes; skips through holds
  src/session.rs:          note() -> Result; field writes
  src/lib.rs:              exports
  tests/*, tests/support/mod.rs, examples/state_size.rs: the churn
keepclone-sync:
  src/records.rs:          the check on a note document
  src/apply.rs:            the hold after import
  src/fork.rs:             the check on the reset; Rank; CopyOrigin;
                           cause strings from CopyCause
  src/checked.rs:          note_meta -> typed reads
  src/note_index.rs, src/engine.rs, src/changed_records.rs: tests
  Cargo.toml:              loro dev-dependency (V5)
  tests/support/broken_note.rs: new (V5)
  tests/holds.rs:          the hold claims
  tests/*:                 notes made readable (V12)
keepclone-core:
  src/lib.rs:              re-exports (root_names.rs must stay green)
  src/account/notes.rs:    NoteOperation, NoteWrite, create_note,
                           note_meta, set_note_meta, Placing, the
                           unranked run and Neighbour::Unplaced gone,
                           rank_above_every_note -> Result<Rank>
  src/account/copies.rs, src/account/attachments.rs
  src/application.rs, application/notes.rs, views.rs, cards.rs,
  editor.rs, rows.rs, view_log.rs
  tests/*:                 the churn; B085/B188 unranked tests go
playground/src/lib.rs:     seed via V12; the fields in place of meta
docs:                      see Checklist step 7
```

## Task Checklist

1. **Baseline first, on the unchanged tree**: capture what every row
   of the table above stores, in a form a test compares after the
   change. Bytes of a note with line attributes differ run to run
   (T109; do not take it); the spelled operations do not
   (`LoroDocument::operations_since`).
2. Document crate: types, the private register module, the trait,
   the adapter, editor, session, copy, content; its tests green.
3. Sync crate: the check, the two holds, fork's rank and marks,
   `checked.rs`; its tests green.
4. Core: account, application, views; the unranked branches and
   their tests go; its tests green.
5. Playground: the seed and the JSON; the scenarios still pass.
6. The claims below, each test seen to fail against a deliberately
   wrong rule before it is kept.
7. Docs, in the same pass:
   - ADR-0039: a dated revision (the typed note; "meta" only as the
     storage of the registers; the rule per field; the one rule for a
     broken note, V1 stored names) and its `## The model` block
     (`:270-280`)
   - ADR-0015: `built_note` loses the "Every note has a rank" part
   - ADR-0033: V11
   - `core/doc/architecture/document.md`: the CD block (`:21-38`),
     "The model, as built" (`:50-70`), the register paragraphs
     (`:112-121`), "Title, registers, sets" (`:1153-1190`), "What the
     sync crate reads of a note" (`:1195-1226`)
   - `core/doc/architecture/application-api.md:195-217`, the paragraph
     on a note nobody placed, goes. Its sentence "A placement counts as
     an edit, for the run as for re-ranked twins" (`:212-214`) keeps
     its twins half, moved into the twins paragraph (`:171-193`), for
     U023 to rewrite; the twins' undo sentence (`:183-185`) stays
   - `core/doc/slices/document/document.md:7`,
     `core/doc/slices/application/application.md:130`,
     `core/doc/slices/sync/sync.md:72`
   - `doc/toolbox.md:236-264`: the second `awk` line and the sentence
     after it name what can still be named once the compiler forbids
     `MetaKey` in the sync crate

## Claims the tests must prove

- Each row of the table stores what it stored at `d1cc4349`; V2's two
  cases are the only difference, and a test names them.
- An unpin of a note never pinned still writes `false` and moves its
  edited time; a pin already held writes nothing.
- Per field, at the adapter: an absent flag reads `false`; a flag of
  another type is broken; a non-hex colour reads `Unreadable` with
  its string, is never broken and a `write_content` from it stores the
  same string; rank absent, empty, outside `a`-`z` or ending in `a`
  is broken; `created_at` absent or not an integer is broken;
  `trashed_at` not an integer is broken; a copy mark without its pair
  or with an unknown cause is broken. A broken read names the field
  and carries no value.
- A pulled row that leaves a note broken is held as
  `malformed-payload`; the stored note reads as before; a later row of
  that note is held behind it.
- A broken checkpoint for a note behind the horizon is held and makes
  no copy.
- `create_note` and both copy causes yield a note that reads, ranked
  above every note.
- A `note_index` entry without a required field is a miss, never a
  note read with a default.
- The manual order over ranked notes is the order it was (the
  existing order tests, unchanged in what they assert).
- No test writes a broken register through the core's public API; the
  only raw document is V5's.

## Boundaries

- `application/messages.rs`, `core/bindings/**`, `mobile/**`,
  `frontend/**`: untouched.
- Stored names, the order of writes in `create_note` and
  `mark_as_copy`, and the commits they make: unchanged (V1, V12).
- U023's: how a rank write is stamped and whether it is an undo step
  (`Placing::write_rank`, `account/notes.rs:1301-1326`, keeps
  `stamp_commits_at` and `on_session`); `updated_at` and
  `Document::updated_at` (V10); a MoveNote naming neither neighbour
  (`rank_of` with two `End`s minting `"n"`). Keep rank writes in that
  one function so U023 changes one place, and leave `FieldWrite` open
  to a field U023 may add.
- T109's: `loro/body.rs` and its `HashMap`s.
- Checklist line ranks (`editor/ranks.rs`, `rank_between(&str)`):
  ADR-0015's rule is for notes only.
- The trash stamp before a keystroke is still read without building
  the note (`account/notes.rs:366-389`'s claim).
- No migration step, no `#[serde(default)]` on `Note` (V9).
- No new `error_types` string, no new `CoreEvent::Logged` (V3).
- Account records (`MapRecord`): untouched.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
# the three awk lines of "awk … core/crates/keepclone-sync/src/*.rs"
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
  the Analysis lists, and in no file under `core/bindings/`.
- No pulled note document is stored except through `apply.rs`
  `import` (`:570-640`) and `fork.rs` `behind_horizon` (`:58-95`);
  `fetch.rs`, `rebuild.rs`, `compact.rs` and `seal.rs` store flags,
  account records or this device's own documents.
- Every note this core writes has `created_at` and a valid `rank`:
  `create_note` writes both; a copy inherits `created_at` from the
  document it is made of and gets a rank in `mark_as_copy`.
- `NoteOperation::SetMeta` is built only in `keepclone-core` tests
  (`tests/support/two_devices.rs:531`, `tests/live_convergence.rs:167`)
  and named in `application/view_log.rs:404`.
- The shell's words already cover `malformed-payload`
  (`mobile/lib/sync/sync_words.dart:354`).
- `rank_between(None, Some(r))` refuses no `r` a `Rank` can hold
  (Analysis).

## Risks

- **Test churn hides a regression.** Hundreds of `.note()` calls and
  every sync or core test that pulls a note made with
  `LoroDocument::new` start failing once the edge holds notes without
  `created_at` and `rank`. Shows as: a test edited to pass where its
  assertion changed. Keep each test's assertion; change only how its
  note is made (V12).
- **A raw compare lost.** Any skip moved from the stored form to the
  typed value changes stored operations and the edited time. Shows
  as: the baseline claim failing on a row other than V2's.
- **The edge check on a partial import.** A row applied while part of
  the note's history waits could read as broken if a change could
  apply without the creation change it builds on. Loro applies a
  change only once its dependencies are in, and every note change
  builds on the creation commit, so this should not occur; a hold of
  a note that later reads whole would show it.
- **A bare name at the core's root** colliding with a `messages.rs`
  type once new types are re-exported there. Shows as:
  `tests/root_names.rs` failing. Reach them through `document_api`.
- **The playground** reads a session over a seed with no rank or
  creation date. Shows as: the scenarios driver logging an error.
- **Size.** The diff touches about 45 source files and most test
  files of three crates. Shows as: one phase dragging past the
  others; each phase ends green, so the work can stop between phases.
