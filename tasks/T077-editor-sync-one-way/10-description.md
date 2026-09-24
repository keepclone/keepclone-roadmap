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

Measured in files and edges (preparation, 2026-09-24):

- **A. Sync stops reaching the editor.** *Open note* takes a callback
  down `SyncStatusAction` → `SyncScreen` → `SetAsideSection` →
  `PicturesTooLargeCard`, filled by the list, which already reaches the
  editor (the app root does not, and would need a new `app -> editor`
  edge). Four lib files and two sync tests change; `SyncStatusAction`
  stops being `const` in the list's app bar; the list's own push pauses
  the view underneath, which the sync screen's does not today
  (`mobile/doc/architecture/sync.md`), so either that behaviour moves
  or the list grows a second push. What stays is the wide edge: the
  editor and the pictures still name sync's whole presence, which is
  the dependency the maintainer asked to narrow.
- **B. The editor and the pictures stop reaching sync (chosen
  direction).** What they read of the presence is its `Status` and a
  notification that it moved. That becomes a port sync does not own,
  which `SyncPresence` implements; `relative_time.dart` leaves `sync`.
  `sync -> editor` stays as a route to a screen, the kind of edge
  `list -> editor` already is.
- **C. Both.** Sync becomes a leaf over `core`. Costs A plus B and buys
  nothing the Goal asks for: one direction is already acyclic.
- **D. Keep the cycle.** `cairn arch check` has no cycle rule, so there
  is no exception to record; it would be prose only, against the
  maintainer's statement.

B is the direction: the sync screen is a peer of the list and, like
it, opens the editor; the editor needs a delivery state, which is the
core's `Status`, not anything of the sync screen's.

### Under B, two placements (defaults, open to veto)

- **The port is a named interface in `mobile/lib/core/`,
  `StatusPresence`** (`Listenable` plus `Status? get status`; the lead's
  flip of 2026-09-24): `SyncPresence` implements it; the editor,
  `PictureSource` and the viewer take that type; `Status` is the core's,
  reached through `lib/core/` already. One file and a row on `core`'s
  page, which says a notification means the status may have moved,
  where `ValueListenable<Status?>` would imply "when the value changed"
  while the presence also notifies on notices. Alternative: Flutter's
  `ValueListenable<Status?>` with `value` answering `status`, no new
  file.
- **`relative_time.dart` moves into the editor**
  (`mobile/lib/notes/editor/relative_time.dart`), and `sync_words.dart`
  reaches it over the `sync -> editor` edge — the precedent is
  `confirm_trash.dart`, which the list reaches in the editor "because
  this edge already runs that way". Alternative: `mobile/lib/core/`,
  which is the seam's slice and holds no wording today.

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
the registry says which way the remaining edge runs and why. The edge
that remains is `sync -> editor`; the editor and the pictures read the
delivery state through a port `sync` does not own. No behaviour
changes.

# Acceptance Criteria

- `mobile/doc/slices/editor/meta.yml` and `pictures/meta.yml` hold no
  `sync` edge; `sync/meta.yml` keeps `editor`, and the imports agree
  (`cairn arch check` reports no error).
- Nothing under `mobile/lib/notes/editor/` or `mobile/lib/notes/pictures/`
  imports a file under `mobile/lib/sync/`.
- The port the editor and the pictures read is owned outside `sync`;
  `relative_time.dart` is no longer under `mobile/lib/sync/`.
- The "waiting for space" mark (card, open note, viewer), the more
  sheet's "Edited …" and "Deleted …", and the set-aside card's "Open
  note" behave as before; their widget tests pass unchanged, and
  `relative_time_test.dart` moves with the code it tests, changing only
  its import.
- The slice pages (`editor.md`, `sync.md`, `pictures.md`) and
  `mobile/doc/architecture/` (`pictures.md`, `editor.md`, `sync.md`)
  say where the port and the time words live, and no page says `sync`
  and `editor` reach each other.
- The mobile gates in `CLAUDE.md` are clean.

# Evidence

- `mobile/doc/slices/editor/meta.yml`, `sync/meta.yml`,
  `pictures/meta.yml`, `list/meta.yml`
- `F135`'s `50-result.md`, Follow-up (the first point)
- `F141`'s `50-result.md`, Follow-up (the first point)
- The imports: `note_editor_screen.dart`, `note_pictures.dart`,
  `editor_bottom_bar.dart`, `picture_source.dart`
- The maintainer's statement of 2026-09-23
