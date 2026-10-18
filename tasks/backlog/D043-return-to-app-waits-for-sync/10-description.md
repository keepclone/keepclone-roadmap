# Say that returning to the app also waits for a running sync

# Abstract

The app's sync page says the flag for a sync in progress is read only by
Sync now, but bringing the app back to the front reads it too, through
the same wait. A developer changing how Sync now waits can miss that the
return to the front changes with it.

# Context

Found in `F144`'s execution (its `50-result.md`, findings not folded
in), 2026-09-27. `F144` is done; the wording outlived it.

What the code does, at `main` `488d77c4`:

```yaml
mobile/lib/sync/sync_clock.dart:
  passNow:   "=> _askedFor(core.syncPass)"   # the return to the front
  syncNow:   "=> _askedFor(core.syncNow)"    # the Sync now button
  _askedFor: one wait for both; after the command lands, if the last
             schedule read said passInFlight, it parks a Completer in
             _waitingForThePass
  _armOnce:  stores schedule.passInFlight; on the first read that says
             false, runs afterWorking and releases every waiter
mobile/lib/sync/sync_running.dart:
  _moved:    on LifecycleEvent.foreground, "await _clock.passNow()";
             nothing follows the await but a catch
```

What the docs say:

```yaml
mobile/doc/architecture/sync.md:
  "## The core owns the rule and the shell owns the timer", lines 68-71:
    "`pass_in_flight`, which only *Sync now* reads (below)"   # wrong
  "## The schedule is instants, not a period", lines 216-230:
    "**_Sync now_ resolves on the schedule, not on the event.**"
    names passNow only in an aside; the wait reads as the button's
core/doc/architecture/application-api.md, Schedule section, 1523-1526:
    "`pass_in_flight` is there for the one caller that waits: a
    "Sync now" coalesced into a running record pass"          # wrong
```

Decided (open to veto in `30-plan.md`): the code is right and the docs
are wrong. Waiting on the flag for the return to the front costs
nothing — no caller acts on its end — so the shared wait stays and the
docs name it.

# Goal

Every page that names the readers of `pass_in_flight` names both: the
return to the front and *Sync now*.

# Acceptance Criteria

- `mobile/doc/architecture/sync.md` no longer says only *Sync now*
  reads `pass_in_flight`.
- Its "resolves on the schedule" paragraph says the return to the
  front and *Sync now* wait the same way, and what stays *Sync now*'s
  alone (the storage read, the spinner, the snackbar) still reads as
  the button's.
- `core/doc/architecture/application-api.md` no longer says one caller
  waits on `pass_in_flight`.
- No code changes, comments included.

# Evidence

- `F144`'s `50-result.md`, findings not folded in, 2026-09-27
- At `488d77c4`: `mobile/doc/architecture/sync.md:68-71, 216-230`,
  `core/doc/architecture/application-api.md:1523-1526`,
  `mobile/lib/sync/sync_clock.dart:147-183, 210-231`,
  `mobile/lib/sync/sync_running.dart:129-144`
