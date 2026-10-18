- 2026-10-18 lead: prepared under a lead; ready, no signal. V3 (a removed name stays in the phone's database until the server stores the cut, usually the same pass) is the row the maintainer should see; open to veto. Waits for a core slot.

## Execution (2026-10-18, under the v2.1 lead, agent2 at 89a03e26)

Assumptions, checked against the tree before the first edit:

- The seal stores the cut as the document in the transaction that
  queues the cutting row: held (`seal_as`, the `cut_to` branch).
- At most one cutting row queued per record: held for `cut()` and the
  fold. The reseal after a pull keeps a held row (`hold.is_some()`)
  beside the new one. It does not matter here: the copy is on the
  record, not on a row.
- `rebuild::on_cut` is the only answer to `BehindCut` on an account
  record, and it rewrites the row from `RecordRow::new`: held
  (`apply.rs` `Imported::RecordBehindCut`).
- `retire` is the only place a stored row is retired: held; it is
  called from the push's ack and from a pull that brings back a row
  still in the outbox (`apply_pulled`). Both are covered.
- `RecordRow` is built only inside `keepclone-sync`: held; every other
  site uses `..RecordRow::new`.
- A held call: I did not hold the push call itself. The test runs B's
  whole pass as soon as A's status shows a queued row (A has pulled and
  sealed) and before A's next call is polled. Same effect: B's cut lands
  between A's pull and A's push, and the test asserts the server refused
  A's checkpoint as behind.
- The sync crate is unchanged between the plan's base `dd3a1423` and
  `89a03e26`.

Probe (step 2): the loss is real. On the base, A's rename against B's
trash ended `trashed(errands)` on both devices in the first case.

Why, found with a throwaway document-crate probe (deleted again): Loro
keeps the frontier change above the cut's root, so the newest change
*is* found by `keys_beyond`. Two different things lose it:

- `started_from` is read at the root, whose state already holds A's own
  value. `Labels::replay` then sees "A did not change this label" and
  takes the cut's entry. So a single label rename is lost.
- A key written before another key in the same cut is below the root
  and is not replayed at all. So a single device rename or a single
  purge survives on the base (devices and purge ignore `started_from`),
  but a purge followed by another label write, or two device names in
  one pass, is lost.

First drafts of the purge and device tests passed on the base for that
reason. Both now write a second key after the one that matters, and
both fail on the base.

Changes against the plan:

- The device-rename test first raced two devices creating the devices
  record. That is the adopted-record merge, not a cut, and no refusal
  happened. It now names one device and settles first.
- The purge test cannot use `assert_the_account_keeps_only_the_marker`
  (it looks for "home", which the test renames). It checks both
  devices' own files instead.
- `storage.rs` pinned `LATEST_VERSION == 13`. The new step moves it:
  the pin moved to a new test of step 14, and every rewinding test runs
  the new `BEFORE_STEP_FOURTEEN` first. This is the pattern each step so
  far followed, not a changed behaviour.
- `blobs.rs`'s unit test `a_file_at_step_nine_...` rewinds the schema
  by hand and failed on the new column ("duplicate column name:
  uncut_document"). It now drops that column first, like the storage
  tests. A file not in the plan's list.
- `doc/security.md` says nothing about when a name leaves the device, so
  it is left alone, as the plan allowed.
- `two_devices.rs`: `shell_on_peer_at`, so the race file can read each
  device's database file.

A6 can fail: with the drop in `retire` switched off, the same-label test
fails with "the laptop keeps errands".

The race file now takes about 38 s, up from 9 s.
- 2026-10-18 lead: review round 1, exit back, 2 findings (no test of seal.rs uncut_of's second-cut branch, plan row V5, the reviewer's mutation M2 survives the suite; storage.md:66-67 'the window is one pass' now false when a cut's push failed, contradicting history.md); no RFC; the reviewer ran every probe. The executor fixes both, folds in the sync.md trap's narrowing, notes seal.rs superseding_base under Noticed, and rebases onto 04eee9fc.

## Answer to review round 1

- Rebased onto `04eee9fc` with no conflict. The fixes are folded into
  the one commit; the tip is `894df817`.
- Finding 1 (V5 untested): new test
  `a_change_kept_through_a_second_unstored_cut_survives_the_overtaking`,
  the reviewer's shape: A renames "errands" to "chores", push 503; A
  renames "home" to "house", push 503; B trashes "errands" and syncs;
  both settle. Under the mutation (the `Some(kept)` arm of `uncut_of`
  answering `record.document.clone()`) it fails: `trashed(errands)`
  where `trashed(chores)` is due. On the tip it passes, 20 of 20 race
  file runs. `a_push_failed_overtaken` is split so the test can fail a
  push without B syncing.
- Finding 2: `storage.md`'s trap now says a name removed by a cut stays
  in the database until the cut is stored when its push fails, and
  points to `history.md`.
- Folded in: `sync.md`'s trap no longer says a lost answer keeps the copy
  until the next stored cut. The next pull drops it (retire or rebuild);
  only a cutting row dropped from the outbox before that pull leaves it.
- Noted, not fixed: `superseding_base` (Noticed in the result).
- 2026-10-18 lead: re-check round 2 at 894df817 (rebased onto 04eee9fc, no conflict, gate rerun by executor and reviewer), exit accept, 0 findings. V3 (a removed name stays in the phone's database until the server stores the cut) is the row for the maintainer to see. Accepted by the lead.
