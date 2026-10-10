- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V7 are the lead's defaults, not reviewed. The phone run (V4) needs the maintainer's word for the S23 that day; until then the task is not launched. H1 becomes an RFC only if the phone figure is over V2's 2 ms.

## Execution, 2026-10-10 (executor under the lead)

Base `6f0ea8a6`, branch `test/T085-stop-keystroke-save-cost-growing`.
The lead's brief: no phone today; steps 1-3 in full, step 4 on the
emulator `emulator-5554` with figures that do not count under V4; no
`storage.md` heading; the phone step goes in `50-result.md`.

### Assumptions (plan, Definition of done)

```yaml
merge_edit writes to_local() per applying keystroke:
  held. Now engine.rs:1491 (the plan's :1258); the kept copy is put in
  the editing form at :1488-1490 (Kept::held_as, :358).
to_local is export_local is ExportMode::Snapshot:
  held. records.rs:55, loro/document.rs:781-784 and :122-124.
loro pinned at 1.16.0: held (Cargo.lock).
the test file's names:
  held. loro_note, loro_arm, Start, is_shallow, stored_is_shallow,
  START_SECONDS, MARKS, STROKES; where_the_store_spends_... runs
  loro_arm for both starts.
no page but doc/toolbox.md names that test or its table:
  held for this test and its table. document.md and application-api.md
  name the file for other measurements. application-api.md:1762 quotes
  this split's slope ("the store's whole-snapshot export, 0.11-0.16 us
  a keystroke"); the new run gives 0.09-0.13, inside the ±30% band.
```

### How the measurement reaches a history (M1-M4)

- The history is typed in sessions of 1,600 keystrokes. Each session
  opens both the editor session and the kept copy for editing from the
  row the last session left (M1), and each keystroke goes through
  merge_edit's steps: the op, `export_delta` since the kept copy, one
  `import`, and the row's `export_local`, which merge_edit writes on
  every keystroke and which flushes Loro's change store (M2). Stamps:
  seven keystrokes a second, sessions a day apart.
- The arranged keystrokes type a word of 8 characters and delete it
  again, so the text at 0, 1,600 and 20,000 held is the same and only
  the history differs. The timed session is 1,650 inserts at the same
  caret over each row (M4).
- The rows at 0, 1,600 and 20,000 come from one arrangement per start.
  A session opens from the row alone, so this equals three separate
  arrangements.
- M3 is asserted: the shallow start's row is shallow at each history
  and after the timed session; the fresh start's never is.
- M5 runs inside the same ignored measurement and asserts what was
  found (below). The Boundary says every new arm is ignored, so it is
  not in the plain suite.
- V7 taken: `loro_arm` now takes `kept.for_editing()`. `loro_note` was
  split into `loro_row` (the stored row) and `loro_note`, which the
  reopened-session arms still use unchanged.

### M5 broke as stated

A note a second device first receives is stored shallow **only when the
account's checkpoint of it cut some history**, that is when the note
had changes older than the ninety-day horizon at the checkpoint. A
younger note's checkpoint cuts nowhere (`horizon.rs` `cut_before`
answers empty frontiers, "the whole history") and arrives full. Shown:
`received_is_stored_shallow` gives false for a note written today and
true for one whose writer let 91 days pass before its first pass.

So the trimmed path is a note's with history older than ninety days,
on every device: the writer's after compaction, a receiver's from the
checkpoint. The description's "on a second phone every note pays the
trimmed path" holds only for those notes.

### Host, release (step 3)

Intel i7-9750H, load average 3-8 during the run. The whole row ran,
15 passed in 193 s. The export of the row from the kept copy, median of
50 keystrokes, µs, at session keystroke N:

```text
fresh row                  N=0    N=400    N=800   N=1200   N=1600  slope/ks
  held 0                  71.7     81.9    129.3    179.2    222.6   0.100
  held 1,600             239.1    289.0    329.9    381.8    158.7  -0.017
  held 20,000            184.0    231.9    273.6    318.8    361.5   0.110
  row bytes, 20,000       8518     8631     8642     8647     8651

shallow row
  held 0                  39.2    133.4    182.5    231.8    281.2   0.146
  held 1,600             243.5    294.5    362.7    416.4    462.9   0.140
  held 20,000           2105.8   2161.5   2215.0   2258.8   2355.2   0.149
  row bytes, 20,000       8443     8556     8567     8572     8576
```

