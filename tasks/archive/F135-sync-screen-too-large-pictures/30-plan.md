# Plan: F135

Cut from the `main` that carries `F125` (`e9f2ba1` or later), `F139`
(the core task named under V2) and `F116`. If any is missing, stop and say so.

## Analysis

- `mobile/lib/sync/sync_screen.dart:64-86`: summary sliver, then
  `SetAsideSection(core:)`, which reads `heldRows()` and draws held
  and quarantined rows, or `nothingIsSetAside`, or a refusal sentence
  (`widgets/set_aside_card.dart:78-96`). The screen listens to the
  presence and rebuilds on every new `Status`; `StatusChanged` follows
  every writing command, so deleting a picture reaches it unasked.
- `F125` gives ids only; `Note` carries `delivery` per attachment but
  is read through an open session (`openNote`, `note`, `closeNote`),
  and opening an open note does nothing, so a sync screen closing its
  reads could close the editor's session. Hence V2.
- `mobile/doc/slices/sync/meta.yml`: `core` is the one edge; `app` has
  no editor edge either. The list pushes `NoteEditorScreen(core:,
  noteId:)`; the trash passes `readOnly: true`, since `Note` has no
  trashed flag. Hence V3.

## Open to veto

| # | Default | Alternative |
|---|---|---|
| V1 | Title `Note · <id head>` via `recordTitleFor`, the old client's and the held rows' | The note's title: a core field, and content on a screen that shows none |
| V2 | Core task, run alone (`F139` carries it): `notes_with_pictures_too_large` becomes entries `{note_id, picture_count}` | Ship a count-free sentence now ("A picture in this note is too large …"), no core task |
| V3 | That core task (`F139`) leaves trashed notes out: the trash is read-only, and a restore brings the card back | List them with a `trashed` flag and open read-only, a card whose remedy needs a restore first |
| V4 | Edge `sync → editor` via `note_editor_screen.dart`, the screen pushes it | Root callback threaded through `SyncRunning` and `SyncPresence`, plus an `app → editor` edge |
| V5 | In "What is set aside", after held and quarantined rows; old sentences verbatim, "Open note" | A section of its own, under its own heading |
| V6 | `F116` first: before it the editor draws no picture | Land now; the button opens a note that cannot show the picture |

## Implementation Strategy

`SyncScreen` hands `status.notesWithPicturesTooLarge` to
`SetAsideSection`, which appends one `PicturesTooLargeCard` per entry
after its rows (V5), through the private `_RowCard` so all three look
alike. The card's action pushes `NoteEditorScreen(core: presence.core,
noteId:)` on the navigator (V4); the editor answers a note gone since
itself. The entries come from the status on every build and are never
copied into section state, so a status without them drops the cards.
`nothingIsSetAside` shows only when all three lists are empty. A
refused `heldRows` read keeps its sentence, and the cards still draw
under it: they come from the status, not that read.

Rejected: a `Note` read per id (session sharing, above); a root
callback (two constructors and a second edge, for a route).

```text
SC  sync screen, one held row and one note with two refused pictures
┌ Sync ──────────────────────────────────────┐
│ Everything is synced                       │
│ Last synced 2 minutes ago                  │
│ All your changes have been sent.           │
│ Next sync in 4s                  Sync now  │
│ ────────────────────────────────────────── │
│ What is set aside                          │
│ ┌────────────────────────────────────────┐ │
│ │ Note · 1a2b3c4d                        │ │
│ │ <held reason>                   Retry  │ │
│ └────────────────────────────────────────┘ │
│ ┌────────────────────────────────────────┐ │
│ │ Note · 9f8e7d6c                        │ │
│ │ 2 pictures are too large for this      │ │
│ │ server. Delete them from their note.   │ │
│ │                            Open note   │ │
│ └────────────────────────────────────────┘ │
└────────────────────────────────────────────┘
```

## Files to Modify (under `mobile/`)

```yaml
lib/sync/sync_words.dart:        picturesTooLargeFor(count), old sentences
lib/sync/widgets/set_aside_card.dart: the card, entries, the empty rule
lib/sync/sync_screen.dart:       hands the entries down
doc/slices/sync/meta.yml:        edge editor via note_editor_screen.dart
doc/slices/sync/sync.md:         "Its one edge" becomes two
doc/architecture/sync.md:        answers list and surface tree
test/sync/sync_screen_test.dart: T1-T4; status_fixture.dart if needed
```

## Task Checklist

- [ ] 1. Baseline: gate green on the cut; confirm the entry shape the
      core task (`F139`) landed and use its names.
- [ ] 2. Tests T1-T4 written against the fake core, each run red.
- [ ] 3. Words, card, section rule, screen hand-down; T1-T4 green.
- [ ] 4. Registry edge and the two docs; `cairn arch check` clean.
- [ ] 5. Done gate; log each test's red run and its mutation.

## Load-bearing tests (each seen red; reviewer repeats the mutation)

| # | Claim | Mutation that must turn it red |
|---|---|---|
| T1 | A status with two entries draws two cards, each with its `Note · <id head>` title and its count's sentence | Draw only the first entry |
| T2 | An empty list draws no card and the section says `nothingIsSetAside`, as `F115` left it; one entry alone suppresses that sentence | Test `held/quarantined` only in the empty rule |
| T3 | "Open note" on the second card pushes the editor for that card's id | Push the first entry's id from every card |
| T4 | A `StatusChanged` whose status has no entries removes the cards on the open screen | Read the entries once in `initState` |

## Boundaries

- `mobile/lib/sync/**`, `mobile/test/sync/**` and the three docs above
  only. No `main.dart` change under V4's default; no edit under
  `mobile/lib/notes/**` (the editor is reached, never changed).
- No core or binding change here: V2's field is `F139`'s.
- `frontend/` is read-only; cite it, import nothing from it.
- The five axes, the badge, `SyncStatusAction` and the banners do not
  move: a refused picture is off the health axis (`ADR-0032`).
- Nothing counts or classifies a `Delivery` in Dart; the count is read.
- No `Timer.periodic`, and no read of `heldRows()` added for the cards.

## Definition of done

```sh
cd mobile && fvm dart format .       # no changes
cd mobile && fvm flutter analyze     # no issues
cd mobile && fvm flutter test        # all green
cairn arch check                     # clean, with the new edge
grep -rln "note_editor_screen.dart" mobile/lib/sync   # set_aside_card.dart only
```

## Risks

- The list is not paused under the sync screen, so an editor opened
  from it reprojects the list's view per keystroke (correct, slower);
  outside this task's boundaries, recorded as a finding.
- `B069` also edits `sync_screen.dart`; rebase, never absorb it.
