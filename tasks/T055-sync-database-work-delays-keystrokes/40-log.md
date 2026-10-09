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
