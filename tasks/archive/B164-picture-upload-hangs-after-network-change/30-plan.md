# B164 plan

## Open to veto

Prepared under a lead at main `5c730846`, with no maintainer in the
session. Each row is the default taken; the task follows it unless the
maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | The kernel's limit on unacknowledged bytes (`TCP_USER_TIMEOUT`, reqwest's `ClientBuilder::tcp_user_timeout`) ends a dead connection | Already reqwest 0.13.5's default on Android; measured on the host (Analysis); judges what the server's machine acknowledged, so it also catches a picture small enough to fit the socket's buffer; no new feature, dependency or code path | A body wrapper on reqwest's `stream` feature, ending an upload when the socket takes nothing for N s: works on every native system, but sees only what the socket takes, so a dead route under a ~1-2 MiB picture still waits the grown bound |
| 2 | The figure is 30 s | reqwest's own default, so Android behaves as it does today, now pinned and tested; four times the connect bound, a quarter of the picture bound | 15 s: a dead connection ends sooner, at more risk of cutting an upload through a long mobile stall or handover |
| 3 | A new field `RequestBounds::unacknowledged`, in `Default`, read by `client_with` | "The figures live once, in `RequestBounds::default()`" (sync.md, the bounds trap); a test can shorten it, as it does every other bound | A constant in `native.rs`: the port stays as it is, but a test of it waits 30 s or more |
| 4 | iOS (F037) and other non-Linux systems are not covered; the doc says the grown bound alone holds there | reqwest offers the option only on android, fuchsia and linux; no iOS shell is built; the shape for it (Darwin's own option through a connector of our own, or row 1's wrapper) is F037's | Cover iOS now with a connector of our own over `socket2` |
| 5 | The browser's adapter (F099) takes no part; the existing sentence "an upload there to a dead route waits the full upload bound" stays | `fetch` sets no socket option; F099 is v2.2 | Decide the browser's answer here |
| 6 | Keep the task, smaller: pin the figure, test it, correct the doc, measure once on the emulator | The doc is wrong today and the behaviour rests on a default nobody chose; `B211` needs this limit in place (below) | Cancel `B164` and correct the paragraph in a doc batch |
| 7 | The emulator run is an acceptance criterion, once at the base and once after | The 11 minutes and the 30 s are both read, not seen; Android may close the socket itself on a network change. Needs `adb root`, not a phone | Host test only; the Android claim rests on reading reqwest and the kernel |
| 8 | Keepalive (15 s, 15 s, 3) and the pool's idle time (90 s) stay reqwest's defaults, unpinned | They govern idle connections; the limit set here covers the case the goal names, a request in flight | Pin them in `RequestBounds` too |
| 9 | `B164` closes none of `B211`; `B211` should depend on `B164` (beside `B149`), not be folded in | See "What this does to B211" | Fold `B211` in |

## Held for the maintainer

None. No ADR changes, no message, no migration. Row 6 is the one
closest to a signal: the task's premise, 11 minutes on a phone, most
likely does not hold on Android today. It is defaulted because keeping
the task costs a field, a builder line, two tests and a paragraph.

## Analysis

What the code does today, at `5c730846`:

```yaml
native.rs:102-107 client_with: reqwest::Client::builder()
  .connect_timeout(connect); everything else reqwest's default
native.rs:54-71 exchange: headers phase bounded by headers_for (an
  upload: max(120 s, bytes at 16 KiB/s)); any reqwest error or an
  expired bound before the headers -> Unreachable::BeforeHeaders
reqwest 0.13.5 client.rs:304-308: tcp_keepalive 15 s, interval 15 s,
  retries 3; tcp_user_timeout Some(30 s) under
  cfg(any(android, fuchsia, linux)); :927-928 hand them to hyper-util's
  HttpConnector, which sets them on each new socket
  (hyper-util 0.1.20 connect/http.rs:902-904)
http.rs: BeforeHeaders -> PassOutcome::Unreachable for every caller;
  no change needed for a connection the kernel closed
```

So on Android (and on this Linux host) a request whose bytes go
unacknowledged for 30 s fails inside reqwest, the headers phase ends in
error, and the upload is `Unreachable::BeforeHeaders` after about 30 s.
`sync.md:1353-1362` says it waits the grown bound; that is true only
where the option is not set (iOS, macOS, Windows).

The preparer's host probe (Linux 5.15, Python, scratch only):

```yaml
8 MiB to a peer that accepts and never reads, option 2 s:
  ETIMEDOUT after 2.51 s; the socket had taken 1.7 MiB
same, no option, the probe's own 6 s cap:
  still blocked at 6.01 s; 1.7 MiB taken
256 KiB, option 2 s:
  taken whole at once; nothing left unacknowledged
```

