# Log

## The plan's empty tile takes the gesture with it

Step 8 says the dragged item's own tile builds an empty box, "so the gap the
packing opens *is* the preview". It previews correctly and never reports the
drop.

Taking the card out of the tree takes its `GestureDetector` with it, which
disposes the `LongPressGestureRecognizer` the whole drag is running on, and
a disposed recognizer fires no `onLongPressEnd`. The symptom is a drag that
looks right the entire way and writes nothing, with the floating card
stranded on the overlay. It cost about an hour, because every intermediate
assertion — the preview order, the re-pack, multi-select ending — passes.

The card now stays in its tile at `Opacity(opacity: 0)`. Written down as a
trap in `notes-list.md`, because the empty box is the obvious build and the
failure names nothing.

## Two of the drag's own tests passed for the wrong reason first

`_settled` holds the preview order after a drop until the query catches up,
which means the screen shows the right thing whether or not a rank was ever
written. The first version of "a card dropped lower down stays there"
asserted the screen and passed while `setRank` was never called.

What caught it was the second test, which reads the ranks back. Both now
assert after `pumpAndSettle`, and the rank assertions are what carry the
claim.

## `watchNotes().first` in a widget test deadlocks

Written into `frontend/CLAUDE.md` and `doc/architecture/testing.md` already,
and still walked into: the first version of the drag tests read the stored
order off the list stream and the test timed out at 30 seconds with no
output. The helpers use `getNote` — a future read — instead.

## The direction F059 introduced, which the plan predates

Asked for by the user alongside the task. `F059` had already recorded the
answer as a follow-up it left to this one: manual takes no arrow and its
`_termsFor` arm ignores the direction, because reversing an order somebody
dragged by hand has nothing to mean.

`NoteSortOrder.reversible` is where that lives, so the sheet and the query
read one rule rather than each testing for `manual`. The plan's
`_termsFor(manual)` is written as a one-argument call — it takes the
direction now, and drops it.

## What was left alone

- **The repository's `watchNotes` still defaults to `lastEdited`.** Only the
  cubit starts on manual. A default of `manual` there would silently change
  every unqualified call, which is the mistake `F059` avoided when it made
  `direction` nullable rather than `descending`.
- **The rebalance.** ADR-0015's account of the lock is corrected and nothing
  is built; `SyncService.purgeSnapshots` does take the account's advisory
  lock, but it is `pg_advisory_xact_lock` and no client can hold one across
  the push-then-purge.
