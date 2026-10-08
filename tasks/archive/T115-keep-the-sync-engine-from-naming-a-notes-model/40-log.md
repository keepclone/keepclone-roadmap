
- 2026-10-09 lead: the preparer reported one signal, H1: "ADR-0038's diagram (line 244) lists sync: gateway, but the new ADR-0023 revision says the core has no gateway. ADR-0038 holds preference claims, so editing it is the maintainer's call". Filed as RFC006; it does not block T115, which lands without the ADR-0038 edit until it is answered. V1 to V11 stand as the lead's defaults, not reviewed; V1 narrows AC1 to keep the maintainer's rule that no test assertion changes.
- 2026-10-09 lead: RFC006 proposed (engineering accept, A). Its reviewer noted for T115: ADR-0033:183 ("the gateway carrying it twice") and ADR-0034:212 are missing from V10's list and from the revision's sentence naming the other records; the executor adds both to that sentence (no edit to either ADR). If RFC006 is answered A before T115 lands, the ADR-0023 revision drops its clause naming ADR-0038's line and the diagram box keeps its right border.

## Execution (executor, under the lead)

- Branch `refactor/T115-keep-the-sync-engine-from-naming-a-notes-model`, cut from 8d66d51a (main with D030 and T089), as the lead said; not from `main` by name. The lead ran `ready` and `start` and takes `review` and the store commit.
- Lead's decisions, as the lead's: V1 to V11 stand; H1 is RFC006, unanswered, so ADR-0038 is not edited and the ADR-0023 revision names its line; ADR-0033 (the gateway carrying a colour twice) and ADR-0034 (`RecordGateway.unknownFieldsIn`) are added to the revision's sentence naming the other records, neither edited; the grep gate gets its toolbox row.
- Assumptions, checked at 8d66d51a before the first edit:
  - V2's greps list exactly the Analysis sites: held, once the draft's file filter was fixed (below). P1 2 hits (note_index.rs:102, 111), P2 15 (fork.rs, note_index.rs), P3 15 (account_records.rs 72, 75, 154, 231-233; apply.rs 513, 523, 606; blobs.rs 592; checked.rs 162; fork.rs 68, 118, 205; store.rs 286).
  - Every test module in sync's `src` is its file's tail: held. Four, in note_index.rs, blobs.rs, engine.rs, pass.rs, each the last item.
  - `SyncError` converts from `DocumentError`: held (`error.rs`, `LocalDocument(#[from])`).
  - `behind_horizon` reached only through `NoteBehindHorizon`, `keep_as_copy` only after it or `deleted_elsewhere`'s class check: held (apply.rs:264, 372).
  - Replaced string comparisons answer false for an unknown type through `from_wire(..).is_some_and(..)`: held, by construction.
  - No test calls fork.rs's private functions or `addresses_of` / `addresses_named_by`: held (grep over the crate).
  - `Document` implementors: `LoroDocument` and the test support's `Recording`; provided methods break neither (the suite compiles).
  - ADR-0038:244 the only diagram line naming the core's gateway: held. ADR-0033:183 and ADR-0034:212 name the old client's gateway in prose, as the lead noted.
- **The plan's P3 draft could not fail on `account_records.rs`.** Its file filter `/(header|records|engine)\.rs$/` also matches `account_records.rs`, so the six by-name sites there were hidden. Anchored at the slash (`/\/(header|records|engine)\.rs$/`), as the toolbox row now is, and the row says why.
- **P2's `\>` is a GNU awk word boundary.** The toolbox row uses `\.attachments([^_[:alnum:]]|$)` instead, which POSIX awk reads alike; run on the base tree it lists the same 15 lines.
- The gate also covers `src/*/*.rs` (`src/http/native.rs`), which the plan's `src/` glob would have left out.
- Deviation from V3: each class question is an exhaustive `match` over the four variants, not a `matches!`, so a fifth type is a compile error at every question rather than a silent `false`. Same answers.
- `fork.rs`'s copy row takes its type from a new `Kept::record_type` field, the forked note's row type (V8); `Kept` is private.
- `rank_above_every_note` now collects the ranks and asks `rank_before_all`; the rank read moved before the marks are set but after the reseal, as before, so it reads the same database state.
- `reseal_shared_pictures` reads `attachment_hashes()` for its any-shared check and then `rewrite_attachments` reads the entries again: one extra read, no extra write or commit.
- The plant step (checklist 6) was replaced by running the three final greps on a copy of the base tree's sources (`git archive 8d66d51a`): each lists hits there and nothing on the branch. That shows each can fail without editing a file and reverting it.
- `core/doc/slices/sync/sync.md`'s paragraph naming `MetaKey` and "a copy's `forked_from`" as what the engine reads had become false; rewritten beside the new paragraph. `core/doc/architecture/sync.md`: no sentence became false; untouched, T089's trap included.
- First clippy over the new test file failed on `type_complexity` (the questions table); a `type Question` alias fixed it. The full suite ran before that edit, and the file was run again after it.
- Committed on the branch with the lead's permission: tip bb2722551b42593b3816378003329c1279ef85ca. Log and result left uncommitted in the store for the lead. Friction: the report `task-execute-T115.md` in the friction store.

