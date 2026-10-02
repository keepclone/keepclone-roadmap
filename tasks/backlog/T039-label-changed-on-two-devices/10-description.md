# Test what the app is told when two devices change a label at once

# Abstract

No test of the core's commands checks two devices changing the same
label before either has seen the other: a rename on one against a move
to the trash on the other, or a delete for good on one against a rename
on the other. The one existing test lets both devices catch up between
every step, the case that cannot go wrong. These are the cases where a
label's name can actually be lost, and what the app reads back there
(the label list and the notes that carried the label) is untested.

# Context

`F109` put the label commands on the application API and pinned them
with one test:

```yaml
tests/application_account.rs:401
  a_label_operation_loses_no_name_and_brings_none_back
  — each operation runs, then both devices settle, then the next one
```

Settling between operations is the case that cannot go wrong. The
interesting ones are the ones where two devices act before either has
seen the other: a rename here against a trash there, a purge here
against a rename there.

**The CRDT half is already covered**, one layer down, in
`core/crates/keepclone-document/tests/account_records.rs`:

```yaml
:190  a_label_renamed_on_two_devices_reads_one_name_on_both
:386  a_rename_made_without_the_purge_leaves_the_label_purged_on_both
:407  a_name_left_under_a_purged_id_is_written_back_once
:431  nothing_writes_a_label_back_under_a_purged_id
```

So purge-against-rename converges correctly at the document layer.
What no test covers anywhere is a concurrent rename against a trash,
and what no test covers at the application layer is what a shell is told
in either case — which label rows it reads back, and what a view holding
those labels shows.

**Added 2026-09-23 (`B075`):** `PurgeLabel` now refuses a label that is
not in the trash (`LabelNotInTrash`), so a test here that purges a label
must trash it first.

# Goal

The concurrent label cases are pinned where a shell meets them, not only
where they converge.

# Acceptance Criteria

- Application-layer tests cover a rename against a concurrent trash and
  a purge against a rename elsewhere, driven as commands on two devices
  that settle only afterwards.
- Each asserts what the shell reads back: the label rows, and the notes
  that carried the label.
- Any case the document crate already answers is named in the test
  rather than re-proved — the application test asserts the surface, not
  the merge.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F109`'s `50-result.md` — the review that found it
- `core/crates/keepclone-core/tests/application_account.rs:401` — the
  settling test
- `core/crates/keepclone-document/tests/account_records.rs:190`, `:386`,
  `:407`, `:431` — the CRDT half, already covered
- `core/doc/architecture/application-api.md` — the label commands