A second host run, at a load average of 6-15, gave the same shape
(shallow 20,000: 2103-2411 µs; fresh 20,000: 185-378 µs).
Arranging the 20,000 took 9.4 s fresh and 27.3 s shallow.

B109's split with the kept copy opened for editing (V7), µs:

```text
                       N=0    N=400    N=800   N=1200   N=1600  slope/ks
fresh   export_local  119.8     74.1    119.8    164.9    258.2   0.092
        kept.import    62.4     34.3     35.7     37.0     45.6  -0.008
shallow export_local   40.9    150.4    184.1    235.0    267.2   0.134
        kept.import    35.1     39.5     38.5     38.8     36.7   0.001
```

Reading:

- **Fresh row: the export does not grow with the history held.** It
  grows within a session (0.10-0.11 µs a keystroke) and starts the next
  session from a few hundred µs: 184 µs at 20,000 held is below 239 µs
  at 1,600. The drop at 1,600 held, N=1,600, matches a change-store
  block being flushed, as the plan read in Loro; not investigated.
- **Shallow row: the export grows with every change held since the
  trim**, about 0.1 µs a change: 39, 244 and 2,106 µs at the session's
  start for 0, 1,600 and 20,000 held. The slope within a session is the
  same at every history (0.14-0.15 µs a keystroke), so the two terms
  add.

### Emulator (step 4, figures that do not count under V4)

`emulator-5554`, `sdk_gphone16k_x86_64`, on the same host, load average
about 9.5. Built with `cargo ndk -t x86_64`, run over `adb` as the
toolbox's phone row says. µs:

```text
fresh row                  N=0    N=400    N=800   N=1200   N=1600  slope/ks
  held 0                 121.0    127.0    184.6    237.5    289.9   0.112
  held 1,600             301.3    372.0    457.2    548.7    243.1   0.015
  held 20,000            376.8    445.6    541.0    516.6    659.8   0.159
shallow row
  held 0                  73.5    213.6    319.3    345.6    417.4   0.205
  held 1,600             371.6    510.3    597.4    663.8    731.1   0.218
  held 20,000           3722.8   3800.2   7005.7   4740.9   4284.9   0.516
```

The 7,005.7 cell is one noisy window (its p10 is 4,542). Arranging the
20,000 took 13.0 s fresh and 70.1 s shallow. M5 gave the same answer.

### Where the task stops

Step 4 on a phone is not done: no phone was attached. Steps 5 and 6
wait for it, as the lead's brief says. `storage.md` is not touched.

For the lead: on the host, the largest shallow cell at 20,000 held is
2,355 µs, over V2's 2 ms; the emulator's is 3.7-4.7 ms. V2 reads the
phone. The plan's Risks send a phone cell within ±30% of 2 ms
(1.4-2.6 ms) to the stop branch, so accepting needs the phone at most
1.4 ms, at least 1.5 times as fast as this host's core on this work.
That is not decided here.
- 2026-10-10 lead: executor hand-back at 4f8f98aa, stopped before checklist step 4 (no phone connected this session; emulator figure recorded, does not count under V4). Executor words: "V2 is not decided, but it leans to stop ... accepting needs the phone at or under 1.4 ms". No RFC yet: the plan opens H1 only if V2 says stop, and the phone has not run. The landed arms go to review now; the task holds at review for the phone step in 50-result.md "## Device check". The maintainer said on 2026-10-10 that the S23 is not connected this session and a task waiting on a phone walk holds or gets a task of its own.

## Review round 1, 2026-10-10 (reviewer under the lead)

Reviewed the landed part at `4f8f98aa` (base `6f0ea8a6`) in a separate
checkout: criteria 3 and 4 in full, criterion 1's host half. Criterion 2
and the phone are out of scope; V2 not applied, H1 not opened.

