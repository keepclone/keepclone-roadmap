# Keep a reset an open-note refresh drained when the refresh fails partway

# Abstract

`refresh_open_notes` takes every reset record before walking the open
notes; an `Err` on one note (a `?` on read, export, import or write)
drops the resets of the notes after it, so no later refresh re-opens
them. The refresh is made to walk every open note and keep the reset of
one it could not refresh.

# Context

```yaml
keepclone-core/src/account/notes.rs:419-447  take_reset_records(), then
                          per open note, in id order (BTreeMap,
                          account.rs:96): read, export_delta, import, write
keepclone-sync/src/engine.rs:704  std::mem::take; nothing puts one back
keepclone-core/src/account.rs:315-327  refresh_after, behind bootstrap,
                          sync_pass and flush_on_exit; its doc comment
                          and application-api.md say the resets are lost
```

A lost reset is `B086`'s hazard by another road: the session is not
re-opened, `take_reset_open_notes` never names it, the view log keeps
accepting views drawn on the discarded text, and each later refresh
exports a delta from a version the stored note no longer descends from.
Found reviewing `B089`; the hole predates it and the `Ok` path has it
too.

The shape (`30-plan.md`, open to veto): every open note is refreshed on
its own; a note that fails keeps its reset in the account for the next
refresh; the first failure in id order is the answer; closing a note
drops its kept reset. A test makes one note fail by flipping its stored
record's type through a second connection to a file database.

# Goal

A reset a pull recorded re-opens its open note on some refresh, however
many refreshes fail before it, and one note's failure delays no other.

# Acceptance Criteria

- A refresh that fails on one open note still re-opens the other reset
  open notes and names them in `take_reset_open_notes`.
- After it, the next refresh that can read the failing note re-opens
  and names it; a reset already applied is not applied again.
- The pass answers the refresh's failure (the engine's own error first).
- A note closed while its reset is kept is not re-opened as reset when
  opened again.
- No message changes; `refresh_open_notes`, `refresh_after` and
  `application-api.md` say what a failure leaves.
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

`notes.rs:419-447`; `engine.rs:704-706`; `account.rs:315-327`;
`application-api.md` ("A pass or flush refused after its pull…"); `B089`
(archived, which recorded the loss); `B086`.
