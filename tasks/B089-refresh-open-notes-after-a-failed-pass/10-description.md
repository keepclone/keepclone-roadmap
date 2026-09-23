# Refresh the open notes even when a pass fails after its pull

# Abstract

A pass or exit flush that pulls and then returns `Err` skips
`refresh_open_notes` and every event: the stored note moved, the open
session, its view log and the list did not, until a later pass
completes. The fix refreshes and announces whatever the pull landed,
and still answers the refusal.

# Context

```yaml
keepclone-core/src/account.rs:264-283   bootstrap, sync_pass, flush_on_exit:
                                        engine.<pass>().await?, then
                                        refresh_open_notes(): ? skips it
keepclone-core/src/application.rs:238   pass(): Err -> Refused, no events
keepclone-core/src/application/sync.rs:206  flush Refused -> no events
keepclone-sync/src/pass.rs:95-126       pull, then seal, gate, push: `?`
keepclone-sync/src/pass.rs:142-160      exit_flush: the same after a pull
keepclone-sync/src/http.rs:81-150       which statuses end, which err
```

What ends a pass after its pull, and what reaches open notes today:

```yaml
offline, a drop mid-push:  Break(Unreachable) -> Ok: refreshed, raised
5xx, 429:                  Break(ServerUnavailable) -> Ok: refreshed
401:                       Break(SignedOut) -> Ok: refreshed, raised,
                           then the session drops to NoAccount (F131)
426:                       Break(UpgradeRequired) -> Ok: refreshed
400/409/413/422 on push:   batch held, pass goes on -> Ok: refreshed
any other status:          Err(UnexpectedStatus) -> NOT refreshed
malformed ack, page, room: Err(UnreadableResponse) -> NOT refreshed
local fault after pull:    Err(Storage/Seal/LocalDocument/Frame/
                           TypeMismatch) -> NOT refreshed
```

So only the `Err` endings are stale. A pulled edit merges later, but a
pulled reset leaves the editor on the discarded document with a view
log that still accepts the old view numbers (`B086`'s hazard), and a
pulled purge leaves the note open. Found reviewing `B086` (done), whose
tests pin the current silence (`an_edit_a_refused_pass_did_not_announce`).

# Goal

An open note, and every open view, reflects every pull that landed,
whatever came after it; the failure is still the reply.

# Acceptance Criteria

- A `SyncPass` that pulls an edit to an open note, then fails with an
  `Err`, replies `Refused` and raises `NoteChanged { Remote }` for it,
  in the fixed order (views, notes, status); the note reads the edit.
- A pulled reset on that path re-opens the note: an edit naming a view
  drawn before it is refused `ViewOutOfDate`. A pulled purge closes it.
- The same for a lifecycle flush that pulls first and then fails.
- A pass whose pull applied nothing raises no `NoteChanged`; the pass
  after an announcing refused pass does not announce the change again.
- A refused pass enters no activity (the trap in `application-api.md`).
- No message changes; `application-api.md` "The events" says it.
- `cd core` gates in `CLAUDE.md` are clean.

# Evidence

`account.rs:264-283`; `pass.rs:95-160`; `http.rs:81-150`;
`notes.rs:402` (`refresh_open_notes`); `application.rs:238-261`;
`application/sync.rs:190-241`; `tests/application_sync.rs:903-966`
(`answer_pushes_with(Some(418))` already produces the case); `B086`.