```yaml
criteria:
  - criterion: 1, host half - measured in release, fresh and shallow,
      kept copy opened for editing, at 0, 1,600 and 20,000 held
    shown: yes
    by: own run, i7 host, load average 4.5. Shallow, held 20000:
      2143.4 2262.3 2185.5 2229.9 2287.6 us (N=0..1600); held 1600:
      248-465; held 0: 41-288. Fresh, held 20000: 192-397; held 1600:
      259-405 then 174 at N=1600. Same decisions as the log - the
      shallow row grows with the history held and its 20,000 cell is
      over 2 ms on the host; the fresh row does not grow past 1,600
      held.
  - criterion: 3, no change to what a row holds without the
      maintainer's word
    shown: yes
    by: git diff 6f0ea8a6 4f8f98aa --stat names only the test file and
      doc/toolbox.md; no ADR, no production file.
  - criterion: 4, core gate clean
    shown: yes
    by: cargo fmt --check exit 0; cargo clippy --all-targets -D warnings
      exit 0; cargo test --no-fail-fast 1,777 passed, 0 failed, 59
      ignored, 101 suites; T115's three awk lines print nothing.
```

What the arm measures, read in the code:

- It times `export_local` of the kept copy alone, per keystroke. The
  kept copy and the editor session are opened from the row with
  `from_local` then `for_editing` at each session's start, as
  `merge_edit` takes it in (`engine.rs:1488-1491`, `Kept::held_as`).
- M3 asserts the form at each history and after the timed session.
  Broken by hand (shallow start left uncompacted): fails with "the row
  at 0 held, left: false, right: true".
- M5 as found by the executor is right. A pass seals
  `export_checkpoint_at(self.horizon)` (`seal.rs:318`), and
  `horizon.rs:10-12` answers an empty cut, "the whole history", for a
  note with nothing older than the horizon. `export_checkpoint` (cut at
  the tip), which the description cites, is used by tests and
  `fork.rs` only. Broken by hand (seal cut at the tip): the test prints
  "true when younger" and fails on `!young && old`.
- The shallow arm stands for both cases the task is about: a note
  compacted on its writer, and an old note a second phone received.
  Both are a trimmed root plus the changes since it, and the arm's kept
  copy takes those changes in one import, as a received checkpoint does.
- V7: `loro_arm` measures what its comment says; my run gives the
  split's export slope 0.067 (fresh) and 0.147 (shallow) us a keystroke.
- Deterministic apart from M5's random ids: fixed peer and stamps. The
  arm cannot fail on the timing (it prints, as the file's measurements
  do); it fails on a row in the wrong form, a keystroke that imports
  nothing, a session not ending at its caret, and M5.
- No history narration in the diff.

Findings:

1. Medium. The shallow 20,000 figure depends on how the arranged
   history's edits group, by a factor near 2.7, across the 2 ms line.
   Own probe, `WORD` changed by hand and restored, shallow held 20000,
   us: `WORD = 1` 4157.7 4002.1 4105.8 4529.2 4528.3; `WORD = 8` (as
   landed) 2143-2288; `WORD = 40` 1519.0 1565.4 1613.2 1657.6 1711.2.
   The log names the pattern but not this dependency. The result's
   "Device check" reads V2 off one pattern's figure, and "about 0.1 us
   a change" (log, result, commit body) holds for 8-character runs only.
2. Low. The Device check takes "its largest cell" as V2's figure; one
   noisy 50-keystroke window can decide it (the emulator's 7,005.7 us
   cell beside a p10 of 4,542). It does not say what to do with an
   outlier.

Signal: whether the phone figure accepts or stops depends on an editing
pattern nobody chose; on the host the same 20,000 changes cost 1.5 to
4.5 ms. Someone who answers for the product should say which pattern V2
reads (one, or the worst of several) before the phone walk.

Exit: accept and signal. The landed part holds criteria 3, 4 and 1's
host half; findings 1 and 2 bear on how the phone figure is read.
- 2026-10-10 lead: review round 1 at 4f8f98aa, exit accept for the landed part and signal, 2 findings (medium: the trimmed cell at 20,000 held is 1.5 to 4.5 ms on the host depending on the word length the arm types, 1, 8 or 40 characters, and the rule reads only the landed 8; low: the largest 50-keystroke window can be one outlier). Reviewer words: "Someone who answers for the product should say which pattern the rule reads (one pattern, or the worst of several) before the phone run." Lead decision, no RFC: which pattern a person types is not the product's choice, so a limit that holds for one pattern only is not a limit. New veto row V8: the arm types 1-, 8- and 40-character words as three starts at 20,000 held, and V2's rule reads the worst of the three cells, each cell the median of its three largest 50-keystroke windows (finding 2). Open to veto; if V2 then says stop, H1 goes to the maintainer as an RFC with all three figures, as the plan says. The reviewer ran its own probes and gates in slot agent3.

