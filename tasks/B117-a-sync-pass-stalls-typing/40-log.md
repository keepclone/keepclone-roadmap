# Log

## 2026-09-25 — measurement (preparation, before the plan)

Taken in preparation, to split the tick by stage and to try the plan's
candidate before choosing it. The scaffolding is not in the repository
and was removed: a thread-local probe in `keepclone-document` (a span
timer, and a count of every `LoroDocument::from_local`), spans around
each stage, the candidate behind an environment switch, and an ignored
test `B117-tick.rs` beside `keystroke_over_a_session.rs`.

```yaml
build:  c8c60b3, release, cargo test --release -p keepclone-core
        --test B117-tick -- --ignored --nocapture --test-threads=1
host:   i7-9750H, 12 threads, file-backed SQLite in /tmp. SHARED AND
        LOADED: load average 4-12 during the runs, and two runs had a
        burst that doubled every figure in one arm (N=100 twice, the
        last arm once). The cells below are from runs whose per-note
        decode sat at its quiet 0.10-0.15 ms; read one with a +-30% band.
setup:  B109's: N other notes (titled, closed; 1, 20, 100; one arm of 20
        with 5 carrying a picture), and one 200-line note (~9 KB) opened
        in the notes list, the caret in line 100. A keystroke every
        150 ms of clock: Edit (one character), then Note read. Every
        5 000 ms of clock, as the phone's schedule sends them: SyncPass,
        then TransferPass, then Note read. 1,650 keystrokes, 48 ticks.
        Nothing arrives from the server: every tick pulls nothing, seals
        the open note's owed edit and pushes it.
cells:  median of ticks 1-5 (early) and 44-48 (late, ~1,500 keystrokes
        in); "steady Edit" is every keystroke that is not the first after
        a tick. Decodes are note-row decodes during the command.
```

### What a tick costs, N = 20 (ms, early -> late)

| | today (c8c60b3) | decodes | candidate (below) | decodes |
| --- | --- | --- | --- | --- |
| SyncPass | 15.4-15.9 -> 23.3-23.8 | 43 | 14.0-14.3 flat | 40 |
| . the checkpoint (TRUNCATE) | 7.5-8.2 flat | 0 | 7.5-7.6 flat | 0 |
| . the seal (open note owed) | 0.6-0.7 -> 3.3-3.5 | 1 (open) | 0.33-0.38 | 0 |
| . pull, push, the rest of the engine | 0.4 | 0 | 0.4 | 0 |
| . the refresh of the open note | 0.7-0.8 -> 3.2 | 1 (open) | 0.04-0.06 | 0 |
| . reproject (the notes list) | 3.2-3.5 | 20 | 3.1-3.6 | 20 |
| . restate | 2.4-2.7 -> 5.0-5.1 | 21 | 2.1-2.5 | 20 |
| . . of which not_on_device | 2.3-2.6 -> 4.9-5.0 | 21 | 1.9-2.4 | 20 |
| . . the ledger, owed/too-large probes | 0.1 | 0 | 0.1 | 0 |
| TransferPass | 12.6-13.4 -> 22.7-24.5 | 104 | 4.1-4.9 flat | 40 |
| . free_unnamed walk | 2.2-2.5 -> 4.9-5.9 | 21 | one walk: 1.9-2.3 | 20 |
| . addresses_notes_name walk | 2.3-2.5 -> 4.8-5.3 | 21 | (the same walk) | |
| . addresses_by_note_recency walk | 2.3-2.4 -> 4.9-5.3 | 21 | (the same walk) | |
| . reproject after it | 3.1-3.3 | 20 | skipped: nothing moved | 0 |
| . restate after it | 2.4-2.6 -> 5.0-5.2 | 21 | 2.1-2.4 | 20 |
| first Edit after the tick | 9.9-10.3 -> 12.5-13.3 | 41 | 9.5-10.6 flat | 40 |
| . its write (merge + transaction) | 4.4-4.6 -> 7.2-7.9 | 1 (open) | 3.9-4.4 | 0 |
| steady Edit | 5.6-6.3 flat | 40 | 5.6-6.7 flat | 40 |
| **the stall: pass + transfer + first-Edit excess** | **32 -> 53** | | **22 flat** | |

