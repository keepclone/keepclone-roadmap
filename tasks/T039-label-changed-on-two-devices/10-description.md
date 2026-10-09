# Test what the app is told when two devices change a label at once

# Abstract

No test of the core's commands has two devices change the same label
before either has seen the other's change, for four races: a rename
against a rename, a rename against a move to the trash, a rename against
a delete for good, and a move to the trash against a note gaining the
label. These are the cases where a name a person typed can be lost or a
deleted one can come back, and what the app then reads back (the label
list, the chips on the notes that carry the label, and whether it is
told the labels moved) is untested.

# Context

`F109` put the label commands on the application API and pinned them
with one test that lets both devices settle after every step, the case
that cannot go wrong:

```yaml
core/crates/keepclone-core/tests/application_account.rs:695
  a_label_operation_loses_no_name_and_brings_none_back
```

Which label races are pinned today, and where:

```yaml
covered:
  delete for good vs a note gaining the label:      # B090
    facade: tests/application_purge.rs:95
      a_label_added_while_another_device_purges_it_ends_on_neither_note
      (and its undo, open-note and alias variants in the same file)
  two devices creating one name:                     # F098, B081, B051
    document: keepclone-document/tests/account_records.rs:147, :171
    engine:   keepclone-sync/tests/account_records.rs:318
    facade:   tests/application.rs:2527 a_merged_label and the tests
              over it (listed once naming the alias, chips, removal)
  two devices deleting different labels for good:    # B037
    engine:   keepclone-sync/tests/account_records.rs:739
not covered at the facade or in the engine:
  rename vs rename, one label:
    document only: keepclone-document/tests/account_records.rs:186
    live only (ignored, by hand): tests/live_convergence.rs:404
  rename vs trash: nowhere
  rename vs delete for good, one label:
    document only: keepclone-document/tests/account_records.rs:436,
    :457, :481
  trash vs a note gaining the label: nowhere
```

The document tests merge two maps by hand. The shipped path is
different: a rename and a delete for good each **cut** the labels
record's history (ADR-0040), and a device holding a concurrent write
rebuilds on the cut and writes its own value back
(`doc/architecture/history.md`). So which write a person ends up seeing
is decided by the engine, and no cargo test drives it.

`PurgeLabel` refuses a label that is not in the label trash (`B075`), so
a test here that deletes a label for good trashes it first, as the
labels screen does.

# Goal

The four uncovered label races are pinned where a shell meets them,
through the application API, and the covered ones are named rather
than proved again.

# Acceptance Criteria

- Each of the four races — rename against rename, rename against trash,
  rename against delete for good, trash against a note gaining the
  label — runs as commands on two devices that sync only after both have
  acted.
- After each, both devices read back the same label list, and the chips
  of a note carrying the label agree with that list on both devices.
- What ADR-0018 decides holds: a rename race ends on one of the two
  names and a rename-against-trash race on one of the two whole entries,
  never a name from one with the state of the other; a delete for good
  wins over a rename, and neither name is in any row the account keeps;
  a trash leaves the label on the note, and a restore brings its chip
  back on both devices.
- A device whose own label write lost is told the labels moved.
- Each claim holds whichever device syncs first.
- The races already covered (see Context) are named in the new tests'
  module doc, not proved again.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F109`'s `50-result.md` — the review that found it
- `core/crates/keepclone-core/tests/application_account.rs:695` — the
  settling test
- `core/crates/keepclone-core/tests/application_purge.rs` — the B090
  race, the pattern a two-device race test here follows
- `core/crates/keepclone-document/tests/account_records.rs:186`, `:436`,
  `:457`, `:481` — the CRDT half
- `doc/adr/0018-records-on-the-wire.md` ("The labels record",
  "Deleting a label"), `doc/architecture/account-records.md` ("Labels"),
  `doc/architecture/history.md` ("A removed name leaves the account")
