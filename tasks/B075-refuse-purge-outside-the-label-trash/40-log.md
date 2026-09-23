# Log — B075

## Baseline, at 09c7c8f, before any edit

```yaml
core:   fmt clean, clippy clean, cargo test 983 passed, 0 failed, 39 ignored
mobile: dart format 176 files (0 changed); analyze no issues;
        flutter test 1131 passed
```

## The plan against 09c7c8f

Written at 2bf9507, before F139, F137 and B080 landed. The seams hold;
only line numbers moved:

```yaml
application/labels.rs:   purge_label :102 -> :158, no_such_label :125 -> :181
account/labels.rs:       Account::purge_label :112 -> :122
application.rs:          PurgeLabel dispatch :378 -> :391
application_account.rs:  :361, :401 -> :463, :503
application-api.md:      :114 -> :116, :862 -> :968, DeleteForever :151 -> :183
labels_screen.dart:      _write :121 -> :123; _purge :186 unchanged
```

B080 (c79ead4) already changed `Account::purge_label`; this task stays
off it, as V8 said. F139's `trashed_at` is about notes and touches no
label seam.

## Deviations from the plan

- **The alias tests are in `application_purge.rs`, not
  `application_account.rs`.** That file already holds
  `two_labels_named_alike`, the only fixture that makes an alias; a
  second copy of it in the account tests would be two fixtures that can
  drift.
- `labels.rs` gains a `done()` helper that `on_label` and `purge_label`
  share, so the refusal mapping of an account error is written once.
- `00-meta.yml` was not moved to `in-progress`: the edit was refused by
  the session's permission check on the store, and the lead's brief
  forbids writing the store through roady. The status is the lead's to
  move.

## Red first

- Core, against today's `purge_label`: the restored, never-trashed and
  pulled-restore tests failed (`Done` where `LabelNotInTrash` was
  expected); the trashed, alias and already-purged tests passed, as
  pins should.
- Mutation: `Ok(None)` calling `account.purge_label` turned
  `a_label_already_deleted_forever_is_no_such_label` and
  `a_label_id_the_account_does_not_hold_names_itself` red.
- Mobile: mapping `Failure_LabelNotInTrash` to `_`, and dropping it from
  the re-read, each turned the new widget test red.

## Generator

The first `flutter_rust_bridge_codegen generate` in this worktree ran
`fvm install` (about two minutes). The second run changed nothing and
the collision line printed nothing; `mobile/.fvmrc` was left as it was.
The generated diff is `LabelNotInTrash` and the `Failure` tags after it
renumbered by one (41 -> 42 ...), nothing else.
