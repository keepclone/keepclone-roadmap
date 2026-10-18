- 2026-10-18 lead: prepared under a lead. The preparer's signal, in its words: "V1 applies option a to three races RFC016 did not name ... This is a small call about product direction"; the plan also revises ADR-0018 and ADR-0040. Filed as RFC024 (maintainer required), which blocks B235; the task stays in backlog with the plan as written for RFC024's option a.
- 2026-10-18 lead: RFC024 accepted by the maintainer, option a. Set ready with the plan as written for a; the ADR-0018 and ADR-0040 revisions are drafted in the task on that answer. Executor starts in agent2 from 488d77c4.

## Execution (agent2, branch `fix/B235-label-trashed-and-renamed-keeps-the-typed-name` from `488d77c4`)

Under the lead: the lead's brief took over the status changes (no `roady task start` / `review` was run; the meta already read `in-progress`), and the commit (permission given for this repository and the store).

### Assumptions (Definition of done), checked before the first edit

```yaml
Write::RemovesAName at labels.rs :103 and :364, KeepsEveryName at :112, :122, :365:
  held (grep)
write_records_removing_a_name callers:
  held — labels.rs :293 and :367; keystrokes.rs :462 and :513;
  account_records.rs :381 and :426; peer.rs :342. Also a test helper of
  that name in account_records.rs :374, renamed with it
records::replay callers (rebuild_on_cut, account_records.rs :152); Labels::replay only through it and the document tests:
  held
Rebuild built only in map_record.rs, read outside the document tests only by records.rs:
  held
create_label tells a restore from a new label by Labels::create's answer against the minted id:
  held (Labels::create answers the trashed label's id, else the minted one)
assert_told_where_it_lost copes with a list neither device wrote:
  held — it asserts "told" for every device whose own write differs from the list
```

### The starting value on a record cut before (checklist step 2)

`fork_at` cannot: on every arrangement whose record had been cut, the first run of the new document tests answered

```text
called `Result::unwrap()` on an `Err` value: Refused("Unknown Error (Not implemented: fork_at on shallow docs)")
```

7 of the new label tests failed that way. The starting value can still be read: `LoroDoc::fork()` (a whole-record copy, which keeps the shallow root) then `checkout(frontiers)` at the shared version. Loro's own consistency check checks a shallow document out at its root, and `checkout` refuses only a version before the root. With that, `a_rebuild_answers_what_this_device_held_where_it_last_agreed` passes for a record never cut, one cut with the shared version at its root, and one cut with the shared version above its root. So V1 stands and the plan was followed; the stop condition ("cannot be found") did not arise. The trap is written down in `core/doc/architecture/document.md`, "A rebuild needs the value this device started from, not two values".

### Plan corrections

- V6, the enum: after the change every caller of `edit_labels` cuts (rename, trash, restore), so `Write::Merges` would have no user and fails `clippy -D warnings` (dead code). The enum is removed instead and `edit_labels` became `cut_labels`, which always cuts. The one-name intent of V6 holds: the engine method is `write_records_cutting` and both parameters are `cutting`.
- Also reworded, not in Files to Modify: `seal.rs`'s module doc, `rebuild.rs`'s module doc two doc comments in `store.rs` and a comment in `keepclone-storage/src/migrations.rs`, which gave "removed a name" as the only reason for a cut.

### Evidence runs

Seven mutations, each run and reverted; their outputs are quoted per criterion in 50-result.md. The race file ran 20 times on the finished tree, 20 of 20 clean. `cargo test --no-fail-fast`: base 2002 passed / 0 failed / 63 ignored, tip 2013 / 0 / 63. Branch tip: `6f19ee8b85a86e82bbbbf80b2eaad22f8ebaa302`. The optional `live_*` run was not made.

### Moved expectations

None. The two tests in `application_sync.rs` (`a_pass_that_pulls_a_label_trash_says_so_after_the_notes_and_the_views`, `a_flush_that_pulls_a_label_trash_says_so_and_the_next_pass_does_not`) pass unchanged with the trash now cutting, as does every other existing test (counts in 50-result.md).

### Lead: fold in the security.md finding

The lead asked to fold the "Noticed" line in before review. `doc/security.md` now says a rename made without the purge reaches the server in that device's own cut, or in a delta only when an exit flush sends it before any pull (`sync.md`, "A write that cuts its record's history"). Committed as `42f6836f`; `cairn adr check` and `cairn arch check`: no findings. New tip: `42f6836fff4dd3039397ee334edf3fdb2d4c66f5`.
