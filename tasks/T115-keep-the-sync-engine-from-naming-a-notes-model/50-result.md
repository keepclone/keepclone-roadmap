# T115 — result

Branch `refactor/T115-keep-the-sync-engine-from-naming-a-notes-model`,
cut from 8d66d51a, one commit, tip
**77c4783d97fbd99e71217bd07246ccb177da666f** (review round 1's two
text findings folded in with `git commit --amend`). Under a lead: the
lead ran `ready` and `start`, holds `roady task review` and the store
commit, and gave permission to commit on the task branch.

## Commit

```text
refactor(sync): keep the sync engine from naming a note's model

The sync crate asked "is this a note?" in six files, read a note's
registers and attachments in three, and matched the labels and
devices records by name: the knowledge of other domains ADR-0023
kept out of the old client's sync layer, growing unchecked.

The class questions are now methods on RecordType, each with its
reason; a note's hashes, trash stamp and rank, and a copy's marks and
rewritten pictures, are functions of the document crate. ADR-0023's
revision says the core has one engine over two record classes and no
gateway, for the same reason. A grep in the toolbox holds the line,
since cairn arch check reads manifests only. No behaviour changes.

Closes T115
```

## Summary

A refactor; nothing on the wire, no schema step, no facade change.
Where to look first: `header.rs` (the class questions), `fork.rs`
(the copy, now through `keepclone-document`'s `copy.rs`), and
`account_records.rs` (the by-name matches gone through `adopted_id`,
`records::replay` and `Edited::of_map`). ADR-0023's revision is in the
same commit.

## Acceptance Criteria

```yaml
AC1_no_kind_named_outside_header:
  evidence: the three greps of the new toolbox row, run on the branch
            and on the base tree's sources (git archive 8d66d51a)
  base:   P1 2 hits (note_index.rs:102, 111), P2 15 (fork.rs,
          note_index.rs), P3 15 (account_records.rs 72, 75, 154,
          231-233; apply.rs 513, 523, 606; blobs.rs 592; checked.rs 162;
          fork.rs 68, 118, 205; store.rs 286)
  branch: 0, 0, 0
  outputs: scratchpad T115-gate-p{1,2,3}-{base,after}.txt
  can_fail: yes, each lists hits on the base
  note: the facade's pass-through reads keep Note, MetaKey and
        MetaValue in their signatures (V1); no `MetaKey::` or
        `MetaValue::` path is left in sync's non-test source. A
        `RecordType` variant is named only in records.rs and engine.rs;
        an `Edited` variant is named where an edit is handed in
        (account_records.rs, checked.rs), as AC1 now says
AC2_class_questions_on_RecordType:
  evidence: header.rs gains ALL, MANY, NAMED_BY_SETTINGS, is_many,
            absence_is_delete, cuts, forks, compacts_to_horizon,
            names_pictures, adopted_id, each with its reason; every
            inventory site calls one (P3 above is empty); the new
            tests/record_type.rs pins every answer for all four types
  can_fail: mutation (a) below
AC3_note_reads_through_document_crate:
  evidence: fork.rs, note_index.rs and blobs.rs call
            attachment_hashes, is_trashed, rank, rank_before_all,
            mark_as_copy and rewrite_attachments (P2 empty); both
            labels-and-devices matches in account_records.rs go through
            adopted_id, records::replay and Edited::of_map (P3 empty)
  new_tests: keepclone-document/tests/copy.rs, 11 tests, including
             one commit for the marks and one commit per rewritten
             entry (undo steps), order kept, an entry left off, the
             first error stopping the rewrite
AC4_existing_tests_unchanged:
  evidence: git diff --stat 8d66d51a HEAD -- '*/tests/*' shows two
            added files (copy.rs +205, record_type.rs +99) and nothing
            else; --diff-filter=M lists no test file; every src hunk in
            a file with a test module sits above its #[cfg(test)]
  cargo_test: see Tests
  clippy: clean
  arch_check: no findings
AC5_ADR_0023_revision:
  evidence: new 2026-10-09 entry at the top of ## Revisions, saying it
            replaces the 2026-09-16 entry; r6 added; header.rs in binds;
            revised gains 2026-10-09; names the gate and every other
            record using the old client's words. records.md,
            core/doc/slices/sync/sync.md and meta.yml follow
  adr_check: no findings
AC6_D030_not_this_task: ADR-0013 untouched
```

## Changes

```yaml
keepclone-sync/src/header.rs: RecordType's class questions and
  adopted_id; a module paragraph saying the rest of the crate names no
  kind
keepclone-sync/src/apply.rs: cuts, forks, compacts_to_horizon
keepclone-sync/src/store.rs: await_reread runs once per type whose
  absence is a delete
keepclone-sync/src/checked.rs: holds_note asks is_many
keepclone-sync/src/blobs.rs: addresses_of_note asks names_pictures
keepclone-sync/src/note_index.rs: LISTED and NAMING bind ?1 to
  RecordType::MANY's wire name; the address readers use
  attachment_hashes and keep their is_address filter
keepclone-sync/src/fork.rs: is_trashed, attachment_hashes (unfiltered,
  as before), mark_as_copy, rewrite_attachments, rank_before_all; the
  copy's row type from the forked note (Kept::record_type); the
  any-shared check, the reseal and the rank above every note stay here
keepclone-sync/src/account_records.rs: NAMED_BY_SETTINGS and
  adopted_id; merge_into through records::replay and Edited::of_map
keepclone-sync/src/records.rs: replay is pub(crate)
keepclone-sync/src/engine.rs: Edited::of_map, used by write_map
keepclone-document/src/document.rs: provided attachment_hashes,
  is_trashed, rank
keepclone-document/src/model.rs: Note::attachment_hashes, Note::rank
keepclone-document/src/rank.rs: rank_before_all
keepclone-document/src/copy.rs: new; mark_as_copy, rewrite_attachments
keepclone-document/src/lib.rs: the module and its exports
tests: keepclone-document/tests/copy.rs, keepclone-sync/tests/record_type.rs (new)
docs: ADR-0023, doc/architecture/records.md, doc/toolbox.md (the gate's
  row), core/doc/slices/sync/{sync.md, meta.yml},
  core/doc/slices/document/document.md, core/doc/architecture/document.md
```

## Tests

On the amended tip 77c4783d:

```yaml
cargo fmt --check: clean (T115-fmt-3.txt)
cargo clippy --all-targets -- -D warnings: clean (T115-clippy-3.txt)
cargo test --no-fail-fast: 95 binaries, 1563 passed, 0 failed,
  55 ignored (T115-test-2.txt)
cairn arch check: no findings (T115-arch-check-2.txt)
cairn adr check: no findings (T115-adr-check-2.txt)
the gate's three greps: empty on the branch, 2/15/15 hits on the base
```

All outputs are in the scratchpad given by the lead, prefixed `T115-`.

## Mutations

Each run alone, the file restored after (outputs `T115-mutation-*.txt`).

```yaml
a_absence_is_delete_true_for_labels:
  cargo test -p keepclone-sync --no-fail-fast: one red,
    record_type.rs::only_a_note_is_many_forks_compacts_names_pictures_and_dies_by_absence
  note: no existing test went red; only the new test sees it
b_no_commit_per_entry_in_rewrite_attachments:
  cargo test -p keepclone-sync --no-fail-fast: every test green,
    attachments.rs's fork and re-seal tests and notes.rs's copy tests
    included. A finding for the reviewer: the plan's Risks said those
    tests show it; they do not
  cargo test -p keepclone-document --no-fail-fast: one red,
    copy.rs::a_rewrite_writes_each_entry_back_in_a_commit_of_its_own
```

## Documentation

- ADR-0023: the revision (V9). Its sentence on other records names
  every one that speaks of the old client's gateway, handler, registry
  or routing seam: ADR-0016, 0018, 0024 §6, 0026 §5, 0027 §3, 0030,
  0033, 0034 and ADR-0038's `sync: gateway` line. ADR-0025's "registry"
  (the backend's slice registry) and the ADR index are not about the
  old client.
- Left alone: every ADR but 0023 (V10; ADR-0038 is H1, RFC006
  unanswered); `core/doc/architecture/sync.md` (no sentence became
  false; T089's trap untouched); `document.md`'s import yaml.
- `core/doc/slices/sync/sync.md`: the sentence that listed `MetaKey` and
  a copy's `forked_from` among what the engine reads had become false;
  rewritten, and the new rule paragraph added. It says the mapping in
  `records.rs` and `engine.rs` is the one place a `RecordType` variant
  is named, and an `Edited` variant is named where an edit is handed in.
  AC1 in `10-description.md` says the same.

## Deviations from the plan

- P3's file filter anchored at `/`: the draft's `records\.rs$` also
  matched `account_records.rs` and hid its six sites.
- P2's `\.attachments\>` written `\.attachments([^_[:alnum:]]|$)`, so
  a non-GNU awk reads it alike.
- The gate covers `src/*/*.rs` too (`src/http/native.rs`).
- The class questions are exhaustive `match`es, not `matches!`, so a
  new type is a compile error at every question.
- Checklist step 6 (plant a token, then remove it) replaced by running
  the final greps on the base tree's sources, which shows each can fail.

## Follow-up

- If RFC006 is answered yes: drop `gateway, ` from ADR-0038:244 and the
  clause naming it from ADR-0023's 2026-10-09 entry (the lead's).
- Mutation (b): no sync test sees the copy's per-entry commits; only
  the document crate's new test does.
- Noticed: the third grep skips `records.rs` and `engine.rs` whole, so
  a kind named elsewhere in those two files is not caught; the toolbox
  row says so.
