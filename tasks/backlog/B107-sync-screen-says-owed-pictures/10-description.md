# Say on the sync screen that pictures are waiting to go out

# Abstract

While a picture is owed (attached here and not yet uploaded), its tile
shows the "Not uploaded yet" mark, but the sync screen says "Nothing
is waiting to go out." The sentence counts only queued record rows.
The core's status has no count of owed pictures, so the shell cannot
say it. The core gains the count, and the screen says it on a line of
its own.

# Context

## What was seen

Device check of 2026-09-24, build `044e912`, F116 step 6: the stack
was stopped, a picture was attached, and its tile showed the mark. The
sync screen said nothing about the picture.

## What the code does now

- Shell: `outboundImpact` (`mobile/lib/sync/sync_words.dart`) reads
  `Status.queued` only: "Nothing is waiting to go out." for 0, and
  "N changes made here have not reached the server yet." otherwise.
  The screen also says how many pictures are not on this device yet
  (`picturesNotOnDevice`, the download side), but not how many are
  waiting to go up.
- Core: `Status` (`core/crates/keepclone-core/src/application/messages.rs`)
  has `has_undelivered_work`, a boolean that includes owed uploads
  (`Account::status`, `engine.owes_uploads()`), and
  `attachments_not_on_device`, a count for the download side. It has
  no count of owed pictures.
- A picture refused as too large is not owed (`U012`) and is named by
  `F135`'s card under "What is set aside". It is not part of this
  count.

## What the old client did

It had the same gap on its sync screen. Its `outboundImpact`
(`frontend/lib/sync/presentation/sync_status_text.dart`) counted
`pendingChanges`, the outbox rows. Owed pictures were counted in one
place only: the sign-out dialog (`account_screen.dart`,
`pendingUploadCount`, the pending uploads some note names), folded
into "N change(s) have not reached the server yet." Its tile said
"Not uploaded yet" and "Not uploaded yet, waiting for space", as
`mobile/` does. So this is not a feature the old client had on the
sync screen. It is a false sentence on the new screen: "Nothing is
waiting to go out" while a picture is waiting.

Keep says nothing per picture either: its sync state is a small line
and has no list of pictures. That is why the screen says a count and
names no note.

## ADR-0032 is revised by this task, on purpose

ADR-0032's 2026-09-16 revision gave the status a **bool** for owed
pictures and said "a bool and not a count", because a number falling
once per picture would republish the status once per picture. In the
core that reason no longer holds: `StatusChanged` is a comparison made
once per command (`restate`, `application/sync.rs`), and a transfer
pass is one command however many pictures it sends. So a count moves
the status once per attach and once per transfer pass, not once per
picture. The task adds a revision entry saying so. The same revision's
other rule stays: the count moves no axis — not health, not the
ladder, not the badge, not the headline. The icon still settles over a
picture that has not gone up.

## Decided here (open to veto; the plan lists each)

- The core adds `Status.attachments_owed: u32`: the pictures the next
  transfer pass would send (pending, not refused as too large, not
  removed from their note). A count, not per-note entries.
- The screen says it on its own line, beside the rows sentence, as the
  download side already does. "Nothing is waiting to go out." is said
  only when both counts are zero.
- On a full account the line says the pictures are waiting for room.
  Offline changes nothing: the headline already says offline.
- It is a line in the summary, not a card. `F135`'s set-aside section
  is for what does not move without the user. An owed picture moves
  on its own.

## Not covered elsewhere

`F135` names notes with too-large pictures. `F144` is about reading
storage while the account is full. `U012` decided what a too-large
picture looks like in the status. `T048` checks the server's limit
before sealing. `B100` counts a refused transfer as a failed attempt.
None of them counts owed pictures on the sync screen.

# Goal

While a picture made here is waiting to be uploaded, the sync screen
says so, and "Nothing is waiting to go out." is only said when nothing
is.

# Acceptance Criteria

- Core: `Status.attachments_owed` counts the pictures this device owes
  the account. Core tests pin it: it rises on attach, falls to zero
  after a transfer pass uploads the picture, leaves out a picture
  refused as too large, and leaves out a picture removed from its note
  before it went up. Attaching a picture raises `StatusChanged` when
  the count moves, and health, loudness, severity, remedy and `queued`
  do not move for it.
- Shell: while `attachmentsOwed` is above zero the sync screen says
  how many pictures are waiting (the wording table in the plan), with
  the full-account wording while the account is full, and never says
  "Nothing is waiting to go out." A widget test over the fake core
  pins both, and one pins that the headline does not change for it.
- ADR-0032 carries a revision entry for the count.
  `core/doc/architecture/application-api.md` (the status) and
  `mobile/doc/architecture/sync.md` (the sync screen) describe the new
  field and the line.
- The core gate, the binding regeneration check and the mobile gate in
  the plan are clean.

# Evidence

- Device check of 2026-09-24 on build `044e912`,
  `{keepclone}/screenshots/phone-checks-044e912.md`,
  F116 step 6
- `mobile/lib/sync/sync_words.dart`, `outboundImpact`
- `mobile/lib/sync/sync_screen.dart`, `_Summary`
- `core/crates/keepclone-core/src/application/messages.rs`, `Status`
- `core/crates/keepclone-core/src/application/status.rs`, `status_over`
- `core/crates/keepclone-core/src/application/sync.rs`, `restate`
- `core/crates/keepclone-sync/src/engine.rs`, `owes_uploads`
- `core/crates/keepclone-sync/src/transfer.rs`, `upload_owed`
- `doc/adr/0032-what-the-app-says-about-sync.md`, revision 2026-09-16
- `frontend/lib/sync/presentation/sync_status_text.dart`,
  `outboundImpact`; `frontend/lib/auth/presentation/account_screen.dart`,
  the sign-out dialog; `frontend/lib/sync/sync_module.dart`,
  `pendingUploadCount`
