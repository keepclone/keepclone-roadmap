# Result — B090

## Commit

```text
fix(labels): finish a purge on notes another device labelled meanwhile

A purge strips only the keys its device has seen. An AddLabel, or an
undo restoring one, made on a device that had not pulled the purge
wrote a key that survived the merge, and nothing took it off: the
note kept an id resolving to nothing, on every device.

Whichever device holds both strips it after the pull: every note when
the pull purged an id not purged before (an alias chain landing on a
purge included), otherwise only the notes the pull received. A device
that knows the purge puts the id on no note.

Closes B090
```

## Summary

After every engine run (pass, bootstrap, flush) and a refresh of the
open notes that succeeded, the account takes off each note every id
whose own entry or alias chain ends at a purge (`purged_among`), stored
notes in one write, open notes through `Session::strip_labels` outside
undo and marked for their editor. The scope is the lead's flip of the
plan's default: every note only when the purged set grew across the
run, the received notes otherwise, none without a purge. The engine
gains a received-records set to answer "the received notes". Both add
paths refuse an id that ends at a purge. ADR-0018 gains a dated
revision and says in its body why the pull strip is neither the
rejected cleanup-on-write hook nor a clever intake.

Where to look: `strip_purged_after_pull` and `sweep` in
`account/labels.rs`; `refresh_after` in `account.rs`.

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:  received_records, take_received_records
core/crates/keepclone-sync/src/pass.rs:    apply_page records each applied row's record id beside
                                           the row count
core/crates/keepclone-core/src/account.rs: the purged set read before each engine run;
                                           refresh_after strips after a successful refresh;
                                           notes_read_after_pulls counts what the strip reads
core/crates/keepclone-core/src/account/labels.rs:
  - strip_purged_after_pull, the sweep and its scope (Sweep, sweep)
  - strip_notes / note_edits, shared with purge_label (its writes unchanged)
  - purged_label_ids, label_ends_at_purge
  - four unit tests pinning the scope
core/crates/keepclone-core/src/account/notes.rs: the add guard in set_note_label and edit_note
core/crates/keepclone-core/tests/application_purge.rs: twelve two-device tests
core/doc/architecture/document.md:        trap "A purge strips only the keys its device has seen";
                                          strip_labels' line names the pull strip
core/doc/architecture/application-api.md: the pull strip and the add guard under Labels;
                                          a sentence under The events
doc/adr/0018-records-on-the-wire.md:      Deleting a label, No cleanup-on-write hook,
                                          revised + 2026-09-23 revision
```

## Tests

```yaml
cargo fmt --check:                           clean
cargo clippy --all-targets -- -D warnings:   clean
cargo test:                                  971 passed, 0 failed, 39 ignored (baseline 955)
git status --porcelain core/bindings/flutter mobile/packages: nothing
cairn adr check:                             no findings
cairn context (labels.rs, pass.rs):          names the new trap
```

Red first: at 42181a1 five of the seven integration tests fail (add,
undo, alias, both add guards); the unknown-id and convergence tests
pass there and are pinned by their mutations. Every load-bearing test
went red under its mutation (40-log.md has each mutation exactly). The
plan's convergence mutation ("writes a note even when nothing was
stripped") cannot fail the test, because the engine stores an unchanged
document as no edit; the rewrite-on-read mutation does fail it. Five
more tests pin the received-notes check alone, the strip's place after
the refresh, the add guard's chain walk and the scope at the call site
(through `notes_read_after_pulls`: the before-set and the drain of the
received set each have a mutation that turns it red).

## Documentation

document.md carries the trap: the mechanism, the scope table, the
residual (a strip lost after its pull is redone only for a note a later
pull brings) and the add guard. application-api.md says what a shell
sees. ADR-0018's body and revision say the strip reaches a concurrent
key and why that is not the rejected hook. ADR-0013 and ADR-0039 were
re-read and left alone; sync.md documents no engine drain API, so the
received set is described in the trap only.

## Follow-up

- A purged label added to a note that does not exist answers `Done`
  through `set_note_label` (the guard runs before the lookup), where it
  answered `NoSuchNote`. Harmless; not filed.
