# Decide how far a sync failure that never ends is escalated

# Abstract

The sync status speaks louder the longer a failure lasts (`ADR-0032`),
but three cases may never get louder: a sync the server refuses every
time, a lasting fault on the device itself (its storage, say) that only
ever says "try again", and a failing streak that a restart forgets. So a
person may keep seeing a calm message over a failure that will not fix
itself. Checked: the first two hold, and the old client went amber after
a day and red after a week where this core stays grey; the third does
not hold.

# Context

From `B091`'s preparation (the lead's note of 2026-09-23), not filed
then because each point is ADR-0032's territory:

1. A pass the server refuses forever at its push never escalates past
   `Blocked`.
2. A local fault that persists (the device's own storage, for example)
   only ever says "try again"; saying `Broken` or offering `Report`
   would be an ADR-0032 change.
3. A restart forgets a failing streak. The old client did the same.

None of the three was checked in the code for this filing, and points 1
and 2 were not compared with the old client. If the old client
escalated where this core does not, that point is a v2 defect; if
neither did, it is new work for a later milestone.

Depends on `B091`, which changes how a refused pass is recorded in the
status (`status.rs`).

Checked at `68bc4230`, after `B091` (`30-plan.md`, Analysis):

1. Confirmed, and it never leaves calm: the windows count from the last
   pull that drained, and the pull runs before the push. The old client
   counted from the last completed sync, so it escalated: a v2 defect.
   A picture the server refuses on every pass (`B100`, `B114`) reads
   the same; the old client said nothing about it.
2. Confirmed: a fault on this device is "try again" whatever it is. It
   escalates on time only if it strikes before the pull drains. The old
   client escalated every one, also with "try again".
3. Dropped: both clocks the ladder reads are on disk. A restart forgets
   only the two flags, until the first pass ends. The old client kept
   its last sync on disk too.

# Open questions

1. When the server keeps refusing what this phone sends, while pulls
   work: count from the last sync that worked both ways, and with
   which words — or leave it calm? (`30-plan.md`, options 1A-1C)
2. When this phone itself cannot finish a sync: the same clock and
   words as point 1, or name the phone as the cause, or leave it?
   (options 2A-2C)

# Goal

A decision, per point, on whether the status should escalate, recorded
in ADR-0032 if it changes.

# Acceptance Criteria

- Each point is confirmed or dropped against the code after `B091`.
- For each confirmed point, the old client's behaviour is recorded and
  the maintainer decides: escalate (a task follows) or leave as is.

# Evidence

- The lead's note of 2026-09-23, "findings (B091 prep, ADR-0032
  territory, not filed)"
- `ADR-0032`; `core/crates/keepclone-core/src/application/status.rs`
