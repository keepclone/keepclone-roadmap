# Keep a keystroke from stalling while the notes file absorbs a big push

# Abstract

After a person comes back with 500 notes written offline, a keystroke
typed while they are sent can still stall 15 to 35 ms, two or three
times in the pass, where the rest wait about 2 ms. The cause is the
notes file, not the sync: SQLite copies its write log into the file
once the log reaches 1,000 pages, and the pass empties the log in its
last step. It was 390 ms before T096; it is now a stall of about two
frames, and nothing is lost.

# Context

Found in T096's execution (its `50-result.md` and `40-log.md`). T096
split the sync's seal and compaction into pieces of ten notes; the
lead decided (T096's plan, V14) that its 16.7 ms bound covers the
pass's own work, and that what is left on a file is this task.

```yaml
measured on the development host, release, 500 owed notes, median of 3:
  core row (keystroke_over_a_session.rs,
  what_a_command_waits_behind_a_push_of_owed_notes):
    in memory, no write log:  longest step 11-13 ms
    on a file:                longest step 31-35 ms
  bridge (mobile/tool/measure), slowest keystroke while they are pushed:
    30 ms (load 4-7), 36.5 ms (load 8-9); medians 1.6-3.4 ms
a probe on Storage::transaction's commit (T096, removed again):
  a commit crossing the automatic checkpoint: 15-30 ms
  the pass's wal_checkpoint(TRUNCATE) in its last step: 9-32 ms
  a commit right after a checkpoint (the log's restart): about 3.5 ms
  a pass writing 500 notes crosses the 1,000-page mark 2-3 times
tried and reverted in T096:
  wal_autocheckpoint = 100: longest step on a file still 34-50 ms
  (load 3-6), so a smaller log alone does not bound it
```

Any write may cross the mark, a keystroke's own included; a push of
hundreds of notes writes enough to cross it several times in a row.
The storage's choices (WAL, `synchronous = NORMAL`, the log emptied at
each pass's end) are in `core/doc/architecture/storage.md`, "What a
keystroke waits for"; `T118` meets the same automatic checkpoint inside
a picture's download step.

Options seen, none chosen:

```yaml
checkpoint at a quiet moment: turn SQLite's automatic checkpoint off and
  run one as a step of its own when no command is waiting, bounded by
  how large the log may grow meanwhile
a different size or mode: measured once (100 pages), not enough alone;
  the fsync each checkpoint makes may be what dominates
accept: two frames, two or three times, after a long time offline
```

Placement: no milestone. Proposed for v2.1's rough edges only if the
maintainer counts a two-frame stall after a large offline backlog as
one; otherwise v2.2.

# Goal

A keystroke typed while hundreds of owed notes are sent waits no
longer than one frame at 60 Hz on the development host, notes file
included — or the maintainer accepts the two-frame stall, and the docs
say so.

# Acceptance Criteria

- With 500 owed notes, the core row's longest step on a file is under
  16.7 ms on the development host, release build, median of three.
- Over the bridge, the slowest keystroke while 500 owed notes are pushed
  is under 16.7 ms.
- What a power cut may take, and what a freed page's old image keeps,
  are no worse than `storage.md` says today, or the change says what
  moved and why.
- `storage.md` says when the write log is copied into the file.

# Evidence

- T096's `50-result.md` ("The two figures") and `40-log.md` ("What is
  still over a frame")
- `core/doc/architecture/application-api.md`, "What is left over a frame
  is the write-ahead log, not the pass"
- `core/crates/keepclone-storage/src/lib.rs`: `Storage::open` (the
  pragmas), `Storage::checkpoint`
