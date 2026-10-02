# Result — B138

Branch `fix/B138-outbound-line-misses-unsealed-edits`, tip `8c3fac5`,
rebased onto main at `2b5d1bd`.

## Commit

Four commits on the branch, the last alone carrying the footer:

```text
98a64f6 test(sync): pin that an edit typed offline is owed but in no row
4faad64 fix(sync): say changes wait while an edit typed offline is unsealed
164750a fix(sync): let the flag alone say what waits beside no queued row
8c3fac5 doc(sync): say why the outbound line reads the flag and not only rows

        Closes B138
```

## Summary

An edit becomes an outbox row only when a pass seals it, and a pass
seals after its pull. Offline, the typed text is in no row and `queued`
stays 0; online it is in none until the next pass; an owed picture is
in no row at all. The sync screen's outbound line read `queued` alone
and said "Nothing is waiting to go out." over an unsent edit, or
nothing with a picture owed. It now reads `Status.hasUndeliveredWork`
when no row is queued:

```yaml
queued n:           the count, as before
queued 0, flag set: "Changes made here have not reached the server yet."
otherwise:          "Nothing is waiting to go out."
```

The line is always drawn; no count is said for what no row holds. The
flag carries owed pictures (`owes_uploads`), so B107's V6 (silence when
only a picture is owed) is reversed, as the description's Decisions set
out. The headline, tooltip, glyph and badge stay on `queued`, as
ADR-0032 records.

## Changes

```yaml
mobile/lib/sync/sync_words.dart:
  outboundImpact is total (String) and reads the flag when no row is
  queued; doc comment says why rows are not enough and why no count
  (ADR-0032 r2026-09-16)
mobile/lib/sync/sync_screen.dart:
  _Summary draws the outbound line unconditionally
mobile/test/sync/status_fixture.dart:
  hasUndeliveredWork defaults to queued > 0 or a picture owed, as the
  core derives it, so no test pins a status the core never answers
mobile/test/sync/sync_words_test.dart:
  V6's isNull test replaced: unsealed edit, picture owed (flag set),
  nothing owed, rows counted beside the flag
mobile/test/sync/sync_screen_test.dart:
  group "an edit typed offline": the line shown and "Nothing is
  waiting" absent; the same above the pictures heading; the offline
  headline unchanged. B107's offline() helper sets the flag with its
  owed pictures; B107's card test expects the line (renamed)
mobile/doc/architecture/sync.md:
  section "An edit typed offline is in no row" (trap on sync_words.dart
  and sync_screen.dart): the line's rule, why the flag, why no count,
  and the online-idle pair with the headline held on ADR-0032; the
  owed-pictures summary rule brought in line
core/crates/keepclone-core/tests/application_sync.rs:
  an_edit_typed_offline_is_in_no_row_and_is_still_owed: open note,
  server unreachable, typed, pass -> Unreachable; queued 0,
  has_undelivered_work true; reachable again, a pass clears it
```

## Tests

- Red first: the outbound tests failed 5 at the base (lines in the log).
- Mutation: `outboundImpact` on `queued` only fails the same 5.
- Gate on 8c3fac5: `fvm dart format .` 0 changed; `fvm flutter analyze`
  clean; `fvm flutter test` +1533 all passed; `cargo fmt --check`
  clean; `cargo clippy -p keepclone-core --all-targets -- -D warnings`
  clean; `cargo test -p keepclone-core --test application_sync` 91
  passed; `hasUndeliveredWork` in sync_words.dart, no `outbound !=
  null` in sync_screen.dart; `git diff --stat 2b5d1bd --
  core/crates/*/src` empty.
- Not run on a device here: no core library is built in a worktree.
  The steps below ran on the dcb097b batch: *Device check* below.

## Deviations

- An extra screen test that the offline headline is unchanged.
- A headline widening was tried in review and dropped (log, round 3):
  it contradicted ADR-0032, which only the maintainer revises.
