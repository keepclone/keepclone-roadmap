# B086 result

## Commit

```text
fix(sync): tell an open editor what a lifecycle flush pulled into it

A Background or GoingAway flush refreshed the open notes but raised
only the views and the status: NoteChanged waited for the next pass.
A shell that stayed open drew a stale editor until then, and a note
the flush reset kept answering view numbers drawn before the reset,
rebasing an edit through the log of a document that is gone.

Closes B086
```

## Summary

`shell_lifecycle`'s flush arm raises its events through `flushed()`:
`reproject(Remote)`, then `changed_notes(Remote)`, then `restate()` —
the order a pass and a transfer use. `changed_notes` also forgets a
reset note's view log, which is what makes an old view `ViewOutOfDate`
right after the flush. No notices, no arrivals; no message, binding or
engine change.

## Changes

```yaml
core/crates/keepclone-core/src/application/sync.rs:
  shell_lifecycle hands a successful flush to `flushed()`, which
  raises views, open notes, status, and says why no notices or
  arrivals ride along
core/crates/keepclone-core/tests/application_sync.rs:
  "the exit flush" section — order per Background and GoingAway, none
  for a flush that moved no open note, none again at the next pass
core/crates/keepclone-core/tests/application_view.rs:
  the fork-reset fixture split into an arrange and an assert helper;
  a flush variant beside the pass variant
core/doc/architecture/application-api.md:
  events yaml: ViewChanged and NoteChanged name the flush; a paragraph
  after "The order is fixed" on what a flush raises, that it announces
  what an earlier refused pass pulled, and that Foreground announces
  no note
```

The sync tests also pin that `Foreground` raises only `StatusChanged`
over an edit a refused pass left unannounced, and that a flush
announces that edit.

## Tests

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test: all green
generated-files status: prints nothing
grep -c "self.changed_notes(" sync.rs: 2
load_bearing: each red first or under its mutation; 40-log.md lists
  the mutation per test
```

## Documentation

`application-api.md`'s events section, as above. `sync.md`'s exit
flush is about the engine and says nothing of events; left alone.

## Follow-up

- T031's line "`shell_lifecycle()` does not call `changed_notes()`"
  is closed by this change; a task-update strikes it.
- F142: if it adds `LabelsChanged`, the flush raises none (its plan);
  `a_flush_announces_the_open_note_it_moved` fails if one appears.
