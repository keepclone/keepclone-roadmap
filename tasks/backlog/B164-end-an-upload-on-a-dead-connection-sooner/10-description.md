# Stop a picture upload hanging for minutes after the phone changes network

# Abstract

When the phone changes network (Wi-Fi to mobile data, or a VPN drops),
the next picture upload can go out on the connection the app kept open
from its last request, which has silently died. The app then waits the whole
time it allows a large picture to upload, about 11 minutes for 10 MiB,
before it treats the server as unreachable, and every picture queued
behind it waits too; note text keeps syncing. Before large pictures were
given more time (`F150`), the same wait was 2 minutes.

# Context

Found in `F150`'s execution (its `50-result.md`, "Findings to file",
`dead_pooled_connection`; named as a risk in its plan). Read on
`feat/F150-park-the-transfer-pass` (tip `0afa75b0`).

```yaml
core/crates/keepclone-sync/src/ports.rs (F150):
  73-78    slowest_upload_bytes_per_second: "an upload's headers phase
           is at least its body at this rate"
  93       16 * 1024
  101-126  headers_for: picture.max(upload_at_floor(body_length))
core/crates/keepclone-sync/src/http/native.rs (F150):
  59-60    the headers and body bounds per request
  104      connect_timeout: the connect bound, a new connection only
core/doc/architecture/sync.md (F150), "The connect bound covers a new
  connection only" (1044-1054): "an upload sent on it waits out its
  whole headers bound before it is Unreachable — under the growing rule
  about 11 minutes for 10 MiB ... A bound on progress, nothing accepted
  by the socket for some seconds, would end it sooner; it needs
  reqwest's stream feature and a body wrapper, and is not built."
```

Before `F150` the same connection waited the fixed 2 minutes: the grown
bound turned a 2-minute stall into an 11-minute one. The old client's
blob bound was the same fixed 2 minutes
(`frontend/lib/core/network/api_timeouts.dart:39-45`).

## Shapes (for preparation)

```yaml
no_progress_bound: nothing accepted by the socket for N s ends the
  upload; needs reqwest's `stream` feature and a body wrapper that
  reports progress (F150 D5's rejected alternative); ends a dead
  connection in N s whatever the size
shorter_pool_idle: pool_idle_timeout well under 90 s; cheap, but a
  connection can die inside any idle window
drop_the_pool_on_resume: a new client (or a cleared pool) on
  Foreground; covers the common Wi-Fi switch across a background, not
  one inside the foreground
```

## Open questions

- Which shape, and whether the browser's adapter (F099, `fetch`, no
  connect phase at all) needs the same answer.
- Does it bite on a phone often enough to measure first: a live run
  that switches networks during an upload (F150's risk named that run).

# Goal

An upload sent on a connection that has died ends within a bound that
does not grow with the picture's size, while an upload that is making
progress on a slow link still gets its grown bound.

# Acceptance Criteria

- A test over a local socket that accepts the connection and then reads
  nothing: a large upload ends `Unreachable` within the new bound, not
  the grown one. Red on F150's tip.
- `tests/request_bounds.rs`' growing-bound test still passes (a slow,
  progressing upload is not cut).
- `core/doc/architecture/sync.md`'s connect-bound section says what now
  ends a dead pooled connection; no "is not built" remains for it.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file" (`dead_pooled_connection`)
  and `30-plan.md`, D5 and Risks
- `core/crates/keepclone-sync/src/ports.rs:73-126`,
  `http/native.rs:59-60, 104`, `core/doc/architecture/sync.md:1044-1054`
  (on F150's branch)
- Depends on `F150`: the grown bound exists only there
