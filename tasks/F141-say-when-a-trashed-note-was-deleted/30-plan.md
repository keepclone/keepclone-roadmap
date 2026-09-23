# Plan — F141: "Edited X ago" / "Deleted X ago" heads the more sheet

## Analysis

- `_openMoreSheet` (`editor_bottom_bar.dart:143`): live and trashed
  branches (after `F140`, by the drawn `Note`); no heading. No clock.
- `relativeTime(int millis, now)`: `sync_words.dart:262`, out of reach
  (the editor's `meta.yml` reaches `core` only). `Note.updatedAt` (unread
  today) and `trashedAt` (`F139`) are Unix seconds, `None` when unset.

## Implementation strategy

Move `relativeTime` and `_plural` unchanged into
`lib/sync/relative_time.dart`, imported by `sync_words.dart`, and give
the editor an edge to `sync` through that one file, as `list` reaches
`say_why_disabled.dart`: one wording said in one place. The screen takes
an optional clock; the sheet reads the drawn note and the clock **when
it opens** and heads its branch, titleMedium as the old sheet: trashed,
"Deleted <relative time>" from `trashedAt`; live, "Edited <relative
time>" from `updatedAt`, and no heading while `updatedAt` is `None`.
At most one heading per sheet; no timer (modal sheet, coarse words).
Rejected: a copy in the editor (wordings drift); a shared slice (an
entry, two edges, one function); `lib/core/` (the seam).

## Files to modify

```yaml
lib/sync/relative_time.dart, sync_words.dart: the move, wording unchanged
lib/notes/editor/: the headings in the bar; the clock on the screen
doc/slices/: editor meta.yml's edge to sync; editor.md, sync.md say so
test/sync/relative_time_test.dart, test/notes/editor/*: the tests below
```

## Task checklist

- [ ] Phase 0: rebase onto `F139`, `F140`; the gate once, a baseline.
- [ ] Phase 1: the load-bearing tests, each seen red.
- [ ] Phase 2: the move, edge, clock; the "Deleted" heading.
- [ ] Phase 3: the "Edited" heading; docs; the gate; mutations re-run.

## Load-bearing tests (each red first; a fake clock far from the real now)

| claim | mutation a reviewer repeats |
| --- | --- |
| a note trashed 2 days 1 hour before the clock: sheet shows "Deleted 2 days ago" | read `DateTime.now()`; separately, pass the seconds as millis |
| a live note updated 3 hours 5 minutes before: sheet shows "Edited 3 hours ago", no "Deleted" | read `trashedAt` for it (the wrong field) |
| a trashed note's sheet shows "Deleted …" and no "Edited …" | draw both headings; separately, read `updatedAt` for it |
| a live note with no `updatedAt`: no heading | fall back to "Edited just now" |
| a note trashed remotely after open (`F140`'s re-read) shows "Deleted" | take the note once at `open()` |
| the words: 59 s and a future instant "just now"; 60 s "1 minute ago"; 59 min "59 minutes ago"; 60 min "1 hour ago"; 24 h "1 day ago"; 2 days "2 days ago" | `inMinutes <= 1`; separately, drop the singular |

## Boundaries

- `mobile/lib/notes/editor/`; `mobile/lib/sync/` only for the move;
  their tests, two slice pages, the editor's `meta.yml`. No core change,
  no regeneration; `frontend/` read-only.
- The sync sentences do not change; `sync_words_test.dart` passes as is.
- The sheets' entries and actions do not change. Cards and the trash
  view are untouched (a `Card` has neither stamp); no per-note "N days
  left": the old client had none, the trash view states the window
  once by design, and the sweep is `F126`.

## Rebase

- `F139`: `Note.trashedAt` is generated (`PlatformInt64?`), never merged
  by hand; both stamps read raw as sync does, `T042` takes them (say so).
- `F140`: each heading in the branch its *trashed* reading selects.
  `F136` (live sheet entries), `F143` edit the same bar: take both sides.

## Definition of done

```sh
cd mobile && fvm dart format .        # nothing changed
cd mobile && fvm flutter analyze      # no issues
cd mobile && fvm flutter test         # all green
cairn arch check                      # clean: the import needs the edge
grep -rn "String relativeTime" mobile/lib        # one line, relative_time.dart
```

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | the sheet's heading (old client; `F140` has no banner) | in the bar, always visible |
| V2 | `relativeTime` moves to `lib/sync/relative_time.dart`, a port the editor reaches | a copy in the editor; a shared slice |
| V3 | an optional clock on `NoteEditorScreen`, as `SyncRunning`'s | none; tests relative to the real now |
| V4 | computed when the sheet opens; no refresh while open | a per-minute timer |
| V5 | no heading on a never-edited note (`updatedAt` `None`) | "Edited just now" |
| V6 | nothing on cards; no "N days left" | follow-ups (a core `Card` field; after `F126`) |
