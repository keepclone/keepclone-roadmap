# Stop sending a removed picture's bytes as soon as it is removed

# Abstract

When a picture is removed while it is still going up, the app stops the
upload, but the phone has usually already handed most of the picture to
its network stack, which sends it anyway. On an emulator link of
16 kbit/s, about 133 KB of a 154,607-byte picture went out in the 70 s
after the delete, nearly the whole picture. A person on a slow or
metered link pays that data and link time for a picture they threw
away, and everything else the app sends meanwhile shares the link with
it.

# Context

Found in `B179`'s device check (2026-10-09, `emulator-5554`, uplink
shaped to 16 kbit/s with `tc`). `B179` (in review, branch
`fix/B179-stop-upload-of-removed-picture`, tip `fce4772e`) cancels the
transfer pass when the picture going up is removed: the core drops the
call, the status stops saying `Uploading`, the next transfer is not held
behind it, and the account keeps no bytes. Those gains held on the
device. What did not hold is the plan's pass line "the Sent bytes stop
rising within a few seconds of the deletion".

## What the device showed

```yaml
picture:            154,607-byte JPEG
delete confirmed:   15:46:51, tc Sent 56,408
sync screen:        15:47:05, "Everything is synced"
tc Sent:            still rising about 2 KB/s until about 15:48:00;
                    189,609 at 15:48:11 (about 133 KB after the delete)
socket, 15:47:42:   FIN-WAIT-1, Send-Q 29,672, notsent 26,752
```

`FIN-WAIT-1` means the app had closed the connection. The kernel still
held the rest of the body in that socket's send buffer and, as a
gracefully closed socket does, sent all of it before the FIN. So
dropping the call frees the app, not the link.

## Why, in the code (main `e5cdb09b`)

```yaml
core/crates/keepclone-sync/src/http/native.rs:
  exchange: the upload's body is handed to reqwest whole
    (builder.body(request.body)); reqwest writes it into the socket as
    fast as the kernel's send buffer takes it
  bounded: "dropping it closes the connection" — a drop is a normal
    close, so the kernel sends what it buffered, then the FIN
  client_with: sets connect_timeout and tcp_user_timeout only.
    reqwest 0.13.5's ClientBuilder offers no SO_LINGER and no send
    buffer size (its tcp_ options: nodelay, keepalive, user_timeout);
    hyper-util's HttpConnector has set_send_buffer_size, no linger
```

The same close ends every dropped call, not only `B179`'s removal: an
expired phase bound, `Background` and `GoingAway` on main, a sign-out,
the server's drop. That is read in the code, not measured; only the
removal was run. `B167` (held by `RFC011`, branch `bb3f5756`) keeps an
upload running when the app is left, and its later cancels (a sign-out,
the server's drop, a removal under `B179`) close the same way.

`B179` wrote the finding into `core/doc/architecture/attachments.md` at
`fce4772e`, section "A removal stops its picture's upload", paragraph
"The cancel frees the app, not the link". This task makes that
paragraph false, so it changes with the code.
`core/doc/architecture/sync.md`, "Every request is bounded by phase",
says an expired bound's request "is dropped and its connection closed";
that sentence says the same about an expired bound.

## Two mechanisms, and what each costs

- **Reset the connection on drop.** With `SO_LINGER` set to 0 on the
  socket, closing it sends a TCP RST and the kernel throws the unsent
  buffer away; the server sees the request reset, and stores nothing
  partial (a body that does not hash to its address is refused).
  Costs: reqwest has no option for it, so the core needs to reach the
  socket some other way (a connector it builds, or a socket hook if
  one exists); linger 0 applies to every close of that socket, a pooled
  idle connection's too, which then ends in a reset rather than a FIN.
  Bytes already in flight or queued below TCP still go; that is a
  window, not the buffer.
- **Stream the body against a small send buffer.** Hand the body to
  reqwest in small pieces and keep the socket's buffer small
  (`SO_SNDBUF`, or `TCP_NOTSENT_LOWAT` for the unsent part only), so
  little is buffered when the call is dropped. Costs: a small
  `SO_SNDBUF` turns off the kernel's buffer autotuning and caps an
  upload's speed at buffer / round trip (16 KB over 100 ms is about
  160 KB/s) on every link; `TCP_NOTSENT_LOWAT` avoids that cap but is
  not on every platform; streaming a body needs reqwest's `stream`
  feature, a dependency change; what is in flight still goes after
  the close.

Recommendation, for the preparer to confirm: the reset. It throws the
buffer away whatever its size and does not slow an upload that is not
cancelled.

## How it is proven

