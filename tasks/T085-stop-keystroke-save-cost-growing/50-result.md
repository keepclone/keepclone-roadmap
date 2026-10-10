# Result — T085

Executed under a lead. The lead's brief took over: the status changes
(`roady task start` and `roady task review` were not run), the commit
in keepclone (made on the task branch, with the lead's permission),
and step 4's device (no phone; the emulator's figures from the first
round are in the log and do not count under V4).

- 2026-10-10 executor: review round 1 answered (V8). Tip `1a4ab937` on
  main `7d715283`.

## Commit

```text
test(core): measure the row's write as a note's history grows

Every keystroke writes the whole note. On a note whose history was
trimmed, Loro re-encodes every change since the trim on each write,
and nothing measured that past one session. The new arm types the
same session over rows holding 0, 1,600 and 20,000 changes: a trimmed
note's write grows with every change held, while a full note's stays
at a few hundred us.

How much a change costs follows how it was typed: at 20,000 held, on
the host, about 4.5 ms for words of 1 character typed and deleted,
2.1 ms for 8 and 1.7 ms for 40. A person's typing is not ours to pick,
so the longest history is typed three ways and the worst is reported,
each row read as the median of its three largest windows so that one
slowed window does not decide it.

It also shows a note a second device receives is stored trimmed only
when its history reaches past the ninety-day horizon. B109's split
now holds the kept copy opened for editing, as merge_edit does.

Closes T085
```

Committed on `test/T085-stop-keystroke-save-cost-growing` as
`1a4ab937`, on main `7d715283`.

## Summary

Measurement only; no production code changed. One new ignored
measurement in `keystroke_over_a_session.rs` times the row's export per
keystroke over the same 1,650-keystroke session after a history held,
fresh and shallow, with the kept copy in the form merge_edit holds it.
The histories are words typed and deleted again: 8 characters long at
0, 1,600 and 20,000 changes held, and 1 and 40 long at 20,000 (V8).
Each row prints its figure, the median of its three largest
50-keystroke windows, and each start prints the worst figure at
20,000. It also checks whether a second device stores a received note
shallow.

What it found, on the host in release (median of 20 runs):

```yaml
fresh row:   does not grow with the history held: 288-416 us at
             20,000 held, whatever the word length.
shallow row: grows with every change held since the trim, 0.08 to
             0.22 us a change by word length. At 20,000 held: 4,477 us
             (words of 1), 2,078 (8), 1,670 (40); V2's figure is the
             first, 2.2 times the 2 ms line.
received:    stored shallow only when the note has history older than
             ninety days; a younger note arrives whole (M5 broke as
             the plan stated it).
```

V2 reads a phone, and no phone was attached. The task stops before
step 4 on a phone; `storage.md` is not touched, and H1 is not opened.
To accept, the phone would need a figure of at most 1.4 ms, about 3.2
times as fast as this host on this work.

## Acceptance Criteria

1. **Measured on host and arm64 phone, fresh and shallow, editing
   form, at 0, 1,600, 20,000; figures in the log** — host: done (log,
   "Host, release" and "Review round 1, executor"). Phone: **open**.
   Can fail: the test does not exist on the base; its M3 asserts fail
   if a row is not in the form its start claims (the reviewer broke it
   by hand and saw it fail).
2. **storage.md says why the term stands, or a shape brings both
   slopes to 0.02 µs/ks** — **open.** Neither is done. The host puts
   V2's figure at about 4.5 ms; the phone, or the lead, decides.
3. **A change to what a row holds is argued against ADR-0040 and
   ADR-0016 and made only on the maintainer's word** — holds: no
   change to what a row holds; `git diff 7d715283 --stat` names only
   the test file and `doc/toolbox.md`. No ADR edited.
4. **The core gate is clean** — fmt, clippy and `cargo test` (see
   Tests).

## Changes

```yaml
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  - what_the_rows_export_costs_as_the_history_held_grows (ignored):
    the export arm per start over the histories in ARRANGED, each
    row's figure (figure_of) and the worst at 20,000; M5 for a young
    and an old note
  - loro_row: the 200-line note's stored row; loro_note now opens it
  - row_is_shallow: stored_is_shallow's read, for any database file
  - loro_arm (V7): the kept copy opened for editing
  - the file's opening comment lists the new measurement
doc/toolbox.md:
  the keystroke row says thirteen measurements and describes the new
  one, its word lengths and its figure
```

The three guards, the reopened-session arms and T055's arm are
unchanged.

## Tests

```yaml
cargo fmt --check:                        clean
cargo clippy --all-targets -D warnings:   clean
cargo test --no-fail-fast:                1,777 passed, 0 failed,
                                          60 ignored, 101 suites
keystroke row, release, host:             16 passed, 351 s (all arms)
new test, release, host:                  20 of 20 passed (M5's
                                          random ids), figures in log
T115 grep gate (three awk lines):         prints nothing
```

The new measurement asserts M3 and M5 and prints the rest.

## Documentation

- `doc/toolbox.md`: the keystroke row's description names the new
  measurement, its word lengths, its figure and its run time.
- Left alone: `core/doc/architecture/storage.md` (the heading is the
  accept branch's, and the rule is not applied yet);
  `application-api.md`'s "what still grows ... 0.11-0.16 us a
  keystroke", which is still true of one session and says nothing of
  the history held. Whichever branch the phone picks fixes that line
  with the figures.

## Device check

The phone step, with `doc/toolbox.md`'s phone row (the
`cargo ndk -t arm64-v8a test ... --no-run` row) for its setup:
`ANDROID_NDK_HOME` set to the NDK `flutter.ndkVersion` names, and the
phone's serial from `adb devices`. Run from the repository root:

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
adb -s <serial> shell getprop ro.product.model
adb -s <serial> shell rm /data/local/tmp/keystroke_over_a_session
```

`<hash>` is the newest file `ls -t` lists without `.d`. The run takes
about 3 minutes on the host; expect more on a phone. It must end in
`test result: ok. 1 passed`.

What to read off, in this order:

1. The line "A note a second device first received is stored shallow:
   false when younger than the horizon, true when older". Any other
   answer fails the test.
2. Under "The row's export over a session, shallow=true", the last
   line: "worst at 20000 held, shallow=true: X us, words of N". X is
   V2's figure (V8): the worst of the three word lengths, each the
   median of its row's three largest 50-keystroke windows (the line
   "median of 3 largest" under each "held 20000, word N" row). Do not
   read the single largest cell.
3. Apply V2 with the plan's Risks band to X:

   | X | Branch |
   | --- | --- |
   | at most 1,400 µs | accept: `storage.md`'s heading (V5) with the host's and the phone's figures for all three word lengths |
   | 1,400 to 2,600 µs (±30% of 2 ms) | stop, a close call: H1 to the maintainer as an RFC, with the three figures |
   | over 2,600 µs | stop: H1 to the maintainer as an RFC, with the three figures |

4. For the record, the "worst at 20000 held, shallow=false" line: the
   fresh row's figure, which does not grow with the history on the
   host.

Write the phone's model, X with its word length, the three shallow
figures at 20,000 and the fresh worst into `40-log.md` beside the
host's (host, median of 20 runs: 4,477, 2,078 and 1,670 µs for words
of 1, 8 and 40); then steps 5-7 of the plan.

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
