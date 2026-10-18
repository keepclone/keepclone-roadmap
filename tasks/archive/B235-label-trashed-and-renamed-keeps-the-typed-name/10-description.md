# Keep the typed name when a label is renamed on one phone and trashed on another

# Abstract

Two phones hold the label "errands". Before either syncs, the person
renames it to "chores" on one and taps Delete on the other, which moves
it to "Deleted labels". After both sync, in three cases of four both
phones show "errands" under "Deleted labels": the typed name is gone
and nobody chose "errands" last. In the fourth case both show "chores"
active and the delete is undone. Which one the person gets depends on
two numbers they never see. RFC016 decided: the label ends under
"Deleted labels" with the name "chores", on both phones, in every sync
order.

# Context

What the code does today, measured by T039 (its `50-result.md`, "What
the code does today", stable over 20 runs):

```yaml
rename "chores" on the laptop, Delete on the phone:
  laptop syncs first, either peer order:   "errands" under Deleted labels
  phone syncs first, laptop peer lower:    "errands" under Deleted labels
  phone syncs first, laptop peer higher:   "chores" active
rename against a delete for good:          the delete wins, every order
rename against a rename:                   the later sync's name, every order
```

Decided by the maintainer, RFC016 option a (accepted 2026-10-18): the
trash always wins and keeps the typed name. Both phones end with
"chores" under "Deleted labels", whichever syncs first; restoring it
brings back "chores". Both actions the person took survive, and no
outcome depends on sync order or on a hidden number.

The likely mechanism, read from the code in the RFC and not built:

```yaml
core/crates/keepclone-core/src/account/labels.rs
  trash_label writes with Write::KeepsEveryName (:112 or :122); a
    rename writes with Write::RemovesAName (:103), which cuts the
    labels record's history so the rebuild on the cut decides.
  so: a trash cuts as a rename does. Then every rename-against-trash
    race passes through the rebuild and the peer numbers no longer
    decide. The Write kind's name says "removes a name"; a trash
    removes none, so the name or its doc changes.
core/crates/keepclone-document/src/account/labels.rs
  Labels::replay (:335): where a phone's own value for an entry meets
    the value the cut holds, after a rebuild. For a trash and a rename
    of one label it writes trashed(<typed name>) instead of choosing
    one phone's whole entry. Its second caller (the adopted-record
    merge) needs the same rule.
  correction (preparation): the two values are not enough. Without the
    value this phone started from, replay cannot tell a trash made at
    the same time from a cut that left the label as it was, and would
    undo a phone's own rename-then-delete or restore. The rebuild has
    to hand that value over too (30-plan.md, Analysis).
core/crates/keepclone-core/tests/application_label_race.rs:330
  a_rename_and_a_trash_of_one_label_at_once_end_on_one_whole_entry:
    T039's test, asserting only that both phones agree; it then pins
    the winner.
```

Records this changes, all named in RFC016 and its engineering review:

- `ADR-0018`: a revision naming the winner of this race, dated the
  landing. The maintainer gave the word in RFC016.
- `ADR-0040`: the list of writes that cut an account record gains the
  trash of a label.
- `doc/architecture/account-records.md`, "Labels": "never a name from
  one and a state from the other" gives way to how name and state
  merge on a rebuild (V1); and the list of writes that cut.
- `doc/architecture/history.md`, "A removed name leaves the account":
  a trash cuts although it removes no name, and why.

Settled in preparation, by defaults open to veto (30-plan.md, "Open
to veto"):

- A label's name and state merge separately on a rebuild, against the
  entry the phone started from (V1). This is option a, applied the
  same way to the races next to it.
- A restore cuts, and so does a create that brings a trashed label
  back (V2, V3). Then a restore against a rename no longer depends on
  the peer numbers either.
- The deferred restore case and the adopted-record merge each get a
  test (V4, V5).
- A cut per trash or restore costs the other phone one more sync pass.
  A label set is small, so this is accepted.

Not in this task: telling the person what was dropped. No option in
RFC016 does, and the RFC names it a task of its own.

# Goal

A label renamed on one phone and moved to the trash on another, before
either syncs, ends in the trash under the typed name on both phones,
whichever syncs first and whatever the devices' peer numbers; restoring
it brings the typed name back.

# Acceptance Criteria

- In all four cases of T039's race (both sync orders, both peer
  orders), both phones end with the label under "Deleted labels" named
  as the renaming phone typed it, and a restore brings that name back
  as an active label on both.
- A label restored on one phone, by its Restore button or by creating
  its name, while the other phone renamed it, ends active under the
  typed name on both, whatever the peer numbers.
- A phone's own rename-then-delete, or its own restore, survives
  another phone's unrelated change to the labels.
- A rename against a rename, and a rename against a delete for good,
  behave as before and their tests still pass.
- The phone whose list moved is still told, as today.
- `ADR-0018` carries the revision, `ADR-0040` lists the trash and the
  restore among the cutting writes, and `account-records.md`,
  `history.md` and the core's sync docs say the rule; `cairn adr check`
  is clean.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- RFC016, accepted 2026-10-18 with option a; its body holds the
  mechanism and the records to change
- `T039`'s `50-result.md`: the measured outcomes, 16 cases, 20 runs
- `core/crates/keepclone-core/tests/application_label_race.rs:330`
- `core/crates/keepclone-core/src/account/labels.rs` `Write`,
  `core/crates/keepclone-document/src/account/labels.rs`
  `Labels::replay`
- `ADR-0018`, `ADR-0040`, `doc/architecture/account-records.md`,
  `doc/architecture/history.md`
