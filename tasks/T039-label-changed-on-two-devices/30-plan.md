# Plan — T039

## Open to veto

Closed by the preparer under a lead, with the default that has the best
grounding. Each stands unless the maintainer says otherwise.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | Which races does the task pin? | Four: rename vs rename, rename vs trash, rename vs delete for good, trash vs a note gaining the label. Not delete for good vs a note gaining the label, nor two devices creating one name | Those two are already pinned at the facade (B090 in `application_purge.rs`; B081/B051 in `application.rs` over `a_merged_label`) and in the engine (F098). The four have no cargo test above the document crate, and rename vs trash has none anywhere |
| V2 | Which winner does a test pin in the rename vs rename and rename vs trash races? | None. It pins what ADR-0018 and `account-records.md` promise: both devices read the same entry, and it is one of the two whole entries the devices wrote | No ADR says which side wins; ADR-0018 says "one register" and Loro's order, and the shipped path is decided by which device rebuilds on whose cut (see Analysis). Pinning a winner would pin a mechanism. Rename vs trash is also signal S1 below |
| V3 | What is "what the shell reads back"? | `Command::Labels` (names, `trashed`), the chips of a note carrying the label in an open Notes view (`Card::labels`), and whether a pass raised `LabelsChanged` on a device whose read-back moved. For the delete-for-good race, also that no row of the labels record holds either name (`labels_rows`, as F109's test does) | These are the three surfaces a shell redraws from. The row check is ADR-0018's "the name is gone from the server", and a concurrent rename is the one way a second name for that label reaches the server |
| V4 | Does each claim have to hold whichever device syncs first? | Yes, both orders, for each race | On the shipped path the outcome depends on who rebuilds on whose cut, so a claim tested in one order says nothing about the other. Peer order (`shell_on_peer`) is the executor's choice where it moves a tie-break |
| V5 | Trash vs a note gaining the label: what is pinned past the trash? | That the note still carries the label (no chip while trashed), and that a restore on either device brings the chip back on both after a sync | ADR-0018: a trash touches no note and is reversible. The restore is what shows the note was not touched |
| V6 | Where do the tests go? | A new file `core/crates/keepclone-core/tests/application_label_race.rs`, over `support/two_devices.rs` unchanged, with a row in `application-api.md`'s test list and in the slice page's tests line | Precedent: `application_purge.rs` and `application_delete_race.rs` each hold one family of two-device races. `application_account.rs` is 1300 lines and is where T038's device-revoke test is likely to land |

No question here needs an ADR change. One question goes to the lead
instead of a default:

**S1 — rename vs trash, which should win?** ADR-0018 leaves it open
("one register", Loro's order); `account-records.md` promises only "one
whole entry". By reading, the shipped engine makes the trash win
whenever the renamer's cut is sealed before it pulls the trash: the
renamer lets the trash row go as written before its cut, and the trasher
rebuilds on the rename's cut and writes its own `trashed:<old name>`
back (`keepclone-sync/src/apply.rs:30-38`, `rebuild.rs:1-11`). The name
the person typed is then gone on both devices, and the label sits in
the label trash under its old name. Not run: this preparation built
nothing. The plan holds either way: V2 pins only the documented claim.
If the lead picks "the trash wins", the test also asserts it and
`account-records.md` says it in one sentence; if "the rename wins", that
is a code change and a task of its own, not this one.

## Analysis

### What the code does today, per race

```yaml
rename vs rename (one label):
  write:    RenameLabel -> Account::rename_label
            (account/labels.rs:97) writes active:<name> with
            Write::RemovesAName, so the labels record is cut
  merge:    both devices cut. The device that pulls the other's cut
            rebuilds on it and writes its own value back
            (MapRecord::rebuild, keepclone-document/src/loro/
            map_record.rs:144) and owes a cut of its own; the other
            then takes that cut whole. One name on both.
  ADR:      ADR-0018 — one register per id; ADR-0040 — every device
            rebuilds on a cut, replaying what the cut does not hold
  covered:  document crate :186 (maps merged by hand, no cut);
            live_convergence.rs:404 (ignored, needs a backend)

rename vs trash (one label):
  write:    the rename cuts; TrashLabel (account/labels.rs:110) writes
            trashed:<name> with Write::KeepsEveryName, a plain delta
  merge:    see S1. The trash row reaches the renamer as written
            before its cut and is let go; the trasher rebuilds on the
            rename's cut and writes trashed:<old name> back
  ADR:      ADR-0018 one register; account-records.md "a rename and a
            concurrent trash of one label settle on one whole entry"
  covered:  nowhere

rename vs delete for good (one label):
  write:    the purger sends TrashLabel then PurgeLabel (B075); the
            purge writes the marker purged/<id> and the bare entry,
            strips the id off every note, and cuts
  merge:    the marker wins on every device: Labels::rename refuses a
            purged id, and keep_labels
            (keepclone-sync/src/account_records.rs:217-242) runs
            repair_purged after a pass, writes `purged` back over a
            name left under a marked id, and marks a cut due
  ADR:      ADR-0018 "Deleting a label": final, the name is gone from
            the server, every device and history
  covered:  document crate :436, :457, :481 (by hand, no cut); no
            engine or facade test of the same label

trash vs a note gaining the label:
  write:    AddLabel on one device writes the id into the note; the
            trash on the other touches no note
  merge:    note and labels record are different records; both land.
            The card draws only active labels (application.rs:908-938,
            active_carried), so no chip while trashed; RestoreLabel
            makes it active again and the chip comes back
  ADR:      ADR-0018 "Deleting a label", tier 1: free, reversible, no
            note touched
  covered:  nowhere
```

### What is already pinned, and by which task

```yaml
delete for good vs a note gaining the label:
  B090  tests/application_purge.rs:95
        a_label_added_while_another_device_purges_it_ends_on_neither_note
        plus :162 (undo), :206 (alias), :377 (open note)
two devices creating one name:
  F098  keepclone-document/tests/account_records.rs:147, :171
        keepclone-sync/tests/account_records.rs:318
        tests/live_convergence.rs:386 (ignored)
  B081  tests/application.rs:2555
        a_merged_label_is_listed_once_naming_the_id_it_merged_away
  B051  tests/application.rs:2633-2700 — chips and removal by either id
renames of two different labels at once:
  B037  keepclone-sync/tests/account_records.rs:535
```

### What the shell is told

`Application::announce_labels` (`application/labels.rs:125-143`)
compares the entries with the ones it last announced and raises one
`LabelsChanged` when they differ. Pulled changes are covered in general
(`tests/application_sync.rs:2217-2356`); no test asks it of a device
whose own write lost a race.

### Test support that exists

`tests/support/two_devices.rs`: `TwoDevices::shell`, `shell_on_peer`,
`send`, `sync`, `sync_as` (answers the events), `labels`,
`label_names`, `create_label`, `create_note`, `open_view`, `cards`,
`labels_events`, `labels_rows`, `CADENCE`. Each race file defines its
own `settle` (`application_purge.rs:37`, `application_account.rs:1283`).

## Implementation Strategy

1. **One new test file, one race per test group.** Each test arranges a
   label (and, where it matters, a note carrying it) synced on both
   devices; then each device sends its command before either syncs;
   then both sync until quiet.
2. **Assert the surface, not the merge.** After the sync, on both
   devices: the label list, the chips of the note, and whether the
   device whose own write lost was told. The merge itself is the
   document crate's, named in the module doc.
3. **Both sync orders.** Each claim runs with each device syncing
   first (V4).
4. **Every assertion must be able to fail.** A claim that "both read the
   same list" passes on two devices that never synced if neither wrote:
   each test also shows the losing write was made (the device read its
   own write before syncing).
5. **Index the file** in `application-api.md`'s test list and the slice
   page's tests line.

Rejected on the way:

- **Driving `Device` methods instead of commands.** The task is what a
  shell is told; `live_convergence.rs` and the document crate already
  ask the account and the map.
- **Pinning a winner for rename vs rename or rename vs trash.** V2, S1.
- **Re-proving B090's and F098's races at the facade.** They are
  pinned; the module doc names them.
- **Extending `support/two_devices.rs`.** Everything needed is there; a
  change there recompiles every two-device test file and is shared with
  every task in the core.

## Files to Modify

```yaml
core/crates/keepclone-core/tests/application_label_race.rs:
  new — the four races, a module doc naming the covered ones
core/doc/architecture/application-api.md:
  one row in the test list (around :2698), beside application_account.rs
core/doc/slices/application/application.md:
  the tests line (around :99) names the new file
doc/architecture/account-records.md:
  only if the lead answers S1 with "the trash wins": one sentence under
  "Labels" saying so
```

## Task Checklist

1. Check the assumptions under "Definition of done" against the tree.
2. Write the rename vs rename tests: one name on both devices, one of
   the two; chips agree with the list; the device whose name lost is
   told; both sync orders.
3. Write the rename vs trash tests: one whole entry on both devices,
   active under the new name or trashed under the old one, never
   `trashed` under the new name nor active under the old; chips agree
   (none when trashed); the losing device is told; both sync orders.
   Record in `40-log.md` which side won in each order.
4. Write the rename vs delete-for-good tests: the label is in neither
   list, the note carries no chip on either device, no row of the
   labels record holds the old or the new name, the renamer is told;
   both sync orders.
5. Write the trash vs gaining-the-label tests: the label is trashed on
   both, the note shows no chip on either; a restore on one device, then
   a sync, shows the chip on both; both sync orders.
6. Module doc: what the file pins, and the covered races with their
   test names (V1).
7. Show each new claim can fail: break it in a scratch edit, see the
   test fail, revert.
8. Index rows in the two docs.
9. Run the product checks.

## Boundaries

- **No source change under `core/crates/*/src/`.** This is a test task.
  If a race shows a defect (two devices reading different lists, a
  name coming back after a delete for good, a chip on one device and
  not the other), stop, log it, and report it: a fix is a task of its
  own (`--milestone none` unless it loses data).
- **Do not touch `tests/support/two_devices.rs` or `tests/support/`.**
  Shared by every two-device test and by T036's claim.
- **Do not edit `application_account.rs`, `application_purge.rs` or
  `application.rs`.** The F109, B090 and B081/B051 tests stay as they
  are; T031 edits `application.rs` and T038 may add to
  `application_account.rs`.
- **Do not assert which side wins** in rename vs rename or rename vs
  trash unless the lead answers S1 (V2).
- **No ADR edit.** `account-records.md` only on S1's "trash wins".
- **No message, command or `Failure` change**, so no binding
  regeneration.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check        # the slice page was edited
```

A core message does not change: no command, reply, event or `Failure`
is added or altered.

Assumptions about the tree, to check before the first edit:

- `TrashLabel` writes with `Write::KeepsEveryName` and `RenameLabel`
  and `PurgeLabel` cut (`core/crates/keepclone-core/src/account/
  labels.rs:97-160`).
- `PurgeLabel` refuses a label not in the label trash (B075).
- `support/two_devices.rs` offers `shell_on_peer`, `sync_as`,
  `labels_events` and `labels_rows` as listed in the Analysis.
- No test file named `application_label_race.rs` exists.
- The covered races are pinned by the tests named in the Analysis at
  roughly those lines.

## Shared with tasks in flight

```yaml
T031 (review):  edits tests/application.rs, application_sync.rs,
                application_rows.rs and core/doc/architecture.md — none
                touched here. Its change to application-api.md (if any
                lands through T030) is in another section
T035 (in progress), T036 (ready):  tests/session.rs only — not touched
T038 (being prepared, device revoke):  likely application_account.rs
                and application-api.md's "Devices" section. Shared file:
                application-api.md, a different section (the test list)
shared files:   core/doc/architecture/application-api.md (test list
                only); core/doc/slices/application/application.md
                (tests line only)
```

## Risks

- **A race turns out not to converge**, or a name comes back. That is a
  defect found, not a failing test to bend: Boundaries say stop and
  report. What would show it: the two devices' lists differ after the
  sync, or `labels_rows` holds the renamed name.
- **A claim that cannot fail.** If the losing write was never made (a
  refused command, a device that synced too early), both devices agree
  trivially. Step 4 of the strategy and checklist step 7 are against it.
- **A sync-order claim that is really a peer tie-break.** If one order
  only passes for one peer order, the claim names the wrong cause;
  `shell_on_peer` is how the executor tells.
- **Too few passes.** A cut, a rebuild, a let-go row and a repair each
  owe one more pass; a `settle` that stops early reads a state halfway.
  What would show it: a test that passes only with more rounds.
