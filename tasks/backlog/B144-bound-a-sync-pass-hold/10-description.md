# Bound how long a sync pass can hold the core

# Abstract

A sync pass holds the core across every network wait, and no wait is
bounded. `NativeHttp` builds `reqwest` with no timeout at all: a dead
link gives up after about 30 s, and a server that accepts the
connection and never answers holds the pass for as long as it likes
(75 s and more, measured on the host on 2026-09-25). A transfer pass
uploads every owed picture, up to 10 MiB each, before it answers. On
the phone every command the person sends in the meantime waits behind
it: a checklist return's row, a pin, an undo, opening a note.

# Context

The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
asks whether a network wait blocking every local command is a design
flaw. The maintainer's answer (2026-09-26) is structure B: one actor,
with the pass parked at the network while commands are served (F150,
F151). That structure removes the wait from the command path, but it
does not bound the wait. A parked pass with no timeout holds the "one
pass in flight" guard for ever, and the status goes on saying
Uploading. So this task is the one the maintainer called "needed under
every design", and it runs first, before B143, T027 and the parking.

What is there now:

```yaml
core/crates/keepclone-sync/src/http/native.rs:
  NativeHttp { client: reqwest::Client::default() }   # no connect, no
                                                      # header, no body bound
  send(): builder.send().await.map_err(|_| Unreachable)
core/crates/keepclone-sync/src/transfer.rs:
  transfer_pass(): owed deletes, then every pending upload, then the
  download queue, in one pass
measured (2026-09-25, on the host, main 26eabe0):
  dead link:          about 30 s (the OS's connect give-up)
  silent server:      unbounded; 75 s+ before the probe was stopped
  a 10 MiB picture:   seconds per picture on a phone link, all under
                      the one hold
```

What the old client did, and what carries (the design note, "What the
old Dart client did"; `B018`):

```yaml
request_bounds:   10 s to the headers, 20 s for the body; the generous
                  bound sits on whichever phase carries an upload's
                  bytes (a PUT's bytes go out before its headers come
                  back)
transfer_slice:   "a pass is short even when the work is not": the
                  transfer took a backlog slice and ended; the next
                  tick continued
```

Three things are this task's:

1. **Per-phase timeouts on `NativeHttp`**, split so an upload's bytes
   are not cut by the bound meant for a silent server. A timeout
   answers what an unreachable server answers today (the pass ends,
   and the status says so), so no message changes.
2. **A per-pass transfer budget.** A transfer pass takes a slice of
   what is owed (one picture, or a byte count) and ends; the next tick
   continues. The status must not say "done" while the rest is owed.
3. **The same bounds on the browser's adapter, if it exists.** Today
   the core has none: the `fetch` adapter is `F099`'s (its "Left by
   F101 and F098"). If it still does not exist when this runs, the
   bounds are written down where `F099` will read them, not built.

A trap under ADR-0042 (the phone's TLS is rustls on ring, the record
that owns how `NativeHttp` is built) records the bounds, on the core's
sync page: an adapter without them turns a silent server into a frozen
app now, and into a guard held for ever once the pass is parked.

## Open questions (for preparation)

- The figures: the old client's 10 s / 20 s, or others measured on a
  phone link.
- The budget's unit: one picture per pass, or a byte count
  (the design note's "still_open").
- Whether a timeout mid-upload keeps anything; a partial upload is
  lost, and the budget is what keeps that loss to one picture.

# Goal

No network wait holds a sync pass without end: every request
`NativeHttp` makes is bounded by phase, and a transfer pass ends after
its budget with the rest left for the next one.

# Acceptance Criteria

- A server that accepts and never answers ends the pass within the
  headers bound, and the status reads what an unreachable server reads;
  a test against a held fake server fails at the base (no bound).
- An upload that is still sending its bytes is not cut by the headers
  bound; a test with a slow body passes where a single short bound
  would fail it.
- A transfer pass with more owed than its budget uploads the budget and
  ends; the next pass continues; the status never reads settled while
  a picture is still owed. Tested, and red at the base.
- The bounds and the budget are written on the core's sync page, with a
  `trap:` binding `http/native.rs` under ADR-0042; `cairn context` on
  that file lists it.
- The browser's adapter, if one exists, has the same bounds; if none
  exists, `F099` names them.
- The core gate in `core/CLAUDE.md` is clean. No message change.

# Evidence

- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  ("What is there now", "Settled with the maintainer, 2026-09-26":
  order, phase 0) and the maintainer's decisions of 2026-09-26
- The design report behind it, facts 1 and 3 (the homework agent's
  measurement, 2026-09-25): the transfer pass uploading every owed
  picture under the one hold; no HTTP timeout, a dead link about 30 s,
  a silent server unbounded, 75 s+ on the host
- `core/crates/keepclone-sync/src/http/native.rs:27` (`reqwest::Client::default()`),
  `:53` (`send`); `core/crates/keepclone-sync/src/transfer.rs:119`
  (`transfer_pass`)
- `B018` (the old client's request bounds, split by phase)
- ADR-0042 (the adapter's construction), ADR-0021 (foreground sync,
  best-effort delivery: a bound loses a delivery attempt, never an edit)
