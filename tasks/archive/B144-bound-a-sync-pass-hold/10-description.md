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
every design" (candidate D, phase 0), and it runs first, before B143,
T027 and the parking. It bounds the hold inside today's structure and
changes no message.

What is there now:

```yaml
core/crates/keepclone-sync/src/http/native.rs:
  NativeHttp { client: reqwest::Client::default() }   # no connect, no
                                                      # header, no body bound
  send(): builder.send().await.map_err(|_| Unreachable)
core/crates/keepclone-sync/src/transfer.rs:
  transfer_pass(): the free, then every pending upload a note names,
  then the download queue, in one pass (the blob deletes are in
  sync_pass)
measured (2026-09-25, on the host, main 26eabe0):
  dead link:          about 30 s (the OS's connect give-up)
  silent server:      unbounded; 75 s+ before the probe was stopped
  a 10 MiB picture:   seconds per picture on a phone link, all under
                      the one hold
```

What the old client did (`frontend/lib/core/network/api_timeouts.dart`,
`frontend/lib/sync/domain/attachment_transfers.dart`; `B018`), and what
carries:

```yaml
request_bounds:   10 s to the headers, 20 s for the body; 2 min on the
                  phase that carries a picture: the headers phase of a
                  PUT (its bytes go out before the headers come back),
                  the body phase of a GET
stalled_body:     a download whose body stalled reached a server that
                  answered, so that address is put off and the next
                  pass starts on another; no headers in time puts
                  nothing off
transfer_slice:   a time slice (1 min) on the backlog's downloads; the
                  pass ended and the next tick continued. Carried as a
                  time budget over the whole transfer, uploads included,
                  and much shorter, because here the pass holds the core
```

## Settled in preparation (2026-09-26)

```yaml
bounds:       the old client's 10 s / 20 s / 2 min, and a 10 s connect
              bound on every request, so a dead route fails in 10 s
              even on an upload's generous phase
where:        the figures in one target-agnostic place beside the
              `Http` port; each adapter enforces them, because only the
              adapter sees where the headers end and each target has
              its own timer (tokio natively, an AbortController in the
              browser)
honest_status: a bound that expires is `Unreachable`, as the old client
              read it: the pass ends, is_offline and last_attempt_failed
              hold, health is Blocked. ServerUnavailable needs a status
              no timeout has, and would be a message change
budget:       time on the engine's clock, 2 s from the pass's start,
              checked after each blob call; a pass always makes at
              least one. The status already says what is still owed
              (notes_with_pictures_owed, has_undelivered_work,
              attachments_not_on_device); a budget-ended pass is
              Completed
partial:      a timed-out upload keeps nothing: the request is dropped,
              the row stays pending, the whole picture goes again
browser:      no `fetch` adapter exists; F099 is told the figures and
              where they live
```

Each is a default taken in preparation; `30-plan.md` names its
alternative.

# Goal

No network wait holds a sync pass without end: every request an
adapter makes is bounded by phase, and a transfer pass ends after its
budget with the rest left for the next one.

# Acceptance Criteria

- A server that accepts and never answers ends a pass within the
  headers bound with `Unreachable`, and a status read after it says
  `is_offline`, `last_attempt_failed` and health `Blocked`; a test
  against a real listener that never answers fails at the base.
- A route that never connects ends within the connect bound, on an
  upload as on any other request.
- An upload still sending its bytes is not cut by the headers bound
  meant for a silent server; a test with a slow upload passes where a
  single short bound would fail it.
- A download whose body stalls after its headers puts that address off,
  so the next pass starts on another; tested.
- A transfer pass with more owed than its budget ends after the call
  that spent it, having moved at least one picture; the next pass
  continues; the status names the note as still owed throughout.
  Tested, and red at the base.
- The bounds are a `trap:` under ADR-0042 on the core's sync page,
  binding `http/native.rs`; the budget is a `trap:` on the attachments
  page, binding `transfer.rs`; `cairn context` on each file lists it.
- `F099` names the bounds its `fetch` adapter owes and where the figures
  live.
- The core gate in `core/CLAUDE.md` is clean and the wasm build still
  compiles. No message changes and no binding is regenerated.

# Evidence

- The design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  ("What is there now", "The candidates" D, "Settled with the
  maintainer, 2026-09-26": order, phase 0) and the maintainer's
  decisions of 2026-09-26
- The design report behind it, facts 1 and 3 (the homework agent's
  measurement, 2026-09-25): the transfer pass uploading every owed
  picture under the one hold; no HTTP timeout, a dead link about 30 s,
  a silent server unbounded, 75 s+ on the host
- `core/crates/keepclone-sync/src/http/native.rs:27` (`reqwest::Client::default()`),
  `:53` (`send`); `core/crates/keepclone-sync/src/transfer.rs:119`
  (`transfer_pass`)
- `frontend/lib/core/network/api_timeouts.dart`,
  `frontend/lib/core/network/api_client.dart` (`_exchange`),
  `frontend/lib/sync/domain/blob_service.dart` (`_isAboutTheBlob`),
  `frontend/lib/sync/domain/attachment_transfers.dart` (`backlogSlice`);
  `B018`
- ADR-0042 (the adapter's construction), ADR-0021 (foreground sync,
  best-effort delivery: a bound loses a delivery attempt, never an
  edit), ADR-0032 (offline is quiet; a picture on its way is not a
  fault)
