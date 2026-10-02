# Drop an open note's change record when sync removes the note

# Abstract

For each open note the core keeps a short record of recent changes, so
it can place edits typed against an older screen. When a sync leaves an
open note unreadable (deleted for good, for example), the core ends the
note's editing session but keeps that record until the note is closed or
the app restarts. Nothing is lost or shown wrong, but it breaks the rule
that the record goes with the session.

# Context

Found in `B155`'s preparation, 2026-09-26 (its `30-plan.md`, "Findings
(to file, not to fix here)"): "A note that no longer reads loses its
session in the refresh but keeps its view log in `Editors.logs` until
the next `Start`."

## The path, at 2ad2b39b

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  509-512   refresh_open_note: read_note(id) -> None ->
            open_notes.remove(id), changed_open_notes.insert(id);
            the facade is not told
core/crates/keepclone-core/src/application/editor.rs:
  50-54     Editors.logs: "It goes with the session: close_note drops
            one and close_every_editor drops them all"
  86-93     close_note: logs.remove(note_id), then the account's close
  100-104   close_every_editor (Start): logs.clear()
```

A shell whose editor meets `NoSuchNote` sends one `CloseNote`
(`mobile/lib/notes/editor/open_note_editor.dart`, `gone`), and
`close_note` removes the log before it asks the account, so in the
ordinary path the log does go, one command later. It stays until
`Start` only when no screen sends that close — a screen gone before
the pass, or a close that never reached the core (`B153`'s stopped
core). The finding's "until the next `Start`" is that worst case.

## Why after B155

`B155` puts a process-wide view floor on the facade, raised whenever a
log is dropped. A log dropped here has to raise that floor like any
other, or a note that reads again under the same id (a restore from a
kept copy is not that, but a future path could be) would issue view
numbers a dropped log already reached. So this is shaped on `B155`'s
rule and lands after it.

## Milestone

v2.1: nothing is lost and nothing is shown wrong; the log is a few
entries that are never read again. No version-1 behaviour depends on
it.

# Goal

A note's view log goes when its session goes, whichever path ends the
session.

# Acceptance Criteria

- A core test: a note open in the facade, a pass that makes it no
  longer read, then the refresh; the facade holds no log for it
  afterwards, and the view floor is raised past the dropped log.
- `core/doc/architecture/application-api.md` (or the page that names
  `Editors`) says the refresh drops the log with the session.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `B155`'s `30-plan.md`, "Findings (to file, not to fix here)", second
  item (cited there at a556344 as `account/notes.rs:496-499`).
- The lines above, read at 2ad2b39b.