Pictures (5 of the 20 notes, stored and confirmed) change nothing in
this table: the walks decode the same rows and no picture is owed, so
B107's owed-list walk never runs (it is a third N-walk per restate while
a picture waits to go up; not measured here).

### The other sizes (ms, early -> late)

| | N = 1 today | N = 1 candidate | N = 100 today | N = 100 candidate |
| --- | --- | --- | --- | --- |
| SyncPass | 10.2-10.6 -> 18.3-20.9 | 8.8-9.6 flat | 47-48 -> 47-71 | 40-47 |
| . of which the checkpoint | 7.1-7.5 | 7.2-8.0 | 13-21 | 14-21 |
| TransferPass | 2.3-2.9 -> 13.2-14.1 | 0.45-0.50 | 56-63 (504 decodes) | 19-20 (200) |
| first Edit after the tick | 5.2-5.3 -> 8.1-8.3 | 4.9-5.0 | 28-32 | 28 |
| steady Edit | 1.2-1.6 | 1.2-1.4 | 24-27 (200 decodes) | 24-26 |

### Reading

**Every decode of the open note in a tick comes from one of two
causes, and both are the kept copy not being used.**

- The tick decodes the open note's grown row eight times: the seal
  (`Sealer::seal_as`), the refresh (`refresh_open_note` ->
  `engine.read_note`), the restate after the pass, the transfer's three
  walks, the restate after the transfer, and the first keystroke's
  merge. At 0.3-0.7 ms early and 2.7-3.3 ms late each, that is the part
  of the tick that grows with the session: the whole of today's
  early -> late climb (N = 1: pass +8-10 ms, transfer +11 ms).
- **The refresh throws the kept copy away on every pass.**
  `refresh_open_note` writes the session back whatever arrived; with
  nothing new the delta is empty, `import` answers `applied: false`,
  and `merge_edit`'s early return drops the copy it took out of the
  slot. From then on `not_on_device` decodes the open row (twice a
  tick) and the next keystroke's merge decodes it (the first-Edit
  decode). The candidate's refresh skip keeps the copy; with it the
  first Edit after a tick decodes nothing (41 -> 40, the 40 being the
  list and the count).

**The first keystroke's remaining excess is the checkpoint's, not the
decode's.** With the candidate the first Edit decodes no more than a
steady one but still costs 3.5-4 ms more, all of it inside the write's
transaction (`write.txn` 3.6-4.1 ms against 0.25-0.5 ms steady). With
the checkpoint also switched off (scaffolding only), the first Edit
equals a steady one (6.3 vs 6.5 ms) and the pass falls to 5.9-6.6 ms:
the first write after a `wal_checkpoint(TRUNCATE)` restarts the log and
pays for it. That term and the checkpoint's own 7.5 ms (N = 20; 13-21 ms
at N = 100) are T055's.

**What is left of the tick after the candidate is two N-walks per
command, and it is the same term every keystroke pays.** The pass's
reproject and restate and the transfer's one walk and restate each
decode every closed note once: 4N a tick against 7N today. A keystroke
decodes 2N (reproject + count) today and after. Removing that term
needs something that answers "what does this note hold" without a
decode of an unchanged row — a projection index or a row-keyed cache —
which is T027's question; T040's measurement is taken here in passing
(restate = the `not_on_device` walk, 95%; the ledger reads 0.08 ms).

**Where the neighbours' terms sit, N = 20, late in a session, ms:**

```yaml
the stall per tick today:          53
  the open note, 8 decodes:        ~22   -> B117 (this task)
  the transfer's two extra walks
    and its no-op reproject:        ~8   -> B117 (this task)
  the checkpoint + the WAL restart: ~11   -> T055
  4N closed-note decodes left:      ~9   -> T027 (and T040)
  engine, ledger, the rest:         ~2
after B117:                        ~22, flat over the session
after T055 as well (switched off): ~11
```

### Not measured

- A pass that pulls something: every tick here pulled nothing, which is
  the case the task is about (the steady state while one person types).
- The owed-list walk (B107): no picture was owed in any arm.
- The phone: host only. The shape (a grown-row decode 4-10x a small
  one) is Loro's and should hold; the milliseconds will not.
- A debug build of the facade session: over 10 minutes for one arm, so
  a facade-level guard in the ordinary run is not possible (the plan's
  guard runs at the account level).
