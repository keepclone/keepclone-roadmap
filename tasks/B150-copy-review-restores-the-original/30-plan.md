# Plan

## Pending decision (not defaulted)

Which of the description's options. It is a product choice the
acceptance criteria hand to the maintainer.

| Option | For | Against |
| --- | --- | --- |
| (a) Restore button (recommended) | The screen already says "Restore it first"; one tap and the comparison is back; `Restore` is already on the seam (`core_notes.dart:38`); mobile-only | A second handler that stays on the screen, a fake that restores, two tests and a doc row |
| (b) Reword only: "…is in the trash. Restore it from the trash to compare the two, or keep the copy as a note of its own." | One string; nothing to get wrong | The person leaves, finds the trash, restores, and comes back through the banner |
| (c) Leave it | Nothing to do; the case is rare (horizon only) and the sentence is true | The sentence still reads as an action the screen does not offer |

Neither the old client nor Keep offers this: the old client's lone-copy
screen had *Got it* alone (`B145`'s plan), and Keep has no copy review
(not grounded in the repository beyond `copy_words.dart`'s doc
comment). The plan below is (a); under (b) it shrinks to the
`copyOfTrashedNoteExplanation` string, its test and the `sync.md` row.

## Open to veto (defaults taken, under (a))

| # | Default | Why | Alternative |
| --- | --- | --- | --- |
| V1 | Label "Restore the note", outlined, under *Got it*; explanation "The note comes out of the trash, and the two can be compared." | *Got it* stays the filled, unchanged button; existing tests keep their geometry | Restore first and filled |
| V2 | Drawn only where the note is in the trash, never beside a gone note | Only a trashed note can be restored | — |
| V3 | On `Done` the screen stays and reads both notes again itself; nothing is said | The screen ignores `Local` changes (`_onEvent`, :99-107), so nothing else would redraw it; the redrawn comparison is the answer | A snackbar "Note restored" |
| V4 | A refusal naming the note (`NoSuchNote`: purged meanwhile) re-reads, and draws the copy alone; any other refusal is said and the screen stays; after back, as B124's V3 | Same arms as *Keep the copy* | — |
| V5 | No undo | Trashing the note again is the undo, and the review's own buttons are what comes next | An Undo snackbar |
| V6 | `copyOfTrashedNoteExplanation`'s words stay | They name both buttons now drawn | — |

## Analysis

Read at `484bc7cb`; still real; B123, B124, B125 do not fix it.

```yaml
mobile/lib/sync/copy_words.dart:75-77  "Restore it first to compare the
  two, or keep the copy as a note of its own."
mobile/lib/sync/copy_review_screen.dart:
  99-107   _onEvent: Remote only
  285-312  _finish pops on success: not usable as is for a stay
  389-395  _aloneBecause: the trashed-note case
  421-427  Got it, the one button where the copy stands alone
mobile/test/sync/copy_notice_test.dart: _World answers Restore with
  Done or `refusingRestore`, and changes no note on Done
core: Restore = write TrashedAt None (application.rs:379-381);
  NoSuchNote for a note not held (by the mapping, not run)
```

## Files to modify

- `mobile/lib/sync/copy_words.dart` — label and explanation.
- `mobile/lib/sync/copy_review_screen.dart` — the button in `_Review`,
  a handler that stays on success; class doc ("none of the three is
  drawn … its one way out").
- `mobile/test/sync/copy_notice_test.dart` — the fake restores a note;
  the claims below.
- `mobile/doc/architecture/sync.md` — the outcome table (≈ 318-327),
  the trashed-note row (≈ 372-374), and the `Local` paragraph
  (≈ 400-407), which says each of its own writes leaves the screen.

## Tests (claims)

- Over a note in the trash, *Restore the note* sends `Restore` for the
  note, and the review then shows both versions and the three outcomes.
- A refused `Restore` (`NoSuchNote`) redraws the copy alone with *Got
  it*, and no sentence is said.
- Beside a gone note (`NoSuchNote` at read), no *Restore the note*.

## Boundaries

- Do not listen to `Local` changes; the handler reads itself.
- Do not change *Got it*, the three outcomes, or `_NoticeAlone`.
- Mobile-only; no core or message change.
- Shared files with B123, B124, B125: `copy_review_screen.dart`,
  `copy_notice_test.dart`, `sync.md`; `copy_words.dart` with B125.
  Lands last: B125, B123, B124, B150.

## Definition of done

From `mobile/`: `fvm dart format .`, `fvm flutter analyze`,
`fvm flutter test`; `cairn arch check`. No device step implied; a
horizon copy cannot be made on demand on a device.

Assumption: `CoreNotes.restore` is the only `Restore` sender this
screen needs.

## Risks

- A restore that lands while a remote change also re-reads: two reads
  in flight; `_readCount` already drops the older answer.
