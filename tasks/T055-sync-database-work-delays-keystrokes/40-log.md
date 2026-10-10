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
