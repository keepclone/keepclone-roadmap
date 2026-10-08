# T115 — plan

Prepared 2026-10-09 against main c26b89cd (f9a6ec26 plus D030's
ADR-0013 edit; `core/` identical), under a lead. Read from the code;
nothing was built or run. A refactor: nothing a person sees, nothing on
the wire, no schema step. The net is the existing tests, unchanged.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **The facade's pass-through reads keep the document crate's types**: `CheckedWrite::note -> Option<Note>`, `note_meta(key: MetaKey) -> Option<Option<MetaValue>>`, `notes()`, `HeldNote { note: Option<Note> }`, and `Document::note()` called to fill the index. Sync hands these values on and reads nothing in them. AC1 is worded so (`10-description.md`). | `tests/checked_write.rs` calls `checked.note(..)` and `checked.note_meta(.., MetaKey::TrashedAt)`; `note_index.rs`'s test module calls `write_entry(db, id, &Note)`. The maintainer's rule is that no test changes, so the literal "no `Note` type" cannot hold. | The literal AC: move those reads into `keepclone-core`, which edits sync's tests (forbidden) and `account/notes.rs` (B187's). A later task, if the maintainer wants it. |
| V2 | **The gate is three greps over the crate's `src/`, each file cut at its first `#[cfg(test)]`** (every test module there is the file's tail: `blobs.rs`, `engine.rs`, `note_index.rs`, `pass.rs`). P1 kind strings `["'](note\|labels\|devices\|settings)["']`; P2 note registers and attachments `MetaKey::\|MetaValue::\|AttachmentRef\|rank_between\|\.attachments\b\|\.meta\.`; both skip `header.rs`. P3 a named variant `RecordType::(Note\|Labels\|Devices\|Settings)` skips `header.rs`, `records.rs` and `engine.rs`, the type-to-document mapping. One toolbox row. | AC1 asks for a toolbox row; the slice already holds its `loro` line by a grep (`core/doc/slices/sync/sync.md`), since `cairn arch check` reads manifests only. A draft of the three, run on today's tree, lists exactly the sites below. | A Rust test that reads the sources and fails `cargo test`: enforced on every run, but a test that greps code is new in this repository. |
| V3 | **`RecordType` gains, in `header.rs`**: `ALL`; `MANY` (the one type an account holds many of: a note) and `is_many()`; `absence_is_delete()`; `cuts()`; `forks()`; `compacts_to_horizon()`; `names_pictures()`; `NAMED_BY_SETTINGS` (labels, devices) and `adopted_id(&Settings) -> Option<String>`. One question each, each with its one-line reason (the reasons are the comments at the sites today). | One method per question keeps each call site reading as its reason, which is what AC2 asks. `MANY` is for the two SQL statements, which need a wire name rather than a predicate. | The RFC's four names only, with `cuts` written `!forks()` and `compact_due` as `forks()`: fewer names, but a site would read a reason it does not have. |
| V4 | **`RecordType` stays in `header.rs`.** | AC1 and ADR-0023's binds name it there; `keepclone_sync::RecordType` is the public path either way. | Its own module `record_type.rs`: `header.rs` would hold only the body's framing. |
| V5 | **`updated_at` is not a note field**: sync keeps reading `Note::updated_at` and `Document::updated_at()` for the download order. | Every record has it (`MapRecord::updated_at`); it says when, not what. Out of P2. | A `Note::updated_at()` accessor: the same knowledge behind a call. |
| V6 | **The document crate's new surface** (all exported from `lib.rs`, so the edge's `via` holds): `Document::attachment_hashes()`, `Document::is_trashed()`, `Document::rank()` (provided methods, `document.rs`); `Note::attachment_hashes()`, `Note::rank()` (`model.rs`); `rank_before_all(ranks)` (`rank.rs`); and a new module `copy.rs` with `mark_as_copy(document, of, cause, rank)` and `rewrite_attachments(document, readdress)`. | Each answers what a note contains or writes what a copy carries; when to fork, which cause, that the copy goes first, which pictures are sealed again and how stay in `fork.rs`. `copy.rs` and not `editor/`: the editor's functions are a shell's edits, skip unchanged values and finish an `Edit`; these must make today's exact calls. | One `fork_copy` function doing the whole copy: moves engine policy into the document crate, which the engineering review rejected (option D). |
| V7 | **`merge_into`'s labels-or-devices match** (`account_records.rs:154`) goes through `records.rs`'s `replay` (made `pub(crate)`) and a new `Edited::of_map(record_type, &MapRecord)` that `write_map` uses too. | AC3: both matches by name in that file. The two arms are `records::replay`'s arms already. | Only line 230, as the description's first draft named. |
| V8 | **`fork.rs:68` and `:205` take the type from the note being forked** (`arriving.record_type`, the note row's `record_type`), not a method. | They name the type of a record already in hand; no question is asked. | `RecordType::MANY` there: a class name where the record's own type is meant. |
| V9 | **ADR-0023's revision is a new dated entry at the top of `## Revisions`**; the 2026-09-16 entry stays as written and the new one says it replaces it. `revised:` gains the day the commit lands; `binds:` gains `header.rs`; a new claim `r6` (logical) carries the core's reading. Draft below. | B206 V7's precedent (a later entry, the earlier one not reworded); the engineering review asked for a replacement, which the new entry states. | Rewrite the 2026-09-16 entry in place: no stale sentence left, but a revision log rewritten. |
| V10 | **The other records that lean on the gateway are not edited** (ADR-0013, 0016, 0018, 0024 §6, 0026 §5, 0027 §3, 0030); the revision says once how their "gateway", "registry" and "routing seam" read in the core. ADR-0038 is held (H1). | `00-RULES.md`: their reasoning does not fail — resolution stays per class, the quarantine stays below the type dispatch — only the word for the owner changes. ADR-0027 holds preference claims, so an edit there is the maintainer's anyway. | Edit each in this commit: wide, and two of them are the maintainer's. |
| V11 | **New tests**: one in `keepclone-sync` (a test module in `header.rs`, or `tests/record_type.rs`) and one file in `keepclone-document/tests/` for the new functions. No existing test file is opened for writing. | The fold's own claims deserve a net beyond the end-to-end tests; adding is allowed, editing is not. | No new test: the sync suite covers the paths end to end. |

## Held for the maintainer

**H1 — ADR-0038's diagram says the core's sync has a gateway.** Its
box reads `sync: gateway, engine, outbox, rungs, quarantine, rejoin,
blobs` (`doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`:244).
The ADR-0023 revision this task writes says the core has no gateway.
ADR-0038 holds preference claims, so `00-RULES.md` makes any edit to
it the maintainer's, and RFC002 authorised ADR-0023 only.
**Recommendation:** drop `gateway, ` from that line in this task's
commit, with no Revisions entry: a word in a component list, not a
change of reasoning. **Until the maintainer answers, the executor does
not edit ADR-0038**; the ADR-0023 revision names the line instead.

## Analysis

Every site below is in `core/crates/keepclone-sync/src`, test modules
left out; the V2 draft gate lists exactly these.

```yaml
class_questions:
  apply.rs:513:  BehindCheckpoint: a note (or a blank record) is held,
                 an account record's row was written before its cut.
                 "only an account record cuts" -> !record_type.cuts()
  apply.rs:523:  BehindCut: a note forks (NoteBehindHorizon), an
                 account record rebuilds (RecordBehindCut) -> forks()
  apply.rs:606:  retire: compact_due only for a note's checkpoint
                 -> compacts_to_horizon()
  store.rs:286:  await_reread: UPDATE ... WHERE type = ?1 for notes;
                 "for an account record an absence is not a deletion"
                 -> one UPDATE per type in ALL with absence_is_delete()
  fork.rs:118:   deleted_elsewhere: no copy of a record not a note
                 -> RecordType::from_wire(..).is_some_and(forks)
  checked.rs:162: holds_note: the row is a note -> is_many()
  blobs.rs:592:  addresses_of_note: only a note names pictures
                 -> names_pictures()
  note_index.rs:102,111: LISTED and NAMING filter type = 'note'
                 -> a bound ?1 of RecordType::MANY.wire_name()
type_in_hand (V8):
  fork.rs:68:    unapplied(reason, Some(RecordType::Note))
  fork.rs:205:   the copy's RecordRow::new(.., RecordType::Note...)
note_reads_and_writes:
  note_index.rs:233-238  addresses_named_by(&LoroDocument): hashes,
                 is_address-filtered
  note_index.rs:247-252  addresses_of(&Note): the same over the value
  fork.rs:124    held.meta(TrashedAt) is an integer -> is_trashed()
  fork.rs:156-161 addresses_of(&LoroDocument): hashes, NOT filtered
  fork.rs:189-198 ForkedFrom, CopyCause, Rank set; one commit
                 -> copy::mark_as_copy
  fork.rs:245-284 reseal_shared_pictures: every entry removed, then
                 each re-added in order under its new or own hash, one
                 commit each; a picture with no bytes or key left off
                 -> sync keeps the any-shared check and the reseal;
                    copy::rewrite_attachments does the rewrite
  fork.rs:312-346 rank_above_every_note / open_rank: Rank from the
                 index's Note or an open note's document; the lowest
                 text rank; rank_between(None, lowest)
                 -> Note::rank / Document::rank, rank_before_all
by_name:
  account_records.rs:72,75  republish(Labels), republish(Devices)
                 -> for t in NAMED_BY_SETTINGS: republish(t,
                    t.adopted_id(&settings)); keep_labels after, as now
  account_records.rs:154  merge_into's view by name -> V7
  account_records.rs:230-233 the pointer by name -> adopted_id
mapping_that_stays (P3 skips these files):
  records.rs:37, 194-209   blank, replay
  engine.rs:119-122, 195, 612-615  Edited::record_type,
                 NoteRowDecodes::record, write_map (-> Edited::of_map)
```

Pinned by tests, so unchanged in signature: `note_index.rs`'s
`Walker`, `walked`, `notes`, `naming`, `write_entry(db, &str, &Note)`,
`is_refused`; `engine.rs`'s `RecordDocument::blank`, `KeptDocuments`;
every public item of the crate (`lib.rs`), which `keepclone-core` and
`tests/` use — `Edited::*`, `RecordType::*`, `HORIZON_CAUSE`,
`DELETED_ELSEWHERE_CAUSE`, `CheckedWrite::*`, `HeldNote`, `read_note`.

`cairn arch check`: sync's `may_depend_on` already names `document`
via `keepclone-document/src/lib.rs`, and the manifest already depends
on it. The fold adds calls across an edge that exists; no registry
change. The `why` text of that edge mentions "the registers a fork's
copy carries", which becomes the copy functions.

## Implementation Strategy

1. **Class questions on `RecordType`** (V3). Each method a `matches!`
   on its variants in `header.rs`, the reason as its doc line. The
   comment at each site today becomes the method's reason; the site
   keeps its own comment only where it says more than the method.
2. **Note reads behind the document crate** (V6). The readers return
   raw hashes; `is_address` stays in sync, because the document crate
   depends on nothing and an address is a blob's, not a note's. The
   copy functions make the same trait calls in the same order as
   `fork.rs` does today: `set_meta` x2 (x3 with a rank) then one
   `commit`; every `remove_attachment` first, then per entry
   `add_attachment` + `commit`, an entry the callback leaves off
   getting neither. `rewrite_attachments` is generic over the
   callback's error (`E: From<DocumentError>`), so the reseal's
   `SyncError` passes through.
3. **The by-name matches** go through `adopted_id`, `NAMED_BY_SETTINGS`,
   `records::replay` and `Edited::of_map` (V7).
4. **The SQL literals** bind a parameter (V3's `MANY`;
   `absence_is_delete` for `await_reread`).
5. **ADR-0023's revision and the docs**, in the same commit as the code
   ("same reason why").

Rejected on the way: a trait the record classes implement (RFC002
option D, until a third class exists); a crate per domain (option B);
moving the facade's reads out of sync (V1); a `Note::updated_at()`
accessor (V5).

### ADR-0023's revision (draft; V9)

Frontmatter: `revised:` gains the commit's date; `binds:` gains
`core/crates/keepclone-sync/src/header.rs`; `rationale` gains:

```yaml
  - id: r6
    kind: logical
    claim: >-
      In the core, how a record is treated differs only by its class —
      a note, or a singleton account record — and that is engine
      policy, so the engine answers it once, on RecordType. What a
      record contains is the document crate's, and sync reads it only
      through that crate's functions; with no domain module beside
      sync, a handler would have nothing to hold.
```

New first entry under `## Revisions`:

> - **<date>** — The core has one engine over two classes of record,
>   and no gateway. This replaces the 2026-09-16 entry below, which
>   said the seam — one handler per domain, in both directions, behind
>   one gateway — is unchanged in the Rust core (`RFC002`, `T115`).
>
>   `keepclone-sync` is the only code that reads records off the wire,
>   and the domains are not modules beside it: they are views of the
>   document crate (`Settings`, `Labels`, `Devices`, the note). What
>   sync has to know per record is how it treats the record's class: a
>   note, many per account, or a singleton account record. Whether an
>   absence is a delete, whether a record it cannot import forks or
>   rebuilds, whether it cuts or compacts to the horizon, whether it
>   names pictures — that is engine policy, so it is answered in the
>   engine, once, as methods on `RecordType`, each with its reason.
>   What a note contains — its attachments, its trash stamp, its rank,
>   the marks a copy carries — is answered and written by functions of
>   the document crate. So the core has no gateway and no per-domain
>   handler, and its type dispatch is not called one.
>
>   The design this record rejected is still rejected. Its "switch on
>   the kind inside the sync layer" was the sync layer knowing every
>   feature's model; sync names none. Outside `header.rs` it names no
>   kind as a string, compares no record's type with a named kind, and
>   reads or writes no note register or attachment, and a grep over the
>   crate's source says so (`doc/toolbox.md`), because `cairn arch
>   check` reads manifests and not `.rs` files. r5 put per-kind
>   properties on the handler because that was the layer with the
>   answer. In the core the answer is the engine's own, so the layer
>   with it is sync, and `RecordType` is where it sits.
>
>   Where another record speaks of this record's gateway, registry or
>   routing seam — ADR-0024 §6, ADR-0026 §5, ADR-0027 §3, and the
>   `sync: gateway` line of ADR-0038's diagram — in the core it means
>   this dispatch: `RecordType`'s methods and the type-to-document
>   mapping in `records.rs`. A third class of record, sharing between
>   accounts for one, reopens the question; a trait the classes
>   implement is the shape to weigh then.

(If H1 is answered yes, the ADR-0038 clause leaves that sentence.)

### `doc/architecture/records.md`:74-76 (draft)

> ... ([ADR-0024](...)). The type also selects how the core's one sync
> engine treats the record — a note, or one of the singleton account
> records — through `RecordType`'s methods, and what a record holds is
> read through the document crate; there is no gateway and no
> per-domain handler ([ADR-0023](../adr/0023-records-route-to-their-domain.md)'s
> latest revision). Both are built.

### `core/doc/slices/sync/sync.md` (draft)

- `src/header.rs` line: "the sealed body: header JSON, then document
  bytes; `RecordType`, and the class questions the engine asks of it".
- Under "The rule that makes it a slice", after the `loro` paragraph:
  **It names no record's model.** Outside `header.rs`, the crate's
  source names no kind as a string, compares no record's type with a
  named kind, and reads or writes no note register or attachment: how
  a class of record is treated is `RecordType`'s methods, and what a
  note holds is the document crate's functions. The facade's reads
  hand the document crate's `Note` on without reading it. The grep in
  `doc/toolbox.md` holds that line (ADR-0023's latest revision).
- `meta.yml`, the document edge's `why`: "the registers a fork's copy
  carries" becomes "a note's attachment hashes, trash stamp and rank,
  and the marks and rewritten pictures a fork's copy carries".

## Files to Modify

```yaml
core/crates/keepclone-sync/src/header.rs:    V3's consts and methods;
                                             V11's test module if there
core/crates/keepclone-sync/src/apply.rs:     513, 523, 606
core/crates/keepclone-sync/src/store.rs:     await_reread
core/crates/keepclone-sync/src/fork.rs:      every site in the Analysis;
                                             imports of MetaKey,
                                             MetaValue, AttachmentRef,
                                             rank_between go
core/crates/keepclone-sync/src/checked.rs:   holds_note (162) only
core/crates/keepclone-sync/src/blobs.rs:     addresses_of_note (592)
core/crates/keepclone-sync/src/note_index.rs: the two SQL consts and
                                             their binds; the two
                                             address readers' bodies
core/crates/keepclone-sync/src/account_records.rs: 72-75, 154, 230-233
core/crates/keepclone-sync/src/records.rs:   replay becomes pub(crate)
core/crates/keepclone-sync/src/engine.rs:    Edited::of_map; write_map
                                             uses it
core/crates/keepclone-document/src/document.rs: three provided methods
core/crates/keepclone-document/src/model.rs: Note::attachment_hashes,
                                             Note::rank
core/crates/keepclone-document/src/rank.rs:  rank_before_all
core/crates/keepclone-document/src/copy.rs:  new: mark_as_copy,
                                             rewrite_attachments
core/crates/keepclone-document/src/lib.rs:   the module and exports
core/crates/keepclone-document/tests/<new>.rs: V11
core/crates/keepclone-sync/tests/<new>.rs:   V11, if not in header.rs
doc/adr/0023-records-route-to-their-domain.md: the revision (V9)
doc/architecture/records.md:                 74-76
core/doc/slices/sync/sync.md, meta.yml:      as drafted
core/doc/slices/document/document.md:        src lines for copy.rs and
                                             the new reads
core/doc/architecture/document.md:           a short subsection after
                                             "Title, registers, sets":
                                             what the sync crate reads
                                             and writes of a note, and
                                             why the copy functions
                                             make raw trait calls; the
                                             "deliberately not here"
                                             rank_between line names
                                             rank_before_all too
doc/toolbox.md:                              the gate's row (V2), in
                                             "Is the code still good?"
```

`core/doc/architecture/sync.md` only where a sentence becomes false,
and never inside T089's waiting-row trap.

## Task Checklist

1. Check the assumptions below against the tree; run V2's three greps
   and keep their output as the "before".
2. `header.rs`: V3. Replace the class-question sites, one file at a
   time, `cargo test -p keepclone-sync` between files.
3. `keepclone-document`: V6's functions, exported; its new tests.
4. `fork.rs`, `note_index.rs`, `blobs.rs`: the note reads and writes
   through them.
5. `account_records.rs`, `records.rs`, `engine.rs`: V7, `adopted_id`.
6. The three greps: empty. Then plant one forbidden token in a
   non-test line of a file the gate covers, see the grep report it,
   and take it out (the "can fail" of AC1).
7. ADR-0023's revision, `records.md`, the slice page and `meta.yml`,
   `document.md` (both), the toolbox row.
8. The product checks below; `git diff --stat -- '*/tests/*'` and a
   look at every `#[cfg(test)]` block in the diff show no existing test
   touched.

## Boundaries

- **No existing test is edited**, in `tests/` or in any `#[cfg(test)]`
  module, in either crate: no assertion, helper, import or fixture. A
  test edit in the diff is a review finding (the maintainer's rule).
  New test files and a new test module in `header.rs` are allowed.
- **No public item of `keepclone-sync` changes or goes**; additions on
  `RecordType` and `Edited::of_map` are the only new ones. The
  crate-private functions the test modules call keep their
  signatures (Analysis).
- **Every replaced comparison answers the same, for all four types.**
  The fork's document calls stay the same calls, in the same order,
  with the same commits. `fork.rs`'s addresses stay unfiltered and the
  index's stay filtered by `is_address`.
- **Engine policy stays in sync**: when a record forks, rebuilds, cuts
  or compacts; that a trashed note gets no copy; the causes; that the
  copy is ranked above every note; which pictures are sealed again and
  the reseal itself. The document crate answers and writes only what
  it is told.
- **`keepclone-document` gains no dependency** (no crypto, no
  `serde_json`), and `loro` stays named only in its manifest and
  `src/loro/`.
- **`keepclone-core`, the bindings, `mobile/` and `keepclone-storage`
  are not touched**: no wire, schema, migration or facade change. B187
  and B183 work in `keepclone-core`.
- **No ADR but ADR-0023 is edited** (V10); ADR-0038 waits on H1.
  ADR-0013 is D030's, done.
- **T089's sections are not edited**: `core/doc/architecture/sync.md`'s
  waiting-row trap and `document.md`'s import yaml.
- **ADR-0023's revision and the code land in one commit.**

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check
cairn adr check
```

plus the new gate row's greps. No wasm or binding build: no facade or
binding source changes, and the document crate gains plain Rust.

Assumptions about the tree, checked before the first edit:

- The V2 greps list exactly the Analysis sites, and nothing else.
- Every test module in `keepclone-sync/src` is its file's tail, so the
  cut at `#[cfg(test)]` drops tests and nothing else.
- `SyncError` converts from `DocumentError` (`error.rs`, `#[from]`).
- `behind_horizon` is reached only through `NoteBehindHorizon`, and
  `keep_as_copy` only after `behind_horizon` or `deleted_elsewhere`'s
  class check (fork.rs:118; `apply.rs:264` calls it for every
  tombstone), so V8's types are always the note type.
- Every replaced string comparison reads its row's type through
  `RecordType::from_wire(..).is_some_and(method)`: an unknown type
  answers false, as the `== "note"` it replaces did.
- No test, in-file or in `tests/`, calls `fork.rs`'s private functions
  or `note_index.rs`'s `addresses_of` / `addresses_named_by`.
- `Document` has one implementor that matters here, `LoroDocument`;
  the new provided methods add to every implementor without breaking
  one.
- `doc/adr/0038-…`:244 is the only diagram line naming the core's
  gateway (H1).

## Risks

- **The copy's history differs by a commit.** If `rewrite_attachments`
  or `mark_as_copy` commits where `fork.rs` did not, or skips one, the
  copy's change history differs and an attachment's draw order can
  move (ADR-0034). Shown by `tests/attachments.rs`'s fork and re-seal
  tests and `notes.rs`'s copy tests.
- **A class flips for one type.** A method answering differently from
  the comparison it replaces for settings, labels or devices changes
  which records are re-read, forked or compacted; most host tests use
  notes and settings. V11's sync test pins every method for all four
  types.
- **`adopted_id` drops a republish.** Iterating `NAMED_BY_SETTINGS`
  in another order, or reading the pointer after `keep_labels`, changes
  what a pass writes. Shown by `tests/account_records.rs`.
- **The gate cannot fail where it matters.** A pattern too narrow
  passes a new site; V2's planted token is the check, and the
  exclusion of `engine.rs` and `records.rs` from P3 is the known gap.
- **A rebase onto in-flight work.** T089 (in progress) edits
  `core/doc/architecture/sync.md` and `document.md`, and adds tests to
  `keepclone-sync/tests/notes.rs` and `account_records.rs` that this
  change must also pass untouched. B183 (ready) edits
  `keepclone-document/src/account/settings.rs` and core files; B187
  (in progress) edits `keepclone-core` and ADR-0024. None shares a
  source file with this task; T115 rebases onto whichever lands
  first and re-runs the greps, since a new site can arrive with it.
  B206 is on main already (`blobs.rs`, `blob_delete_waits`).