## Review round 1 (reviewer, under the lead, 2026-10-09)

Checked out bb272255 detached in the reviewer's own worktree; base 8d66d51a.

```yaml
exit: back (two low-severity text findings; no code finding)
gates:
  cargo fmt --check: clean
  cargo clippy --all-targets -D warnings: clean
  cargo test --no-fail-fast: 95 binaries, 1563 passed, 0 failed, 55 ignored
  cairn arch check: no findings
  cairn adr check: no findings
  gate greps: branch 0/0/0; base (git archive 8d66d51a) 2/15/15, the
    Analysis sites exactly, so each can fail
constraints:
  existing tests edited: none (--diff-filter=M on */tests/* empty; every
    src hunk lies above its file's #[cfg(test)]: note_index 357,
    engine 1329, blobs 674; no test module in the other changed files)
  one commit, ADR-0023 with the code: yes
  untouched: keepclone-core, bindings, mobile, keepclone-storage,
    keepclone-sync lib.rs, keepclone-document Cargo.toml, ADR-0038,
    core/doc/architecture/sync.md, document.md's import yaml
re_derived (Note / Settings / Labels / Devices / unknown string):
  apply.rs compact_due: old == "note" -> T F F F F;
    new from_wire.is_some_and(compacts_to_horizon) -> T F F F F
  store.rs await_reread: old one UPDATE for 'note'; new one UPDATE per
    type in ALL with absence_is_delete -> the same single UPDATE 'note'
  fork.rs deleted_elsewhere: old == "note" -> T F F F F;
    new from_wire.is_some_and(forks) -> T F F F F
  also: apply.rs 513 !cuts / 523 forks (enum, no unknown), checked.rs
    is_many, blobs.rs names_pictures: same answers
  fork.rs Kept::record_type: always "note" (apply.rs:496 holds a type
    mismatch before NoteBehindHorizon; deleted_elsewhere checked forks)
note_reads_call_for_call:
  addresses: same attachments() read, same is_address filter on the
    index side, none on the fork side
  is_trashed: same meta(TrashedAt) Integer match
  copy marks: set ForkedFrom, CopyCause, Rank (if any), one commit, same
    order; the rank is read before the marks now, from the database
    and open rows, not the copy, so the same value
  reseal: one extra attachments() read for the any-shared check; then
    remove all, per entry callback -> add -> commit, None skips both;
    store_sealed still before that entry's add
  rank: min by str Ord equals the old strict-less fold; Text only
  merge_into: only reached for Labels/Devices (republish over
    NAMED_BY_SETTINGS; adopted_id None for Settings/Note returns early)
findings:
  - F1 low, doc/adr/0023-records-route-to-their-domain.md:220: the
    sentence naming the records that speak of the gateway, handler,
    registry or routing seam leaves out ADR-0016 (297, 373, 384:
    RecordGateway.markDirty, the gateway refusing a trigger, its
    assembler), ADR-0018 (536, 603: the gateway; 634: RecordHandler)
    and ADR-0030:324 ("ADR-0023's routing seam"). Shown by
    grep -n -i 'gateway' doc/adr/*.md and
    grep -n -i 'registry\|routing seam\|RecordHandler' doc/adr/*.md
  - F2 low, core/doc/slices/sync/sync.md:72: "the type-to-document
    mapping in records.rs and engine.rs is the one place a kind's
    variant is named" is not true: account_records.rs:235
    Edited::Labels(..), checked.rs:108-109 Edited::Note(..). The third
    grep matches RecordType:: only, so it cannot see them. AC1's last
    clause reads the same way. Shown by the awk of the third grep with
    the pattern /::(Note|Labels|Devices|Settings)/
noticed:
  - r5 and the third alternative ("Hanging the per-kind attributes off
    RecordKind") still read as rejected while r6 puts the class answers
    on RecordType; the 2026-10-09 entry argues why. Worth the
    maintainer's reading at the accept, with the title "one record
    gateway" beside "the core has no gateway".
  - the gate's known gap (records.rs, engine.rs skipped whole) holds
    only mapping today; acceptable as documented.
not_run:
  - mutation probe (absence_is_delete flipped for labels; the per-entry
    commit in rewrite_attachments moved out of the loop): the harness
    refused the build into the shared target; both edits discarded.
    The new tests' assertions read as catching both by inspection only.
  - 20 repeated runs: not needed; both new test files use fixed ids.
```
- 2026-10-09 lead: review round 1, exit back, 2 findings (both low, text: the revision's sentence naming other records is incomplete; the sync slice page's "one place a kind's variant is named" is false), no signal. The reviewer could not run its mutation probes: the harness refused its builds into the shared target; the executor runs them in round 2 and records the output.

## Review round 2 (executor)

