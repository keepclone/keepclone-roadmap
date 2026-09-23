# Refresh the open notes even when a pass fails after its pull

# Abstract

A pass or exit flush that pulls and then fails returns `Err` before
`refresh_open_notes` runs: the stored note moved, the open session and
its changed mark did not, until a later pass completes.

# Context

```yaml
keepclone-core/src/account.rs:272-283   engine.<pass>().await?, then
                                        refresh_open_notes(): ? skips it
keepclone-sync/src/pass.rs:112-126      pulls, then seal, gate, push: `?`
keepclone-sync/src/pass.rs:150-165      exit_flush: same after its pull
keepclone-core/src/application.rs:244   a refused pass raises no event
```

Offline ends a pass as `Break`, not `Err`; this is a refusal mid-pass
(`UnexpectedStatus`, `Storage`, `Seal`). Meanwhile the editor draws the
note as it was, and a note the pull reset or purged stays open. Found
reviewing `B086` (done), whose flush announcement stops at the same `?`.
Open: whether a refused pass also raises `NoteChanged` for what it
moved, or only keeps the marks for the next pass. No message change.

# Goal

An open note reflects every pull that landed, whatever came after.

# Acceptance Criteria

- A `SyncPass` that pulls an edit to an open note, then fails on push,
  leaves the session holding the edit; red at 43350c6.
- The same for an exit flush that pulls first.
- A pulled reset or purge re-opens or drops the open note on that
  path, and the reply is still the pass's refusal.
- `cd core` gates in `CLAUDE.md` are clean.

# Evidence

`account.rs:272-283`; `pass.rs:112-126`, `:150-165`; `notes.rs:374-402`
(`refresh_open_notes`); `application.rs:244-248`; `B086`'s result.
