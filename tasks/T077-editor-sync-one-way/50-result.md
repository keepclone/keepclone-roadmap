# Result — T077

## Commit

```text
refactor(mobile): let sync reach the editor, and nothing reach back

The editor and the pictures named sync's presence to read one Status,
and the editor said time through sync's words, while sync pushed the
editor: two slices depending on each other, and a second cycle through
pictures. They now read core's StatusPresence, which SyncPresence
implements, and relativeTime lives in the editor, where sync's words
reach it over the edge that already ran that way.

Closes T077
```

## Summary

Direction B. The editor and the pictures stop reaching `sync`; the one
edge left between the two slices is `sync -> editor`, and both cycles
(`editor <-> sync`, `sync -> editor -> pictures -> sync`) are gone. No
behaviour change: the same `SyncPresence` object is handed across the
same pushes, typed as the narrower port.

```yaml
edges_before:
  editor -> sync:   [sync_presence.dart, relative_time.dart]
  pictures -> sync: [sync_presence.dart]
  sync -> editor:   [note_editor_screen.dart]
edges_after:
  sync -> editor:   [note_editor_screen.dart, relative_time.dart]
```

## Changes

- `mobile/lib/core/status_presence.dart` — new: `StatusPresence`,
  `Listenable` plus `Status? get status`; says a notification does not
  promise the status moved.
- `mobile/lib/sync/sync_presence.dart` — implements it; its surface is
  unchanged.
- `note_editor_screen.dart`, `note_pictures.dart`, `picture_source.dart`
  — `presence` typed `StatusPresence?`; the sync import goes.
- `relative_time.dart` and its test — moved from `sync/` to
  `notes/editor/`; `sync_words.dart` and `editor_bottom_bar.dart` import
  it there; the test changes its import line only.
- Registry: `editor/meta.yml` and `pictures/meta.yml` lose `sync`, their
  `core` edge's `why` names the port; `sync/meta.yml`'s editor edge gains
  `relative_time.dart` and says it runs one way.

## Tests

`cairn arch check` no error; `fvm dart format` 0 changed; `fvm flutter
analyze` clean; `fvm flutter test` 1411 passed, as on main. Under
`mobile/test` only the moved test's import line changed. No device run.

## Documentation

Slice pages `core.md` (the port's row), `editor.md`, `pictures.md`,
`sync.md`; architecture `editor.md` (where `relativeTime` lives),
`pictures.md` (the CD, the "waiting for space" join, the pushed-route
trap's prose; its `binds` unchanged), `sync.md` (the set-aside section).

## Follow-up

- `00-meta.yml`'s abstract and `10-description.md` still name
  `ValueListenable<Status?>` from before the 2026-09-24 flip.
- The registry still refuses no cycle; the retro's question, as the
  description says.
