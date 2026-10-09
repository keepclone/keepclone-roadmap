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

## Review, 2026-10-09

Reviewer at `30c05f56` (detached, own worktree agent2), base
`378ec21f`. Outputs in the reviewer's scratchpad, prefixed `B164-`.

```yaml
gates: fmt clean; clippy --all-targets -D warnings clean; cargo test
  --no-fail-fast 1631 passed, 0 failed, 57 ignored (97 suites); cairn
  adr check and arch check exit 0. wasm build not rerun
criteria:
  AC1 (Linux and Android): shown. Host U1 green. Android, beyond the
    executor's evidence: request_bounds cross-built (cargo ndk -t
    x86_64 test --release --no-run) and run on emulator-5554 over adb:
    11 passed, U1 included. So the core's figure (1 s in WATCHED),
    not reqwest's 30 s, ends the upload on Android's kernel too
  AC2: shown. U2 and the growing pair green on host and emulator
  AC3: shown by the executor's run (base and tip alike, ~30.6-30.7 s
    against a 257 s grown bound; blob stored whole). Not rerun here;
    on its own it cannot tell the core's figure from reqwest's default,
    which the Android U1 run above does
  AC4: shown. "is not built" at sync.md:1371 on the base, absent at the
    tip; no other doc says a dead pooled connection waits its grown
    bound (git grep pooled, "stream. feature", "network change")
  AC5: shown (gates above)
mutations, run here, each restored:
  r-m1 cfg'd tcp_user_timeout line removed (reqwest's 30 s default
    left): U1 red "took 10.002024527s" on host; same on the emulator,
    "took 10.001779195s"; nothing else red
  r-m2 an upload's headers bound set to bounds.unacknowledged: U2 red
    (unwrap of Err at :288), with five older bound tests; U1 green
  r-m3 Default 29 s: U3 red (left 29s, right 30s); nothing else red
reading:
  reqwest 0.13.5 client.rs:307-308, 927-928, 1806-1813 and hyper-util
    0.1.20 http.rs:901-906: the option is set on every new socket under
    the same cfg the adapter uses, so a pooled connection carries it.
    No other reqwest client is built in core (git grep)
  no history narration in the added lines
nits (text only, no criterion broken):
  sync.md:1303-1304 and :1329: "every adapter bounds every phase" and
    "The adapter enforces them" now head a list holding a figure the
    kernel enforces and the browser never does; ports.rs:52-58 was
    qualified for this, sync.md was not
  sync.md:1323 "On Android and Linux only" where every other line
    says Android, Linux and Fuchsia
  sync.md:1297 is 88 characters, left from the reflow of :1294-1296
  native.rs:96 "the only bound on a pooled connection that died": the
    grown headers bound also bounds it; "the only one that does not
    grow" is what the next clause means
emulator: left as found (reverse tcp:8080, wifi_on 1, mobile_data 1);
  the pushed test binary removed
exit: accept
```

- 2026-10-09 lead, round 1: exit accept at 30c05f56, 0 findings, 4 text nits; probes ran (three mutations, an Android cross-built run on emulator-5554), gate 1631 passed. Lead rebased onto 9f22fa4a (clean, 8b0c1bb0) and fixed the four nits (46c6d004); round 2 re-check and a full gate run by the same reviewer at 46c6d004.

## Review round 2, 2026-10-09

Reviewer at `46c6d004` (agent2, detached), rebased onto `9f22fa4a`.
Outputs prefixed `B164-r2-`.

```yaml
rebase: git range-diff 378ec21f..30c05f56 9f22fa4a..8b0c1bb0 shows
  both commits "=" (identical patches)
gates: fmt clean; clippy --all-targets -D warnings clean; cargo test
  --no-fail-fast 1631 passed, 0 failed, 57 ignored (97 suites); cairn
  adr check and arch check exit 0
nits of round 1, git diff 8b0c1bb0..46c6d004: all four now say what
  the code does (list intro, enforcement sentence, Fuchsia in the row,
  :1297 rewrapped, native.rs "the only bound that does not grow")
finding:
  native.rs:98 is 92 characters, against core/CLAUDE.md's 80-character
    rule: the fix rewrapped two lines of the comment and joined the
    third onto "It is set on every new socket,". Shown by
    awk 'length > 80' over native.rs and ports.rs: "native.rs: 98: 92";
    fmt does not wrap comments, so the gate passes
nit: sync.md:1331-1332 "the connection bound is the kernel's" can be
  read as the list's `connect` row, which the adapter enforces; naming
  it `unacknowledged` would not
exit: back, for the one rewrap; no probe rerun (the diff is text only)
```
- 2026-10-09 lead, round 2: exit back at 46c6d004, 1 finding (a 92-character comment line left by the lead's fix) and 1 nit (name the bound in sync.md); gate 1631 passed; no probes, text only. Lead amended the fix commit (58f8009c); round 3 re-check and gate by the same reviewer at 58f8009c.

## Review round 3, 2026-10-09

- reviewer at `58f8009c` (agent2, detached): `git diff 46c6d004
  58f8009c` is the native.rs rewrap and `unacknowledged` named at
  sync.md:1330-1331; no line over 80 in native.rs or ports.rs, and in
  sync.md's bounds section only the two link lines that were long on
  the base; fmt clean, clippy clean, cargo test --no-fail-fast 1631
  passed, 0 failed, 57 ignored (97 suites; outputs `B164-r3-*`).
  Exit: accept.
- 2026-10-09 lead, round 3: exit accept at 58f8009c, 0 findings, gate 1631 passed; the tip in 50-result.md updated by the lead to 58f8009c (the rebase and the four-sentence fix).
