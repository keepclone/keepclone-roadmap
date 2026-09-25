# Say what is waiting to go out while a note is being written offline

# Abstract

With the phone offline, a person creates a note, types into it and
opens the sync screen. The text has not gone out, but the screen
either says "Nothing is waiting to go out." or, as seen on the
emulator, says nothing about outgoing work at all. An open note's
edits become outbox rows only when a pass seals them, and a pass that
cannot reach the server never gets that far. The screen's line counts
rows, not edits, although the core's status already says an edit is
owed. The line reads that answer; nothing in the core changes.

# Context

## What was seen

Device batch on main at 26eabe0 (2026-09-25, emulator, wifi and mobile
data off): after creating a note and typing into it, the sync screen
showed no outbound line at all, although the typed text had not gone
out.

## Why, verified at 63f37ef

```yaml
core/crates/keepclone-sync/src/pass.rs:100-131 pass():
  step 4 pull_to_drain (:112) returns on Unreachable; step 7
  seal_open_records (:120) and step 8 seal_owed (:121) come after it.
  Offline, nothing is sealed: the typed edit stays a record with
  due_at set, in no outbox row.
core/crates/keepclone-sync/src/engine.rs:1058-1090 status:
  queued = outbox rows with no hold; the unsealed edit is in none
core/crates/keepclone-sync/src/engine.rs:1017-1020 owes_edits:
  any record with due_at set, due or not
core/crates/keepclone-core/src/account.rs:342-347:
  has_undelivered_work = queued > 0 || owes_edits || owes_uploads
core/crates/keepclone-core/src/application/messages.rs:1191-1193:
  Status.has_undelivered_work reaches the shell; nothing under
  mobile/lib reads it
mobile/lib/sync/sync_words.dart:71-76 outboundImpact:
  reads queued and notesWithPicturesOwed only
  queued 0, a picture owed  -> null (B107's V6: the section says it)
  queued 0, nothing owed    -> "Nothing is waiting to go out."
  queued n                  -> "n change(s) made here have not ..."
mobile/lib/sync/sync_screen.dart:120, :136:
  the line is drawn only when outboundImpact answers
```

**Why the emulator showed no line.** `outboundImpact` returns null in
one case only: no row queued and a note listed with a picture owed. So
a picture was owed from earlier in that batch; the same state without
one says "Nothing is waiting to go out." Both are wrong.

## What the old client said

`frontend/lib/sync/presentation/sync_status_text.dart:59-64`: the same
three sentences over `pendingChanges`, the outbox row count. Its
snapshot queue made a row 5 s after the last keystroke whatever the
network (`frontend/doc/architecture/outbox.md`, "debounced 5s"), so
offline it said "1 change made here has not reached the server yet."
after five seconds, and the badge showed 1. The feature is the line
saying the edit waits; the count is its look. Keep shows no count at
all.

## Decisions

Each is a default taken in preparation, open to the maintainer's veto;
the alternative is on the line below it.

- **The line reads `has_undelivered_work`** (the shell), with no new
  field and no change to the pass. Rows queued: the count, as now. No
  row queued but work undelivered, or a picture owed: "Changes made
  here have not reached the server yet." with no number. Otherwise
  "Nothing is waiting to go out." The line is always drawn.
  - Instead: a core field for unsealed edits (a message change,
    bindings regenerated), or sealing on a failed pull as the exit
    flush does (moves the pass the F150/F151 design parks and B144
    bounds, and seals a delta per pass per open note while offline).
- **With a picture owed and no row queued, the line speaks** rather
  than staying silent (B107's V6 reversed). The status cannot tell an
  unsealed edit from an owed picture, `has_undelivered_work` covers
  both, and "changes made here" is true of either; the section below
  still names which notes hold the pictures.
  - Instead: keep V6's silence for pictures alone, which needs the
    core field above to know an edit is also owed.
- **The badge, the glyph and the headline stay on `queued`.**
  ADR-0032 §1 and r2026-09-16 put the count of rows on the badge and
  keep a picture on its way off it; the offline headline already says
  "Offline. Your changes are saved on this device."
  - Instead: a dot on the badge while an edit is unsealed, which needs
    the core field (the bool also covers pictures) and an ADR-0032
    revision.

# Goal

While any edit made on this device has not reached the server, the
sync screen never says that nothing is waiting to go out, and it never
stays silent about it.

# Acceptance Criteria

- The core is offline, an edit is typed into an open note, and no
  picture is owed (status: health blocked, offline, `queued` 0,
  `hasUndeliveredWork` true). The sync screen says "Changes made here
  have not reached the server yet." and does not say "Nothing is
  waiting to go out." A widget test drives this through the fake core
  and fails at the base.
- The same with a picture owed: the same sentence is on the screen,
  above *Pictures waiting to go out*. Tested; fails at the base.
- With rows queued the count is said as before; with nothing queued,
  nothing undelivered and no picture owed, "Nothing is waiting to go
  out." Tested.
- A core test pins the contract the line reads: after a pass that
  could not reach the server, an edit typed into an open note is in no
  row (`queued` 0) and `has_undelivered_work` is true.
- `sync_words.dart`'s doc comment and `mobile/doc/architecture/sync.md`
  say what the line reads and why.
- The badge, the headline and the tooltip do not change.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green; the core gate in `core/CLAUDE.md` is clean.

# Evidence

- Found in the device batch on main at 26eabe0, 2026-09-25, on the
  emulator, offline.
- The code references above, read at 63f37ef.
- `frontend/lib/sync/presentation/sync_status_text.dart:59-64`,
  `frontend/doc/architecture/outbox.md` (the old client's line and its
  debounce).
- `B107` wrote the rule for the owed pictures (its plan's V6). `F108`
  made a pass seal an open note's edits.
