
- 2026-10-09 lead: preparer signal H1, in its words: "fixing the case where many uploads are waiting rewrites ADR-0014 §8 ... the ADR rules send such a change to the maintainer". Filed as RFC010, which blocks B165; the plan is written for either answer, recommendation a. B165 stays at backlog until RFC010 is answered.
- 2026-10-09 lead: preparer finding not filed: "one upload that fails on every pass also holds back every upload behind it. B211 is the nearest task." Under either RFC010 answer the later uploads stay behind the failing one every pass; what fails on every pass is a refused or proxy-cut body, which B211 and B195 are about. Not filed; re-judged when B165 is executed.
- 2026-10-10 lead: RFC010 accepted, option a, after a rework that took the sync screen's false "not stored" line out of the question (filed as B225). Folded in: H1 decided; the third criterion is now that the picture lands, the list's words are B225's; since B178 the owed-download check reads Drawings, new criterion and T9; ai_confidence stays 3. B165 stays at backlog: the edits wait for the maintainer's read, which `roady task ready B165` commits.

## Execution (2026-10-10, executor under the lead)

Branch `fix/B165-downloads-wait-behind-uploads`, cut from f3f7fec1 in the
agent2 slot. The lead took over the status commands and the store
commits; no `roady task` command was run here.

### Assumptions about the tree, checked at f3f7fec1

- `record_upload` and `upload_step` are the only places an upload's
  answer ends the pass; `transfer_ended(.., Completed)` is called only
  from `next_call`, `after_upload` and `download_step`. **Held** (read of
  `transfer.rs`; `transfer_start_beside` also calls `transfer_ended`,
  with the stopped account state, never `Completed`).
- `TransferPlan` is built only in `transfer_start`. **Held**
  (`transfer_start_beside`, the one struct literal).
- F153's not-stored list is read off `wanted_blobs` and an address
  leaves it when `downloaded()` stores its bytes. **Held**
  (`engine.rs` `answered_not_stored`; `downloaded` removes the address
  from `wanted_blobs`). C2 does not read the list, as the criteria now
  say (the list's words are B225's): it asserts the arrival and the
  transfer's counts.
- B166 left `next_call`, `upload_step`, `after_upload`, `download_step`
  and `TransferPlan` as the plan describes. **Held.** B178's `Drawings`
  is in `TransferPlan` and `next_download`, as step 1 said to re-read.
- `FakeServer` had no way to fail blob uploads alone. **Held**; added
  `fail_blob_uploads(UploadFault)`.
- No test in `keepclone-core/tests` pinned that a failed upload ends the
  transfer before a download. **Held**: the whole suite passes with no
  existing test edited.
- B225 is in the base: the new tests and doc sections sit beside its
  sections, so there was nothing to rebase around.

### Notes

- The owed-download check (`owes_a_download`) drops the addresses at the
  head of the queue that are owed nothing, as `next_download` already
  did, rather than peeking without touching the queue. A pure peek
  re-reads every held address (two transactions each) after every
  upload: on a full-copy device with thousands of pictures held, that
  is thousands of reads per upload. Dropping them reads each once per
  pass, as at the base. The plan's "without popping the queue" is read
  as "without taking the download it would send", which is what the
  check leaves at the head.
- The fake's upload fault is met before `set_unreachable`, so a test
  can fail the `PUT` with a 503 and the `GET` with no route (T4).
- `UploadFault` is reached as `support::fake_server::UploadFault` (and
  `two_devices::fake_server::UploadFault`, that module made `pub`): a
  re-export from the shared support module is unused in every other
  test crate that declares it, and clippy's `-D warnings` refused that.
- Mutations run by hand, each reverted: the owed check ignoring
  `Drawings` turns T9 red; not clearing the uploads after a failure
  turns T5 red; a 401/426 treated as a failed upload turns T3 red.
  T1, T2, T2b, T4, T6, T7, C1 and both C2 tests are red at the base.
- ADR-0032 re-read for row 9: its alternative "the core already uploads
  before it downloads" stays true, since every pass starts with an
  upload. Not edited.
