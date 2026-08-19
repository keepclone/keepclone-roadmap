# Log

## The plan put `nextAttemptAt` on the status; it cannot go there

Plan step 6 and the file table said the scheduler exposes `nextAttemptAt`
and "the tracker folds it into the status". Following that would have
broken the property the whole value rests on.

`SyncStatus` compares by value precisely so that the tracker republishing
every five seconds does not notify — that is what keeps the five-second
tick from rebuilding the notes grid, and the architecture doc already said
so. `nextAttemptAt` moves forward on every tick, so with it on the status
*every* republish would differ and every surface reading the status would
rebuild once per tick. The plan's own Boundaries forbid exactly that
outcome ("the app bar must not rebuild on a timer"), so the two halves of
the plan contradicted each other.

Corrected: the scheduler exposes it, `SyncModule.nextAttemptAt` forwards
it, and the countdown widget on the sync screen reads it live each second.
It reaches nothing the status could have told it, and the fact is fresher
than a sampled copy would have been. Written down as a trap on
`sync-status.md` — "nothing that moves with the clock may be a field on
`SyncStatus`" — because the next person to want a live value on the status
will hit the same wall.

## Health is capability, not backlog

The plan's derivation sketch left one case genuinely open: what queued
changes do to the health axis. Reading them as `blocked` — "something is
outstanding a retry may fix" — would make a user typing a note put the app
into "sync cannot happen", which is worse than the state being replaced.

Settled as: health answers *can it*, and queued work on a working
connection is `healthy`. What says three changes are waiting is the
activity, the badge and the sentence. `isStale` still forces `blocked`, so
`F001`'s escalation survives.

Consequence worth knowing: a failed attempt that is not connectivity is now
`calm` until the 24-hour window, where it used to be amber at once. That
follows from the settled ladder ("blocked, recent -> grey") rather than
from a new decision, and is recorded as a cost in ADR-0032.

## `SyncStatus.unknown` needed one more bit, not a fourth state

Under the old enum the seed was `waiting`, which is why it never drew a
checkmark. Under two axes the seed's facts — nothing running, nothing
outstanding — are exactly the settled cell, so the seed would have shown a
checkmark over an account nothing had looked at: the defect this task
closes, in the one place it was not present before.

Added `observed`, a bool that is false only on the seed. It is not a health
value — it says the facts have not been read, which is not a claim about
any of them — and it keeps `F001`'s "Checking…" sentence reachable without
a fourth state on either axis.

## The floor is not allowed to delay a failure

The plan's risk table named this and left the mechanism open. Latching the
activity means a status can carry `downloading` and an unreachable server
at the same instant.

Resolved by ordering rather than by more state: the glyph and the sentence
both switch on **health first** and describe the activity only when health
is `healthy`. So the latch never needs to know about failures, and no
"cancel the floor" path exists to get wrong. It is a trap block on
`sync-status.md`, because reversing those two switches would silently
reintroduce the bug.

## Two activities inside one floor: the last one wins

The plan said "a state may be entered immediately and may not be left
before the floor expires" and "a second report during the floor extends
nothing", which leaves what happens to the second report undecided. Chosen:
the last report during a floor is what the floor hands over to, and it
takes a floor of its own.

So a flush that both received records and had rows to push, and finished
inside a second, shows one activity rather than two. Nothing false is
shown, a single-phase flush — nearly all of them — is unaffected, and the
alternative (a queue of pending activities) is machinery for a case that
lasts under a second.

## The prioritised fetch announced a download it had not done

First implementation reported `downloading` before `BeforeFirstPull`'s
fetch. That step runs on the first flush of every launch and a fresh
account has none of those records, so an empty account announced a download
on every cold start — which the engine tests caught immediately. Moved to
after the answer: reported only when the fetch actually returns records.

## Testing an activity needs a seam, because the engine is per-session

A widget test's harness has a permanently null session, so it assembles no
engine and nothing can report a phase. Added `SyncModule.reportActivity`,
`@visibleForTesting`, matching the existing `SyncModule.teardown`
precedent. Nothing in `lib/` calls it; the real reporter is wired at
assembly.

Two repeating animations now exist on sync's surfaces — the icon's pulse
and the screen's countdown — and both defeat `pumpAndSettle`, which is the
`B011` failure mode. The countdown is safe by construction today (no
session, so no loop, so no timer); the pulse is not, so the icon tests that
enter an activity `pump` fixed frames. Both are one trap block.
