# Log

- 2026-10-09 lead: prepared; the preparer reported signal S1, "which should win when one device renames a label and another trashes it at the same time?" (ADR-0018 names no winner; the code appears to let the trash win and lose the typed name on both devices). Lead's handling: not decided and no RFC yet; V2 stands (the tests pin no winner for rename vs rename and rename vs trash, only that both devices converge on one whole entry), and no sentence naming a winner goes into account-records.md. What the tests show the code does is written in the result for the maintainer; whether that is the wanted rule is their question, raised in the kickoff. Readied; core slot after T036 and T038.

## Execution (2026-10-09, executor under the lead)

Branch `test/T039-label-changed-on-two-devices`, tip `586a6b69`, cut from 630c580d in the agent3 slot as the lead's brief said (not from `main`). The lead took over `roady task start`, `roady task review` and the store commit; this session committed the worked repository with the lead's permission.

Assumptions under "Definition of done":

- `RenameLabel` cuts (`Write::RemovesAName`), `TrashLabel` does not (`Write::KeepsEveryName`), `PurgeLabel` cuts: held (`account/labels.rs:93-160`).
- `PurgeLabel` refuses a label outside the trash (B075): held, `Failure::LabelNotInTrash`.
- `support/two_devices.rs` offers `shell_on_peer`, `sync_as`, `labels_events`, `labels_rows`: held. It also offers `a_database_file` and `TwoDevices::device_at`, which the purge check uses.
- No `application_label_race.rs`: held.
- Covered races at roughly the named lines: held, lines shifted (B081's test is at `application.rs:2591`, not 2555; the engine's B037 race is `account_records.rs:739`, the plan's analysis said 535, which is a rename of two *different* labels).

Plan corrections:

- **The rows check could not fail on its own.** `labels_rows` gives sealed rows, and the keyring that opens them is private to `two_devices.rs`, which the Boundaries forbid touching. Reading the label back says nothing either: a purge marker makes every read of the id say `purged` whatever name the entry still holds (`Labels::entries`, `keepclone-document/src/account/labels.rs:102`). So the test opens a fresh device over a database file of its own, lets it pull the one checkpoint, and searches that file's bytes for both names, with an untouched label "home" as the control that the search reads the record.
- **Peer order is part of every case.** Each race runs four times: either device syncs first, and either device is the lower peer (`shell_on_peer`). Peer order turned out to decide one cell (below), so this was needed.
- **"Told" is pinned per pass, not only for the loser.** Every pass, in the arrangement too, that moves the list a device reads must raise `LabelsChanged`; the loser check comes on top.

Which side won, per case (stable over 20 runs of the file; peer = the number `shell_on_peer` gave):

```yaml
rename vs rename (laptop "chores", phone "tasks"):
  laptop syncs first, either peer order: "tasks"   # the phone's
  phone syncs first, either peer order:  "chores"  # the laptop's
  i.e. the device that syncs second keeps its name
rename vs trash (laptop renames to "chores", phone trashes "errands"):
  laptop syncs first, laptop peer 1:  trashed "errands"
  laptop syncs first, laptop peer 2:  trashed "errands"
  phone syncs first,  laptop peer 1:  trashed "errands"
  phone syncs first,  laptop peer 2:  active "chores"
rename vs delete for good: deleted in all four
trash vs a note gaining the label: trashed, the note keeps the id, a
  restore brings the chip back on both, in all four
```

Scratch edits to show the claims can fail (each reverted with `git checkout -- <file>`; the tree was clean after each):

- `announce_labels` compares only the number of entries (`application/labels.rs:138`): all four tests fail at the race step, on the device whose list moved without being told (rename: "chores" to "tasks"; trash: active to trashed; purge: "chores" to gone).
- Dropping `announce_labels` from a record pass (`application/record.rs:257`): all four fail, already in the arrangement.
- Cards draw a trashed label as a chip (`application.rs` `active_carried`): the two trash races fail on "the laptop's chips".
- The purge race survived each of its two defences removed alone: `repair_purged` off in `keep_labels` (`keepclone-sync/src/account_records.rs:232`), and the purged-id guard off in `Labels::write` (`keepclone-document/src/account/labels.rs:417`). With both off it fails with "the account keeps chores" in the third case (phone syncs first, laptop peer 1; the two laptop-first cases passed), while the list read back still showed the label gone. The byte check is the only part of the test that sees this.
- Not broken by a scratch edit: "one whole entry, never the name of one with the state of the other". The entry is one encoded text value, so no one-line edit splits it; the evidence is the comparison with the two lists each device read before syncing.

## Rebase (lead's request)

Rebased onto ae32cfc7 (T036 landed), no conflict; the tip moved from `586a6b69` to `464892b1`. fmt, clippy, `cargo test` and `cairn arch check` rerun on the new tip: all clean, 1730 passed, 0 failed, 57 ignored.

## Review round 1 (2026-10-09, fresh reviewer, tip `464892b1`, base ae32cfc7)

Exit: accept.

- Checks rerun: fmt and clippy clean; `cargo test --no-fail-fast` 99 binaries, 1730 passed, 0 failed, 57 ignored; `cairn arch check` no findings; the new file 5 runs, 4 passed each.
- Mutations rerun, each reverted: trashed labels drawn as chips fails both trash races on "the laptop's chips"; both purge defences off fails "the account keeps chores" (phone syncs first, laptop peer 1); `announce_labels` comparing counts fails all four on "... and it was not told".
- "What the code does today" checked twice: derived from `pass.rs` (pull, then seal, then push), `seal.rs` (the cut is made at seal), `apply.rs`/`rebuild.rs` (a cut pulled before one's own seal is rebuilt on; a delta pulled before it merges by Loro's order), and printed per case in a scratch run. Both agree with the result.
- The byte search can fail (the purge mutation) and reads only the client's own database; no server content is read in clear.
- V2 holds: no winner in the module doc, `application-api.md` or the slice page.
- Nit: `core/doc/slices/application/application.md:102` leaves a short line ("over the phases and") after the insert.

- 2026-10-09 lead: review round 1, exit accept, 0 blocking findings, 1 nit (in the result's Noticed), no RFC from the review; the reviewer ran every probe itself. Reviewed in slot agent3 detached at the tip 464892b1 (rebased onto ae32cfc7 before the review, no conflict). The preparer's signal S1 (rename against trash) is now RFC016, drafted from the result's "What the code does today"; it blocks nothing, T039 pins no winner. Accepted at 464892b1; main at ae32cfc7.
