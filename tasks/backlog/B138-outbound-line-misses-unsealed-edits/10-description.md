# Say what is waiting to go out while a note is being written offline

# Abstract

With the phone offline, a person creates a note, types into it and
opens the sync screen. The text has not gone out, but the screen
either says "Nothing is waiting to go out." or, as seen on the
emulator, says nothing about outgoing work at all. The cause is that
an open note's edits become outbox rows only when a pass seals them,
and a pass that cannot reach the server never gets that far. The
screen's line counts rows, not edits.

# Context

## What was seen

Device batch on main at 26eabe0 (2026-09-25, emulator, wifi and mobile
data off): after creating a note and typing into it, the sync screen
showed no outbound line at all, although the typed text had not gone
out.

## Why, at 4c15ab2

```yaml
mobile/lib/sync/sync_words.dart:59-76 outboundImpact:
  reads status.queued and status.notesWithPicturesOwed only
  queued 0, a picture owed  -> null (B107: the pictures section says it)
  queued 0, nothing owed    -> "Nothing is waiting to go out."
  queued n                  -> "n changes made here have not reached..."
mobile/lib/sync/sync_screen.dart:120, :136:
  the line is drawn only when outboundImpact answers
core/crates/keepclone-sync/src/pass.rs:100-127 pass():
  step 4 pull_to_drain (:112) returns when the pull ends;
  step 7 seal_open_records (:120) and step 8 seal_owed (:121) come
  after it. Offline, nothing an editor holds open is sealed.
core/crates/keepclone-sync/src/engine.rs:1030 status:
  queued = outbox rows with no hold; an unsealed edit is in none
core/crates/keepclone-sync/src/engine.rs:983-992 owes_edits:
  "An edit typed a second ago is in no outbox row ... A caller
  counting only queued rows would therefore answer that everything is
  synced while the newest edit is still on this device alone."
core/crates/keepclone-core/src/account.rs:342-347:
  has_undelivered_work = queued > 0 || owes_edits || owes_uploads
core/crates/keepclone-core/src/application/messages.rs:1191-1193:
  Status.has_undelivered_work reaches the shell; no file under
  mobile/lib reads it
```

The core already knows the edit is owed and says so in
`has_undelivered_work`. The screen's line reads `queued` only, and so
does the app bar's badge (`mobile/lib/sync/widgets/sync_status_action.dart:48-49, :84`).

The observed "no line" needs `notesWithPicturesOwed` to be non-empty.
With no picture owed, the same state says "Nothing is waiting to go
out.", which is false. Both answers are wrong. Which one the emulator
hit is not known; a picture owed from earlier in the session would
explain it.

## Open questions

- **What "waiting to go out" means while a note is open.** The
  options:
  - (a) The line also reads `has_undelivered_work`. With no row queued
    but work undelivered, it says something like "Changes made here
    have not reached the server yet." with no count. This is the
    smallest option and uses what the core already answers.
  - (b) The line counts the notes that owe an unsealed edit. This needs
    a new field on `Status`.
  - (c) A pass seals what is due before it tries the network, so the
    rows exist offline. This touches the order the pass rests on (pull
    before a checkpoint, `pass.rs:49-54`) and ADR-0016's cadence.
- Whether the badge follows the same answer, or stays a count of rows.
- Why the emulator showed no line: whether a picture was owed, or
  whether the screen drew a status read before the edit.

# Goal

While any edit made on this device has not reached the server, the
sync screen never says that nothing is waiting to go out, and it never
stays silent about it.

# Acceptance Criteria

- The core is offline, an edit is typed into an open note, and no
  picture is owed. The sync screen's outbound line says that changes
  made here have not reached the server, and does not say "Nothing is
  waiting to go out." A widget test drives this through the fake core
  and fails at the base.
- The same with a picture owed: the screen still says the edit is
  waiting, in the line or beside the pictures section. Tested.
- The chosen answer to the open question is written where
  `sync_words.dart` and the sync architecture page say what the line
  means.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green. If the core changes, the core gate in `core/CLAUDE.md` is
  clean too.

# Evidence

- Found in the device batch on main at 26eabe0, 2026-09-25, on the
  emulator, offline.
- `mobile/lib/sync/sync_words.dart:59-76`,
  `mobile/lib/sync/sync_screen.dart:120, :136`
- `core/crates/keepclone-sync/src/pass.rs:100-127`
- `core/crates/keepclone-sync/src/engine.rs:983-992, :1030`
- `core/crates/keepclone-core/src/account.rs:342-347`
- `B107` wrote the rule for the owed pictures. `F108` made a pass seal
  an open note's edits.
