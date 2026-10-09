# Sign the app out at once when the server says this device is signed out

# Abstract

A phone removed from the account while the app was closed — from a
laptop, or by the server after 90 days without a call (ADR-0003) —
opens onto its notes as if nothing happened. The sync icon says
"Everything is synced", or "Not synced since … Check the connection",
no sync runs, and the edits made there show as waiting to be sent;
only Sync now, a screen that asks the server, or leaving the app brings
up "This device was signed out…". Every path that meets the server's
sign-out should land on that sentence in the same answer, as a sync
running in the open app already does.

# Context

`T026` settled that a server saying this device is signed out drops the
session to `NoAccount { cause: SignedOut }`: the token entry goes, the
keyring and every record stay, one `PhaseChanged` says so. `B069`
(done 2026-10-09) made the app close every screen over the notes when
that `PhaseChanged` comes. Both hold for a pass in the open app. Two
paths reach the server's answer without the drop, so no `PhaseChanged`
comes and `B069` has nothing to act on.

```yaml
Open whose first sync ends signed out (session.rs:366-388, open):
  Reply::Opened { bootstrap: SignedOut } with PhaseChanged { Open };
  the engine records the account as signed_out, so the schedule names
  no pass (sync.rs:298-306) and every later Open's first sync answers
  SignedOut from that record without asking the server (fetch.rs:35).
  The token stays in the keychain, so a restart opens the same way.
  Ends at: Sync now, a command that reaches the server, or leaving the
  app (the exit flush ends signed out and the session drops).

the drop itself (session.rs:503-516, the_server_signed_this_device_out):
  a refused removal of the token entry, or an open note whose seal the
  store refuses, returns no event. The command's answer says SignedOut;
  the phase stays Open.
```

What the person sees today, after the phone was removed from the
account while the app was closed:

```yaml
1. "Opening your account…", then the notes list. Notes open and edit;
   every edit is stored on the phone.
2. the sync icon, read off a status no pass has touched this session:
   last sync under a day ago: "Everything is synced", or "… waiting
     to be sent" after an edit
   1-7 days: "Not synced since …. Check the connection and sync
     again." (warn); remedy SyncNow
   over 7 days (always, after the 90-day sign-out): the same, as alarm
3. the sync screen: no "Next sync in…" line; a Sync now button.
4. a tap on Sync now: the pass ends signed out at once, the session
   drops, B069 closes the sync screen, the connect screen says "This
   device was signed out. Its notes are still here — join the same
   account again to sync them."
5. or Devices / Recovery kit / a passphrase change: refused "This
   device is no longer signed in to the account.", then the same drop.
6. or Home: the exit flush ends signed out and drops; on return, the
   connect screen with the sentence, and after every restart.
```

Keep, as this repository records it (`mobile/doc/architecture/auth.md`,
the sign-out row), says "You've been signed out" and shows nothing of
the account as synced; it does not show a removed account's notes as
in sync. Not checked on a device in this preparation.

## Decided

Defaults taken under a lead; each is a row of `30-plan.md`'s "Open to
veto".

- Decided: **an `Open` whose first sync ends signed out drops in the
  same answer.** The phase moves from `Enrolled` straight to
  `NoAccount { cause: SignedOut }`, with one `PhaseChanged` and no
  `PhaseChanged { Open }`. The reply stays `Opened { bootstrap:
  SignedOut }`. The other branch the task was filed with — say the
  delay on the API page — is rejected: the delay is the usual path for
  a revoked phone, not a window.
- Decided: **the drop always lands.** A refused removal of the token
  entry, or a refused seal of an open note, does not keep the account
  open. The removal is tried again at the next `Open` (above) or the
  next refusal; a refused seal costs only a due time, and nothing is
  sent until the device joins again.
- Decided: **the in-app sign-out keeps its refusal** (`T033`): a
  person who asked to sign out and whose note would not seal is told,
  and the account stays open.
- Decided: **no status code changes for a signed-out account** (the
  note `T031`'s preparation left here: its remedy reads `SyncNow`).
  Once both drops land, no `Status` is answered while the engine
  records signed_out: the phase leaves `Open` in the answer that
  recorded it. The API page and the `AccountState::SignedOut` doc say
  so.

# Goal

Whatever meets the server's sign-out — a pass, a command, or the first
sync of an `Open` — the phone lands on "This device was signed out…"
in the same answer, and nothing ever shows a signed-out account as
synced or waiting to sync.

# Acceptance Criteria

- An `Open` whose first sync ends signed out leaves the phase
  `NoAccount { cause: SignedOut }` with exactly one `PhaseChanged`, and
  none for `Open`; the reply is `Opened { bootstrap: SignedOut }`, the
  token entry is gone, the keyring and the records stay.
- The same holds when the engine already recorded signed_out and the
  server is not asked, and after a restart.
- The server's drop whose removal of the token entry is refused still
  ends in `NoAccount { cause: SignedOut }` with one `PhaseChanged`; the
  next `Open` after a restart lands there again.
- The server's drop while an open note's seal is refused still ends in
  `NoAccount { cause: SignedOut }` with one `PhaseChanged`, and the
  note's typed text is still in the records.
- A `SignOut` the person asked for, refused by a seal, still refuses
  and leaves the account open (`T033`'s behaviour).
- After each of the paths above, a `Status` is refused `NoAccount`.
- The code docs, `application-api.md` and `account.md` say every path
  that meets the server's sign-out drops in the same answer; none says
  the first sync's answer waits for a later pass.
- Core and mobile product checks are clean, and regenerating the
  binding changes nothing after the task's own regeneration.

# Evidence

- `T026`'s `50-result.md` and `40-log.md` — the review that found both
- `B069`'s `50-result.md` — the app follows a `PhaseChanged`; it has
  none to follow on these paths
- `core/crates/keepclone-core/src/application/session.rs:366-388`
  (`open`) and `:503-516` (`the_server_signed_this_device_out`)
- `core/crates/keepclone-sync/src/fetch.rs:34-36` and
  `pass.rs:456-463` — a recorded signed_out ends every pass at once
- `core/crates/keepclone-core/src/application/sync.rs:298-306` — no
  pass is scheduled while signed_out
- `core/crates/keepclone-core/tests/session.rs:785-815` — the test that
  pins today's delay
- `mobile/lib/sync/sync_words.dart:336-390` — the sentences in step 2