The peer here is alive and its kernel shuts the window; Linux applies
the option to that case too (zero-window probes). A dead route is the
retransmission case, which the option has covered since Linux 2.6.37;
the host cannot make it without root, so the emulator run is where it
is seen.

## Implementation Strategy

1. `RequestBounds` gains `unacknowledged: Duration`, documented as how
   long bytes sent may go unacknowledged by the server's machine before
   the connection is given up; enforced where the platform offers it
   (Linux and Android, through reqwest), elsewhere not, and not by the
   browser. `Default` sets 30 s.
2. `client_with` takes the bounds (or the two figures) and sets
   `tcp_user_timeout(bounds.unacknowledged)` under the same `cfg` that
   reqwest puts on the method. `with_bounds` passes them.
3. The tests below; the existing ones get the field in `SHORT` with a
   value that leaves their claims untouched.
4. `sync.md`'s bounds trap: the figure list gains the row; the
   "connect bound covers a new connection only" paragraph says what now
   ends a dead pooled connection, after how long, on which systems, and
   that a moving upload is not touched.
5. The emulator run (Definition of done).

Rejected on the way: the body wrapper (row 1), a shorter pool idle
time and a pool dropped on Foreground (each covers part: a connection
can die inside any idle window, and a switch inside the foreground is
missed), and leaving reqwest's default implicit with only the doc
corrected (the figure that decides when an upload is given up would
sit outside `RequestBounds`, untested, and change with a reqwest
release).

## Claims the tests must prove

The executor picks the mechanism and the mutation for each.

```yaml
request_bounds.rs (on Linux and Android only, cfg like the method):
  U1: an upload larger than both sockets' buffers to a peer that
      accepts and then takes no more bytes ends
      Unreachable::BeforeHeaders within `unacknowledged` plus slack,
      well short of its grown headers bound. It fails when the adapter
      does not apply the figure.
  U2: an upload to a peer that takes its bytes slowly but steadily,
      for longer than `unacknowledged` in all, finishes with the
      server's status: the figure does not cut a moving upload.
  U3: the default carries 30 s.
  U4: the existing tests keep their claims with the new field in their
      bounds: the growing-bound pair, the headers-bound test whose
      server pauses before reading, the connect and silent-server ones.
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/ports.rs:
  RequestBounds: the field and its doc; Default; the struct's doc
  ("every target's adapter enforces them") qualified for this one
core/crates/keepclone-sync/src/http/native.rs:
  client_with and with_bounds; client_with's doc
core/crates/keepclone-sync/tests/request_bounds.rs:
  SHORT (and so GROWING) gains the field; U1-U3; the module doc's list
core/doc/architecture/sync.md:
  the bounds trap (about :1279-1367): the figure list and the
  paragraph at about :1353-1362
```

No other file. Not `transfer.rs`, `http.rs`, `attachments.md` or
`application-api.md`: a connection the kernel closes is the same
`Unreachable` as any dead route, read as today.

## Task Checklist

1. Rebase onto `B149` once it has landed; check the assumptions below;
   log any that broke.
2. The emulator run at the base (Definition of done), before any edit:
   how long an upload on a silenced connection takes to be given up.
3. Add the field, the builder line and U1; U1 green, and red under its
   mutation.
4. U2, U3; the existing tests with the field.
5. `sync.md`; grep `core/doc`, `doc/`, `mobile/doc` and the
   `keepclone-sync` comments for any other sentence that says a dead
   pooled connection waits its grown bound, or that a progress bound is
   not built.
6. The core gates and the wasm build.
7. The emulator run after the change; both times under
   "## Device check" in `50-result.md`.

## Boundaries

- **The grown upload bound stays as it is**: `headers_for`,
  `upload_at_floor`, `picture`, `slowest_upload_bytes_per_second` and
  their figures. Whether a moving upload is ever cut is `B211`'s.
- **A download's bounds stay**: `body_for` and the picture bound on a
  `GET`'s body are `B166`'s. The limit set here judges bytes sent, so it
  does not touch a download whose body stops coming.
- **`http.rs` does not change**: the kernel's close is
  `BeforeHeaders`, `Unreachable`, offline, as any dead route.
- **No engine or application code**: `transfer.rs`, `application/*`,
  the status rules and `B149`'s stall handling are untouched.
- **No new dependency or feature**: no `stream`, no `socket2` in
  `Cargo.toml`, no connector of our own.
- Keepalive and `pool_idle_timeout` stay reqwest's defaults (row 8).
- No message, binding, migration or `Status` field. Nothing under
  `mobile/` or `core/bindings/` is committed; an uncommitted log line
  for the emulator run is reverted.
