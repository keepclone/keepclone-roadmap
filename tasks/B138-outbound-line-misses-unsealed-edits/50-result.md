# Result — B138

Branch `fix/B138-outbound-line-misses-unsealed-edits`, tip `8d8adf1`,
cut from main at `63f37ef`.

## Commit

Three commits on the branch, the last carrying the footer:

```text
2b0fcd9 test(sync): pin that an edit typed offline is owed but in no row
b461623 fix(sync): say changes wait while an edit typed offline is unsealed
8d8adf1 doc(sync): say why the outbound line reads the flag and not only rows

        Closes B138
```

## Summary

Offline, a pass ends at its pull and seals nothing, so text typed into
a note is in no outbox row and `queued` stays 0. The sync screen's
outbound line read only `queued` (and went silent when a picture was
owed), so it said "Nothing is waiting to go out." over an unsent edit,
or nothing. It now reads `hasUndeliveredWork` after the rows:

```yaml
queued n:                           the count, as before
queued 0, flag set or picture owed: "Changes made here have not reached the server yet."
otherwise:                          "Nothing is waiting to go out."
```

The line is always drawn. B107's V6 (silence when only a picture is
owed) is reversed, as the description's Decisions set out. Badge,
glyph, headline, tooltip and the pictures section are unchanged.

## Changes

```yaml
mobile/lib/sync/sync_words.dart:
  outboundImpact is total (String); reads hasUndeliveredWork or the
  owed-pictures list when no row is queued; doc comment says why rows
  are not enough and why a picture owed makes it speak
mobile/lib/sync/sync_screen.dart:
  _Summary draws the outbound line unconditionally
mobile/test/sync/sync_words_test.dart:
  V6's isNull test replaced by four cases: unsealed edit, picture
  owed, nothing owed, rows counted beside the flag
mobile/test/sync/sync_screen_test.dart:
  group "an edit typed offline, which no pass has sealed yet": the
  sentence shown and "Nothing is waiting" absent; the same above the
  pictures heading with a picture owed; headline unchanged. B107's
  owed-picture card test now also expects the sentence (renamed)
mobile/doc/architecture/sync.md:
  new section "An edit typed offline is in no row" with a trap block
  on sync_words.dart and sync_screen.dart, the rule and its reason;
  the owed-pictures "summary:" rule brought in line
core/crates/keepclone-core/tests/application_sync.rs:
  an_edit_typed_offline_is_in_no_row_and_is_still_owed: open note,
  server unreachable, typed, pass -> Unreachable; queued 0,
  has_undelivered_work true; reachable again, a pass clears it
```

## Tests

- Shell tests red at the base (5 failures, lines in the log), green
  after the fix.
- Mutations: `outboundImpact` on `queued` only fails the same five; the
  flag dropped (pictures kept) fails the two offline-edit tests.
- Gate: `fvm dart format .` 0 changed; `fvm flutter analyze` clean;
  `fvm flutter test` +1530 all passed (base 1524); `cargo fmt --check`
  clean; `cargo clippy -p keepclone-core --all-targets -- -D warnings`
  clean; `cargo test -p keepclone-core --test application_sync` 91
  passed; both greps as expected; `git diff --stat 63f37ef --
  core/crates/*/src` empty.
- Not run on a device: no core library is built in a worktree. Steps
  below for the next APK batch from main.

## Deviations

- The core gate ran scoped (fmt over the workspace; clippy and the test
  on keepclone-core / application_sync only), per the lead, since the
  warm cargo targets were shared with other executors. No core source
  changed, so the rest of the workspace cannot have moved.
- The core baseline ran on the branch, not at the base, for the same
  reason; the test only pins behaviour the base already has.

## Emulator steps (next APK batch from main)

1. Install the APK built from main (no core change: the packed `.so`
   at main serves).
2. `adb shell svc wifi disable` and `adb shell svc data disable`.
3. With no picture owed: create a note, type into it, go back to the
   list, open the sync screen from the app bar — without leaving the
   app (going to the background flushes, which seals the edit into a
   row, and the screen then shows a count instead, which is also
   correct). Expect "Changes made here have not reached the server
   yet." and no "Nothing is waiting to go out."; headline "Offline.
   Your changes are saved on this device."; badge empty. Screenshot.
4. Attach a picture to a note, still offline, and open the sync screen
   again: the same sentence, above *Pictures waiting to go out*.
   Screenshot.
5. Turn the network back on through a small script (the guard refuses
   the word in a command line; a script running `adb shell svc wifi`
   with the re-enabling argument), wait for a pass: the line returns to
   "Nothing is waiting to go out." once the picture has gone up too.

## Documentation

`mobile/doc/architecture/sync.md` as above. ADR-0032 is unchanged: the
badge and headline stay on `queued`, and the line states a fact
without a count, as §7 prefers.

## Follow-up (findings to file)

- Online, idle and healthy, the headline and glyph say "Everything is
  synced" while an unsealed edit waits for the next pass
  (`_healthySentence` reads `queued`), which the core test
  `an_account_with_work_owed_never_says_everything_is_synced` names as
  the thing prevented.
- Offline the badge stays empty while edits are unsealed, where the old
  client showed their count after 5 s; any mark needs a core field for
  unsealed edits and an ADR-0032 revision.
- Not seen here (no device run): a pending blob no note names keeps the
  flag true with no picture card listed; the line would then speak with
  nothing on screen to point at. Watch for it in the device batch.
