# Result — D043

## Commit

Committed under the lead's permission on
`doc/D043-returning-waits-for-a-running-sync`, tip
`4975b90dc0787169d858a544283eec6ded79e19b`, cut from `488d77c4`:

```text
doc(sync): say that returning to the app also waits for a running sync

Both pages named Sync now as the only reader of pass_in_flight, but the
return to the front waits on it through the same method. A developer
changing how Sync now waits could miss that the return changes too.

Closes D043
```

Steps the lead took over: the commit (above), and the status changes.
No `roady task start` or `roady task review` was run; the lead moves
the status.

## Summary

Two pages said only *Sync now* waits on `pass_in_flight`. The code has
both `passNow` (the return to the front) and `syncNow` (*Sync now*)
wait through one method, `_askedFor`. Three passages now name both
callers. *Sync now*'s own facts (storage read, spinner, snackbar) are
unchanged and still read as the button's.

## Acceptance Criteria

### 1. `sync.md` no longer says only *Sync now* reads `pass_in_flight`

Before (`488d77c4`, `mobile/doc/architecture/sync.md:70-71`):

> and `pass_in_flight`, which only *Sync now* reads (below).

After (`:70-71`):

> and `pass_in_flight`, which the return to the front and *Sync now*
> both wait on (below).

Check that can fail: `git grep -n "which only \*Sync now\* reads"`
finds `sync.md:71` at `488d77c4` and nothing on the branch.

### 2. The "resolves on the schedule" paragraph names both callers; *Sync now*'s facts stay the button's

Before (`sync.md:216-225`, the start of the paragraph):

> **_Sync now_ resolves on the schedule, not on the event.** `syncNow`
> sends its `SyncNow` through the guard — as `passNow`, for the front,
> sends its `SyncPass` — and then waits for the first schedule read that
> says `pass_in_flight` is false […] A press while a pass is already
> running is coalesced into it by the core and gets no `PassFinished`
> of its own, and a sink that resubscribed may have missed one, so the
> flag is what it waits on; on a full account the running pass reads
> the storage for it when it has not pushed yet, else the next pass
> does.

After (`sync.md:216-228`):

> **A pass somebody asked for resolves on the schedule, not on the
> event.** The return to the front and *Sync now* wait the same way, in
> one method: `passNow` sends its `SyncPass` and `syncNow` its
> `SyncNow` through the guard, and each then waits for the first
> schedule read that says `pass_in_flight` is false — the one
> `SyncRunning` makes on the pass's `StatusChanged` — after the
> surfaces have read the status it left. One asked for while a pass is
> already running is coalesced into it by the core and gets no
> `PassFinished` of its own, and a sink that resubscribed may have
> missed one, so the flag is what both wait on. For the front nothing
> acts on the end: `SyncRunning` awaits `passNow` and does nothing
> after it. The tap is the one whose end shows: on a full account the
> running pass reads the storage for it when it has not pushed yet,
> else the next pass does.

The rest of the paragraph (the tap after room was freed, the status
line, the snackbar) is byte-for-byte the base text: `git diff -U0
488d77c4` shows the hunk ending at "So a tap after room was freed".

The code that makes it true:

- `mobile/lib/sync/sync_clock.dart:158`
  `Future<void> passNow() => _askedFor(core.syncPass);`
- `mobile/lib/sync/sync_clock.dart:165`
  `Future<void> syncNow() => _askedFor(core.syncNow);`
- `sync_clock.dart:179-182`: after the command lands, if the last
  schedule read said `passInFlight`, a `Completer` is parked in
  `_waitingForThePass` and awaited.
- `sync_clock.dart:224-230`: the first read saying false runs
  `afterWorking()` and then releases every waiter.
- `mobile/lib/sync/sync_running.dart:139-143`: `await
  _clock.passNow();` inside a try with an empty catch; nothing follows.

Check that can fail: `git grep "Sync now_ resolves on the schedule"`
finds `sync.md:216` at `488d77c4` and nothing on the branch.

### 3. `application-api.md` no longer says one caller waits

Before (`488d77c4`, `core/doc/architecture/application-api.md:1523-1526`):

> `pass_in_flight` is there for the one caller that waits: a "Sync
> now" coalesced into a running record pass gets no `PassFinished` of
> its own, so it waits for a schedule that says none is in flight.

After (`:1523-1526`):

> `pass_in_flight` is there for a pass a shell asked for — a "Sync
> now", or a return to the front: one coalesced into a running record
> pass gets no `PassFinished` of its own, so it waits for a schedule
> that says none is in flight.

Check that can fail: `git grep "for the one caller that waits"` finds
`application-api.md:1524` at `488d77c4` and nothing on the branch.

### 4. No code changes, comments included

`git diff --name-only 488d77c4 -- mobile/lib core/src packages` prints
nothing. `git diff --stat 488d77c4` names only the two doc pages.

## Changes

| File | Now |
|------|-----|
| `mobile/doc/architecture/sync.md` | The `Schedule` paragraph names both waiters; the bold paragraph under "The schedule is instants, not a period" states the shared wait first, then *Sync now*'s own facts. |
| `core/doc/architecture/application-api.md` | The prose after the `Schedule` block names both kinds of coalesced pass that wait on the flag. |

No heading renamed, no `trap:` block added or moved, no ADR edited.

## Tests

Docs only; no build or test suite applies (plan, Definition of done).

| Check | Result |
|-------|--------|
| `cairn adr check` | no findings |
| `cairn arch check` | no findings |
| `cairn context mobile/lib/sync/sync_clock.dart` | still lists the trap "The schedule is instants, not a period", and `read next` names `mobile/doc/architecture/sync.md#the-schedule-is-instants-not-a-period` |
| pre-commit hook | no findings |

## Documentation

Changed: the three passages above. Left alone on purpose:
`application-api.md:246-247` (veto row 5, an example of why the field
exists), `application-api.md:253-255` (*Sync now*'s storage read,
the button's alone), `sync.md:188-190` (already names both callers),
and every code comment.

## Follow-up

None.
