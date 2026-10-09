# Log

- 2026-10-09 lead: prepared with no signal, readied. The five defaults are the lead's decisions, open to veto. Core slot after T036.

## Execution

Branch `fix/T038-check-own-id-before-revoking`, cut from 100a68b7 (`main`).
The plan was written at 6ee846ce; T031 landed since.

Assumptions, checked before the first edit:

```yaml
guard is listing.current in revocation, nothing else decides the refusal:
  held. ThisDeviceCannotBeRevoked appears in application/devices.rs:60
  and messages.rs (the variant) only, outside tests.
Account's engine reads the meta table device.rs writes, without a write:
  held. SyncEngine::meta and core Storage::meta_get both call
  keepclone_storage::Storage::get; neither writes.
held id equals the row's device_id after Enrolment::enrol on one account:
  held. tests/enrolment.rs a_first_enrolment_keeps_the_id_it_introduced_itself_with
  pins it; open_account mints nothing (device_id() is called only from
  enrol and restore_keys).
fake server switches are public fns; a binary not calling one is clippy-clean:
  held. Every includer puts the module under allow(dead_code).
no task in flight edits the four code files:
  held. T036 and T039 plans name fake_server.rs and application_account.rs
  only to keep off them.
```

- The "Devices" paragraph the plan names at application-api.md:2364-2368
  sits at :2371-2375 on this tree; the edit is that paragraph, the one
  stating the refusal.
- The no-id test cannot fail on the base: the base already decides by
  the flag everywhere. It was run against a mutant whose no-id arm
  answers `false` instead, and fails there (Done instead of the refusal).
  The list-flag asserts were run the same way against a mutant that
  derives `DeviceListing.current` from the id (the rejected shape), and
  fail there.
- The no-id state is built as a second installation whose database held
  another account and enrols onto this one with no sign-out between
  (`Installation::moved_beside`); the test asserts the database holds no
  id before it acts.

- 2026-10-09 lead: executor tip ed6e325c, one commit over 100a68b7 (main); no signal. Reviewed at ed6e325c in agent2, detached at the tip (agent3 holds T035's review; the branch ref stays).

- 2026-10-09 lead, review round 1: exit accept, 0 blocking, 1 non-blocking finding (the no-id case answering true survives the suite; veto row 2's reason is unpinned), no RFC; the reviewer ran every probe itself in agent2. The lead sends it back as a one-test fold-in for a re-check.

## Review round 1

- Finding (no-id case answering `true` survives the suite): taken. Added
  `a_database_holding_no_id_still_revokes_another_device` in the moved
  setup: the other device's row, which the server does not flag, is
  revoked. Against the mutant `None => true` it fails ("left: Refused {
  failure: ThisDeviceCannotBeRevoked }, right: Done"); the mutant was
  reverted. Commit 4e21bade, on top of ed6e325c, the task id in its body.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, no RFC; the reviewer re-ran the test file, fmt and the arch check (the executor ran clippy on the tip). Tip 4e21bade, two commits over 100a68b7.

- 2026-10-09 lead: rebased onto 6aaa2ebd (main after T042, mobile only) with no conflict; tip 8ce89dee. After the rebase: cargo fmt clean, clippy clean, cargo test 1722 passed 0 failed. Accepted.
