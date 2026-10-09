# B164 result

## Commit

On branch `fix/B164-picture-upload-hangs-after-network-change`, tip
`58f8009c`, three commits over base `9f22fa4a` (rebased by the lead from
`378ec21f`, no conflict), the first two committed by the executor under
the lead's permission and the third by the lead after the review:

```text
5a8cebc9 fix(sync): end an upload on a dead connection by a figure the core owns
         (ports.rs, native.rs, request_bounds.rs; footer "Closes B164")
8b0c1bb0 doc(sync): say what ends an upload on a dead pooled connection
         (sync.md; body names B164 without a keyword)
58f8009c doc(sync): say which bound is the kernel's, and on which systems
         (sync.md, native.rs; the review's four text nits)
```

## Summary

The premise did not hold on Android: reqwest 0.13.5 already sets the
kernel's 30 s unacknowledged-bytes limit there, and the emulator showed
the base giving up a silenced upload after about 30 s. The task now
pins that figure in `RequestBounds`, sets it explicitly, tests it both
ways on real sockets, and corrects `sync.md`, which said such an upload
waits its grown bound. Nothing a person sees on Android changes.

Where to look: `client_with` in `native.rs` (the `cfg`'d builder line),
the field's doc in `ports.rs`, U1 and U2 in `tests/request_bounds.rs`.

## Acceptance Criteria

```yaml
AC1 large upload to a peer that accepts and then takes no more bytes
    ends Unreachable within the new figure, not the grown bound, on
    Linux and Android:
  host: U1 an_upload_whose_bytes_go_unacknowledged_ends_within_the_limit
    green (limit 1 s, headers bound 10 s, asserts < 4 s); red under m1
    (adapter does not apply the figure, reqwest's 30 s left): "took
    10.001255392s" (B164-m1.txt)
  Android: the emulator run (AC3) is the Android half; the test itself
    is compiled for Android but runs on the host only
AC2 a slow upload that keeps moving past the figure still finishes;
    the growing-bound tests pass:
  U2 an_upload_that_keeps_moving_outlasts_the_limit_and_finishes green
    (about 3.2 s against a 1 s limit, asserts 201 and > 2 s); red under
    m2 (the figure applied as a whole-request timeout), U1 green under
    m2 (B164-m2.txt)
  the growing pair, the paused-server headers test, the connect and
    silent-server tests: green with SHORT.unacknowledged = 15 s
    (B164-rb1.txt, B164-test.txt)
AC3 emulator, upload whose connection goes silent mid-body while new
    connections still reach the server: given up within about the
    figure, goes up whole later:
  base 378ec21f: about 30.7 s, then up=1 Completed 35 s later; blob
    4218310 bytes stored
  tip: about 30.6 s, then up=1 Completed 35 s later; blob 4217991
    bytes stored
  record passes completed every 5 s throughout both silences
  grown bound for those pictures: 257 s. Base and tip alike, as the
    plan's Risks expected (reqwest's default); see Device check
AC4 sync.md's bounds section says what ends a dead pooled connection,
    on which systems, the figure; no "is not built" for it:
  the figure list has `unacknowledged: 30 s`; the paragraph "A dead
    pooled connection is ended by the kernel's limit, not by a phase
    bound" says TCP_USER_TIMEOUT, 30 s, Android/Linux/Fuchsia, iOS/
    macOS/Windows waiting the grown bound, a moving upload untouched.
    `grep -n "is not built" core/doc/architecture/sync.md` prints
    nothing; on the base it printed :1371
AC5 core gates clean: below
U3 the default carries 30 s:
  a_connection_is_given_up_after_thirty_seconds_unacknowledged; red
    under m3 (Default 15 s) (B164-m3.txt)
```

## Changes

```yaml
core/crates/keepclone-sync/src/ports.rs:
  RequestBounds::unacknowledged, its doc (what, enforced by the kernel
  where reqwest offers it, nothing elsewhere or in the browser); 30 s
  in Default; the struct doc says the kernel, not the adapter's timer,
  enforces this one
core/crates/keepclone-sync/src/http/native.rs:
  client_with takes the bounds and sets tcp_user_timeout under
  reqwest's own cfg (android, fuchsia, linux); its doc says why
core/crates/keepclone-sync/tests/request_bounds.rs:
  SHORT gains the field (GIVE_UP); WATCHED; U1, U2, U3;
  read_request_pausing (read_request calls it with no pause); module
  doc
core/doc/architecture/sync.md:
  the bounds trap: the figure list's row; the dead-pooled-connection
  paragraph rewritten; the opening's "has a timeout by default"
```

## Tests

```yaml
cargo fmt --check:                 clean (B164-fmt.txt, empty)
cargo clippy --all-targets -D warnings: clean (B164-clippy.txt)
cargo test --no-fail-fast:         1631 passed, 0 failed, 57 ignored
                                   (B164-test.txt; main 1628 + U1-U3;
                                   load 16.5 at the start)
wasm-pack build bindings/wasm --release --target web: built, "Your
                                   wasm pkg is ready" (B164-wasm.txt)
cairn adr check:                   no findings (B164-adr.txt)
cairn arch check:                  no findings (B164-arch.txt)
model gate, three awk lines:       no output (B164-awk1..3.txt)
```

Outputs are in the lead's scratchpad, prefixed `B164-`. Host load is
beside each device run in the log.

## Device check

```yaml
device:  emulator-5554, x86_64 core from cargo ndk (NDK 28.2 passed on
         the line), fvm flutter build apk --debug --target-platform
         android-x64, each with an uncommitted PassFinished probe
stack:   keepclone-b164 on :8164; the app joined at
         http://10.0.2.2:8164 after pm clear; down -v afterwards
link:    tbf 1 Mbit/s on wlan0 egress, under adb root
silence: iptables DROP on the upload connection's local port, both
         directions; removed after the transfer ended
```

| run | build | silenced (last ack) | transfer `Unreachable` | after | next upload | host load |
| --- | --- | --- | --- | --- | --- | --- |
| base | main 378ec21f | 08:54:45.3 | 08:55:15.98 | ~30.7 s | up=1 at 08:55:51, 4218310 bytes stored | 1.95 |
| tip | branch | 09:00:12.0 | 09:00:42.63 | ~30.6 s | up=1 at 09:01:17.6, 4217991 bytes stored | 3.50 |
| Wi-Fi off | branch | `svc wifi disable` 09:02:34.2 | 09:02:34.64 | ~0.4 s | up=1 at 09:02:39.8 over mobile data | 3.02 |

What it shows: an upload on a connection that goes silent is given up
in about 30 s on Android at both base and tip, not the 257 s grown
bound, and goes up whole on the next transfer. Turning Wi-Fi off does
not need the limit: Android closes the socket at once.

**What the emulator holds now:** the debug build of this branch's
core (the APK carries the probe, which logs only), signed in to the
account made on `keepclone-b164`, whose stack is gone, so it shows
offline, as before the run. Three notes (`xbase`, `xxtip`, `xxwifi`),
each with a noise picture. tc removed, iptables at its own chains,
radios on (`wifi_on` 1, `mobile_data` 1), `adb unroot`, `adb reverse
tcp:8080 tcp:8080` in place.

## Documentation

`core/doc/architecture/sync.md`'s bounds trap, as above. Left alone:
`attachments.md` and `application-api.md` (the kernel's close is the
same `Unreachable` as any dead route); ports.rs's "about 11 minutes"
in `Default` (it is the grown bound, still true); `doc/toolbox.md`'s
slow-link bullet (D048's).

## Lead's overrides of the skill

The lead ran `roady task ready`, `start` and will run `review`; the
commits on the task branch are the executor's under the lead's
permission; the device and stack instructions are the lead's.

## Follow-up

Findings to file: none.

For the lead (from the plan, not edited here): B211 should add B164 to
its `depends_on`; with the limit pinned, B211 can stop cutting a moving
upload without reqwest's `stream` feature.

Noticed:

- The silencing recipe (ss for the port, iptables on it) is not in
  `doc/toolbox.md`; D048 covers shaping only.
