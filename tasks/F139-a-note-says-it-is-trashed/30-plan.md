# Plan — F139: say on a note whether it is in the trash

## Analysis

- `note_of` (`application/editor.rs:616`) reads `Standing`, which holds
  `trashed_at`, and copies only `pinned` and `archived`. `Label.trashed`
  (`messages.rs:1371`, `application/labels.rs:143`) is the precedent.
- A remote trash of an open note: `TrashedAt` is a register in the note
  document, so `refresh_open_notes` (`account/notes.rs:368`) imports it
  and the pass raises `NoteChanged { Remote }` (`application.rs:263`).
  No test pins that for a trash; the `Note` read after it says nothing.
- The mobile editor on that event re-reads and stays editable
  (`open_note_editor.dart:677`); `readOnly` is the trash screen's
  parameter. The old client derived it from `session.note.trashedAt`
  (`frontend/…/note_editor_screen.dart:393`): a mobile follow-up.
- `fixtures/golden-path.json` holds one `NoteRead`; `tests/golden_path.rs`
  replays it and `mobile/test/support/golden_path.dart:207` decodes it.
- Dart `Note(` literals: five — `test/notes/editor/note_fixture.dart:43`,
  `test/sync/status_fixture.dart:84`, `test/support/golden_path.dart:207`,
  `test/notes/list/trash_screen_test.dart:165,197`. None in `mobile/lib`.

## Implementation strategy

`pub trashed_at: Option<i64>` on `Note`, after `archived`, copied from
`standing.trashed_at` (the lead flipped V1 on 2026-09-23: the old
client's trashed-note sheet showed "Deleted 2 days ago", a v2 feature
that needs the seconds, and a bare flag would cost a second
regeneration later; the shell reads "trashed" as non-null). Rejected:
`trashed: bool` (V1); a flag on `Card` (the view answers it; every card would carry a
constant); a `NoteTrashed` event (`NoteChanged` fires; the read says what).

**Rebase onto** main carrying `F128` (LabelsCarried, CarriedLabel,
LabelCoverage), `F131` (a cause on `Phase::NoAccount`), `F130`
(`note_layout` on `DeviceSettings`) and `F125` if merged
(`CardAttachment.delivery`). Each edits another struct in `messages.rs`:
take both sides. Never merge generated files; regenerate after rebasing.

## Files to modify

```yaml
core/crates/keepclone-core/src/application/messages.rs: the field, documented
core/crates/keepclone-core/src/application/editor.rs:   note_of sets it
core/crates/keepclone-core/tests/application_editor.rs: the three tests
core/crates/keepclone-core/fixtures/golden-path.json:   "trashed": false
core/doc/architecture/application-api.md: editor-session yaml (the field,
  on Note and not Card, and why); events (a note trashed elsewhere while
  open is a NoteChanged like any pulled edit)
frb_generated.rs, keepclone_core/lib/src/rust/**: regenerated only
mobile/test/{the four files above}: the field
mobile/lib/notes/editor/{open_note_editor.dart:75,note_editor_screen.dart:39},
mobile/doc/slices/editor/editor.md:39, mobile/doc/architecture/editor.md:546,
mobile/doc/architecture/notes-list.md:554: drop the claim that Note has no
  trashed field; readOnly stays the opener's parameter (V4)
```

## Checklist

- [ ] Phase 0 — rebase; the gate once for a baseline; recount `Note(`.
- [ ] Phase 1 — the core tests, each seen red; the field; the fixture;
      `application-api.md`.
- [ ] Phase 2 — regenerate; the collision check; a second run is a no-op.
- [ ] Phase 3 — the five Dart literals, the five stale claims; the gate.

## Load-bearing tests (`tests/application_editor.rs`, through `dispatch`)

| claim | mutation a reviewer repeats |
| --- | --- |
| trashed, then opened: `Note` answers `trashed: true` | `trashed: false` in `note_of` |
| restored: `trashed: false` | `trashed: true` in `note_of` |
| trashed on the other device while open: the pass raises `NoteChanged { Remote }` for it; `Note` answers `true` | drop `changed_open_notes.insert` under `imported.applied`; separately `trashed: false` |
| the golden path carries the field | delete `"trashed"` from the fixture |

The event half may be green at once; the trashed half must be red. A red
event half is fixed only inside `refresh_open_notes`, or reported.

## Boundaries

- `mobile/lib` behaviour: none. `readOnly` stays a parameter; nothing
  reads `note.trashed`; `_raised` and `copy_review_screen.dart` are
  untouched (`B079`, `F127` own those).
- `Card`, `cards.rs`, `views.rs`, the filters: untouched.
- `open_note` keeps opening a trashed note (F120); no new `CoreEvent`,
  `Command` or `Failure` variant.
- Generated files only through the generator. `frontend/` is read-only.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
touch core/crates/keepclone-core/src/application/messages.rs \
      core/crates/keepclone-core/src/application/editor.rs  # shared target
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 \
  | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                  # prints nothing; the tree's status is as before this run
cd mobile && fvm dart format .                            # nothing changed
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -c "pub trashed_at: Option<i64>" core/crates/keepclone-core/src/application/messages.rs  # 1 or more
grep -c '"trashed"' core/crates/keepclone-core/fixtures/golden-path.json            # 1
grep -rn "no .trashed. field\|no trashed flag" mobile/lib mobile/doc                # nothing
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | `trashed_at: Option<i64>` (flipped by the lead: it also serves the old editor's "Deleted 2 days ago" line, which v2 keeps, in one regeneration) | `trashed: bool`, as `Label.trashed` |
| V2 | `Card` unchanged | a flag per card (redundant with the view) |
| V3 | the remote-trash event pinned here; the editor's reaction an unfiled mobile follow-up | the editor derives read-only here (a `mobile/lib` change) |
| V4 | the five stale claims reworded here | left to the follow-up (false from merge on) |
| V5 | no `depends_on` on F128/F131/F130; the slot orders them | add them |

## Risks

- Regeneration moves more than `trashed`, or analyze flags `lib/`: stop
  and report; do not patch `lib/`. A stale shared target: the red runs.
- The milestone lists `F128`, `F131` after `B075`: rebase onto what main
  holds at Phase 0.