- ADRs untouched.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && wasm-pack build bindings/wasm --release --target web
```

The wasm build because `ports.rs` builds for the browser too.

The emulator run, through the rows "`cd core && cargo ndk -t arm64-v8a
-t x86_64 -o <jniLibs> build --release -p keepclone-flutter`", "`cd
mobile && fvm flutter build apk --debug`", "The shell on the emulator,
against the packed release library" and "Driving the emulator by hand",
with a stack of its own (`WEB_PORT=… docker compose -p <project> up
--build -d`). The claim: an upload of a large picture, on a link shaped
slow enough that it is still sending (`tc` on `eth0` under `adb root`,
as `B169`'s result says), whose own connection then goes silent while
new connections still reach the server, is given up within about the
figure and goes up whole on a later pass. How the one connection is
silenced and how the times are read are the executor's. Also recorded,
not a criterion: whether turning Wi-Fi off mid-upload ends the
connection at once (Android closing the socket itself).

**Device.** The emulator is needed, under `adb root`; it can share the
session with `B149`'s and `B211`'s shaped-link runs. No phone is needed,
and the task can finish without one.

**No message, binding or migration change.**

Assumptions about the tree at `5c730846`, to check before the first
edit:

- `Cargo.lock` resolves `reqwest` 0.13.5 and `hyper-util` 0.1.20, and
  reqwest's default `tcp_user_timeout` is 30 s on android and linux.
- `client_with` (`native.rs:102-107`) sets only the connect bound.
- `RequestBounds` is built field by field only in
  `tests/request_bounds.rs` (`:28`, `:39`, `:184`).
- No doc but `sync.md:1353-1362` says a dead pooled connection waits
  its grown bound.
- After `B149` lands (it is in progress and lands first): `ports.rs`,
  `http.rs` and `http/native.rs` are unchanged by it (its Boundaries),
  and its edits in `sync.md` are the bounds trap's "An expired bound is
  `Unreachable`" paragraph and the "How a status is classified" clause.
  Re-read the bounds trap after the rebase before editing it.

## Risks

- **U1 depends on the kernel.** Linux applies the option to a peer that
  shuts its window only on newer kernels (it does on 5.15 here). On an
  older host U1 would wait the grown bound without a code fault. What
  would show it: U1 red on a host where the probe in Analysis also
  blocks.
- **The base already ends in ~30 s on the emulator.** Expected from the
  reading; it answers "does it bite" (no, on Android) and is recorded,
  not a failure.
- **Android closes the socket before the limit does.** Then the run at
  both base and tip ends fast; the silenced-connection claim still
  needs a connection Android does not close, which is why it is
  silenced rather than switched.
- **The figure cuts a moving upload.** Only if no acknowledgement comes
  for 30 s, which is a dead route by any reading. What would show it:
  U2 red, or the emulator's shaped upload given up while it moves.
- **A macOS or Windows developer** runs U1 and U2 compiled out; the
  `cfg` must be the same one reqwest uses, or clippy on such a host
  warns of an unused value.

## Shared with other tasks

```yaml
B149 (in progress, lands first; B164 rebases onto it):
  sync.md bounds trap: B149 the "An expired bound is Unreachable"
    paragraph and "How a status is classified"; B164 the figure list
    and the "connect bound" paragraph two paragraphs below. No code file
    in common: B149 keeps ports.rs, http.rs, native.rs unchanged
B166 (being prepared; lands after B164):
  ports.rs (RequestBounds: both may add a field and edit Default and
    the struct's doc), native.rs (client_with, exchange's body phase),
    request_bounds.rs (SHORT, GROWING, the module doc), sync.md's
    figure list. Conflicts are mechanical. B164's limit judges bytes
    sent and does nothing for a download whose body stops; B166's own
    description says B164's bound "would serve downloads too", which is
    not so for this shape. For a download, reqwest 0.13's
    `read_timeout` (per read, no feature needed) is the nearest
    equivalent; that is B166's to weigh
F153 (ready): no file in common
B211 (backlog): see below
```

## What this does to B211

`B211` is a slow upload (below 16 KiB/s) cut by its grown bound and
then read as offline. `B164` changes neither the grown bound nor how a
cut reads, so it closes none of `B211`.

It gives `B211` what its first shape lacks: on Android a connection
that makes no progress now ends in 30 s by a figure the core owns. With
that in place, `B211` can stop cutting a moving upload at all (raise or
drop the grown headers bound), so a slow picture neither ends nor reads
offline, and only a route that is really gone does. That is one more
shape for `B211`'s open question, and it does not need `reqwest`'s
`stream` feature, which `B211`'s description assumes.

Proposed to the lead, not edited here: `B211` adds `B164` to its
`depends_on`, and its description names this shape; it is not folded
in, because whether a slow upload is ever cut and what the status says
about it is `B211`'s product question (ADR-0032) and needs its own
shaped-link run.
