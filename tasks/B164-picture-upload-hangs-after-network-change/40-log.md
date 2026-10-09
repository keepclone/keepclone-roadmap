- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V9 are the lead's defaults, not reviewed; V6 (keep the task, smaller, after the premise turned out likely false on Android: reqwest already sets the kernel's 30 s unacknowledged-bytes limit) is the lead's call. Needs the emulator on a shaped link; no phone; lands after B149 and before B166. B211 should depend on B164 (task-update once B164 lands).

## Execution, 2026-10-09

Branch `fix/B164-picture-upload-hangs-after-network-change`, cut
detached from main's `378ec21f` (B149's merge), as the lead's brief
says. The lead took over `roady task ready`/`start`/`review` and the
commits (permission passed for the task branch).

Lead's decisions, logged as the lead's: V1 to V9 stand as written
(the kernel's unacknowledged-bytes limit is the shape, reqwest's
option, Linux-family only; 30 s, reqwest's default; a field
`RequestBounds::unacknowledged` set in `client_with`; iOS and the
browser take no part; the task stays, smaller; the emulator run at the
base and after is a criterion; keepalive and pool idle time stay
reqwest's defaults; B164 closes none of B211). Boundaries as the plan
draws them; `http.rs` unchanged; no engine, application, message,
binding, migration or mobile change.

### Assumptions, checked against 378ec21f

```yaml
Cargo.lock reqwest 0.13.5, hyper-util 0.1.20: held (Cargo.lock:2321,
  1159); reqwest's default tcp_user_timeout Some(30 s) under
  cfg(any(android, fuchsia, linux)): held (client.rs:307-308, the
  builder method at :1806-1813 under the same cfg)
client_with sets only the connect bound: held (native.rs, unchanged by
  B172/T074/T075/B149)
RequestBounds built field by field only in tests/request_bounds.rs:
  held (SHORT, GROWING by ..SHORT, `fixed` by ..GROWING); no other
  crate builds one
no doc but sync.md says a dead pooled connection waits its grown
  bound: held (grep of core/doc, doc, mobile/doc and keepclone-sync
  for pooled, "is not built", 11 min, TCP_USER_TIMEOUT); the 11 minutes
  in ports.rs's Default doc is the grown bound itself and stays true
B149's edits in sync.md: the "An expired bound is Unreachable"
  paragraph only; the connect-bound paragraph two below was as the
  plan quoted it. ports.rs, http.rs, native.rs unchanged by B149: held
```

### What was done beyond the plan's list

- sync.md's trap opening said "Neither `reqwest` nor `fetch` has a
  timeout by default", which the 30 s default makes untrue in the
  letter; now "bounds a request's time".
- sync.md also says a network the phone turns off is not the case the
  limit is for, from the Wi-Fi-off observation below.

### Tests and their mutations (outputs B164-m1..m3.txt)

```yaml
U1 an_upload_whose_bytes_go_unacknowledged_ends_within_the_limit:
  16 MiB to a peer that accepts and never reads; limit 1 s, headers
  bound 10 s; asserts BeforeHeaders in under 4 s
  m1 (client_with sets reqwest's 30 s instead of bounds.unacknowledged):
    red, "took 10.001255392s"; nothing else red
U2 an_upload_that_keeps_moving_outlasts_the_limit_and_finishes:
  4 MiB read 64 KiB per 50 ms (about 3.2 s); asserts 201 and more
  than twice the limit
  m2 (client_with sets reqwest's whole-request timeout to
    bounds.unacknowledged instead of the kernel's limit): red
    (unwrap of Err at :286); U1 green under it; nothing else red
U3 a_connection_is_given_up_after_thirty_seconds_unacknowledged
  m3 (Default 15 s): red; nothing else red
U4: SHORT gains unacknowledged: GIVE_UP (15 s), longer than any of the
  existing tests' bounds, so their claims stand; all 8 green
```

U1 and U2 carry reqwest's own cfg, so a macOS or Windows host compiles
them out; `read_request_pausing` is shared with `read_request` and
used on every host.

### Device check: what it took

- Own stack `keepclone-b164` (BACKEND_PORT 8164, WEB_PORT 9164); the
  app signed out with `pm clear` and made a new account at
  `http://10.0.2.2:8164`. `down -v` at the end.
- A probe (uncommitted, reverted before the commits) in
  `sync_running.dart` logged each `PassFinished`, the transfer's
  `uploaded` and outcome, with the time.
- Pictures: three 2400 px noise JPEGs (4.8 MB) pushed to
  `/sdcard/Pictures` and scanned; the picker's re-encode made them
  4.2 MB sealed. Grown bound for that: max(120 s, 4.2 MB / 16 KiB/s)
  = 257 s.
- Shaping: `tc qdisc add dev wlan0 root tbf rate 1mbit burst 16k
  latency 500ms` under `adb root` (route to 10.0.2.2 is wlan0, as D048
  says), so the upload runs for about 35 s.
- Silencing one connection: `ss -tni dst 10.0.2.2` names the upload's
  local port (the one with a large Send-Q); `iptables -I OUTPUT -p tcp
  --sport <port> -j DROP` and `iptables -I INPUT -p tcp --dport <port>
  -j DROP`. Other connections, new and pooled, still reached the
  server (record passes completed every 5 s throughout). Both rules
  deleted after the transfer ended.
- The base build is main's core (378ec21f, x86_64, cargo ndk) in a
  debug APK with the probe; the tip build the same over the branch's
  core. `install -r` kept the account between them.

```yaml
base (378ec21f), load 1.95:
  upload on its own new connection, ~1.9 MB acked
  silenced at about 08:54:45.3 (last ack)
  transfer Unreachable 08:55:15.98: about 30.7 s
  next transfer at once on the other pooled connection: up=1
    Completed 08:55:51 (35 s at 1 Mbit/s); blob 4218310 bytes stored
tip, load 3.50:
  upload on the pooled connection the record passes had used
  silenced at about 09:00:12.0 (last ack, 1.1 MB acked)
  transfer Unreachable 09:00:42.63: about 30.6 s
  up=1 Completed 09:01:17.6; blob 4217991 bytes stored
Wi-Fi off mid-upload (tip, recorded, not a criterion), load 3.02:
  svc wifi disable at about 09:02:34.2; transfer Unreachable 09:02:34.64
  (Android closed the socket itself), again 0.15 s later; the route
  moved to eth0 and up=1 Completed 09:02:39.8 over mobile data
```

The base and the tip end alike, as the plan's Risks expected: reqwest's
default already ended the connection at 30 s. The task pins the figure;
it changes nothing a person sees on Android today.

- 2026-10-09 executor: emulator restored: tc removed, iptables back to
  its chains only, radios on (wifi_on 1, mobile_data 1), the pushed
  pictures and scripts removed, `adb unroot`, `adb reverse tcp:8080
  tcp:8080` back.
- 2026-10-09 executor: gates at the tree of 30c05f56: fmt, clippy
  clean; cargo test --no-fail-fast 1631 passed, 0 failed, 57 ignored
  (load 16.5 at start); wasm-pack build ok; cairn adr/arch check no
  findings; the three awk lines no output. Commits a464e15a (code,
  Closes B164) and 30c05f56 (doc). Branch tip 30c05f56. Not run:
  `roady task review` (the lead's).
- 2026-10-09 lead: the executor handed back at tip 30c05f56 (gates green, emulator run at the base and the tip in 50-result.md). The maintainer stopped this lead before a reviewer was launched; the task stays in-progress, its worktree and branch kept, for the next lead to run roady task review and a fresh reviewer. Emulator after the run: a debug build of the tip (with an uncommitted log-line probe in its APK), signed in to an account on a gone stack, 3 notes with noise pictures; reverse 8080 and radios on, unrooted, no shaping.
