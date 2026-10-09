# Result — T074

Branch `doc/T074-how-a-trashed-label-comes-back`, cut from `e5e25a1f`;
tip `0166a47b`. Two commits, made by the executor under the lead's
permission:

```text
20acc53a test(core): pin how a trashed and a purged label answer a rename
0166a47b doc(core): say every way a label leaves the trash, and the name it gets
         (footer: Closes T074)
```

## Taken over by the lead

- `roady task ready`, `roady task start` and `roady task review`: the
  lead's; the executor ran no status command and committed nothing in
  the store.
- The commit: the lead passed its permission for the task branch.
- What to read: the lead named `core/CLAUDE.md`, the API doc's labels
  section, ADR-0018 and `cairn context` for each changed file.

## Summary

The core's API doc now says how a label leaves the label trash and
under which name: Restore under the name it was trashed with, a create
under the name as typed, a rename under the new name; each keeps its id
and its notes. A trap heading hands that rule to whoever edits
`Labels::rename` or the application's label commands. Two tests pin
what no test checked: a rename of a trashed label, and Trash, Restore
and Rename of a purged id. No behaviour changed.

The plan's veto rows V1 to V6 stand as written (the lead's decision);
the change rests on each of them.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| The API doc names the three ways out and the name each gives | `core/doc/architecture/application-api.md`, labels section: the RenameLabel row "a trashed label -> Done; active under the new name, its id and its notes kept"; the table under "Trashing keeps the name"; the trap heading "A create or a rename brings a trashed label out of the trash". `git grep` on `e5e25a1f` finds "comes back under what it was called" at :2052 and no trashed-label RenameLabel row; on the tip, the reverse | The claim is new on the branch, and the wrong one is gone |
| A rename of a trashed label answers `Done`, active under the new name, its id and its notes | `a_rename_brings_a_trashed_label_back_under_its_own_id_and_new_name` (`application_account.rs`). Mutation M1 — `Labels::rename` keeps a trashed entry trashed — fails it: "out of the trash" | The test can fail, and passes on today's code |
| Trash, Restore and Rename of a purged id answer `NoSuchLabel` and change nothing | `a_label_deleted_forever_is_no_label_to_trash_restore_or_rename`: each reply, the label list empty, and the server's row count unchanged after a pass. M5 (`on_label` without its refusal) fails the replies. M4 (the edit runs after the refusal, and Restore clears the purge marker) fails on the row count alone: left 3, right 2 | Both halves can fail; the row count sees a write every list misses |
| Core gates clean | `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test --no-fail-fast` (counts under Tests) | |

Mutations M2 (a purged entry rewritten as purged) and M3 (a refused
rename sent on to the account) leave every test passing, because
neither writes: Loro's map does not record a value set to what it
already is, and a rename the document crate refuses changes nothing.
The plan's risk "a purged entry written again as purged" is not a
write; the test's comment names the purge marker cleared instead.

The new tests use random ids, but no claim depends on their values or
order (one label, one note each), so they were not run 20 times.

## Changes

```yaml
core/crates/keepclone-core/tests/application_account.rs:
  R1 a_rename_brings_a_trashed_label_back_under_its_own_id_and_new_name;
  P1/P2 a_label_deleted_forever_is_no_label_to_trash_restore_or_rename;
  a no_such_label(id) helper, also used by the existing purged-id test
core/doc/architecture/application-api.md:
  labels section only — the table (RenameLabel's trashed and purged
  rows, CreateLabel's name as typed, Trash/Restore on a purged id), the
  "Trashing keeps the name" paragraph with the three ways out, a
  sentence that nothing brings a purged label back, and the trap heading
core/crates/keepclone-core/src/application/labels.rs:
  doc comments of trash_label and rename_label; no code
core/crates/keepclone-core/src/account/labels.rs:
  doc comments of rename_label (adds a purged label among the `false`
  answers) and trash_label (it said the same "comes back under it");
  no code
```

## Tests

| Check | Output | Result |
|---|---|---|
| `cargo fmt --check` | `T074-fmt.txt` | clean |
| `cargo clippy --all-targets -- -D warnings` | `T074-clippy.txt` | clean |
| `cargo test --no-fail-fast` | `T074-test.txt` | exit 0; 1622 passed, 0 failed, 57 ignored (main: 1620 and 57; the two new tests) |
| `cairn arch check` | chat | no findings |
| `cairn adr check` | chat | no findings |
| `cairn context` on both bound files | chat | the new trap is listed for both |
| `cairn context core/doc/architecture/application-api.md` | chat | no trap binds the page, as the schema wants |
| the model gate's three `awk` lines (`doc/toolbox.md`) | chat | all three print nothing |

Output files are in the scratchpad the lead named
(`/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`),
prefixed `T074-`, the mutation runs among them. No device;
nothing ran by hand against a stack.

## Documentation

- Updated: the API doc's labels section; four doc comments.
- Left alone: the `:315` PurgeLabel row (it stays true; the labels
  table now says the same for RenameLabel); `messages.rs` (Boundary);
  `mobile/doc/architecture/labels.md` (V6: the shell re-reads `Labels`);
  ADR-0018 (it says a trashed label is reversible, not how it returns).

## Follow-up

None filed.

Noticed: `Account::rename_label` hands the labels record to the engine
as a write that cuts history even when `Labels::rename` refused; M3
showed no row reaches the server for it. Not examined further.