## Review round 1, executor, 2026-10-10

New tip `1a4ab937` on main `7d715283` (rebased; the round's change is
amended into the one commit, which carries `Closes T085`). V8 is added
to the plan's veto table as the lead wrote it.

```yaml
finding 1 (word length):
  done. ARRANGED types words of 8 for 0, 1,600 and 20,000 held, and
  words of 1 and 40 for 20,000 held, each arranged from scratch. The
  arm prints the worst figure at 20,000 per start. Correction to this
  log's "about 0.1 µs a change" (Host, release, Reading): that holds
  for words of 8 only; over the three lengths it is 0.08 to 0.22 µs a
  change held.
finding 2 (one window decides):
  done. Each row prints its figure, the median of its three largest
  50-keystroke windows (of five, so the second largest). The Device
  check reads that figure.
rebase:
  T055 added what_the_end_of_a_pass_adds_to_a_keystroke. The conflict
  was in the file's opening comment; resolved keeping both lines. The
  toolbox row says thirteen measurements; both tasks' arms are kept.
```

Interpretation taken: the three word lengths at 20,000 held are
arranged for both the fresh and the shallow start; V2 reads the
shallow one.

Host, release, i7-9750H. Each row's figure at 20,000 held, µs, over
the 20 runs of the new test (run for M5's random ids; load average
3.4 to 6.7 over the hour):

```text
                     median    min      max
shallow, words of 1   4,477   4,152   12,991
shallow, words of 8   2,078   2,020    4,574
shallow, words of 40  1,670   1,548    4,624
fresh, words of 1       372     339      408
fresh, words of 8       322     288      362
fresh, words of 40      345     322      416
```

The maxima are single runs well off the rest (words of 1: four runs
at 8.7-13.0 ms, the other sixteen at 4.2-6.0 ms); their cause is not
shown. A single run at load 3.4 gave 4,780, 2,277 and 1,580 for 1, 8
and 40; the whole row's run gave 4,272, 2,225 and 3,682 (that run's
words-of-40 windows ran from 2,662 to 4,233). Arranging the shallow
histories took 28-31 s (8), 49-51 s (1) and 21-29 s (40); the new
test takes about 3 minutes.

