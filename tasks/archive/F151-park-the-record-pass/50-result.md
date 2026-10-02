# F151 result

Branch `feat/F151-park-the-record-pass-r2`, base `84607642`, tip
`38031365` (five commits, `Closes F151` on the last only). 87 files,
+6586 −1748. The review's fixes are folded into the commits they
belong to; `feat/F151-park-the-record-pass` still ends at `e73c8372`,
the same tree with the fixes as three separate commits on top of
`2e0e72f8` (the reset that would have moved it was refused; 40-log,
round 2).

## Commit

```text
aeb5586c refactor(sync): write the record pass as steps with the network between
1b725591 feat(sync): serve every command while a record pass pulls and pushes
81e65939 fix(sync): read a command's check in the transaction that writes it
610004ef fix(sync): let the measurement's second device wait for its pass
38031365 doc(sync): say the record pass waits at the network, and what it costs
```

The bodies are on the branch (`git log 84607642..feat/F151-park-the-record-pass-r2`).

## Summary

```yaml
engine (keepclone-sync):
  the record pass is steps: record_start / record_answer / record_cancel
  over a RecordPlan kept on the engine; the request borrows nothing;
  sync_pass, flush_on_exit and bootstrap drive the same steps; a second
  record pass while one is parked is refused (RecordPassInFlight);
  checked_write runs a command's check and its writes in one closure
application (keepclone-core):
  SyncPass answers Accepted; each step's transaction is followed, before
  the next command, by the open notes' refresh (page merge, fork-reset
  reopen with view-log renewal, tombstone drop) and the step's events and
  activity; PassFinished { Record { outcome } } last; Schedule carries
  pass_in_flight; a SyncPass while one is out is coalesced; Background,
  GoingAway, sign-out and the server's drop cancel it
  Devices, RevokeDevice and AttachmentBytes (a download) are parked on
  their call (serve -> Answering::Later) and answered by take_answers
storage: Storage::transaction is BEGIN IMMEDIATE
F1: DeleteForever, MoveNote (one transaction for every rank), PurgeLabel
  and KeepCopyContent read their checks inside the transaction that writes
actor (flutter bindings): calls by ticket, parked commands' reply
  channels by parked id; the loop never waits at the network
shell (mobile): syncPass -> Accepted; the clock frees at Accepted;
  Sync now resolves on the first schedule read with !passInFlight; the
  three parked commands go beside the ordered lane
```

## Acceptance criteria

```yaml
held harness answers Edit, SplitLine, SetPinned at every await:
  tests/application_record.rs (every delete page, pull page, refetch,
  507 storage read, room read, refusal pull and retry, push). "Red at the
  base" not run: the harness needs the steps API, which the base lacks;
  the actor's load-bearing test was shown red against a stand-in holding
  its pass inside serve (40-log, phase B)
page refreshes in its step (merge, fork reset, tombstone): tested
  (application_record, application_view); the tombstone test pins
  NoteNotOpen after the page's step and the copy holding what was typed
four commands' checks in one transaction, a page on either side: tested
  (tests/application_checked.rs, 8; keepclone-sync tests/checked_write.rs,
  3); greps for "one command at a time / a pull only inside SyncPass" in
  keepclone-core/src and application-api.md: none
BEGIN IMMEDIATE: storage test shown red first ("the other connection
  wrote: Ok(1)"); ADR-0038 not revised
per-step StatusChanged/NoteChanged, Downloading before PassFinished,
  Uploading while the push is out: tested; the ADR-0032 trap deleted from
  application-api.md, cairn context status.rs lists it 0 times, activity_of's
  doc no longer repeats it
first sync answers a command between two pages: tested
coalesced SyncPass, engine refuses a second, the four guarded things
  intact: tested (application_record, record_steps)
Background / GoingAway cancel between steps, late answer after sign-out
  writes nothing: tested; a cancelled pass's page answered while the next
  pass waits on its own writes and raises nothing, and the next pass ends
  once under its own id (a_cancelled_passs_late_page_is_not_taken_for_
  the_next_passs; red with the ticket check removed)
a step that ends refused still raises what it committed: the re-read's
  drained step commits a DeletedElsewhere copy and a label collapse, then
  fails at the seal; NoticeRaised and LabelsChanged come before
  PassFinished { Refused } (a_step_that_fails_after_its_page_still_raises_
  what_the_page_committed; red with the refused step raising the status
  alone)
three parked commands with held responses; shell sends them off-lane:
  tested (core and mobile)
schedule's flag, clock frees at Accepted, Sync now resolves on the flag
  (a coalesced press included): tested (mobile)
U016's window: rewritten in its description
gates clean, bindings regenerated: yes
```

## Tests

```yaml
core cargo test --no-fail-fast:  base 1338 passed / 0 failed / 52 ignored
                                 tip  1383 passed / 0 failed / 53 ignored
core fmt --check, clippy --all-targets -D warnings: clean
the two new tests and the pinned merge test: 20 runs each, 20 ok
  (a_pulled_merge_raises_labels_changed_though_the_names_read_the_same
  asserts at least one LabelsChanged: whether the page's step raises one
  too follows the random label ids)
mobile flutter test:             base +1602, tip +1608, all passed
mobile format (0 changed), analyze (no issues): clean
codegen, then git status:        no change at the tip
tool/measure (release library, own backend): 5 passed
live, own backend (compose project keepclone-f151, :8151, maintenance
  every 2 s): live_sync 6, live_account 4, live_convergence 19,
  live_session 2, live_attachments 5 — 36 passed, 0 failed; torn down -v.
  Run at 2e0e72f8; not rerun for the review's fixes, which change
  keepclone-sync/src in a doc comment only and the actor not at all
cairn adr check: no findings; cairn arch check: the base's 10 notices
```

