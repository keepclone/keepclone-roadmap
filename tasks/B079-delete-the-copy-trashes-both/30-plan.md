# Plan — B079: the review never trashes the copy of a trashed note

## Analysis (at `e9f2ba1`)

- `copy_review_screen.dart`: `_read` (:96) runs once, from `initState`,
  and nothing listens after; `_readNote` (:127) maps only `NoSuchNote`
  to null; `_body` (:146) draws Delete the copy wherever the note read.
  `OpenNote` on an open note answers `Done`, no refcount
  (`core/doc/architecture/application-api.md:543`): a re-read is safe.
- Old client (`frontend/lib/notes/…/conflict_review/`): a trashed
  original → `dangling` (copy alone, "no longer in your notes", *Got
  it*); a trashed copy → the screen leaves; it re-read on every change.
- Seams exist: `_World` (`copy_notice_test.dart`) answers from a map,
  `FakeCoreClient.raise` puts an event; `aNote` is `status_fixture.dart:85`.

## Strategy

One predicate, **the note is there to compare** (read, `trashedAt ==
null`), feeds `_Versions`, the sentence and the outcomes; a trashed
original takes the copy-alone branch with its own sentence. A trashed
copy goes where a `NoSuchNote` copy goes. A subscription on
`_core.events` re-runs `_read` on `CoreEvent_NoteChanged` with
`Origin_Remote` for either id, cancelled in `dispose`; no spinner on a
re-read, none while `_acting`. Rejected: `_readNote` returning null for
a trashed note (says "no longer in your notes"; F127 needs the note).

## Rebase note and seam with F127

On main carrying `F139`: generated `Note.trashedAt` (`PlatformInt64?`;
never edit `packages/keepclone_core/`), and F139's field in `aNote`,
which this makes a named parameter, default null (if F139 did, take
its). `F130` touches `copy_notice_test.dart`, `F135`
`status_fixture.dart`: take both sides. **F127** loses its "reads as
trashed" criterion and test row to this task, puts its keep-one outcome
inside the same *there to compare* block, and renames *Delete the copy*
in these tests (its V2). Lead: F127 gains `depends_on: B079`.

## Files

```yaml
mobile/lib/sync/copy_review_screen.dart: predicate, trashed copy, events
mobile/lib/sync/copy_words.dart: copyOfTrashedNoteExplanation
mobile/test/sync/copy_notice_test.dart: the tests below
mobile/test/sync/status_fixture.dart: aNote's trashedAt parameter only
mobile/doc/architecture/sync.md: the table (:265-269) gains both trashed
  rows; when Delete the copy is offered; the re-read
```

## Checklist

- [ ] Phase 0 — F139 merged; the gate once for a baseline.
- [ ] Phase 1 — the tests below, each seen red, output in `40-log.md`.
- [ ] Phase 2 — `copy_words.dart`, then the screen.
- [ ] Phase 3 — `sync.md`; the gate; each mutation repeated.

## Load-bearing tests (`copy_notice_test.dart`, 'the review')

| claim | mutation a reviewer repeats |
| --- | --- |
| a note in the trash leaves the copy and *Keep both* only, and says the note is in the trash | drop the `trashedAt` test from the predicate; separately, show `copyAloneExplanation` there |
| a live note beside a live copy offers the comparison and both outcomes, as today | read the predicate as always false |
| a copy in the trash leaves the notice and *Dismiss this notice* | drop the copy's `trashedAt` test |
| a note trashed on another device while the review is open takes *Delete the copy* away | drop the subscription; separately, match `copyId` only |
| a copy trashed on another device while open leaves the notice alone | match `noteId` only |
| a remote change after the screen is popped opens neither note again (a leaked session) | leave the subscription uncancelled |

## Open to veto

| # | default | the other way |
| --- | --- | --- |
| V1 | trashed original: the copy's card alone, as the old client and `NoSuchNote` do | both cards, the note's greyed and headed "In the trash" |
| V2 | "The note this copy was made from is in the trash. Restore it first to compare the two, or keep the copy as a note of its own." | the old client's "no longer in your notes" (untrue of the trash) |
| V3 | trashed copy: the notice alone and *Dismiss this notice* (the old client's screen left) | the copy card greyed and *Keep both*; or nothing offered, so a restore brings the review back (acknowledging is permanent here, where the old client's mark came back with a restore) |
| V4 | re-read on `NoteChanged` with `Origin_Remote` for either id: a local change here is this screen's own `Trash`, which pops | any origin; or read once, as today |
| V5 | *Keep both* keeps its label and sentence in the trashed case, as in the `NoSuchNote` case | the old client's *Got it* |
| V6 | no "trashed N days ago" line | say it from `trashedAt` |

## Boundaries

- Only the five files above. The banner, `sync_presence.dart`,
  `_NoticeAlone`'s own sentence, and every other `mobile/lib/sync/` file
  stay as they are; no third outcome (F127).
- No core change, no edit under `mobile/lib/core/`, `mobile/test/support/`
  or `mobile/packages/`. `frontend/` is read-only.
- `_readNote` keeps narrowing gone to `NoSuchNote`; any other refusal,
  first read or re-read, stays the could-not-read sentence.

## Definition of done

```sh
cd mobile && fvm dart format .       # 0 changed
cd mobile && fvm flutter analyze     # No issues found!
cd mobile && fvm flutter test        # green; baseline + the new tests
grep -c "trashedAt" mobile/lib/sync/copy_review_screen.dart           # 2 or more
grep -c "copyOfTrashedNoteExplanation" mobile/lib/sync/copy_words.dart # 1
grep -c "CoreEvent_NoteChanged" mobile/lib/sync/copy_review_screen.dart # 1 or more
grep -c "in the trash" mobile/doc/architecture/sync.md                # up from baseline
git status --short core frontend mobile/lib/core mobile/packages      # nothing
```

## Risks

- A re-read that loses a race to a later one draws an old answer (the
  old client's comment at `conflict_review_cubit.dart:49`): a read that
  finishes after a newer one started must not draw.
- A tap between the remote trash and the re-read still trashes the copy;
  `Trash` is undoable (`ADR-0013`), so accepted, not guarded.
