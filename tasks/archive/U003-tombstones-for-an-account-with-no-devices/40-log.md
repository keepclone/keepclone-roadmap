# Log

## The plan's second test could not have held as written

Checklist step 6 said: "purge through A, pull with A and B,
`maintenance.run()` once so the watermark leaves `epoch`, [...] then
`maintenance.run()` again and assert the tombstone is still there."

Those two pulls put both cursors past the tombstone, so the *first*
`maintenance.run()` collects it — the pass it was there to make harmless is
the pass that empties the account. The final assertion had nothing left to
assert on.

Corrected by dropping the pulls: after `purgedNote()` neither device has ever
pulled, so the first pass seeds both cursors at 0 and collects nothing (the
tombstone is at `seq` 2). It still moves `devices_swept_through` off the
epoch, which is the only thing that pass was needed for. Everything after it
is unchanged from the plan — age both `created_at` values out of the seed
window, forget both cursor rows, run again.

The corrected shape is also strictly better at what the case is for: it
reaches the "cursor row missing, seeding cannot restore it" state without
either device ever having pulled, so nothing in the setup depends on where a
cursor happened to land.

## Both new tests were checked against an inverted implementation

Neither assertion is worth much if it passes either way, and the two guard
opposite failures, so each was run against the implementation that should
break it:

- `if (true) return 0` — the behaviour before this task, keeping the early
  return on an empty cursor set. *an account with no device left has its
  tombstones collected* FAILED, as it must.
- `if (false) return 0` — the "trust the empty cursor set, no new port"
  shape the plan rejected. *a device the seeding step cannot reach still
  holds a tombstone* FAILED, as it must.

Worth recording because the second test passes on `main` too: it is a
regression guard on the fail-safe, not evidence of the new behaviour, and a
later reader deleting it as redundant would remove the only thing keeping
the cheap shape out.

## Step 13: neither ninety-day claim needed an edit

`backend/doc/architecture/authentication.md` ("Ninety days is therefore also
the ceiling on how long a deleted note's tombstone can survive") and
ADR-0003's "Also decided" section both became true with this change rather
than false, which is what the plan predicted. Checked and left alone; the
ADR-0013 revision entry says so explicitly, so the next reader does not have
to re-derive that the two now agree.

## The trap's binds are a glob, not two paths

`backend/src/main/kotlin/com/keepclone/backend/sync/DeviceCursorReconciler.kt`
spelled out is 82 characters at the indentation a `trap:` block puts it at,
past the repo's 80. Written as `.../sync/DeviceCursor*.kt`, which the trap
schema permits and which also picks up `DeviceCursorsRepository.kt` — where
`lowestCursor`'s deliberate `limit 1` shape lives, and that shape is half of
what the trap is about.

## Correction from the maintainer: ADR-0013's body needed the clause too

Review asked whether ADR-0013 was wrong. It was not — "the tombstone itself
is dropped once every active device's cursor is past its `seq`" holds
vacuously over an empty device set, and that vacuous truth is the entire
argument this task rests on.

The defect was elsewhere: `doc/architecture/deletion.md` got a clause for the
empty set (plan step 12) and the record it mirrors did not, so the
authoritative page was left vaguer than its index. Worse, that sentence is
the one whoever wrote `collectTombstones` had read, and they answered the
empty set the other way. A general rule whose degenerate case is stated
nowhere gets decided by whoever implements it.

So the numbered list's purge item now carries the clause, and the 2026-08-19
revision entry says why a sentence that was already true needed one. The
repo's convention supports it: the 2026-08-12 entry reads "The reasoning
above said 'offered'", and the body no longer says it — bodies are corrected
and the correction is recorded.

Audited the rest of the record in the same pass rather than only the sentence
asked about. `r1`-`r4` and all three `alternatives` are untouched by this
change; the dated revision entries are historical and superseded, not
rewritten. `50-result.md` names both.
