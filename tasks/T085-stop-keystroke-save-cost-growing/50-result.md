# Result — T085

Executed under a lead. The lead's brief took over: the status changes
(`roady task start` and `roady task review` were not run), the commit
in keepclone (made on the task branch, with the lead's permission),
and step 4's device (no phone today; the emulator's figures are
recorded and do not count under V4).

## Commit

```text
test(core): measure the row's write as a note's history grows

Every keystroke writes the whole note. On a note whose history was
trimmed, Loro re-encodes every change since the trim on each write,
and nothing measured that past one session. The new arm types the
same session over rows holding 0, 1,600 and 20,000 changes: a trimmed
note's write grows by about 0.1 us per change held, 2.1-2.4 ms at
20,000 on the host, while a full note's stays at a few hundred us.

It also shows a note a second device receives is stored trimmed only
when its history reaches past the ninety-day horizon. B109's split
now holds the kept copy opened for editing, as merge_edit does.

Closes T085
```

Committed on `test/T085-stop-keystroke-save-cost-growing` as
`4f8f98aa`, on base `6f0ea8a6`.

## Summary

Measurement only; no production code changed. One new ignored
measurement in `keystroke_over_a_session.rs` times the row's export per
keystroke over the same 1,650-keystroke session after 0, 1,600 and
20,000 changes held, fresh and shallow, with the kept copy in the form
merge_edit holds it. It also checks whether a second device stores a
received note shallow.

What it found, on the host in release:

```yaml
fresh row:   does not grow with the history held. 72-223 us over a
             session at 0 held, 184-362 us at 20,000.
shallow row: grows with every change held since the trim, about
             0.1 us a change. 2,106-2,355 us over a session at
             20,000 held; over V2's 2 ms on the host already.
received:    stored shallow only when the note has history older than
             ninety days; a younger note arrives whole (M5 broke as
             the plan stated it).
```

The rule V2 reads a phone, and no phone was attached. The task stops
before step 4 on a phone; `storage.md` is not touched, and H1 is not
opened. The lead decides whether the phone walk stays in this task or
goes to a follow-up.

## Acceptance Criteria

1. **Measured on host and arm64 phone, fresh and shallow, editing
   form, at 0, 1,600, 20,000; figures in the log** — host: done (log,
   "Host, release"). Phone: **open**. Only the emulator ran (log,
   "Emulator", marked as not counting under V4). Can fail: the test
   does not exist on the base; its M3 asserts fail if a row is not in
   the form its start claims.
2. **storage.md says why the term stands, or a shape brings both
   slopes to 0.02 µs/ks** — **open.** Neither is done. The host
   already puts the shallow cell at 20,000 over 2 ms, which points to
   the stop branch and H1; the phone decides (log, "Where the task
   stops").
3. **A change to what a row holds is argued against ADR-0040 and
   ADR-0016 and made only on the maintainer's word** — holds: no
   change to what a row holds; `git diff 6f0ea8a6 --stat` names only
   the test file and `doc/toolbox.md`. No ADR edited.
4. **The core gate is clean** — fmt, clippy and `cargo test` (see
   Tests).

## Changes

```yaml
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  - what_the_rows_export_costs_as_the_history_held_grows (ignored):
    the export arm per start, and M5 for a young and an old note
  - loro_row: the 200-line note's stored row; loro_note now opens it
  - row_is_shallow: stored_is_shallow's read, for any database file
  - loro_arm (V7): the kept copy opened for editing
  - the file's opening comment lists the new measurement
doc/toolbox.md:
  the keystroke row says twelve measurements and names the new one
```

The three guards and the reopened-session arms are unchanged.

## Tests

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test --no-fail-fast:                1,777 passed, 0 failed,
                                          59 ignored, 101 suites
keystroke row, release, host:             15 passed, 193 s (all arms)
new arm alone, release, host:             run twice, same shape
new arm, release, emulator-5554:          1 passed, 99 s
T115 grep gate (three awk lines):         prints nothing
```

The new measurement asserts M3 and M5 and prints the rest. M5's two
devices take random ids and keys, so the measurement ran 20 times on
the host in release: 20 passed.

## Documentation

- `doc/toolbox.md`: the keystroke row's description names the new
  measurement and how long its arrangement takes.
- Left alone: `core/doc/architecture/storage.md` (the heading is the
  accept branch's, and the rule is not applied yet);
  `application-api.md`'s "what still grows ... 0.11-0.16 us a
  keystroke", which is still true of one session and says nothing of
  the history held. Whichever branch the phone picks fixes that line
  with the figures.

## Device check

The phone step, for whoever holds an arm64 phone (the S23):

```sh
cd core && cargo ndk -t arm64-v8a test --release -p keepclone-core \
    --test keystroke_over_a_session --no-run
ls -t target/aarch64-linux-android/release/deps/keystroke_over_a_session-*
adb -s <serial> push \
    target/aarch64-linux-android/release/deps/keystroke_over_a_session-<hash> \
    /data/local/tmp/keystroke_over_a_session
adb -s <serial> shell chmod 755 /data/local/tmp/keystroke_over_a_session
adb -s <serial> shell env TMPDIR=/data/local/tmp \
    /data/local/tmp/keystroke_over_a_session \
    what_the_rows_export_costs_as_the_history_held_grows \
    --ignored --exact --nocapture --test-threads=1
adb -s <serial> shell rm /data/local/tmp/keystroke_over_a_session
```

`ANDROID_NDK_HOME` set to the NDK `flutter.ndkVersion` names, as the
toolbox row says. Expect a few minutes: the emulator took 99 s, 70 s
of it arranging the shallow 20,000.

What to read off:

```yaml
the line: "A note a second device first received is stored shallow:
          false when younger than the horizon, true when older"
the table "The row's export over a session, shallow=true":
  the "held 20000" row: its largest cell is V2's figure
  over 2,600 us:           stop branch, H1 to the maintainer
  1,400-2,600 us (±30%):   stop branch, a close call, the maintainer
                           decides
  at most 1,400 us:        accept; storage.md's heading with both
                           machines' figures
the table "shallow=false", "held 20000": for the doc; the fresh path
  does not grow with the history held on the host
the phone's model: adb -s <serial> shell getprop ro.product.model
```

The figures go into `40-log.md` beside the host's; then steps 5-7.

## Follow-up

- The phone walk above (steps 4-6), if the lead moves it out of this
  task.
- If the phone says stop: H1, with M5's correction. The trimmed path
  is a note's with history older than ninety days, on every device,
  and not every note a second phone received. H1's "What the user
  sees" says "on a second phone (every note there came from the
  server)", which is wrong for notes younger than the horizon.
- `U017` (reopen grows with history) and this term are both about
  shallow rows holding up to ninety days of changes; the figures here
  are its input too.

## Noticed

- The fresh row's export drops at 1,600 held, N=1,600 (382 to 159 µs
  on the host, 549 to 243 on the emulator): a change-store block
  flushed, as the plan's reading of Loro predicts. Not investigated.
- H1's option (a) names migration 0011, but `keepclone-storage`'s
  `migrations.rs` already has a step 0011; the journal would take the
  next free number.
