# Decide whether Sync now pressed during a sync also sends what was just typed

**Answered by the maintainer (2026-10-06): accept as is in the core,
and show the button busy while something moves.** *Sync now* skips the
wait for the next sync. The button shows busy while the status reports
activity, so a tap rarely joins a running pass; one that does is served
by it, and an edit typed after its seal goes 5 s later while the screen
says it waits. Recorded in ADR-0032's 2026-10-06 revision and
`application-api.md`; `F153` builds the button.

# Abstract

Sync now pressed while a sync is running joins that sync instead of
starting one, and stops spinning when it ends, so an edit typed after
that sync had gathered its changes is not in it. A person who types and
presses Sync now at once can see the spinner stop while "changes
waiting" still shows; the edit goes out with the next scheduled sync,
due 5 seconds after the running one started. The old client did the
same, the app before `F151` did better, and whether to run one more sync
after is the maintainer's call.

# Context

Found in `F151`'s execution. Read on `feat/F151-park-the-record-pass`
(tip `2e0e72f8`).

```yaml
core/crates/keepclone-core/src/application/record.rs:67-78 (F151):
  sync_pass: "only Accepted while a pass is already in flight";
  if self.sync.record.is_some() { return (Reply::Accepted, vec![]) }
core/doc/architecture/application-api.md:997-1008 (F151):
  "a 'Sync now' coalesced into a running record pass gets no
  PassFinished of its own, so it waits for a schedule that says none is
  in flight"; the next pass is named "five seconds after the one that
  ended started"
mobile/lib/sync/sync_clock.dart (F151):
  64-69    "A pass somebody asked for resolves when the schedule says
           it is over ... a press coalesced into a pass already running
           included"
  136-160  passNow: waits for the clock's own command, sends the pass,
           then waits for a schedule read with passInFlight false
core/crates/keepclone-sync/src/pass.rs:390-404 (F151): the seal is one
  step after the pull and refetch; an edit typed after it is owed for
  the next pass
```

**The old client did the same.** `frontend/lib/sync/domain/
sync_scheduler.dart:146-158`: `syncNow` calls `flushNow`, which at
`:186-188` returns the flush already in flight ("joining a flush
already in flight rather than starting a second one"). So this is not
a regression against version 1's reference. It is a question of
whether the new shell should do better.

**`main` before F151 did better.** At `84607642` the record pass is
held inside its command. `passNow` (`mobile/lib/sync/sync_clock.dart:
127-137`) waits for the clock's running command and then sends a
`SyncPass` of its own, which runs a whole new pass. So there, a press
always sealed what was typed before it. F151 gives that up in return
for serving keystrokes while a pass is out.

How Keep answers a manual refresh during a running sync is not
checked here.

## Options (the maintainer's call)

| Option | What the person sees | Cost |
|---|---|---|
| **Accept as is** | The press ends with the running pass; an edit typed just before it goes within about 5 s, on the next tick | none; a sentence in `application-api.md` saying so |
| **One more pass after** | The press ends only after a pass that started after it, so every edit typed before the press is sent (or refused) by the time the spinner stops | the core remembers "a press arrived meanwhile" and starts a pass at the running one's end; that pass's `PassFinished` names the press's `command_id`; passNow waits for it. The press can take two passes' time |
| **One more pass only if something was sealed after** | As above, but only when an edit is owed at the running pass's end | the same, plus the check; a press with nothing new costs nothing extra |

# Goal

The maintainer has chosen what *Sync now* means during a running
pass, and the core, the clock and the docs say it.

# Acceptance Criteria

- The choice is recorded here (and in ADR-0032's text, if it
  changes what the indicator promises).
- If the choice is to keep things as they are: `application-api.md`
  says that a coalesced press does not wait for an edit sealed after
  the running pass's seal step, and the task closes.
- Otherwise: a core test in which a `SyncPass` arrives while a pass is
  parked after its seal step, and an edit lands between, shows that
  edit sent before the press's pass ends. A clock test shows `passNow`
  resolving only then. Both are red on F151's tip.
- The mobile and core gates are clean.

# Evidence

- `F151`'s `10-description.md` (the coalesce, PassInFlight) and
  `50-result.md` ("a coalesced SyncPass", tested)
- `core/crates/keepclone-core/src/application/record.rs:67-78`,
  `core/doc/architecture/application-api.md:997-1008`,
  `mobile/lib/sync/sync_clock.dart:64-69, 136-160` (F151's branch)
- `frontend/lib/sync/domain/sync_scheduler.dart:146-158, 186-188` (the
  old client's join)
- Depends on `F151`: the coalesce exists only there
