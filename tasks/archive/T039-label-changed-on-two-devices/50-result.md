# Result — T039

Branch `test/T039-label-changed-on-two-devices`, tip `464892b1`:
rebased onto ae32cfc7 (T036 landed) with no conflict; first cut from
630c580d.

Steps the lead took over (its brief): `roady task start`, `roady task
review` and the store commit. This session committed the worked
repository, with the lead's permission.

## Commit

```text
test(labels): pin what two devices read after changing one label at once

Four races had no test above the document crate: a rename against a
rename, against a trash and against a delete for good, and a trash
against a note gaining the label. The shipped path cuts the labels
record and rebuilds on the cut, so the outcome is the engine's and was
untested. Each race now runs through the application API in both sync
orders and both peer orders, and pins the label list, the note's chips,
that a pass moving the list tells the shell, and for the delete for
good that the account's one checkpoint spells neither name.

Closes T039
```

## Summary

One new test file, `application_label_race.rs`, with one test per race.
Each test runs four cases: either device syncs first, and either device
is the lower peer. In each case both devices act before either syncs,
each reads its own write back, then both sync until two rounds in a row
send no row and move no list.

Where to look: `Race::settle` and `told_pass` (the "told" claim, checked
on every pass), `Race::agreed_list` (one list on both devices, chips as
that list promises), and `assert_the_account_keeps_only_the_marker`
(the byte search, and why it is bytes).

No source changed. No winner is pinned for rename against rename or
rename against trash (V2); what the code does there is below for the
maintainer.

## What the code does today

Stable over 20 runs; "peer" is the number a device writes as.

- **A rename against a rename:** the device that syncs **second** keeps
  its name, whatever the peers. The name typed on the device that synced
  first is gone on both devices, and that device is told the labels
  moved.
- **A rename against a trash:** in three cases of four the trash wins.
  The label ends in the label trash under its **old** name on both
  devices, and the name the person typed is gone. The rename wins only
  when the device that trashed syncs first **and** the renaming device
  has the higher peer number. So in that sync order, which side wins is
  decided by two internal numbers, not by anything the person did.
- A rename against a delete for good: the delete wins in all four, as
  ADR-0018 says.
- A trash against a note gaining the label: the label is trashed on
  both, the note keeps it, and a restore on either device brings the
  chip back on both.

In every case both devices end on the same list, on one of the two whole
entries, and never on a mix. No label entry was lost and no second entry
appeared.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
| --- | --- | --- |
| Four races, commands on two devices, synced only after both acted | the four tests; each asserts each device's own write in its list before the first sync | each device's write was made and read back before any sync, in every case |
| Same list on both; chips agree with it | `Race::agreed_list` in every test; scratch edit drawing trashed labels as chips | lists equal and chips as promised in all 16 cases; the edit failed both trash races on "the laptop's chips" |
| ADR-0018 holds: one of two names; one of two whole entries; delete for good wins and neither name is in any row; trash leaves the label on the note and a restore brings the chip back on both | rename tests assert `list == laptop_wrote \|\| list == phone_wrote`; purge test asserts the label gone, the note without it, one checkpoint row, and a fresh device's database file without "errands" and "chores" but with "home"; trash test restores and checks chips on both | all hold in all four cases. With both purge defences (`repair_purged`, the guard in `Labels::write`) removed in a scratch edit, the purge test failed "the account keeps chores" while the list read back still showed the label gone |
| A device whose own write lost is told | `told_pass` on every pass, plus `assert_told_where_it_lost`; scratch edit making `announce_labels` compare only the count of entries | all pass; with the edit all four tests fail at the race step on the losing device |
| Each claim holds whichever device syncs first | `CASES`: both sync orders × both peer orders | all 16 cases pass, 20 runs in a row |
| Covered races named, not proved again | the file's module doc | names B090, F098/B081/B051 and B037 with their test names |
| fmt, clippy, test clean | `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test --no-fail-fast` in `core/` | all clean on `464892b1`; the tests: 99 binaries, 1730 passed, 0 failed, 57 ignored (the live tests) |

## Changes

```yaml
core/crates/keepclone-core/tests/application_label_race.rs:
  new — the four races, four cases each; the module doc names the
  covered races
core/doc/architecture/application-api.md:
  a row for the new file in the test list
core/doc/slices/application/application.md:
  the tests line names the new file
```

## Tests

- `cd core && cargo fmt --check`: clean.
- `cd core && cargo clippy --all-targets -- -D warnings`: clean.
- `cd core && cargo test --no-fail-fast` on `464892b1`: 99 test
  binaries, 1730 passed, 0 failed, 57 ignored (the live tests, which
  need a server).
- `cargo test -p keepclone-core --test application_label_race`, 20 runs
  in a row: 4 passed each time; the outcome of every case was the same
  in each run.
- `cairn arch check`: no findings.

## Documentation

Index rows only. `doc/architecture/account-records.md` and the ADRs are
untouched: no sentence names a winner (lead's decision on S1).

## Follow-up

- S1 stays the maintainer's: which should win when a rename and a trash
  of one label race. The facts above are what the RFC would start from.

## Noticed

- The purge race is held twice over: the purged-id guard in
  `Labels::write` and `repair_purged` in `keep_labels` each keep the
  name out alone; only with both removed does the name stay. Nothing
  pins either one alone at this level.
- `labels_rows` cannot say what a row holds: the keyring is private to
  `support/two_devices.rs`. F109's `a_label_operation_loses_no_name_and_brings_none_back`
  checks only that one checkpoint is left, which a name written back
  under a purged id would pass.
- `core/doc/slices/application/application.md:102` is left as a short
  line after the insert (reviewer's nit, not rewrapped after the review).
