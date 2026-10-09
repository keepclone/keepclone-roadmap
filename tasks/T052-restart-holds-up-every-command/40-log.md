# Log: T052

## Preparation (2026-10-09, at f3c63e77)

The task was filed when a sync pass ran inside its command and held the
mailbox to the end. Since F150 and F151 a pass answers `Accepted` and
waits on the network outside the mailbox, so a re-subscribe waits for
one step, not a sync. Since B137 the shell sends nothing before
`start()` answers, so no command from the new isolate meets the lock.
The Goal and the criteria were rewritten around a measurement, with a
bar that decides whether the code changes.

Freeing the lock cannot make any command answer sooner: a command past
the lock posts behind the same envelope and waits there. What it would
save is a runtime worker blocked for the hold, per command that meets
the lock. That is why the plan expects the docs-only outcome.

- 2026-10-09 lead: readied. Rows 1 to 10 are the lead's decisions, open to veto. The preparer reported that the premise (every command waits for the whole sync) no longer holds since B137, F150 and F151; the lead takes row 1 (measure on emulator-5554 over 20 hot restarts, then 2A docs-only unless a dispatch waits 16 ms or more) rather than cancelling, since the task exists to put those figures on record. Not an RFC: no user is affected either way. Runs after F124; needs a core slot (the probe build) and the emulator, one agent on it at a time.