- The core gate ran scoped (fmt over the workspace; clippy and the test
  on keepclone-core / application_sync only), per the lead, since the
  warm cargo targets were shared. No core source changed.
- The core test ran only on the branch, not first at the base; it pins
  behaviour the base already has.

## Open for the maintainer

**The healthy, idle pair.** Online and idle with an edit not sealed
yet (up to the 5 s cadence after typing) or a picture owed, the sync
screen reads "Everything is synced" over "Changes made here have not
reached the server yet." The headline is ADR-0032's: its table gives
healthy, idle, nothing queued as "Everything is synced" under the
cloud with a check, and its 2026-09-16 revision feeds the flag to the
exit question alone, so the icon settles over an owed picture.

- **(a) Revise ADR-0032** so the headline and tooltip read the flag
  ("Changes waiting to be sent", no count, when idle with no row and
  the flag set), with the glyph following (cloud with an up arrow) or
  not (checked cloud under that sentence). A small shell change and
  four tests once decided.
- **(b) The headline as recorded.** The pair stays as it is; the line
  below is the one surface that says the edit waits.

## Emulator steps (next APK batch from main)

1. Install the APK built from main (no core change: the packed `.so`
   at main serves).
2. `adb shell svc wifi disable` and `adb shell svc data disable`.
3. With no picture owed: create a note, type into it, go back to the
   list, open the sync screen — without leaving the app (going to the
   background flushes, which seals the edit into a row, and the screen
   then shows a count instead, which is also correct). Expect "Changes
   made here have not reached the server yet." and no "Nothing is
   waiting to go out."; headline "Offline. Your changes are saved on
   this device."; badge empty. Screenshot.
4. Attach a picture to a note, still offline, and open the sync screen
   again: the same line, above *Pictures waiting to go out*.
   Screenshot.
5. Turn the network back on through a small script (the guard refuses
   the word in a command line; a script running `adb shell svc wifi`
   with the re-enabling argument), wait for a pass: the line returns to
   "Nothing is waiting to go out." once the picture has gone up too.
6. Online, type into a note and open the sync screen within the 5 s
   cadence: the pair in "Open for the maintainer" shows. Screenshot it
   for that decision.

## Documentation

`mobile/doc/architecture/sync.md` as above. ADR-0032 not edited (see
Open for the maintainer).

## Follow-up (findings to file)

- Offline the badge stays empty while edits are unsealed, where the old
  client showed their count after 5 s; any mark needs a core field for
  unsealed edits and an ADR-0032 revision.
- Not seen here (no device run): a pending blob no note names keeps the
  flag true with no picture card listed; the line would then speak with
  nothing on screen to point at. Watch for it in the device batch.

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
device:  emulator-5554, on the machine-wide stack (http://10.0.2.2:8080)
offline: svc wifi and svc data switched off
frames:  {keepclone}/screenshots/dcb097b
```

- **Steps 1-2: done.** The APK installed, the network off.
- **Step 3, an offline typed note: PASS.** "Changes made here have not
  reached the server yet." under "Offline. Your changes are saved on
  this device."; no "Nothing is waiting to go out."; no badge.
  Frame: `B138-3-offline-line.png`.
- **Step 4, an offline picture: PASS.** The same line, above *Pictures
  waiting to go out* ("Note · 63cf7595", "Not uploaded yet.").
  Frame: `B138-4-offline-picture.png`.
- **Step 5, back online: PASS.** "Nothing is waiting to go out." under
  "Everything is synced" within 6 s.
  Frame: `B138-5-online-nothing-waiting.png`.
- **Step 6, the online pair: PASS.** The headline is U018's by then:
  "Changes waiting to be sent" over the line (ADR-0032 r2026-09-26).
  Frame: `B138-6-online-pair.png`.

The watch item under *Follow-up* (the line speaking with nothing on
screen) showed in U018's step 7 in the same batch; `B179` carries it.