The device step is the proof: `B179`'s device check, run again (its
`50-result.md`, "Device check", steps 1 to 7). With the uplink shaped
to 16 kbit/s and a picture of about 150 KB removed while it goes up,
the `tc` Sent counter stops rising within a few seconds of the delete,
and `ss` shows no socket of the app's left in `FIN-WAIT-1` with bytes
not sent. A host test can pin the mechanism (a listener that stops
reading, a dropped upload, a reset rather than the rest of the body),
but only the shaped link shows that the bytes stop.

## What Keep does

Not checked. Nothing found grounds whether Google Keep's Android client
stops sending a picture's bytes when it is removed mid-upload.

# Open questions

- **Which mechanism.** The reset (recommended above) or a small buffer.
  The choice decides whether an acceptance criterion on upload speed is
  needed.
- **How the core reaches the socket.** reqwest 0.13.5 offers neither
  option on its builder. Whether a connector or hook it accepts can set
  `SO_LINGER`, or the core needs a connector of its own (and whether
  that adds a dependency, which `CLAUDE.md` asks to be explained first),
  is not checked.
- **Whether every dropped call should reset.** A dropped record call is
  retried whole and a replayed push stores nothing new, so a reset
  should cost nothing there; that is assumed, not checked against the
  record pass's tests.
- **The browser's adapter.** `fetch` with an `AbortController` leaves
  the connection to the browser. Whether the web shell (`F099`, v2.2)
  needs anything is out of this task, which is the native adapter.
- **Placement.** This task has no milestone. v2.1's scope is closed to
  a found task that does not lose data or block a task already there.
  This one loses no data (the picture was removed on purpose and the
  account keeps no bytes) and blocks no task: `B179` delivers its other
  gains without it, and `B167` waits on `RFC011`. So it falls outside
  v2.1. Proposed: v4, beside the other slow-link costs left after v2.1;
  the maintainer may read wasted data on a metered link as v2.1's
  "sync on a slow link" and take it there after `B179`.

# Goal

When the core drops an upload call that is still sending — a picture
removed while it goes up first of all — the picture's bytes stop leaving
the phone within seconds, rather than whatever the socket had buffered
going out over the following minute.

# Acceptance Criteria

- On a device or emulator with the uplink shaped to 16 kbit/s, a
  picture of about 150 KB removed while its upload is under way: the
  `tc` Sent counter stops rising within 5 s of the delete, and `ss`
  shows no socket of the app's in `FIN-WAIT-1` with bytes not sent.
  At the base the counter rises for about 70 s.
- A test on the host, against a listener that stops reading, shows a
  dropped upload's connection ending without the rest of its body
  being delivered. Red at the base.
- An upload that is not cancelled, a download and a record call answer
  as before: the core gate in `core/CLAUDE.md` is clean, and the
  core's `live_sync` tests pass against a running stack.
- `core/doc/architecture/attachments.md` ("The cancel frees the app,
  not the link") and `core/doc/architecture/sync.md` (an expired
  bound's dropped request) say what a drop now does to the link.

# Evidence

- `B179`'s `50-result.md`: "Device check" (the yaml block, the
  paragraph "The bytes still went.") and "Follow-up"
- `B179`'s `artifacts-b930631f/B179-7-samples.txt`: the `tc` Sent
  samples from 15:46:13 to 15:48:11 and the `ss` reading at 15:47:42
- `core/doc/architecture/attachments.md` at `fce4772e`, "A removal
  stops its picture's upload", paragraph "The cancel frees the app, not
  the link"
- `core/crates/keepclone-sync/src/http/native.rs` at `e5cdb09b`:
  `exchange`, `builder`, `client_with`, `bounded`
- `core/doc/architecture/sync.md` at `e5cdb09b`, "Every request is
  bounded by phase, or a silent server holds its pass": "The request is
  dropped and its connection closed"
- reqwest 0.13.5 `src/async_impl/client.rs`: `tcp_nodelay`,
  `tcp_keepalive*`, `tcp_user_timeout`, no linger or send buffer;
  hyper-util 0.1.20 `connect/http.rs`: `set_send_buffer_size`, no linger
- `roady roadmap search` for "send buffer", "FIN-WAIT", "SO_LINGER",
  "cancelled upload": only `B179` holds them

B179's reviewer, 2026-10-09: the phone's network stack grows a connection's send buffer as the connection runs, and the app attaches photos up to 2560 px, often 0.5 to 1.5 MB, so the 133 KB seen in one run is not a known limit and many real photos may still go out whole after the removal. The samples of that run: tc Sent 11,030 bytes at the upload's start, 56,408 at the delete, 189,609 at the end.
