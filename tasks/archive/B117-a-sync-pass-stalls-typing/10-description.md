# Stop a sync pass stalling the note being typed in every five seconds

# Abstract

While a note is open the core runs a sync pass and a transfer pass
every five seconds, and between them they decode the open note's grown
row eight times and every other note seven times, whether or not
anything changed. Measured in preparation (N = 20, host, release): the
two commands and the dearer keystroke after them stall typing 32 ms at
the start of a session and 53 ms after 1,500 keystrokes, against a
6 ms keystroke. Keep never stalls typing on a sync.

# Context

## The finding

`B109`'s arm B found it (a pass 21-35 ms, the keystroke after it
11-18 ms). This task's preparation split it by stage: its `40-log.md`,
"2026-09-25 — measurement", has the tables, the host and the method.

```yaml
N = 20, ms, early -> late in a session
the stall per tick:    32 -> 53
  the open note's row decoded 8 times a tick     ~22 late, and the
                         whole of the climb: each decode 0.3 -> 3 ms
  the transfer's three walks and its no-op reproject: ~8 more than one
                         walk costs
  the checkpoint and the first write after it:   ~11, flat   (T055)
  every closed note decoded 4 more times:        ~9, flat    (T027)
```

## Why the open note is decoded eight times

The engine keeps the open note decoded for its keystrokes (`sync.md`,
"An open record's document is kept decoded between keystrokes"), and
B109 taught the picture count to read it. The tick does not use it:

```yaml
Sealer::seal_as          decodes the row to export the owed delta
refresh_open_note        decodes the row to diff it against the
                         session, then writes the session back: with
                         nothing new that write applies nothing, and
                         merge_edit's early return drops the kept copy
after that, on every pass:
  restate's count, twice (after the pass, after the transfer)
  the transfer's three walks (free, uploads, download order)
  the next keystroke's merge
```

## Where the neighbours stop

```yaml
T055  the checkpoint (7.5 ms at N = 20) and the ~3.5 ms the first write
      after a TRUNCATE checkpoint pays: measured here, not fixed here
T027  every closed note decoded by the list's reprojection and by the
      picture walks: 2N a keystroke, 4N a tick once this task lands.
      Only an index or a row-keyed cache removes it
T040  restate's cost: measured here (the not_on_device walk is 95% of
      it); the decode it pays is T027's term
B118  a reopened note built from its grown row: another mechanism
```

This task owns the open note's decodes in the tick and the transfer's
extra walks: the part that grows with the session, and the part only a
tick pays.

## Why v2, before F117

A stall every five seconds under a person's fingers is a limit the
shipped app has now, and the maintainer's rule is that a known
production limit is a bug fixed in the work, not after it. Its open-note
term grows with the session; its closed-note term with the account.

## Settled in preparation (the maintainer's veto stands)

- **What the transfer reads:** one walk of the notes per transfer
  pass, inside the free's transaction, the open note read from the kept
  copy; the uploads and the download order use that same read. An
  address index or a row-keyed cache is T027's, not this task's.
- **The refresh** skips an open note whose stored row the kept copy
  still describes byte for byte (not tombstoned, no reset waiting):
  nothing can have arrived for it. Every other case runs as today, so
  `B089`'s and `B093`'s failure paths are untouched.
- **The target**, at N = 20 on the host in release: a tick with nothing
  to move costs under a frame (16.7 ms) with the checkpoint left out and
  reported beside it; the first keystroke after a tick costs at most
  twice a steady one; neither grows over a 1,600-keystroke session
  (late within 1.3x early). Measured with the candidate: ~11 ms,
  1.6-1.7x, flat.

# Goal

Typing through a sync tick costs no more late in a session than early,
and the tick decodes the open note not at all and every other note no
more often than a keystroke does.

# Acceptance Criteria

- A tick with nothing to move — a sync pass that pulls nothing and a
  transfer pass that moves nothing — and the keystroke after it decode
  the open note's row zero times, counted by an engine figure in the
  ordinary `cargo test` run; the same test fails at c8c60b3.
- A transfer pass decodes each closed note row at most once, and a
  transfer that leaves the undelivered pictures unchanged does not
  rebuild the open views; counted, and failing at c8c60b3.
- The kept copy survives a pass that brought nothing: the first
  keystroke after it decodes no row (`documents_decoded`).
- A pull into an open note, a reset, a deletion elsewhere and a refresh
  that fails still behave as `account_sync.rs` and `application_sync.rs`
  pin them, unchanged; uploads, downloads and the free answer what the
  transfer tests pin, unchanged.
- The tick is measured in release before and after (an ignored test
  with a `doc/toolbox.md` row), and the target above is met or the log
  names the neighbour's term that stands in the way.
- `core/doc/architecture/` says what a tick decodes and why, with a
  `trap:` binding the refresh, the seal and the transfer walk: a
  per-tick step must read the open note from the kept copy while the
  copy describes the row.
- No message changes; the core gate in `core/CLAUDE.md` is clean.

# Evidence

- This task's `40-log.md` — the stage split, before and after the
  candidate, at N = 1, 20, 100
- `B109`'s `40-log.md` arm B and H6; its `50-result.md` Follow-up
- `core/crates/keepclone-core/src/account/notes.rs`
  (`refresh_open_note`), `core/crates/keepclone-sync/src/engine.rs`
  (`merge_edit`'s early return, `KeptDocuments`),
  `core/crates/keepclone-sync/src/seal.rs` (`Sealer::seal_as`),
  `core/crates/keepclone-sync/src/transfer.rs` (`transfer_steps`,
  `download_missing`), `core/crates/keepclone-sync/src/blobs.rs`
  (`free_unnamed`, `addresses_notes_name`, `addresses_by_note_recency`),
  `core/crates/keepclone-core/src/application/sync.rs` (`transfer`,
  `transferred`, `INTERVAL_MILLIS`)
