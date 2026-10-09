# Stop a picture upload hanging for minutes after the phone changes network

# Abstract

When the phone changes network (Wi-Fi to mobile data, or a VPN drops),
the next picture upload can go out on the connection the app kept open
from its last request, which has silently died. `F150` read that the app
then waits the whole time it allows a large picture to upload, about 11
minutes for 10 MiB, with every picture queued behind it. On Android the
HTTP library already ends such a connection after 30 s by a default
nobody set or tested, so the limit is unpinned, untested and described
wrongly; on iOS (F037) the 11 minutes would hold.

# Context

Found in `F150`'s execution (its `50-result.md`, "Findings to file",
`dead_pooled_connection`; named as a risk in its plan).

```yaml
at main 5c730846:
  core/crates/keepclone-sync/src/ports.rs:
    78, 93     slowest_upload_bytes_per_second: 16 KiB/s
    104-125    headers_for: an upload's headers phase is
               max(picture 120 s, bytes at the floor); 10 MiB -> 640 s
  core/crates/keepclone-sync/src/http/native.rs:
    102-107    client_with: sets connect_timeout only; every other
               socket option is reqwest's default
  core/doc/architecture/sync.md:
    1353-1362  "The connect bound covers a new connection only": an
               upload on a dead pooled connection "waits out its whole
               headers bound ... about 11 minutes for 10 MiB"; a
               progress bound "needs reqwest's stream feature and a body
               wrapper, and is not built"
reqwest 0.13.5 (Cargo.lock), src/async_impl/client.rs:
  304-308      defaults: tcp_keepalive 15 s, interval 15 s, 3 retries;
               tcp_user_timeout 30 s on android, fuchsia and linux only
  927-928      passed to hyper-util's connector, which sets
               TCP_USER_TIMEOUT on every new socket
               (hyper-util 0.1.20 connect/http.rs:902-904)
```

`TCP_USER_TIMEOUT` is the kernel's limit on how long sent bytes may go
unacknowledged by the other machine before it closes the connection. A
connection that died with a network change acknowledges nothing, so on
Android an upload on it is closed after about 30 s, whatever its size,
and the adapter reads that as `Unreachable` before the headers. A slow
upload that is moving gets acknowledgements and is not touched.

Measured by the preparer on this host (Linux 5.15, a Python probe, not
the adapter): a write of 8 MiB to a loopback peer that accepts and never
reads ended `ETIMEDOUT` after 2.5 s with the option at 2 s, once the
peer's buffers held 1.7 MiB; without it the write was still blocked at
6 s. A 256 KiB write was taken whole at once, so a peer's kernel that
still acknowledges hides a small upload from this limit; a dead route
acknowledges nothing, so it does not.

Not seen on a phone: neither the 11 minutes nor the 30 s. Android may
also close a socket itself when the network it used goes away.

**Decided** (preparation under a lead, each open to veto in
`30-plan.md`):

- The shape is the kernel's limit, set explicitly from a new figure
  beside the others in `RequestBounds`, 30 s, the value Android runs
  with today. Rejected: a body wrapper on reqwest's `stream` feature
  (it sees what the socket takes, not what the server's machine
  acknowledges, so it misses a picture that fits the socket's buffer),
  a shorter pool idle time, and a pool dropped on Foreground (each
  covers only part of the cases).
- The browser's adapter (F099, `fetch`) takes no part: it can set no
  socket option. iOS (F037) is not covered: reqwest offers the option
  only on Linux-family systems. The doc says so for both.
- Whether it bites on a phone is measured once on the emulator, at the
  base and after the change; no phone is needed.

# Goal

An upload sent on a connection that has died ends within a bound that
does not grow with the picture's size, while an upload that is making
progress on a slow link still gets its grown bound.

# Acceptance Criteria

- Over a local socket whose peer accepts and then takes no more bytes, a
  large upload ends `Unreachable` within the new figure, not the grown
  bound, on Linux and Android.
- A slow upload that keeps moving for longer than the new figure still
  finishes, and the growing-bound tests in `tests/request_bounds.rs`
  still pass.
- On the emulator, an upload whose connection goes silent mid-body,
  while new connections still reach the server, is given up within
  about the new figure and goes up whole on a later pass.
- `core/doc/architecture/sync.md`'s bounds section says what ends a
  dead pooled connection, on which systems, and the figure; no "is not
  built" remains for it.
- The core gates in `core/CLAUDE.md` are clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file" (`dead_pooled_connection`)
  and `30-plan.md`, D5 and Risks
- `core/crates/keepclone-sync/src/ports.rs:78-125`,
  `http/native.rs:102-107`, `core/doc/architecture/sync.md:1353-1362`
  (at main `5c730846`)
- reqwest 0.13.5 `src/async_impl/client.rs:304-308, 927-928, 1800-1811`;
  hyper-util 0.1.20 `src/client/legacy/connect/http.rs:902-904`
- The preparer's host probe (`30-plan.md`, Analysis)
- Depends on `F150` (done): the grown bound
