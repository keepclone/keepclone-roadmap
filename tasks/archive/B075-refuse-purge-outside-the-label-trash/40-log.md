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

## Review

Fresh reviewer, on `review/B075`: `112e335` rebased onto `cfd1ad4`
(one mobile editor commit ahead of `09c7c8f`; no conflict).

```yaml
seams, re-derived:
  Application::purge_label: >-
    resolve_label once. Some(Trashed) -> Account::purge_label(id as sent),
    which resolves again to the same target (one command at a time, no
    await). Some(Active) -> LabelNotInTrash { id as sent }. resolve never
    answers Merged (chain_end follows it) and filters Purged, so an alias
    answers for its label and a purged id or an alias ending in one is
    None -> NoSuchLabel. A read error -> refusal(error), nothing written
    (before, on_label let the edit meet it; same answer).
  no write, no event: >-
    a refusal calls only resolve_label (labels_view reads settings and
    the map); write_and_follow returns no events for a Refused reply.
  docs: >-
    messages.rs (PurgeLabel, LabelNotInTrash), application-api.md (the
    command table, the labels table, the paragraph beside DeleteForever)
    and mobile labels.md (refusals table, re-read, the race) match the
    code. The sentence is B068's (trash_actions.dart _restoredElsewhere,
    notes-list.md). frontend/ had the same hole and no sentence; its
    screen offered purge only on a TrashedLabel row, as mobile/ does.
    Nothing dropped.
  other senders: >-
    every other PurgeLabel through the shell (application.rs,
    application_purge.rs `purged`) trashes first; the record-level
    Account::purge_label callers are untouched, as the plan says.
gates:
  core:   fmt clean; clippy -D warnings clean; cargo test 990 passed,
          0 failed, 39 ignored (991 after the added test)
  mobile: dart format 178 files (0 changed); analyze no issues;
          flutter test 1169 passed (cfd1ad4's tests included)
  generator: regenerate changed nothing (git status clean); collision
          line printed nothing; generated diff is the variant and the
          renumbered tags
mutations (production code, restored after each):
  M1 purge any resolved label (drop the Trashed check): red —
     a_label_never_trashed, a_restored_label,
     a_restore_pulled_from_another_device,
     an_alias_of_an_active_label
  M2 NoSuchLabel instead of LabelNotInTrash: red — the three refusal
     tests in application_account.rs
  M3 Ok(None) -> account.purge_label: red —
     a_label_id_the_account_does_not_hold_names_itself,
     a_label_already_deleted_forever_is_no_such_label, and the added
     an_alias_of_a_label_deleted_forever_is_no_such_label
  M4 purge when the id is an alias, whatever its label's state: red —
     an_alias_of_an_active_label_is_refused_delete_forever
  M5 purge only a trashed label reached by its own id (the raw-entry
     reading): red — an_alias_of_a_trashed_label_deletes_that_label_forever
  M6 shell: no sentence for Failure_LabelNotInTrash (falls to `_`): red —
     the widget test
  M7 shell: no close-and-re-read for it: red — the widget test
changes:
  - core/crates/keepclone-core/tests/application_purge.rs: added
    an_alias_of_a_label_deleted_forever_is_no_such_label. The description
    says an alias ending at a purge answers NoSuchLabel and this task
    pins it; only the direct id was pinned. Green on the executor's
    code, red under M3. No production change.
```
