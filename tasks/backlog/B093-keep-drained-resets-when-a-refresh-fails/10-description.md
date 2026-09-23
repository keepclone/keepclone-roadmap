# Keep a reset an open-note refresh drained when the refresh fails partway

# Abstract

`refresh_open_notes` takes every reset record before walking the open
notes; an `Err` on one note (`?` at 407, 421, 423, 424) drops the resets
of the notes after it, so no later refresh re-opens them.

# Context

```yaml
keepclone-core/src/account/notes.rs:402-430  take_reset_records() at 403,
                          then per open note, in id order (BTreeMap,
                          account.rs:96): read, export_delta, import, write
keepclone-sync/src/engine.rs:699  std::mem::take; nothing puts one back
keepclone-core/src/account.rs:264-283  bootstrap, sync_pass, flush_on_exit
```

A lost reset is `B086`'s hazard by another road: the session is not
re-opened, `take_reset_open_notes` never names it, the view log keeps
accepting views drawn on the discarded text, and each later refresh
exports a delta from a version the stored note no longer descends from.
Found reviewing `B089`, which adds refreshes after a refused pass; the
hole predates it and the `Ok` path has it too. Fix shape, for
preparation to choose: take a note's reset only once its refresh
succeeds, or put back the unhandled ones on `Err`. Open: how a test
makes one note of several fail without a fault-injecting store.

# Goal

A reset a pull recorded re-opens its open note on some refresh, however
many refreshes fail before it.

# Acceptance Criteria

- After a refresh fails on one open note, the next refresh re-opens the
  reset notes it did not reach and names them in `take_reset_open_notes`;
  a reset already applied is not applied twice.
- No message changes; the doc comment says what a failure leaves.
- `cd core` gates in `CLAUDE.md` are clean.

# Evidence

`notes.rs:402-430`; `engine.rs:699-701`; `account.rs:264-283`; `B089`
(its branch edits the callers in `account.rs`); `B086`.
