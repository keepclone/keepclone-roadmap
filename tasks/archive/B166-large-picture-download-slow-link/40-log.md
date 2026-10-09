- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V10 are the lead's defaults, not reviewed. Landing order, the lead's call where the two preparers differed: B164 lands first (smaller, already ready, adds the RequestBounds field), B166 rebases onto it and reuses its figure; B166 lands after B149 and F153. No device needed. The no-Range finding (a download that dies late starts from zero) is filed, see the next line.
- 2026-10-09 lead: the preparer's no-Range finding is filed as B213 (core and backend; no milestone; v2.1 after B166 proposed if the maintainer reads a picture that never arrives as stuck for good, else v4).

## Execution (under a lead, slot agent3, branch fix/B166-large-picture-download-slow-link from main e5d8095f)

The lead's brief took over: the start (status was already
in-progress), `roady task review`, and the commit (made on the branch,
with the lead's permission passed on).

### Assumptions, checked at e5d8095f before the first edit

```yaml
download_only_blob_get:   held. Carries::Download is set at http.rs:176
                          alone; body_for is called at native.rs:60 alone
struct_literals:          held, with one more: B164's WATCHED and the
                          test's `fixed` are `..SHORT`/`..GROWING`
                          updates, so only default() and SHORT need the
                          new field
put_off_stalled_caller:   held. downloaded()'s BodyLost arm alone, with
                          sent_at in scope (transfer.rs:846)
b149_f153_lengths:        held. B149 (9cb7f1b8) made a stall end the pass
                          Completed and left the lengths; F153 added
                          Stall::stalled_at and end_picture_wait, no length
on_each_stall_inside:     held (fake_server.rs:557, inside the GET)
two_minute_places:        held, lines moved: transfer.rs:61-75 and
                          :602-604, attachments.md:711-729,
                          sync.md:1314-1365, mobile sync.md:230, test
                          comments attachments.rs:1157 and :1237. A grep of
                          core/doc, mobile/doc, doc found no other
```

### Where the plan's picture of B164, B149 and F153 differs from what landed

- **B164 added no no-progress figure.** It landed as
  `RequestBounds::unacknowledged`: the kernel's `TCP_USER_TIMEOUT` on
  bytes *sent* and not acknowledged, Android/Linux/Fuchsia only. The
  lead's line above says B166 reuses B164's figure. It cannot serve a
  download: once a body is coming, the client has nothing outstanding
  to send, so a silent body never trips it, and it is read on three
  systems only. So B166 adds its own field, `no_progress`, 30 s (veto
  row 3 rewritten, row 11 added). Same value as `unacknowledged`, not
  the same concept.
- The plan's "connect bound covers a new connection only" paragraph in
  sync.md is now B164's "A dead pooled connection is ended by the
  kernel's limit, not by a phase bound". B166 adds one sentence there:
  a download that dies mid-body is the window's, not the kernel's.
- B149 and F153 landed as their plans said; nothing else differs.

### Dead ends and surprises

- The existing test `the_put_off_for_a_stall_runs_from_when_the_call_gave_up`
  no longer catches a wait counted from `sent_at` alone: its stall
  costs exactly the first wait, so twice the cost from sending still
  outlasts the next pass. The new long-stall tests catch that mutation
  (M6 in `50-result.md`), so the old test is left as it was.
- The first live run on the task's own stack failed
  `a_rejoin_after_a_collected_purge_forgets_it_and_keeps_the_edit`
  ("no tombstone collected in 60 s"): the stack was brought up without
  the maintenance cron `core/doc/architecture/sync.md`, "The live
  tests", asks for. Rerun with that compose override: 37/37. Not this
  change's.
- D048 (backlog) sizes its stalling rate from the 2-minute bound; with
  this change a steady rate no longer stalls a picture. Reported to the
  lead; D048 not edited.
- 2026-10-09 lead, round 1: exit back at 9148b6e7, 2 findings (attachments.md:761-763 and application-api.md:241-242 say a repeated stall waits at least twice as long, false once the last wait is over 30 min because the doubling stops at the hour; transfer.rs:61-62 and attachments.md:715-716 say a stall costs at least the 30 s window, false when the server closes the body early), 1 nit (ragged comment tests/attachments.rs:1160-1162); no signal; probes ran (10 mutations red, wasm build and clippy clean, live 37/37, 1669 passed). Reviewer noticed a body that never ends grows memory without limit: lead files it. Executor resumed.

## Review round 2

The lead decided finding 1: fix the doc, not the code. All three are
fixed and folded into the task commit by amend (tip e32183b3).

1. **"Waits at least twice as long" after Sync now was false** past a
   30-minute wait: the doubling stops at the hour, so after an
   80-minute wait a cheap stall waits 60. `attachments.md` and
   `application-api.md` now state the rule: the longer of twice the
   stall's cost and twice the last wait, the doubling capped at the
   hour. The same claim in `transfer.rs`'s `end_picture_waits` doc was
   false too and is fixed the same way. `messages.rs:132` and `:229`
   say "waits twice as long" as well; they are B209's slot, so they
   are reported to the lead, not edited.
2. **"At least the 30 s window" was false**: a body the server cuts off
   ends at once. `transfer.rs`'s `FIRST_STALL_WAIT_MILLIS` doc and
   `attachments.md` now say: next to nothing when the server cuts the
   body off, the window when it goes silent, plus however long it came
   before.
3. The ragged test comment at `tests/attachments.rs:1160` is rewrapped.

Gates on e32183b3: fmt and clippy clean; `cargo test --no-fail-fast`
97 binaries, 1669 passed, 0 failed, 57 ignored; `cairn adr check` and
`cairn arch check` no findings.
- 2026-10-09 lead, round 2: executor fixed the three findings, amended: tip e32183b3; 1669 passed. messages.rs:132 and :229 carry the same false "waits twice as long" (B209 holds that file; the next message change carries the sentence, noted in B209's log). Same reviewer re-checks at e32183b3.
- 2026-10-09 lead, round 2: exit back at e32183b3, 1 finding (transfer.rs:927 at 99 characters after the rewrap) and 1 nit (application-api.md:246 reflow); sentences hold against the reviewer's probe; 1669 passed. Lead rewrapped both and amended: tip e0130df0. Same reviewer re-checks at e0130df0.
- 2026-10-09 lead, round 3: exit accept at e0130df0, 0 findings, 1669 passed. Accept at e0130df0; veto rows 11-13 are the executor's defaults, judged obvious by the reviewer.
