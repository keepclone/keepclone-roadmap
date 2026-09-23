# Say on the sync screen that pictures are waiting to go out

# Abstract

While a picture is owed (attached here and not yet uploaded), its tile
shows the "not uploaded" mark, but the sync screen says "Nothing is
waiting to go out." The sentence counts only queued record rows. The
core's status has no count of owed pictures, so the shell cannot say
it.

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
  no count of owed pictures. `owes_uploads` answers
  `!blobs::pending(db).is_empty()`, so the count is one query away.
- A picture refused as too large is not owed (`U012`) and is named by
  `F135`'s card. It is not part of this count.

## What the old client did

The old client had the same gap. Its `outboundImpact`
(`frontend/lib/sync/presentation/sync_status_text.dart`) counted
`pendingChanges`, the outbox rows. Owed picture bytes only fed
`hasUndeliveredWork`, which held a closing browser tab (`F094`). So
this is not a feature the old client had. It is a false sentence on
the new screen: "Nothing is waiting to go out" while a picture is
waiting.

## Not covered elsewhere

`F135` names notes with too-large pictures. `F144` is about reading
storage while the account is full. `U012` decided what a too-large
picture looks like in the status. `T048` checks the server's limit
before sealing. `B100` counts a refused transfer as a failed attempt.
None of them counts owed pictures on the sync screen.

## Open questions (for preparation)

1. The sentence. For example "1 picture has not reached the server
   yet." next to the rows sentence, or one sentence for both. The
   rows sentence stays true on its own.
2. Whether "waiting for space" (a full account) changes the words.
   The account-full sentence already says that changes wait.

# Goal

While a picture made here is waiting to be uploaded, the sync screen
says so, and "Nothing is waiting to go out." is only said when nothing
is.

# Acceptance Criteria

- Core: `Status` carries how many pictures this device owes the
  account (too-large ones left out). A core test pins the count: it
  rises on attach and falls after the transfer pass uploads it.
- Shell: the sync screen says how many pictures are waiting to go out
  while the count is above zero, and never says "Nothing is waiting
  to go out." while a picture is owed. A widget test over the fake
  core pins both.
- `core/doc/architecture/application-api.md` (the status) and
  `mobile/doc/architecture/` (the sync screen) describe the new field
  and sentence.
- The core and mobile gates in `CLAUDE.md` are clean.

# Evidence

- Device check of 2026-09-24 on build `044e912`,
  `{keepclone}/screenshots/phone-checks-044e912.md`,
  F116 step 6
- `mobile/lib/sync/sync_words.dart`, `outboundImpact`
- `mobile/lib/sync/sync_screen.dart`
- `core/crates/keepclone-core/src/application/messages.rs`, `Status`
- `core/crates/keepclone-core/src/account.rs`, `status`
- `core/crates/keepclone-sync/src/engine.rs`, `owes_uploads`
- `frontend/lib/sync/presentation/sync_status_text.dart`,
  `outboundImpact`; `frontend/lib/sync/domain/sync_status.dart`,
  `hasUndeliveredWork`
