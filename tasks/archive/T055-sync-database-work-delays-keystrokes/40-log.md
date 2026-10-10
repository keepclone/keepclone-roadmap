# Log: T055

## Preparation (2026-10-10, under a lead)

**The named fix does not reach a keystroke.** The description asked for
a second connection for reads inside `keepclone-storage`. A keystroke's
`Edit` is a write, and on the phone it waits in the core thread's inbox
for the running step to return (`actor.rs:389-430`), not on a lock. A
second connection on that thread frees nothing; one on its own thread
is ADR-0038's rejected "A sync thread with its own connection", and the
browser refuses a second connection. The criteria asking for it were
replaced; `storage.md` and `attachments.md` say the opposite today and
are the task's to correct.

**The old figures predate F151.** B117's checkpoint and restart figures
(26eabe0e, 2026-09-25) were taken when a whole pass held the thread;
F151 (1b725591, 2026-09-26) made a step the unit a keystroke waits
behind. "A third of a second" for a multi-picture fork is four times
the one measured 10 MiB picture, never measured.

**A frame is the wrong bar.** The editor draws the character without
waiting for the core (`mobile/doc/architecture/editor.md`, "No
keystroke waits for the core"), so a late answer drops no frame; the
bar is set on the answer's delay instead (plan, row 5).

- 2026-10-09 lead: readied. Rows 1 to 8 are the lead's decisions, open to veto. S1 is taken as its option (a): T055 measures and records; if the re-seal of a copy's pictures crosses the 50 ms bar, the executor writes the figures and the proposed split under Follow-up and the lead files the split as its own task (it changes the pass's steps and gives up the fork's single transaction, so it is not folded in). Not an RFC: a measurement decides it and no user is affected by the recording. Runs after T053 lands (both edit keystroke_over_a_session.rs).

## Execution (2026-10-10, under a lead)

Branch `test/T055-sync-database-work-delays-keystrokes`, cut from
6f0ea8a6 in the slot agent2. T053 is done (archived), so the plan's
"runs after T053" held.

### The plan's assumptions

- `Storage::checkpoint` callers: held. `pass.rs:403` (`empty_the_log`),
  `Storage::close` (`lib.rs:183`), `keepclone-core/src/storage.rs:57`,
  `bindings/wasm/src/lib.rs:190`; nothing else outside tests.
- `empty_the_log` runs only from `after_record_step`: held
  (`pass.rs:317`, inside the step that leaves no call out).
- `reseal_shared_pictures` only from `keep_as_copy`: held
  (`fork.rs:185`); `keep_as_copy` from `fork.rs:78` (`behind_horizon`)
  and `:138` (`deleted_elsewhere`), which `apply.rs:425` and `:272`
  call.
- `a_laptop_behind_the_horizon` shares one picture of the size given:
  held. Generalised to `behind_the_horizon(account, laptop, pictures,
  bytes)` so the arm can put the laptop on a file and share four.
- The actor serves one envelope at a time: held (`actor.rs:383-431`,
  `run` awaits `serve` per envelope).

### How the shares are measured

The plan asks for the checkpoint's own share of the ending step and the
restart's own share of the first Edit, and warns that the file-minus-
memory difference carries other I/O. The core's connection is not
reachable from the test, so the shares are taken with a second
connection on the same file (`Beside`, at `synchronous = NORMAL` like
the core's): it runs `wal_checkpoint(TRUNCATE)` just before the ending
step (which step that is comes from `tick_arm`'s step count, asserted
equal), and it writes one `meta` row right after the pass and once
between ticks. The difference of the two writes is the restart. The
in-memory arm gives the ending step's other work. Nothing is switched
off in the product for these.

A side finding of the method: the ending step after the side checkpoint
still costs ~11.5 ms. It restarts the log with its own writes and
empties that small log again, so the emptying is the fsyncs, not the
size, for a log of keystrokes.

### Figures (release, host, load noted)

The tick, `what_the_end_of_a_pass_adds_to_a_keystroke`, load 3.4-3.7:

```yaml
closed notes:                           1      20     100
SyncPass steps:                         3       3       3
ending step (= longest), on a file:   9.36   9.23   9.62   # median of 48
log emptied apart, before it:         8.01   8.08   7.99
ending step after that:              11.51  11.61  11.87   # restart + own emptying
write right after the pass:           3.40   3.41   3.41
same write between ticks:             0.05   0.05   0.05
the restart:                          3.35   3.36   3.36
first Edit after the tick:            4.58   4.55   4.59
steady Edit:                          1.08   1.11   1.13
first Edit's excess:                  3.49   3.44   3.46
in memory, N = 20: ending step 1.0-1.1, longest 1.3-1.4, first Edit = steady
```

The fork, `a_forked_copys_reseal_holds_the_step_that_applies_its_page`,
growth of the applying step (step 2 of 5) over 64-byte pictures, two
runs at load 4.8 and 2.9:

```yaml
                    on a file          in memory
1 x 3 MiB           28.7 / 35.6        19.3 / 19.3
4 x 3 MiB          243.2 / 263.9       81.0 / 78.5
1 x cap            181.7 / 228.6       64.7 / 72.8
4 x cap            766.0 / 849.0      285.5 / 285.8
ending step grew:  1 x 3 MiB 22.6 / 32.9; the others 0-20
```

A first run at load 10-14 gave the same shape (1 x 3 MiB 28.7, 4 x 3 MiB
215, 1 x cap 174, 4 x cap 852).

**Why the file costs so much more than memory, and why the ending step
does not grow for a picture at the cap:** SQLite's automatic checkpoint
(1,000 pages, 4 MiB) runs inside the commit that takes the log past it.
Checked once with `wal_autocheckpoint = 0` added by hand to
`Storage::open` and reverted before any commit (scaffolding, not in the
diff): the applying step for 1 x cap fell to 89.8 ms and the ending step
grew by 87.4 ms; 4 x cap 468.7 and 296.2; 4 x 3 MiB 116.6 and 122.2;
1 x 3 MiB unchanged (32.4 and 30.8), since it stays under the threshold.
So copying a picture's pages costs about 8 ms per MiB here, and storage.md's
"the checkpoint does not grow with the log" holds only for a log of
rewrites of the same pages. The doc now says so.

### Decision per piece (row 5's bar: 50 ms, host, release, file, median)

- The log's emptying at the end of a pass: ~8 ms of a 9.2-9.6 ms step,
  flat in N. Under. Left as it is; figures and reason in storage.md.
  Row 6 does not trigger.
- The restart: 3.4 ms, nearly all of the first Edit's 3.5 ms excess.
  Under. Left with the next write (row 3); written in storage.md.
- The re-seal: one 3 MiB photo 29-36 ms, under; four photos 243-264 ms,
  one picture at the cap 182-229 ms, four at the cap 766-849 ms, all
  over. S1 is (a): figures in attachments.md, the split under Follow-up
  in 50-result.md, no code.
- Not a piece of this task but found by it: any one step that writes a
  picture at the cap pays SQLite's automatic checkpoint inside it (~90 ms
  on top of the write here). Besides the re-seal that is a picture's
  download in a transfer pass, unmeasured. Under Follow-up.

### At the commit

Committed as 7fb33ff4. Both rows re-run there at load 4.7-11: the
ending step 13.4-13.5 ms, the log emptied apart 11.5-11.7 ms, the
restart 3.4-3.6 ms; the re-seal 27.7 / 250 / 191 / 850 ms. Higher than
the docs' figures by the load, same decisions. The docs keep the
load 3-5 figures, with the load named beside them.

## Review round 1 (2026-10-10, reviewer)

Read at 7fb33ff4 in the slot agent2, base 6f0ea8a6. Exit: **back**, for
three small doc corrections. Every criterion's evidence holds and every
decision stands; the findings are about how true three doc sentences
are, not about the bar.

### Gates, run at the tip

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:                  1,777 passed, 0 failed, 59 ignored
cairn arch check:                           no findings
boundaries: git diff 6f0ea8a6 7fb33ff4 --stat touches two test files
  and three docs; no src, message, api, actor or engine file
```

### The arms, run with the toolbox rows (load 5.5-6.3, 12 cores)

```yaml
what_the_end_of_a_pass_adds_to_a_keystroke (median of 48):
  closed notes:                    1       20      100
  ending step, on a file:        10.3     11.8    11.9
  log emptied apart before it:    9.1     10.3    10.3
  ending step after that:        11.8     12.0    12.6
  restart (after - between):      3.41     3.40    3.42
  first Edit / steady Edit:      4.53/1.06 4.61/1.14 4.70/1.20
  in memory, N = 20: ending step 1.2, first Edit 1.1 = steady 1.0-1.1
a_forked_copys_reseal_holds_the_step_that_applies_its_page,
growth of the applying step (step 2), median of 3:
                      on a file   in memory
  1 x 3 MiB            33.3        20.3
  4 x 3 MiB           180.6        83.1
  1 x cap             144.9        68.1
  4 x cap             657.6       296.6
```

Same decisions as the result: the end of a pass and the restart are
far under 50 ms; one photo's re-seal is under; the other three cells
are over. The file cells for 4 x 3 MiB and 1 x cap came out about 30%
under the docs' ranges, at a higher load.

### The method, checked

- **The second connection's checkpoint is honest about what it
  claims.** It does not take the cost out of the ending step: the step
  after it still costs 11.8-12.6 ms, because it then restarts the log
  (~3.4 ms) and empties its own small log again. The docs do not use
  that figure. The share "emptying is nearly all of the step" stands on
  two routes that agree: the side checkpoint (9.1-10.3 ms) and the file
  step minus the in-memory step (10.3-11.9 minus 1.2).
- **The steady Edit is the same write as the first Edit after the
  pass.** In memory, where there is no log, the two take the same time
  (1.1 against 1.0-1.1 ms), and both decode no note row. The
  TransferPass between the pass and the first Edit writes nothing, or
  the first Edit would not pay the restart; it does (3.47 ms excess
  against a 3.41 ms restart).

### My own probe

`wal_autocheckpoint = 0` added by hand to `Storage::open`, the fork row
run, the change discarded (`git checkout`), the slot left clean:

```yaml
              applying step  ending step grew  (automatic on: step, end)
1 x 3 MiB         30.8            8.9             33.3, 15.7
4 x 3 MiB        125.5           36.9            180.6,  1.5
1 x cap           97.4           27.8            144.9,  1.0
4 x cap          474.9          329.7            657.6,  5.4
```

So SQLite's automatic checkpoint does run inside the step that takes
the log past 4 MiB, and moves the copy there from the pass's end. The
committed arm shows that much without the probe: in exactly the three
cells over 4 MiB, the ending step stops growing and step 3 grows by
3.4-4.3 ms, which is the log's restart after SQLite rewound it. Its
size does not repeat: for one picture at the cap the probe here puts it
at about 48 ms inside the step and 28 ms at the end, against this log's
92-139 ms and 87 ms. The rate per MiB came out between 2.8 and 8.9 ms
across cells.

### Findings

1. **Low. `storage.md`, "Pictures make the emptying grow", gives the
   automatic checkpoint as "about 8 ms per MiB" and "about 90 ms on
   top of the write" without saying both come from one by-hand probe
   that no toolbox row re-runs.** The probe above gave about 48 ms and
   3-9 ms per MiB. `attachments.md` names the probe as by hand; this
   paragraph does not, and "about half of what a re-seal costs" rests
   on the 90 ms. The same holds for Follow-up 2 in `50-result.md`
   ("~90 ms"). Shown by: the probe table above against
   `storage.md:209-219`.
2. **Low. `storage.md`, "Both stay as they are", says a keystroke's
   answer comes "at most about 10 ms late when it meets the end of a
   pass, and the next one 3.4 ms late".** The keystroke that waits for
   the ending step is itself the first write after it, so it pays both:
   about 13 ms. Still far under the bar. Shown by: `apart_arm` puts the
   restart on the first write after the ending step, and in `tick_arm`
   only a TransferPass, which writes nothing, comes between that step
   and the first Edit.
3. **Low. The same page says a log past a thousand pages "is emptied by
   SQLite itself, `PASSIVE`".** Twenty lines up it says `PASSIVE`
   rewinds the log and leaves its bytes in the file, and
   `keepclone-storage/src/lib.rs:158-163` says the same: it copies the
   log into the database, it does not empty it. Shown by:
   `storage.md:149-151` against `:211-213`.

Nothing else found: no added sentence narrates history (grep of the
added lines for "used to", "no longer", "previously", "now "), every
link and anchor the change added resolves, and "Twelve measurements"
counts the file's twelve measurement tests.
- 2026-10-10 lead: review round 1, exit back, 3 findings (all low, all in storage.md: the probe-only figures named as such, the keystroke after the ending step pays both pieces, the automatic checkpoint copies and does not empty). No RFC. The reviewer ran its own probes and gates in slot agent2 at 7fb33ff4.
- 2026-10-10 executor: review round 1 answered in 368df0d2 (tip; 7fb33ff4 keeps `Closes T055`). 1: `storage.md` and `attachments.md` name the per-MiB and in-step figures as the by-hand probe's, which no toolbox row re-runs, and give both runs' range (3-9 ms per MiB; 50-90 ms in the step for one picture at the cap; a third to a half of the re-seal); the 3 MiB end-of-pass cost is the arm's range, 16-33 ms; 50-result.md Follow-up 2 and Device check say the same. 2: "Both stay as they are" and the bold lead say the keystroke that waits for the ending step pays the restart too, about 13 ms; one typed after the pass pays 3.4 ms. 3: SQLite's `PASSIVE` checkpoint is said to copy the log into the database and leave its bytes, in both pages. `cargo fmt --check` clean; every link the change added resolves (checked by hand: targets and the two anchors exist).
- 2026-10-10 reviewer: review round 2 at 368df0d2, exit back, one finding (low). Findings 1-3 are closed: both pages and 50-result.md name the per-MiB and in-step figures as a by-hand probe that no row re-runs, with a range; the keystroke after the ending step pays both, about 13 ms; `PASSIVE` copies and leaves the bytes. `git diff --stat 7fb33ff4 368df0d2` touches only the two docs; `cargo fmt --check` clean. Remaining: `storage.md` "By that rate the end of a pass, which copies at most about 4 MiB, costs some 20 to 45 ms" and 50-result.md's Device check ("about 20 to 45 ms here by the probe's per-MiB range") do not follow from the 3 to 9 ms per MiB they cite: 4 MiB at that rate is 12 to 36 ms (20 to 45 is the 3 MiB arm's 16-33 ms scaled to 4 MiB, which is not the rate named). Under the bar either way. Nit, not a finding: two added lines run past the page's wrap width (`storage.md` "pass has ended pays the restart alone…", 123 characters; `attachments.md` "with it on. One 3 MiB photo…", 77).
- 2026-10-10 lead: review round 2 at 368df0d2, exit back, 1 finding (low: "20 to 45 ms" for the end of a pass does not follow from 3 to 9 ms per MiB over 4 MiB; 12 to 36 ms) and two lines past the wrap width. No RFC.
- 2026-10-10 executor: review round 2 answered in f80e8b0e (tip; 7fb33ff4 keeps `Closes T055`). `storage.md` now says the end of a pass spends 12 to 36 ms copying by the probe's rate, on top of the 8 ms its emptying costs with nothing to copy; the 20-45 ms had added that 8 ms without saying so. 50-result.md's Device check says the same and that it is derived, not measured. The two lines are rewrapped to 76. `cargo fmt --check` clean.
- 2026-10-10 reviewer: review round 3 at f80e8b0e, exit accept. `git diff 368df0d2 f80e8b0e` touches only `storage.md` and `attachments.md`. The round-2 finding is closed: 4 MiB at 3 to 9 ms per MiB is 12 to 36 ms, on top of the 8 ms the table gives for the emptying; 50-result.md's Device check says the same and marks it derived, not measured; the two long lines are rewrapped. `cargo fmt --check` clean. No finding remains.
- 2026-10-10 lead: review round 3 at f80e8b0e, exit accept, 0 findings. No RFC. Main moved to 4df3e675 (U011, docs only) since the branch was cut: rebased onto that hash and every suite run again, no new review (no conflict).
- 2026-10-10 executor: rebased onto 4df3e675 without conflict; new tip 7d715283 (5a6c2ebb carries `Closes T055`, then 7b4854dc, 7d715283). At the tip: `cargo fmt --check` clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test --no-fail-fast` 1,777 passed, 0 failed, 59 ignored.
