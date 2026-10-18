# Plan — D043

## Open to veto

| # | Default | Why | The other choice |
|---|---------|-----|------------------|
| 1 | The code is right; only the docs change. | The return to the front awaiting `passNow` past the pass costs nothing: `_moved` does nothing after the await but catch. Sharing one wait with *Sync now* is one rule in one method. | File a code task to make `passNow` return when its command lands. Nothing would gain from it. |
| 2 | Also fix the same false claim in `core/doc/architecture/application-api.md` (Schedule section, "for the one caller that waits"). Adds `core` to the task's components. | It is the same fact, one sentence, and the fold-in rule covers it. Leaving it keeps the core page wrong. | Keep the task to the mobile page and file the core sentence separately. |
| 3 | No new `trap:` block. Correct the prose in place. | The paragraph sits under "The schedule is instants, not a period", whose trap already binds `sync_clock.dart`, so `cairn context` already hands it to whoever edits `_askedFor`. The shared wait is visible in the code: `passNow` and `syncNow` are adjacent one-liners on `_askedFor`. | A new heading and trap binding `sync_clock.dart` and `sync_running.dart`, so `sync_running.dart` gets it too. |
| 4 | Re-title the bold paragraph to name both callers, e.g. "**A pass somebody asked for resolves on the schedule, not on the event.**", then keep *Sync now*'s own sentences after it, marked as the button's. | The current title reads as the button's alone, which is the defect. The new title matches the class comment in `sync_clock.dart` (lines 75-80). | Keep the title and add one sentence that the front waits too. |
| 5 | Leave `application-api.md:246-247` ("a "Sync now" coalesced into a running record pass waits on it") as it is. | It is an example of why the field exists, not a claim that it is the only reader. | Name both callers there too. |

## Analysis

What the code does at `488d77c4`:

- `mobile/lib/sync/sync_clock.dart`
  - `passNow()` is `_askedFor(core.syncPass)`; `syncNow()` is
    `_askedFor(core.syncNow)` (lines 147-165).
  - `_askedFor` (167-183) waits for the guard, sends through `_work`,
    then, if the schedule read as the command landed said
    `passInFlight`, parks a `Completer` in `_waitingForThePass` and
    awaits it.
  - `_armOnce` (210-239) stores `schedule.passInFlight` in
    `_passSaidInFlight`; on the first read that says false with
    waiters, it runs `afterWorking()` and then releases them.
    `cancel()` and `dispose()` release them too.
- `mobile/lib/sync/sync_running.dart` `_moved` (129-144): on
  `LifecycleEvent.foreground`, `await _clock.passNow()` inside a
  `try` whose catch does nothing. Nothing follows.
- `mobile/lib/sync/sync_screen.dart` `_syncNow` (381-) awaits
  `presence.syncNow()`, which is `_clock.syncNow()`
  (`sync_running.dart:54`); the spinner and snackbar hang on that.

So two callers wait on `pass_in_flight`: the return to the front and
*Sync now*. Only *Sync now* has a surface that acts on the wait's end.

What is wrong or silent:

- `mobile/doc/architecture/sync.md`, "## The core owns the rule and the
  shell owns the timer", lines 68-71: "`pass_in_flight`, which only
  *Sync now* reads (below)". Wrong.
- Same file, "## The schedule is instants, not a period", bold
  paragraph "**_Sync now_ resolves on the schedule, not on the
  event.**", lines 216-230: names `passNow` only in a dash aside
  ("— as `passNow`, for the front, sends its `SyncPass` —"), so the
  wait reads as the button's alone. Its later sentences (storage read
  on a full account, the spinner stopping, the snackbar) are *Sync
  now*'s only and stay so.
