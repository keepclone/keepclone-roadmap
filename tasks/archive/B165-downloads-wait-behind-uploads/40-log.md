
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

## Review round 1 (2026-10-10, reviewer under the lead)

Read at 82349165 (base f3f7fec1) in the agent2 slot. Exit: **back**,
for four doc lines; the code, the tests and the criteria hold.

Gates, run here:

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 101 suites, 1790 passed, 0 failed, 59 ignored
cairn adr check / cairn arch check: no findings
repeat: keepclone-sync attachments 20 of 20 green (96 passed, 1
  ignored each); keepclone-core application_transfer 20 of 20 green
  (55 passed each)
the tip's tests on the base's transfer.rs: 9 red (6 sync, 3 facade),
  as 50-result.md says; T3, T5, T9 green there
```

Mutations, each restored with `git checkout`:

```yaml
no turns, budget checked after every upload: red
  a_download_comes_down_in_the_first_pass_behind_a_backlog_of_uploads,
  every_pass_owing_both_starts_with_an_upload_and_takes_turns,
  a_pass_whose_upload_failed_ends_with_that_failure_at_its_budget,
  a_picture_not_stored_lands_once_stored_behind_a_backlog_of_uploads
a failed upload ends the pass: red T1, T2, T4, the budget test, C1,
  C2 (failing upload)
the budget's owed check ignores a waiting drawing (next_download
  still honours it): red a_pass_beside_a_waiting_drawing_ends_at_its_
  budget_after_one_upload, and only it
a 401/426 on an upload goes on to the downloads: red
  an_upload_refused_for_the_account_ends_the_pass_before_any_download
```

Probes of my own (four tests added to attachments.rs, run, removed):
a 401 on the second upload after a download landed (`[PUT, GET, PUT]`,
ends `SignedOut`, the download reported, the second upload pending); an
upload answered 429 then a download answered 503 (ends with the
download's 503); an upload cut at the cap with a download owed (one
download past the budget, ends `Unreachable`; the next pass sends the
oldest upload, then the other download); a download the owed check
dropped (put off by a stall in pass 1, skipped in pass 2, fetched in
pass 3 once its wait ended). All four green.

Interleavings, from `transfer.rs` at the tip:

1. Upload 5xx, a download lands, budget out: `upload_failed` kept,
   `download_step` ends through `transfer_finished` with the 5xx; the
   download is reported and raises `AttachmentsArrived`; reads failed
   as at the base.
2. Upload at the cap spends the budget, a download owed: `after_upload`
   sees one owed and goes on; one download past the budget; ends
   `Completed` (or the cut's `Unreachable`, row 2).
3. Upload fails, then a download fails: a route failure or a status
   ends the pass with the download's own outcome; a stall or a 404
   puts the picture off and the pass goes on, ending with the upload's
   failure.
4. 401 on the second upload after a download landed: ends `SignedOut`
   at once; the landed download stays reported.
5. Dropped queue entry: `plan.downloads` is built per pass from that
   pass's walk, and `owes_download` writes nothing, so a picture dropped
   as not owed is asked for again in the next pass once owed (probe
   above). Nothing can be dropped for good.

The deviation (the owed check drops entries owed nothing): sound. The
entries it drops are the ones `next_download` would skip; the only
difference from a pure look is that it may look earlier in the pass,
so a wait ending mid-pass is taken one pass later at worst.

Criteria: all six shown, the "red at the base" ones re-run here.
Boundaries held: `git diff --stat f3f7fec1` touches no file under
`keepclone-core/src`, no `RequestBounds`, adapter, ADR-0032; the
budget figures, `owes_download`, `download_queue`, `wait_longer`,
the stall put-off and the blob deletes are unchanged; ADR-0014 changed
only §8's sentence (paragraph reflowed), `revised:` and the entry as
drafted. The new trap has the schema's shape and binds code.

Findings:

1. (minor, a written rule: keep docs true) `attachments.md:475-477`,
   the not-stored list's trap: "every transfer download behind this
   device's own uploads (ADR-0014 §8)" is false at the tip; a download
   now waits at most one upload per pass. Shown by
   `grep -n "behind this device's own uploads" core/doc/architecture/attachments.md`
   -> line 476. Not on the plan's grep list.
2. (minor, same rule) `http.rs:67`, `BlobExchange::Ended`: "The pass
   ends here, as for a record." is false for an upload that ends
   unreachable, in a 5xx or a 429, which now ends only the uploads.
   `BodyLost`'s doc beside it was updated; this one was not.
3. (nit) `sync.md:322-323`: "the transfer still ends offline" holds
   only unless a later call ends it with its own (probe: a download
   answered 503 ends it `ServerUnavailable`, which reads failed, not
   offline). `sync.md:1533` "once its downloads have gone" says the
   same less exactly.
4. (nit, no history narration) test doc comments narrate the change:
   `application_transfer.rs:2075` "no longer hold back" and
   `attachments.rs:1316` "no longer holds every download". Say what
   holds instead.
- 2026-10-10 lead: review round 1 at 82349165, exit back, 4 findings (2 minor doc lines false at the tip: attachments.md:476 "every transfer download behind this device's own uploads", http.rs:67 "The pass ends here, as for a record"; 2 nits: sync.md "still ends offline" loose, two "no longer" test comments). No RFC. The reviewer ran the gates, four mutations, 20 repeats and four probes of its own in slot agent2; the five interleavings re-derived hold.
- 2026-10-10 executor: review round 1 answered in b47e736e (on 82349165). 1: the trap at `attachments.md:475-477` now says a pass's downloads take turns with this device's uploads, at most one upload per pass; a grep of the tree for "behind ... own uploads", "behind anything being uploaded", "behind the uploads" and "uploads before" finds only ADR-0014's revision entry (which quotes the old §8 on purpose) and ADR-0032's alternative (row 9, still true). 2: `BlobExchange::Ended`'s doc names its causes and says a delete and a download end their pass, an upload only its pass's uploads on no route, 5xx or 429, the pass on 426/401. 3: both `sync.md` sentences now say the transfer ends offline / unreachable unless a later download ends it with an outcome of its own. 4: both test comments say what holds. `cargo fmt --check` clean; `cargo test --no-fail-fast` 1790 passed, 0 failed, 59 ignored.
- 2026-10-10 reviewer: review round 2 at b47e736e, exit **accept**. `git diff 82349165..b47e736e` changes only `///` doc comments and two .md files; no code line changed (a grep of the .rs diff for added or removed lines other than `///` finds none). All four findings are closed, and each new sentence is true of `transfer.rs`: the not-stored trap now says downloads take turns with uploads; `BlobExchange::Ended` names its causes and what each kind of call does with them; both sync.md sentences now say "unless a later download ends it with an outcome of its own"; both test comments say what holds. `cargo fmt --check` clean.
- 2026-10-10 lead: review round 2 at b47e736e, exit accept, 0 findings. No RFC. The device run offered in 50-result.md "## Device check" was not run: no device step is required (plan row 7).
