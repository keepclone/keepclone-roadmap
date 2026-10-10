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