- F1: ADR-0023's 2026-10-09 entry now also names ADR-0016 (`RecordGateway.markDirty` and its assembler), ADR-0018 (the gateway and `RecordHandler` in its revisions) and ADR-0030's routing seam. A sweep of `doc/adr/*.md` for gateway, registry, "routing seam" and RecordHandler finds, outside ADR-0023: 0016, 0018, 0024, 0026, 0027, 0030, 0033, 0034, 0038, all named now; 0025 (its "registry" is the backend's slice registry, not the old client) and README.md (ADR-0023's own title in the index) are left out on purpose. No other ADR edited.
- F2: `core/doc/slices/sync/sync.md` narrowed to "the one place a `RecordType` variant is named", and says an `Edited` variant is named where an edit is handed in (`account_records.rs`, `checked.rs`). AC1's last clause in `10-description.md` corrected the same way (store, uncommitted). The toolbox comment above the third grep now says "a RecordType variant" too.
- Folded into the single commit with `git commit --amend`; new tip 77c4783d97fbd99e71217bd07246ccb177da666f.
- Mutation (a), `absence_is_delete` true for labels, `cargo test -p keepclone-sync --no-fail-fast`: one red, `record_type.rs::only_a_note_is_many_forks_compacts_names_pictures_and_dies_by_absence`. No existing test (rejoin, deletes) went red: only the new test sees it.
- Mutation (b), the per-entry `commit()` taken out of `rewrite_attachments`' loop, `cargo test -p keepclone-sync --no-fail-fast`: **every sync test green**, `tests/attachments.rs`'s fork and re-seal tests and `notes.rs`'s copy tests included, against the plan's Risks line that said they show it. Run over `keepclone-document` too: one red, `copy.rs::a_rewrite_writes_each_entry_back_in_a_commit_of_its_own`. A finding for the reviewer, not fixed here.
- Both mutations restored before the amend; `git status` clean of source changes.
- Gates on 77c4783d: fmt clean, clippy clean, `cargo test --no-fail-fast` 95 binaries, 1563 passed, 0 failed, 55 ignored; arch and adr check no findings; the three greps empty.

## Review round 2 (reviewer, under the lead, 2026-10-09)

Checked out 77c4783d detached; base 8d66d51a. Code identical to
bb272255 (`git diff --stat bb272255..77c4783d -- core/crates` empty);
only sync.md, ADR-0023 and toolbox.md changed.

```yaml
exit: accept
F1: closed. Rerunning the grep for gateway, registry, routing seam and
  RecordHandler over doc/adr/*.md finds, outside ADR-0023, 0016, 0018,
  0022, 0024, 0025, 0026, 0027, 0030, 0033, 0034, 0038. All are named
  except 0022 (superseded) and 0025 (the backend's slice registry).
F2: closed. sync.md:72-75 now says RecordType variant; the Edited
  variants it names are at account_records.rs:235 and
  checked.rs:108-109, as written. AC1 and the toolbox comment match.
mutation_b (per-entry commit in the copy's picture rewrite):
  base: fork.rs at 8d66d51a committed once per entry (line 281,
    inside the loop; its doc comment says so)
  probe: on 8d66d51a, commit moved out of the loop,
    cargo test -p keepclone-sync --no-fail-fast: 19 binaries,
    284 passed, 0 failed, 6 ignored;
    a_horizon_copy_draws_its_pictures_in_the_order_the_note_had and
    a_picture_both_notes_show_is_sealed_again_for_the_copy ok
    (T115-review-base-mutant.txt); mutation discarded
  judgement: the base pinned the per-entry commit nowhere in the sync
    crate. The branch keeps the same calls. The new copy.rs test is
    the first to pin it: a gain, not a finding. The plan's Risks line
    expected the sync tests to show it; they do not.
gates on the tip:
  tests/ modified: none (--diff-filter=M empty)
  fmt: clean; clippy -D warnings: clean
  cargo test --no-fail-fast: 95 binaries, 1562 passed, 1 failed,
    55 ignored; the one is a_tick_costs_the_same_late_in_a_session
    (T088), passed run alone -> 1563
  cairn adr check, cairn arch check: no findings
  the three greps: empty
noticed:
  - ADR-0023's entry places ADR-0024's mention at §6. §6 says "router".
    The gateway and handler words are in ADR-0024's revisions (256,
    285).
  - The reason given for the per-entry commit, that the tags then carry
    the order they were written in, held under a single commit in the
    base probe. The order test stayed green. The commit's own effect
    is the copy's change count and its undo steps. copy.rs's module
    comment and document.md's new section give that reason.
not_run:
  - the base mutation over keepclone-core's tests (sync crate only)
```
- 2026-10-09 lead: review round 2, exit accept, 0 findings, no signal; the reviewer ran the base mutation on the sync crate only. Named for the maintainer at the accept: ADR-0023's 2026-10-09 entry (its tension with r5, the third rejected alternative and the title; ADR-0024 cited as §6 whose own word is "router"). Rebased onto 4c3c7f6b (B187; no shared file); core gate re-run by the lead, see below.
- 2026-10-09 lead: rebased tip 3835d23d; fmt clean, clippy clean, cargo test --no-fail-fast 1567 passed, 0 failed, 55 ignored; cairn adr check and arch check clean (agent2 target, run by the lead).
