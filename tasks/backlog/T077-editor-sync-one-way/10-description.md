# Let the editor and sync slices depend on each other one way only

# Abstract

In the mobile shell, the `editor` and `sync` slices depend on each
other. The editor reads sync's presence and its time words; sync pushes
the editor from the sync screen. The maintainer, 2026-09-23, dislikes
two-way dependencies because they are hard to test and to reason
about, unless removing one is very awkward. This task picks where to
cut and makes the dependency run one way.

# Context

## The two edges today

From `mobile/doc/slices/editor/meta.yml` and
`mobile/doc/slices/sync/meta.yml`:

```yaml
editor -> sync:
  - mobile/lib/sync/sync_presence.dart   # F116: the presence handed
                                         # across the push, on to the
                                         # pictures ("waiting for space")
  - mobile/lib/sync/relative_time.dart   # F141: the more sheet's
                                         # "Edited …" / "Deleted …"
sync -> editor:
  - mobile/lib/notes/editor/note_editor_screen.dart
                                         # F135: the set-aside card's
                                         # "Open note" pushes the editor
```

Users in the code: `note_editor_screen.dart` and `note_pictures.dart`
import `sync_presence.dart`; `widgets/editor_bottom_bar.dart` imports
`relative_time.dart`. `pictures` also reaches `sync_presence.dart`
(`picture_source.dart`), and reads one thing from it:
`presence.status?.accountState == AccountState.full`
(`delivery_mark.dart`). `list -> sync` and `list -> editor` are one
way and not part of this.

The registry holds one more cycle through the same edge:
`sync -> editor -> pictures -> sync`. It is the only other one; both
go away when either `sync -> editor` goes, or both `editor -> sync`
and `pictures -> sync` go.

`F135`'s result named this and suggested the side that moves; `F141`'s
result named it again.

## The options

- **A. The editor stops reaching sync (default).** What the editor and
  the pictures need from the presence is narrower than the presence:
  whether the account is full, and a way to be told when that changes.
  That becomes a small port that `sync` does not own, for example in
  `mobile/lib/core/` or a small slice of its own, which the list fills
  from the presence and hands across the push. `relative_time.dart`
  moves beside it, since the sync screen and the editor's more sheet
  both use it. `sync -> editor` stays as a route to a screen, which is
  what the other routes in the registry are.
- **B. Sync stops reaching the editor.** The set-aside card's "Open
  note" takes a callback, which the list (or the app) fills with the
  push. Sync then names no editor file. The editor keeps its edge into
  sync. This moves less code but leaves the editor depending on sync's
  presence type, which is wider than what it reads.

A is the default: it removes the wide dependency, and the route that
stays is the kind the registry already treats as a plain edge. The
preparer confirms or argues for B.

## The registry's rules

`mobile/doc/slices/README.md` and each slice's `meta.yml` hold the
edges; the format is `doc/architecture/slices/schema.yml`. A new home
for the narrow port needs its slice to own it (a new slice's `meta.yml`
and page, or `core`'s `owns`), and every `via` that names a moved file
changes with it. `cairn arch check` must still pass.

## For the retro, not this task

`cairn arch check` has no rule against a cycle between slices; the
schema has none either (`F135` and `F141` both noted it). Whether the
registry should refuse one is a question for `workflow-retro`, not
for this task.

# Goal

The mobile slice graph has no cycle: `editor` and `sync` do not depend
on each other, nor does `sync -> editor -> pictures -> sync` close, and
the registry says which way the remaining edge runs and why.

# Acceptance Criteria

- Only one of `editor -> sync` and `sync -> editor` remains in
  `mobile/doc/slices/*/meta.yml`, and the code imports agree
  (`cairn arch check` passes).
- Under A: the editor and the pictures name no file under
  `mobile/lib/sync/`; the narrow port they read is owned outside
  `sync`; `relative_time.dart` lives beside it. Under B: nothing under
  `mobile/lib/sync/` names a file under `mobile/lib/notes/editor/`.
- The "waiting for space" mark, the more sheet's "Edited …" and
  "Deleted …", and the set-aside card's "Open note" behave as before;
  their existing widget tests pass unchanged or are moved with the
  code they test.
- The slice pages (`editor.md`, `sync.md`, `pictures.md`, `list.md`
  as touched) and `mobile/doc/architecture/` say where the port lives.
- The mobile gates in `CLAUDE.md` are clean.

# Evidence

- `mobile/doc/slices/editor/meta.yml`, `sync/meta.yml`,
  `pictures/meta.yml`, `list/meta.yml`
- `F135`'s `50-result.md`, Follow-up (the first point)
- `F141`'s `50-result.md`, Follow-up (the first point)
- The imports: `note_editor_screen.dart`, `note_pictures.dart`,
  `editor_bottom_bar.dart`, `picture_source.dart`
- The maintainer's statement of 2026-09-23
