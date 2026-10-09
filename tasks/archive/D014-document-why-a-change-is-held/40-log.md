# Log: D014

## Preparation

- The abstract as filed was already false when it was written. The three
  reasons were on `doc/architecture/sync-loop.md` from 610dc761
  (2026-09-17); the task was created 2026-09-22 from `F115`'s preparation,
  which read the frozen `frontend/` page. The task was trimmed to what
  the live page lacks, not cancelled: the entry paths into
  `rejected-permanently`, what is not a hold, and a route from the code
  through `cairn context`.
- `frozen-by-owning-domain` needed no question: `ADR-0028`'s 2026-09-17
  revision already says no domain holds a version.
- The page stays at the root rather than moving under
  `core/doc/architecture/`, as the old criterion asked; veto row 1 says
  why.

## Execution

Branch `doc/D014-document-why-a-change-is-held`, cut from f3c63e77 as the
lead's brief said; tip 4de7baa6. Status changes and the store commit are
the lead's.

Assumptions, checked on f3c63e77:

- Broken: "no other enum names a hold". `HoldReason` is defined three
  times, not twice: also `keepclone-core/src/application/messages.rs`,
  the copy a shell's binding is generated from. `application/rows.rs`
  maps it and branches on it (`can_retry`). The trap binds both, so the
  criterion "the files that define or branch on a hold reason" holds;
  veto row 3's list had four of the six. The generated bindings (`frb_
  generated.rs`, the Dart package) are not bound: generated output.
- Held, wider than written: `rejected-permanently` is set only in
  `push.rs` (155, 274, 296), and cleared only by `retry_rejected`,
  `retry_rejected_record` and `superseding_base`. Every hold also goes
  with its record's outbox on more paths than a tombstone or a cut:
  `delete_here`, a fork (`fork.rs:80`), a rebuild on a cut
  (`rebuild.rs:41`), a refetch (`fetch.rs:206`), a losing account record
  (`account_records.rs:177`). The page lists them on one line.
- Held: the other two are set and cleared only by `gate_hold` through
  `gate` (`seal.rs:74`); `gate` skips `rejected-permanently` rows.
- Held, narrower than written: `newest_min_write` is lowered by an
  applied row (`apply.rs:606`); `rebuild.rs:50` sets it, but the rebuild
  drops the record's rows first, so it never clears a held row.
- Held: `is_frozen_by_quarantine` excludes `missing-history`.
- Held: `push.rs:55` sends nothing while `awaits_reread`; a full account
  sends only checkpoints with no hold set (`push.rs:58-110`).

The not-a-hold list says the status's account state and health carry a
full account, a sign-out, an upgrade and an unreachable server; it does
not claim the status carries a rejoin's re-read or a merge.

- 2026-10-09 lead: rebased onto 2654b76c (main after T046) with no conflict; the tip is now cdd974ea (the same change as 4de7baa6). Review round 1 starts at cdd974ea in the executor's worktree, detached. The trap binding six files instead of the plan's four (messages.rs holds a third HoldReason enum, rows.rs branches on it) is accepted by the lead: the criterion asks for every file that defines or branches on a reason.

## Review round 1

Reviewer, at cdd974ea. Exit: back. Checks: `cairn adr check` and
`cairn arch check` clean from the worktree root; `cairn context` on each
of the six bound files names the trap and
`sync-loop.md#a-held-row-has-one-of-three-reasons-and-nothing-else-is-a-hold`.
The three `set` sites hold: push.rs:155 (`hold_what_the_pull_did_not_end`),
push.rs:274 (`record_ack`, `Refusals::of` at 413-434), push.rs:296
(`hold_whole_request`, statuses from http.rs:102). Four sentences are
wrong against the code. The executor answers each below.

```yaml
R1-1 blocks:
  where: doc/architecture/sync-loop.md:163-165
  says:  the next edit "is sealed as a delta from the last version the
         server stored"
  code:  seal.rs:219-220 drops the rows in superseding_base, then
         kind_for (seal.rs:359-380) may seal a checkpoint: a record with
         no stored checkpoint (a new note whose first row was refused;
         apply.rs:601, 659 are the only places has_checkpoint turns
         true), cut_due, or the policy. Then no delta is sealed.
R1-2 blocks:
  where: doc/architecture/sync-loop.md:230-231
  says:  behind checkpoint or record_deleted: "the pull in the same pass
         answers it"
  code:  push.rs:115-125 (`delivered`) pulls only for Delivery::First
         with Checkpoints::Allowed. The exit flush without a pull and a
         refusal in the retry batch leave the rows to the next pass. The
         same page says so at sync-loop.md:61-63.
R1-3 blocks:
  where: doc/architecture/sync-loop.md:208-211
  says:  a sign-out and an unreachable server "are in the status's
         account state and health"
  code:  a sign-out is never in a Status: the account drops to
         NoAccount { cause: SignedOut } and a Status is refused there
         (application/messages.rs:1579-1583). Unreachable is
         `is_offline` (messages.rs:1458-1464), not account_state.
         A screen branching on AccountState::SignedOut writes the
         branch this trap warns about.
R1-4 blocks:
  where: core/doc/architecture/sync.md:219
  says:  step 9, the gate, "hold a row with one of three reasons"
  code:  gate() sets two and skips rejected-permanently
         (seal.rs:73-85); the push sets it (step 10, push.rs).
R1-5 does not block:
  where: doc/architecture/sync-loop.md:139-142 and the not-a-hold list
  what:  the quarantined row also leaves by the retry moving it to the
         waiting rows, letting it go or resetting it
         (apply.rs:318-331), not only by applying. A pulled row waiting
         on its history is a state apply.rs:18 calls "not a hold"; the
         list does not name it.
R1-6 does not block:
  where: core/doc/architecture/sync.md:222
  what:  a markdown link inside the ```text fence (168-233) renders as
         literal text, at 93 characters.