V2's figure on the host is now the words-of-1 row, about 4.5 ms: 2.2
times the 2 ms line. To accept, a phone would have to give at most
1.4 ms (the Risks' ±30% band), about 3.2 times as fast as this host
on this work. Not decided here.

Checks: fmt clean; clippy clean; `cargo test --no-fail-fast` 1,777
passed, 0 failed, 60 ignored, 101 suites; the whole keystroke row 16
passed in 351 s; the new test 20 of 20 passed; T115's three awk lines
print nothing. The emulator was not used this round.
- 2026-10-10 lead: executor round 2 at 1a4ab937 (V8 built, rebased onto 7d715283). Executor words: "V2 reads words of 1, about 4.5 ms on the host ... To accept, a phone would need at most 1.4 ms, about 3.2 times as fast as this host." Lead: no phone is, so V2 says stop without the phone run, and H1 goes to the maintainer as RFC017, which blocks T085. The task holds at review until the answer; the phone commands stay in 50-result.md for whoever wants the figure.
- 2026-10-10 reviewer, review round 2 at `1a4ab937` (on `7d715283`): exit accept. V8 is built as written: `ARRANGED` types words of 8 at 0, 1,600 and 20,000 held and words of 1 and 40 at 20,000; `figure_of` takes the second largest of five window medians, which is the median of the three largest; the arm prints each start's worst at 20,000. The rebase is right: `git diff 7d715283..1a4ab937` touches none of T055's lines, `what_the_end_of_a_pass_adds_to_a_keystroke` is kept, and "Thirteen measurements" matches the file (16 tests, of which 3 are guards). Own run, host, load average 2-5, shallow at 20,000, median of 3 largest: words of 1 4,233.9 µs > words of 8 2,101.3 > words of 40 1,643.4; worst 4,233.9 µs, over 2 ms. Fresh worst 352.6. M5: false when younger, true when older. Gates: fmt and clippy exit 0; `cargo test --no-fail-fast` 1,777 passed, 0 failed, 60 ignored, 101 suites; T115's three awk lines print nothing. A maintainer can run the Device check from it and the toolbox's phone row alone: setup, commands, which line to read and the V2 table with the ±30% band are all there.
- 2026-10-10 lead: review round 2 at 1a4ab937, exit accept, 0 findings; the reviewer re-ran the arm and the gates in slot agent3. T085 holds at review: RFC017 blocks it. Slot agent3 is given to B047 meanwhile; the branch stays at 1a4ab937 and is rebased when the answer comes.
- 2026-10-10 lead: RFC017 withdrawn after both agent reviews ended in questions (user: the editor never waits for the save and storage.md already records 13 ms as not felt, so no figure shows b is felt; engineering: a journal does not shorten opening, so "one decision covers U017" was not grounded). Lead decision, open to veto: V2 is overridden; the bar is the written one for a keystroke's answer, 50 ms (storage.md after T055), and the worst cell, 4.5 ms host and 4.7 ms emulator, is under it by an order of magnitude, so the term is accepted and recorded (V5) and the phone step is a confirmation, not a gate. The storage question stays with U017, which gains the save cost's rate so the heaviest notes are judged there with phone figures. Executor round 3 runs in a plain worktree on the branch (docs and rebase only); the reviewer runs the suites in a slot.
- 2026-10-10 executor, round 3 at `c6cbddd1` (rebased onto `b47e736e` without conflict, docs folded into the one commit with `Closes T085`): V2 and V4 rows updated in `30-plan.md`; `storage.md` gains "A trimmed note's save grows with the changes it holds, and that is accepted" after "What a keystroke waits for", its `trap:` binding `engine.rs`, `loro/document.rs` and the test file (`cairn context core/crates/keepclone-sync/src/engine.rs` lists it; `cairn arch check`: no findings); `application-api.md`'s "what still grows" line points to it (it named the one-session slope only); U017's description gains the save's rate and figures. Nothing built or run this round.
- 2026-10-10 reviewer, review round 3 at `17dc452d` (on `b5758e1d`): exit accept. storage.md's new heading matches the log: 4.5, 2.1 and 1.7 ms trimmed at 20,000 held, at most 0.4 ms never trimmed, 0.08-0.22 µs a change, and the emulator's 4.7 ms (words of 8, the median of its three largest windows from round 1) marked as not a phone figure. It states the 50 ms bar and why (the editor does not wait for the save; 13 ms already recorded as not felt). The plateau at the trim holds (`compact.rs`: every pass compacts at the horizon a note that is not open). The B224 extrapolation is right (2,000 a day × 90 = 180,000; × 0.08-0.22 µs = 14-40 ms) and is marked as not measured and left to U017. `cairn context` lists the trap for engine.rs, loro/document.rs and the test file. The added doc lines narrate no history. Plan rows V2 and V4 say what the lead's line says. 50-result.md: criteria 1 and 2 pass with evidence, and the Device check confirms rather than decides. Criterion 1's phone half passes only under the lead's V4 change (open to veto); the criterion's text in 10-description.md still names a phone. Low: 50-result.md still names tip `c6cbddd1` on `b47e736e` (lines 10-11, 43-44, 102, 145-147), not `17dc452d` on `b5758e1d`. Gates at `17dc452d`: fmt and clippy exit 0; `cargo test --no-fail-fast` 1,793 passed, 0 failed, 60 ignored, 101 suites (B047 adds tests); T115's three awk lines print nothing; `cairn arch check` "No findings".
- 2026-10-10 lead: review round 3 at 17dc452d (the lead's rebase onto b5758e1d, no conflict, suites run again by the reviewer), exit accept, 1 low (the result named the old tip; fixed by the lead, a store text edit). The description's goal names V4's change. No RFC.
