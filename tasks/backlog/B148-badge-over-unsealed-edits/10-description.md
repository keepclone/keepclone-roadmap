# Mark the sync badge while an edit typed offline is unsealed, as the old client did

# Abstract

Offline, with the app in front, text typed into a note is in no outbox
row: a pass seals after its pull, and a pass that cannot reach the
server stops before sealing. The sync icon's badge counts rows
(`Status.queued`), so it stays empty over those edits. The old
client's badge showed their count about 5 seconds after typing, since
its rows were written on that cadence whether or not the server was
reachable. Nothing says the edits wait until the person opens the sync
screen, where `B138`'s outbound line does.

# Context

Found in `B138`'s execution, 2026-09-26 (its Follow-up).

```yaml
new_shell:
  badge: mobile/lib/sync/widgets/sync_status_action.dart,
    isLabelVisible: queued > 0, label: queued
  queued: outbox rows; an edit becomes one when a pass seals it
  offline: the flush on leaving the foreground seals as it fails;
    staying in front, nothing seals, queued stays 0
  the_core_knows: has_undelivered_work, a bool, set by unsealed edits
    and owed pictures alike; no count of unsealed edits
old_client:
  badge: frontend/lib/sync/presentation/sync_status_icon.dart,
    isLabelVisible: pendingChanges > 0
  pendingChanges: its outbox rows, written about 5 s after typing,
    online or not
ADR-0032:
  table: the badge counts edits (the count on the badge says queued
    work waits, section 1)
  r2026-09-16: the undelivered flag feeds the exit question and
    nothing else, "not the badge, which goes on counting edits"
```

## What a fix needs

- **A count** (the old client's shape) needs a core field for
  unsealed edits: which notes have edits since their last seal, or how
  many. ADR-0032 section 7 and the 2026-09-16 revision argue against a
  number on the status that republishes as it moves. The count moves
  only on a note's first edit since its seal, not per keystroke. That
  argument has to be made in the revision.
- **A mark with no number** could read the existing flag, but the flag
  also carries owed pictures, which the 2026-09-14 and 2026-09-16
  revisions keep off the badge.
- Either way it is an ADR-0032 revision, which is the maintainer's.

## Ties

`U018` asks the same revision a neighbouring question online: whether
the headline reads the flag. If the maintainer takes `U018`'s (a),
this task's mark should be argued in the same revision, or at least
against it.

`v2.1` by the lead's placement. The old client had this, so if the
maintainer wants it in version 1 it moves before `F117`.

# Goal

Offline, with the app in front, the sync icon marks that edits made
here have not gone out, as soon as the old client's badge did, and
ADR-0032 says what the mark reads.

# Acceptance Criteria

- The maintainer has chosen the mark (a count from a new core field,
  or a mark from a flag that excludes owed pictures), and ADR-0032 has
  a revision entry saying so.
- A core test: offline, an edit typed into an open note, and a pass
  that ends `Unreachable`. The status carries the new field; a later
  pass that seals and pushes clears it.
- A widget test: the badge shows the mark over that status and hides
  it once the field clears.
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row", says what the badge reads.
- The core and mobile gates are clean; the bindings are regenerated if
  the status gained a field.

# Evidence

- `B138`'s `50-result.md`, Follow-up
- `mobile/lib/sync/widgets/sync_status_action.dart` (badge on
  `queued`); `frontend/lib/sync/presentation/sync_status_icon.dart`
  (badge on `pendingChanges`)
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row"
- `doc/adr/0032-what-the-app-says-about-sync.md`: section 1, section 7,
  Revisions 2026-09-14 and 2026-09-16
- `core/crates/keepclone-core/tests/application_sync.rs`:
  `an_edit_typed_offline_is_in_no_row_and_is_still_owed`
