# Result — T085

Executed under a lead. The lead's brief took over: the status changes
(`roady task start` and `roady task review` were not run), the commit
in keepclone (made on the task branch, with the lead's permission),
step 4's device (no phone; the emulator's figures from the first round
are in the log and do not count under V4), and V2's rule, which the
lead overrode on 2026-10-10 (plan, V2 row).

- 2026-10-10 executor: round 3, the term accepted and recorded. Tip
  `17dc452d` on main `b5758e1d` (the lead's rebase of `c6cbddd1` from
  `b47e736e`, no conflict; the suites were run again at `17dc452d`).

## Commit

```text
test(core): measure the row's write as a note's history grows

Every keystroke writes the whole note. On a note whose history was
trimmed, Loro re-encodes every change since the trim on each write,
and nothing measured that past one session. The new arm types the
same session over rows holding 0, 1,600 and 20,000 changes: a trimmed
note's write grows with every change held, while a full note's stays
under 0.4 ms.

How much a change costs follows how it was typed: at 20,000 held, on
the host, about 4.5 ms for words of 1 character typed and deleted,
2.1 ms for 8 and 1.7 ms for 40. A person's typing is not ours to pick,
so the longest history is typed three ways and the worst is reported,
each row read as the median of its three largest windows so that one
slowed window does not decide it.

storage.md records the cost as accepted: the editor never waits for
the save, and the worst figure is far under the 50 ms a keystroke's
answer is held to. A list typed into heavily is left to U017.

It also shows a note a second device receives is stored trimmed only
when its history reaches past the ninety-day horizon. B109's split
now holds the kept copy opened for editing, as merge_edit does.

Closes T085
```

Committed on `test/T085-stop-keystroke-save-cost-growing` as
`17dc452d`, on main `b5758e1d` (rebased from `c6cbddd1` on `b47e736e`).

## Summary

No production code changed. One new ignored measurement in
`keystroke_over_a_session.rs` times the row's export per keystroke over
the same 1,650-keystroke session after a history held, fresh and
shallow, with the kept copy in the form merge_edit holds it. The
histories are words typed and deleted again: 8 characters long at 0,
1,600 and 20,000 changes held, and 1 and 40 long at 20,000 (V8). Each
row prints its figure, the median of its three largest 50-keystroke
windows, and each start prints the worst figure at 20,000. It also
checks whether a second device stores a received note shallow.

What it found, on the host in release (median of 20 runs):

```yaml
fresh row:   does not grow with the history held: 288-416 us at
             20,000 held, whatever the word length.
shallow row: grows with every change held since the trim, 0.08 to
             0.22 us a change by word length. At 20,000 held: 4,477 us
             (words of 1), 2,078 (8), 1,670 (40).
received:    stored shallow only when the note has history older than
             ninety days; a younger note arrives whole (M5 broke as
             the plan stated it).
```

The term is accepted against the 50 ms bar a keystroke's answer is
held to (V2 as the lead overrode it), and `storage.md` records why,
with the figures, the ninety-day cap and the heavy list left to
`U017`. `U017`'s description now carries the save's rate, so its phone
measurement takes the save beside the reopen.

## Acceptance Criteria

1. **Measured on host and arm64 phone, fresh and shallow, editing
   form, at 0, 1,600, 20,000; figures in the log** — passes as the
   lead's V2 and V4 rows now read it: the host figures are in the log
   ("Host, release" and "Review round 1, executor"), the emulator's
   are there labelled as not counting, and the phone run is a
   confirmation of an accepted term, not a gate (Device check below).
   Can fail: the test does not exist on the base; its M3 asserts fail
   if a row is not in the form its start claims (the reviewer broke it
   by hand and saw it fail).
2. **storage.md says why the term stands, with those figures** —
   passes: `core/doc/architecture/storage.md`, "A trimmed note's save
   grows with the changes it holds, and that is accepted", after "What
   a keystroke waits for", with a `trap:` block. Can fail: the heading
   is not on the base; `cairn context
   core/crates/keepclone-sync/src/engine.rs` lists it on the branch and
   not on `b47e736e`.
3. **A change to what a row holds is argued against ADR-0040 and
   ADR-0016 and made only on the maintainer's word** — holds: no
   change to what a row holds; `git diff b47e736e --stat` names the
   test file, `doc/toolbox.md`, `storage.md` and `application-api.md`.
   No ADR edited. H1 (RFC017) was withdrawn.
4. **The core gate is clean** — fmt, clippy and `cargo test` at
   `1a4ab937` (see Tests). This round changed docs only; the reviewer
   runs the suites on `c6cbddd1`.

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
core/doc/architecture/storage.md:
  the new heading: what the trimmed save costs, why it is accepted,
  where it stops growing, and the heavy list left to U017
core/doc/architecture/application-api.md:
  "what still grows" points to the new heading for a trimmed note
```

The three guards, the reopened-session arms and T055's arm are
unchanged.

## Tests

At `1a4ab937` (round 2; this round's rebase onto `b47e736e` and its
changes touch no code):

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

At `c6cbddd1`: `cairn arch check` gives no findings, and `cairn context
core/crates/keepclone-sync/src/engine.rs` lists the new trap. Nothing
built or run.

## Documentation

- `core/doc/architecture/storage.md`: the accepted term (V5).
- `core/doc/architecture/application-api.md`: its one-session slope
  line points to the new heading.
- `doc/toolbox.md`: the keystroke row's description names the new
  measurement, its word lengths, its figure and its run time.
- Store: `U017`'s `10-description.md` gains a paragraph with the save's
  rate and figures (its meta and plan untouched).

## Device check

The phone run confirms the accepted term; it decides nothing in this
task. Setup is `doc/toolbox.md`'s phone row (the
`cargo ndk -t arm64-v8a test ... --no-run` row): `ANDROID_NDK_HOME` set
to the NDK `flutter.ndkVersion` names, and the phone's serial from
`adb devices`. Run from the repository root:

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

What to read off:

1. "A note a second device first received is stored shallow: false
   when younger than the horizon, true when older". Any other answer
   fails the test.
2. Under "The row's export over a session, shallow=true", the last
   line, "worst at 20000 held, shallow=true: X us, words of N": the
   worst of the three word lengths, each the median of its row's three
   largest 50-keystroke windows (the "median of 3 largest" line under
   each "held 20000, word N" row). Not the single largest cell.
3. The same line for shallow=false: the fresh row's worst.

Put the phone's model and those figures into `storage.md`'s table
beside the host's. X far under 50 ms confirms the heading. X at or near
50 ms contradicts it: that goes to the lead, not into the doc.

## Follow-up

- The phone confirmation above.
- `U017` judges the heavy case: by the rate, `B224`'s list (about
  180,000 changes held) costs 14 to 40 ms on the host, more on a
  phone, which is where the 50 ms bar could be reached.

## Noticed

- The fresh row's export drops at 1,600 held, N=1,600 (382 to 159 µs
  on the host, 549 to 243 on the emulator): a change-store block
  flushed, as the plan's reading of Loro predicts. Not investigated.
- The plan's H1 option (a) names migration 0011, but
  `keepclone-storage`'s `migrations.rs` already has a step 0011; a
  journal, if `U017` ever chooses one, takes the next free number.