```

- 2026-10-09 lead: review round 1 at cdd974ea, exit back, 4 blocking findings (four sentences wrong against the code), 2 nits, no RFC; the reviewer ran its own probes (the cairn checks and the code). Round 2 goes to the same executor.

### Executor's answers, round 1

Amended into the one commit; tip aa8265d4 on 2654b76c.

```yaml
R1-1: fixed. The next edit drops the outbox rows and seals one row, a
      delta or a checkpoint as kind_for decides (no stored checkpoint,
      a cut owed, the policy).
R1-2: fixed. The item says the pull is in the same pass after the pass's
      first batch when it may pull, and in the next pass after the exit
      flush without a pull and after the retry batch; it links the
      page's opening paragraphs.
R1-3: fixed. account_state for a full account and a needed upgrade,
      is_offline for an unreachable server, and a sign-out never reaches
      a status (NoAccount { cause: SignedOut }).
R1-4: fixed. Step 9 says the gate recomputes two holds and skips a row
      the push (step 10) held rejected-permanently.
R1-5: fixed. frozen-by-quarantine's `cleared` names the four ways the
      quarantine's retry takes a row out (apply.rs:310-334); the
      not-a-hold list adds a pulled row waiting on its history.
R1-6: fixed. The link left the text block for a sentence after it; every
      line of the block is within 80 characters.
```

Step 10 of the core page said record_deleted and a behind checkpoint
are "answered by one pull in the same pass", the same gap as R1-2. At
the lead's word it is fixed in this task, not noted: the pull is in the
same pass after the first batch when the pass may pull, otherwise in the
next pass. Amended; tip 7f9cafa3 on 2654b76c.

## Review round 2

Reviewer, at 7f9cafa3. Exit: accept. Each sentence checked again
against the code:

```yaml
R1-1: closed. sync-loop.md:167-171 matches superseding_base then
      kind_for (seal.rs:219-220, 359-380). Nit, not blocking: the
      checkpoint conditions leave out that a pass that may not write a
      checkpoint (an exit flush without a pull) or a frozen record seals
      a delta; the page's "Pull before a checkpoint" says the first.
R1-2: closed. sync-loop.md:238-242 matches `delivered`
      (push.rs:115-125): First with checkpoints allowed pulls; the exit
      flush without a pull and Delivery::Retry go to push_done.
step 10 (core sync.md:226-231): closed, same code.
R1-3: closed. sync-loop.md:215-219 matches messages.rs:1420 and
      1458-1464 (account_state, is_offline), 1579-1583 (SignedOut never
      answered), application/status.rs:393 (UpgradeRequired mapped).
R1-4: closed. core sync.md:219-222 matches gate() (seal.rs:73-85).
R1-5: closed. sync-loop.md:139-145 names the four retry exits
      (apply.rs:310-334; Reset is a fork or a rebuild, apply.rs:468-470);
      the waiting row item matches apply.rs:18-22; its anchor resolves.
R1-6: closed. The link is in a paragraph after the fence (core
      sync.md:237-239). Every line of the text block is within 80.
      Nit: two new link lines in sync-loop.md (rejoin, 82 characters;
      waiting row, 92) run past 80; a link cannot wrap there, and four
      older lines on the page do the same.
```

Checks: `git diff 2654b76c..7f9cafa3 --stat` touches the four files of
round 1 only. `cairn adr check` and `cairn arch check`: no findings.
`cairn context` on each of the six bound files names
`sync-loop.md#a-held-row-has-one-of-three-reasons-and-nothing-else-is-a-hold`.

- 2026-10-09 lead: review round 2 at 7f9cafa3, exit accept, 0 blocking findings, 2 nits (in the result's Noticed), no RFC; the reviewer ran its own probes (the cairn checks and the code). Accepted at 7f9cafa3; main at 2654b76c, no rebase needed.
