# B179 review, round 1

Reviewer: a fresh agent under the lead, 2026-10-09. Tip `fce4772e`, base
`e5cdb09b`, in the slot `agent3` (left detached at the tip, clean).

## Criteria

```yaml
- criterion: an upload out whose picture is removed (off its note,
    deleted forever here, delete pulled) is dropped; marker, no bytes
  shown: yes
  by: K1, K2, K3 green at the tip; red under "the stop never cancels",
    "write_and_follow does not call the stop" (K1, K2) and "the record
    step does not call the stop" (K3). On the device the app closed the
    socket. The device's "no bytes" claim cannot fail on its own: the
    removal's DELETE leaves the marker at the base too. The 14 s settle
    is the device claim that tells the change apart
- criterion: an upload not sent yet is not sent; the pass goes on
  shown: yes
  by: K4 and the engine test red under "next_upload does not skip"
- criterion: a removal leaves alone another picture's upload and any
    download
  shown: yes
  by: K5's three red under "cancel any upload on any write" and "no
    upload gate, engine answers for a download too"
- criterion: has_undelivered_work false after the record pass and the
    next transfer
  shown: yes
  by: K6, and K2/K3 end on it; red under the no-cancel mutation
- criterion: attachments.md, application-api.md, transfer_start's doc
  shown: partly
  by: read against the code; each says what the code does, except the
    device numbers (finding 1). cairn context lists the new trap for
    both files it binds
- criterion: emulator, U018 step 7 at 16 kbit/s
  shown: yes
  by: samples and frames in artifacts-b930631f/: "Everything is synced"
    at 15:47:05, 14 s after the delete at 15:46:51
- criterion: the core gate is clean
  shown: yes
  by: my run, below
```

## Mutations run (each restored; tree clean after)

| Mutation | Red |
| --- | --- |
| the stop never cancels | K1, K2, K3, K6, K7, the kept claim |
| any upload out cancelled on any write | K4, K5 keystroke and other picture, K2, `a_keystroke_is_answered_while_an_upload_is_out`, `a_record_pass_between_two_steps_runs_and_the_transfer_lands_after_it`, `sync_now_while_a_transfer_is_out_makes_the_next_due_as_it_ends` |
| no upload gate, and the engine answers for a download out too | K5 download |
| `next_upload` does not skip | K4, the engine test |
| `after_record_step` does not call the stop | K3 |
| `write_and_follow` does not call the stop | K1, K2, K6, K7, the kept claim |
| `write_and_follow` stops after the restate | K1 ("restated stale") |
| the record step's cancel after the pass's end | none, as the executor said |
| (mine) `owes_delete` matches any other address (`<>`) | 11 tests, K1-K7 and K5 other picture among them |
| (mine) `owes_delete` ignores a delete a wait holds back | K2, the kept claim |
| (mine) the stop announces `Cancelled` but keeps the pass, so the late answer is taken | K1, K2, K3, K6, the kept claim, K7 on `late.is_empty()` |

**The order no fake can see.** A pulled tombstone is applied in a page
that is never the last, so in production too that step does not end
the pass. The one step that queues a delete and can end the pass is the
rejoin's drained re-read: refetch and push have nothing, and the blob
delete goes in step 2 of the next pass. A test could be written through
a rejoin in the fake. It matters little: both events go out in one batch,
and no shell reads `PassFinished` (the executor checked).

## Gate (my run, at fce4772e)

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:                 1701 passed, 0 failed, 57 ignored, 97 targets
wasm build and clippy (toolbox rows):      clean
cairn adr check / cairn arch check:        no findings / no findings
added lines over 80 characters:            none
```

## Paper checks

```yaml
removed: an address in blob_deletes. Every act that puts one there
  checks first that no note names it (write_note_removing_blob,
  queue_deletes_of_note, copy_onto_note). A fork runs before
  apply_tombstone's queue, so a copy naming the address owes no delete
out_dropped: a removal (K1), a delete forever (K2, the delete held by a
  wait still counts), a pulled delete (K3)
queued_skipped: next_upload reads owes_delete in the transaction that
  reads the bytes (K4)
untouched: a keystroke, another picture, a download of the removed
  picture (K5). The gates on the app side and the engine side each cover
  the same case. Only both removed together turn K5 red
has_undelivered_work: the record pass sends the DELETE (step 2) and the
  edit; the next transfer's free lets the pending row go (K6)
late_answer: the ticket no longer matches, and the engine plan is gone.
  It writes nothing (K7, my mutation)
reattached_photo: a new content key gives a new address, so no delete
  is owed; the executor's test passes at base and tip
unchecked_case: the only path that names an owed address again is
  B212's (a copy made on another device behind the horizon keeps an
  address this device removed). The picture is lost there by the DELETE,
  with or without B179. B179's skip only changes whether bytes land
  before the marker blanks them. B179 loses no picture
fakes: the fake server leaves a marker on DELETE of an address never
  stored, and answers 410 to a PUT on a marker, as BlobsRepository does.
  Its "dropped call never reaches the server" is the optimistic case.
  The real body may still arrive, before or after the DELETE. K7 covers
  "stored before", and the marker covers "after"
row_11: a sound default. The DELETE goes anyway, so the account ends
  with a marker either way. ADR-0014 §5/§6 hold
row_12: the right call. B167 needs a rebase anyway (it conflicts with
  B178 in application/transfer.rs), and the resolution is written in
  50-result.md. It belongs in B167's log too, so its rebaser finds it
```

## Findings

1. `core/doc/architecture/attachments.md:729-730` says "the whole
   150 KB picture left after the delete". The task's own samples
   (`B179-7-samples.txt`) disagree: tc Sent was 11 030 when the upload
   started, 56 408 at the delete and 189 609 at the end. So about 45 KB
   left before the delete, and the rest (about 110 KB of the picture,
   133 KB with overhead and the record pass) left after it. The same
   run shows the socket held the whole remainder of the body. It does
   not show a buffer of about 133 KB, so "usually" in the paragraph
   rests on one run of one size. Fix: say the rest of the body went out
   after the delete, and give no buffer size.

## Signal

The stop frees the app but not, for the sizes the app attaches, the
link. One run showed the kernel holding the whole remainder. Linux
grows a socket's send buffer with the connection, and the picker allows
2560 px at quality 88, often 0.5 to 1.5 MB. So "larger than that buffer"
is not a known bound, and many real photos may still go out whole. On a
metered link that is the cost the abstract names. Whether that cost is
taken now or left to the follow-up the lead filed is a product call.

## Exit

back (finding 1, a two-line doc fix) and signal

## Round 2 (tip bc356ad6)

- Finding 1 is closed. The paragraph says the rest of the body went out
  after the delete, from one run and one size, with no buffer size. That
  matches the samples (56 408 at the delete, 189 609 at the end). The
  doc file is the only change since fce4772e, and no added line is over
  80 characters. The gate is clean: fmt and clippy, cargo test 1701
  passed, 0 failed, 57 ignored (97 targets), and both cairn checks
  report no findings. The signal went to B217. Exit: accept.
- Rebased onto main fd8b7c14, tip 68bc4230: fmt and clippy clean;
  cargo test 1707 passed, 0 failed, 57 ignored (98 targets); the wasm
  build and wasm clippy clean; cairn adr check and arch check report no
  findings.
