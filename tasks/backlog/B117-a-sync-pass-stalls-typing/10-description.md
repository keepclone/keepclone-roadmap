# Stop a sync pass stalling the note being typed in every five seconds

# Abstract

While a note is open the core runs a sync pass and a transfer pass
every five seconds, and each walk decodes every note row, the open
note's grown one included, whether or not anything about that note
changed. B109's measurement put the pass at 21–35 ms and the first
keystroke after it at 11–18 ms, against 6–9 ms around it: a person
typing feels a hitch on every tick. Keep never stalls typing on a
sync.

# Context

## The finding

`B109`'s measurement of 2026-09-24 (its `40-log.md`, "measurement",
arm B; host i7-9750H, release, loaded, read with a ±30% band):

```yaml
setup:        20 other notes and one open 200-line note, the notes
              list open, a keystroke every 150 ms of clock
a pass:       21-35 ms           # Application::dispatch, arm B
first Edit after a pass: 11-18 ms
median Edit around it:    6-9 ms  # itself mostly T027's and T040's
                                  # constant, see below
stage split:  not taken; B109 measured the slope, not the pass (H6)
```

The phone runs both passes on one tick, every `INTERVAL_MILLIS`
(5 000 ms, `application/sync.rs`) while in the foreground, so the
figure recurs for as long as somebody types.

## What changed since T024

`T024` took a keystroke over the bridge to about 1 ms and accepted a
once-a-pass cost in exchange: the pass empties the write-ahead log at
its end (`Storage::checkpoint`, 6.5–32 ms, measured then). Since then
`F108` made every pass seal the open note, and the tick grew the work
below. None of it is measured apart; the 21–35 ms is the sum.

## What one tick decodes (at e511e93, read from the code)

```yaml
sync pass  (keepclone-sync pass.rs, Account::sync_pass)
  seal_open_records -> seal_owed -> Sealer::seal_as
    RecordDocument::from_local of every owed row; the open note owes
    its edit on every pass while typed in, so its grown row is decoded
    although the engine's kept copy (T024) already describes it
  empty_the_log: the checkpoint                        # T055's
Account::refresh_after -> refresh_open_notes (account/notes.rs)
  refresh_open_note: engine.read_note decodes the open row whole,
    then export_delta against the session - on every pass, a pass
    that pulled nothing included
Application::pass
  reproject: every non-open note decoded per open view  # T027's
  restate -> attachments_not_on_device: every note row decoded
    # the open note's row is B109's; the rest is T040's
transfer pass  (keepclone-sync transfer.rs -> blobs.rs)
  free_unnamed -> addresses_notes_name       every note decoded
  addresses_notes_name (for upload_owed)     every note decoded again
  addresses_by_note_recency (download)       again, after a full pull
  then Application::transferred: reproject and restate once more
```

So a tick decodes every note four to six times and the open note's
whole history at least three, to learn which addresses notes name and
what the open note holds — answers that did not move unless a note
did. The first keystroke after a tick is dearer by more than the
decodes explain: the cause is not established (candidates: the
checkpoint leaving the next write cold, a copy the kept slot no longer
matches). The measurement is what settles it.

## Where the neighbours stop

```yaml
B109  (in-progress) the open note's decode in restate's count; its
      ignored test keystroke_over_a_session.rs is this task's harness
T055  the checkpoint on the keystroke's thread (a second connection)
T027  the reprojection's decode of every note (a projection index)
T040  what restate costs per writing command, at 1,000-10,000 notes
T053  the bytes a typed character adds - size, not time
```

This task owns the rest of the tick: the seal's and the refresh's
decode of the open note, and the transfer pass's walks. Where the
measurement shows a neighbour's term dominating, the figure goes to
that task rather than the fix coming here.

## Why v2, before F117

A stall every five seconds under a person's fingers is a limit the
shipped app has now, not a follow-up: `F117` makes `mobile/` the
client, and the maintainer's rule is that a known production limit is
a bug fixed in the work, not after it. It grows with the notes on the
device, so at hundreds of notes it is no longer a hitch but a pause.

## Open questions

- What a transfer pass should read instead of decoding every note: one
  shared walk per pass, a per-note address set written with the row
  (the index `B109`'s plan weighed and set aside), or a cache keyed by
  the row's bytes. Shares ground with `T027`'s index.
- The target figure. Proposed: at 20 notes, a tick with nothing to move
  costs under a frame (16.7 ms) on the host in release, the checkpoint
  excluded and reported beside it; the first keystroke after a tick
  within twice the median one. Open to the maintainer.
- Whether the post-pass refresh may skip a note the pull did not touch,
  or must still ask the stored row; `B089`/`B093` pinned its failure
  paths and they must keep holding.

# Goal

Typing through a sync tick feels like typing between ticks: the tick
does not decode a note whose row did not change, and the keystroke
after it costs what any other keystroke costs.

# Acceptance Criteria

- The tick is measured stage by stage on the pattern of
  `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`
  (ignored, release, `--test-threads=1`): the sync pass's seal, pull,
  push and checkpoint, the refresh, the reprojection and the restate,
  the transfer pass's walks, and the keystroke after each. Before and
  after are in `40-log.md`; `doc/toolbox.md` carries the command.
- The open note's row is not decoded by the pass's seal or by the
  post-pass refresh while the engine's kept copy still describes it.
- A transfer pass that moves nothing decodes no note row whose bytes
  are unchanged since the last walk, and no pass decodes a row twice.
- A test in the ordinary `cargo test` run counts the note decodes of a
  tick with nothing to move (the engine's decode counter, as `T024`'s
  keystroke tests do) and fails at e511e93.
- The upload, download and free answer what they answered before in
  every case the transfer tests cover; `B089`'s and `B093`'s refresh
  tests pass unchanged.
- The figure the maintainer sets is met or the log says which
  neighbour's term stands in the way.
- `core/doc/architecture/sync.md` says what a tick costs and carries a
  `trap:` block binding the pass and the transfer walks: a per-tick
  walk must not decode a row nothing changed.
- No message changes; the core gate in `CLAUDE.md` is clean.

# Evidence

- `B109`'s `40-log.md`, "2026-09-24 — measurement", arm B and H6;
  its `30-plan.md` V4, which files this apart
- `T024`'s `50-result.md` — the checkpoint's cost, the kept copy
- `core/crates/keepclone-sync/src/pass.rs` (`pass`, `empty_the_log`),
  `engine.rs` (`seal_open_records`, `read`), `seal.rs` (`seal_as`),
  `transfer.rs` (`transfer_steps`, `download_missing`), `blobs.rs`
  (`free_unnamed`, `addresses_notes_name`, `addresses_by_note_recency`)
- `core/crates/keepclone-core/src/account/notes.rs`
  (`refresh_open_notes`), `account.rs` (`refresh_after`),
  `application.rs` (`pass`, `reproject`), `application/sync.rs`
  (`INTERVAL_MILLIS`, `transferred`)