- `core/doc/architecture/application-api.md`, the prose after the
  `Schedule` yaml block ("**The schedule is how a shell learns a pass
  ended.**"), lines 1523-1526: "`pass_in_flight` is there for the one
  caller that waits: a "Sync now" coalesced into a running record pass
  gets no `PassFinished` of its own". Wrong: a `SyncPass` from the
  front coalesced into a running pass gets none either, and waits.

Already right, left alone: `sync.md` lines 188-190 ("Every pass goes
through that one guard, including the two nobody scheduled"); the
class and method comments in `sync_clock.dart` and `sync_running.dart`.

## Implementation Strategy

Rewrite three passages in place, describing the target only (no "used
to", no mention of the earlier wording):

1. `sync.md` lines 70-71: name both readers, e.g. "which the return to
   the front and *Sync now* both wait on (below)".
2. `sync.md` bold paragraph: open with the shared rule for both
   callers (`passNow` and `syncNow` send through the guard and resolve
   on the first schedule read that says no record pass is in flight,
   after the surfaces read the status it left; a coalesced one gets no
   `PassFinished`, and a resubscribed sink may have missed one). Say
   in one clause that for the front nothing acts on the end. Then keep
   *Sync now*'s own sentences, marked as the button's.
3. `application-api.md` 1523-1526: say a pass a shell asked for and
   that was coalesced gets no `PassFinished` of its own — a "Sync now"
   or a return to the front — and waits on the flag.

Rejected: a new trap (row 3); a code change to stop the front waiting
(row 1).

## Files to Modify

| File | Why |
|------|-----|
| `mobile/doc/architecture/sync.md` | The two passages above are wrong or read as the button's alone. |
| `core/doc/architecture/application-api.md` | Same false claim, one sentence (row 2). |
| the task's `00-meta.yml` | `components` gains `core` (row 2). |

## Task Checklist

1. Check the assumptions below against the tree.
2. Fix `sync.md` lines 70-71.
3. Rewrite the bold paragraph in "The schedule is instants, not a
   period".
4. Fix `application-api.md` 1523-1526.
5. Grep both pages and `mobile/doc/`, `core/doc/`, `doc/` for any other
   sentence saying one caller reads or waits on `pass_in_flight`; fix
   any found the same way.
6. Run the checks under Definition of done.

## Boundaries

- **No code and no code comment changes**: `sync_clock.dart`,
  `sync_running.dart`, `sync_screen.dart`, `core_sync.dart` and the
  generated `packages/keepclone_core/` stay as they are. Their
  comments are already right.
- **No ADR edit.** ADR-0021 and ADR-0032 bind `sync.md`; nothing here
  changes what they decide.
- **No heading renames** in either page: a heading is a trap's name
  and anchor in `cairn context` output. The bold paragraph title is
  not a heading and may change.
- **Do not add or move a `trap:` block** (row 3).
- **Do not touch the rest of the bold paragraph's facts**: what a
  full account's storage read does, when the spinner stops, what the
  snackbar is kept for, the transfer the tap makes due. Only who
  waits changes.
- No history narration: describe what is, not what the page said.

## Definition of done

Product checks (docs only; no build or test suite applies):

- `cairn adr check`
- `cairn arch check` (reads the trap blocks in both pages)
- `cairn context mobile/lib/sync/sync_clock.dart` still lists "The
  schedule is instants, not a period"

Assumptions about the current tree:

- `passNow` and `syncNow` are both one-line calls of `_askedFor` in
  `mobile/lib/sync/sync_clock.dart`.
- `_moved` in `sync_running.dart` is the only caller of `passNow`, and
  nothing follows its await but a catch.
- The only sentences claiming one reader or one waiting caller of
  `pass_in_flight` are `sync.md` 70-71 and `application-api.md`
  1523-1526.
- `B235` (in progress) does not edit these passages.

## Risks

- Another task edits `sync.md` or `application-api.md` meanwhile: a
  text conflict, visible at merge.
- The rewrite drifts into restating *Sync now*'s facts and changes one
  of them: the diff against the Boundaries shows it.
