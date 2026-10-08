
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