## Measurement

What a command waits behind a record pass: before, the whole pass; now,
the longest step.

```yaml
core, release, host, first sync, median of 3, ms:
                          the whole pass   its longest step   steps
  N = 1,000,  two views        496               54              12
  N = 1,000,  no view          436               43              12
  N = 10,000, two views       9857              162             102
  N = 10,000, no view         5563              101             102
  (what_a_command_waits_behind_a_record_pass; fake server, no network)
bridge, release library, own backend on this host:
  500 owed notes pushed: Accepted after 1.7 ms, PassFinished after 1391 ms
  338 keystrokes while it was out: median 2.1 ms, mean 4.0, slowest 390
  (the step sealing the 500 notes); a steady keystroke 1.6 ms
```

In `application-api.md`, "A command waits behind one step of a record
pass, never behind the pass".

## Documentation

`application-api.md` (vocabulary, Why each shape, KeepCopyContent's SD,
schedule, lifecycle, events per step, what the module does not own,
tests, the activity section replacing the deleted trap, the
measurement), `sync.md`, `storage.md`, `attachments.md` (D8),
`bindings.md`, `core/doc/architecture.md` (trap index), the application
and sync slice pages, `mobile/doc/architecture/sync.md`,
`doc/toolbox.md`, `mobile/doc/architecture/editor.md` (the tombstone
per step: what was typed after the page's step is in neither note);
ADR-0038's `built_note` loses its two Not-built phrases and says the
record pass and the check read in the writing transaction are built
(F151), nothing else in the record; U016's window section in the store.

**What the one transaction does not cover is said.** MoveNote, PurgeLabel
and KeepCopyContent store their rows in one transaction, but a note
open in an editor is changed in its session inside the closure; a
rollback leaves the session as it was, and the change lands with the
note's next write, as after any failed write to an open note. The
all-or-nothing claims are gone from application-api.md, notes.rs,
labels.rs, copies.rs and checked.rs.

## Findings to file

```yaml
reprojection_per_page:
  a first sync of 10,000 notes with two views open costs 9.9 s against
  5.6 s with none: every page's step reprojects every open view over
  all notes held so far, where a pass held to its end reprojected once.
  No command waits for it (the longest step is 162 ms), but the first
  sync's total CPU grows ~77%. The fallback — reproject at the drain —
  leaves the list still until the last page: a behaviour choice for the
  maintainer. Written in application-api.md
frb_pool_workers:
  a parked command (Devices, RevokeDevice, an AttachmentBytes download)
  blocks one of frb's num_cpus pool workers until the network answers;
  more parked downloads than cores leave the lane's next command waiting
  for the first to answer — no worse than a download in the lane, which
  held everything. Written in bindings.md
seal_step:
  the step that seals every owed note is the longest over the bridge
  (390 ms for 500 notes on the host): a large backlog's first seal is
  one step. Not split here
activity_latch:
  Uploading shows while a push is out and latches only when the ack
  stored rows (not at the send), so a batch the server refuses whole
  earns no upload (plan said: latched at the send)
notices_and_labels_per_step:
  NoticeRaised and LabelsChanged are raised per step, refused steps
  included; a copy a page makes is announced in that step
refresh_failure_carried:
  an open note's refresh failing mid-pass does not end the pass; its end
  answers the first failure after the engine's own error
second_device_example:
  core/bindings/flutter/examples/second_device.rs is built and run only
  by tool/measure; phase B's message change reached it only when the
  measurement ran (fixed in 80266138)
f1_race_not_observable:
  the four commands' page-on-either-side tests pass before and after F1:
  on one writer no page lands inside a dispatch, so F1 is where the read
  sits; the red proof is the storage test on two connections
```

## Emulator

None run; nothing here needs a device beyond the bridge measurement on
the host. A device check, when one is made: open a note, press Sync now
while another device's many edits come in, type throughout — every
keystroke lands, the icon pulses during the pull, the spinner stops when
the pass ends. It ran on the dcb097b batch: *Device check* below.

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
devices: Galaxy S23 (SwiftKey) and emulator-5554, on one
         account on the machine-wide stack
frames:  {keepclone}/screenshots/dcb097b
```

- **Every keystroke lands while another device's many edits come in:
  PASS.** The same note open on both. The emulator appended 55 lines in
  three bursts (EmuA01-15, EmuB01-20, EmuC01-20). The phone typed 20
  words (Pwa … Pwt), one every 2 s, during bursts B and C. The phone's
  editor never closed, and showed the emulator's lines below its caret
  while it typed. After the last pass both editors hold the same text:
  every phone word in order, then all 55 lines in order. The note's
  "Purgetwo" became "Purge two" when the caret was placed after it:
  SwiftKey's autocorrect, not the sync.
  Frames: `phone-F151-13-mid.png`, `phone-F151-13-end.png`,
  `emulator-F151-13-end.png`; the editors' text from `uiautomator
  dump`: `phone-F151-13-ui.xml`, `emulator-F151-13-ui.xml`.
- **The icon pulses during the pull; the spinner stops when the pass
  ends: dropped** by the maintainer on 2026-10-03. The editor has no
  sync icon and no Sync now, so the step does not apply to it.
