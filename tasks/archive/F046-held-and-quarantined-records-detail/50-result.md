# Result

## Commit

```
feat(sync): say which record is held, and offer the way out

The icon said something was wrong and nothing said which record. The two
detail lists now ride on `SyncStatus` rather than being counted and thrown
away, `RecordAttention` groups them by record instead of by direction, and
three surfaces render that one value: a records screen reached from the
account screen, an app-level banner for a systemic hold, and the note
itself — a marker on its card, and a read-only editor for a record this
device may not write, saying it is showing this device's own last version.

Underneath, `frozen-by-inbound-hold` splits into `frozen-by-quarantine` and
`frozen-by-owning-domain`. One word was written for two opposite facts: a
version that could not be read, and a version a domain is deliberately
holding while the user types. The gate already tested them separately and
collapsed the answers, so every surface downstream would have had to
re-derive which it was. It also closes a defect F001 left behind — a
version arriving under an open editor turned the app bar amber; that row now
reads as `waiting`.

No discard action, deliberately: ADR-0028 §5's "discard when superseded" is
the engine's, and retry is the safe superset (ADR-0028, ADR-0024, ADR-0026
and ADR-0030 revised).
```

## Summary

`F001` built the ambient half — one status, one icon, one sentence. This is
the half that names a record and acts on it, which is what ADR-0024's "What
the user sees", ADR-0028 §5 and ADR-0026 §2 have all been asking for.

**The seam is that the detail lists ride on the status.** `SyncStatus`
carries the `OutboxHoldDetail`s and `QuarantineDetail`s themselves, not
their lengths, so the screen that names a record and the icon that counts
them cannot disagree — a second loader beside the status would be `F001`'s
defect again, one layer up. Everything else is a pure function of that
value.

**The reason vocabulary was lossy, and the fix is the foundation of the
rest.** `SyncEngine._holdFor` tested two conditions and wrote one word for
both. Now the quarantine is asked first and the domain only when the
quarantine has not answered, so a record that is both broken and open in an
editor records the fault — the remedy outranks the reassurance.

**One of the five reasons is not a fault**, and that is the whole point of
splitting it. `SyncStatus.needingAttention` is `held` minus the rows held by
their owning domain, and state, severity and remedy all read the filter. The
row stays inside `pendingChanges`, so the shell says an edit is waiting
rather than looking synced — and no amber icon, no banner, no marker, no
entry on the records screen. Its one report is the editor's own strip:
"This change goes out when you finish editing this note."

**Nothing shows note content.** The screen names records by kind and the
head of their id; "which note is that?" is answered by the marker on the
note's own card. Both reportable types are constructed so that they have no
field which could carry a payload, which is what makes `Copy detail` safe.

**No discard button**, per the task's decision 3. The engine already drops a
held row the moment a newer version of the record is delivered; the retry
drops every held row and re-assembles from the domain tables. A discard the
user could press could only cancel an undelivered edit while the shell went
quiet over a stale copy on the server. Where a newer row is waiting behind a
held one, the list says so in words.

## Changes

**The vocabulary**

- `OutboxHold.frozenByInboundHold` → `frozenByQuarantine`, plus
  `frozenByOwningDomain`. `SyncEngine._holdFor` writes whichever is true,
  quarantine first. `RecordHandler.isFrozen`'s doc names the reason a yes
  now records.
- Stored by name on a v1 schema with no production data, so no migration —
  a dev device holding a row under the old name throws on read, and
  clearing account data is the answer (`40-log.md`).

**The seam**

- `SyncStatus` carries `held` and `quarantined`, exposes `needingAttention`,
  and keeps `heldRows` / `quarantinedVersions` as getters over them, so
  `sync_status_text.dart` and both existing surfaces were untouched.
- Value equality on `SyncStatus`, `OutboxHoldDetail` and `QuarantineDetail`
  — `listEquals` from Flutter's foundation, not `package:collection`, which
  is transitive only. Without it the five-second republish would rebuild the
  notes grid.

**New**

- `sync/domain/record_attention.dart` — `RecordAttention` and the two pure
  lookups. `recordsNeedingAttention` groups the filtered list;
  `attentionFor` groups all of it, because the editor is the one surface
  that reports its own note's domain hold.
- `sync/presentation/record_attention_text.dart` — the wording tables, the
  kind labels, the editor's lines, the card's messages, and the copyable
  report.
- `sync/presentation/records_needing_attention_screen.dart` — the list, the
  retry, the copy, the empty state.
- `sync/presentation/systemic_hold_banner.dart` — ADR-0026's "Escalation,
  not lockdown", down while `UpdateRequiredBanner` is up.

**The shell and the note**

- `account_screen.dart` — a tile that appears only when something is held.
- `notes_list_screen.dart` — the banner between the other two, and the grid
  wrapped in the status so each card can carry its own message.
- `note_card.dart` — `attentionMessage`, a plain sentence rather than sync's
  own type, rendered as a tooltipped and semantics-labelled marker.
- `note_editor_screen.dart` — read-only for a frozen record: title, body,
  labels, pin, archive **and the app bar's Labels button**, which the plan
  did not name and which pushes a screen that assembles the same snapshot.
- `label_chip_input.dart` — `enabled`, which hides the add field and takes
  the delete handles off the chips.

## Tests

`fvm flutter test`: **592 passed, 9 skipped** (the skips are
`test/integration/`, which skips itself when the backend is unreachable).
`fvm flutter analyze`: no issues. `fvm dart format .`: clean.

New: `record_attention_test.dart` (15), `record_attention_text_test.dart`
(16), `records_needing_attention_screen_test.dart` (10),
`systemic_hold_banner_test.dart` (5).

Extended: `outbox_gate_test.dart` (+2 — a record held under a live editor
through the real ADR-0030 path, and one that is quarantined *and*
domain-held, which names the quarantine), `sync_status_test.dart` (+7 — the
non-fault reads as `waiting`, contributes no severity, stays in the pending
count, and the status compares by value), `account_screen_test.dart` (+3),
`note_editor_screen_test.dart` (+7), `notes_list_screen_test.dart` (+3).

Worth naming: the wording test walks **every** `OutboxHold` and every error
constant in `unreadable_record.dart` and asserts the sentences are all
distinct, so a value added later cannot reach a user through a fallback.
The payload-freedom test builds a record holding every hold and every error
type at once and asserts a distinctive note body appears nowhere in the
report.

## Documentation

- **ADR-0028** — §1 lists five reasons; a 2026-08-13 revision argues the
  fifth in the shape the fourth was argued, and records that §5's discard is
  the engine's rather than a button. Nothing else in it changed.
- **ADR-0024** — the 2026-08-09 revision names `frozen-by-quarantine`; the
  2026-08-12 revision's bullet now separates *whether* a row goes out
  (common to both holds, unchanged) from what is said about it (no longer
  shared); a new revision records that "What the user sees" is built.
- **ADR-0026** — the rename, plus a revision recording that §2's own
  sentence is now rendered per record, and the cost section says so.
- **ADR-0030** — the rename, plus a revision saying its hold's reason is now
  its own, that nothing about the hold or its ownership changed, and what
  the shell does differently as a result.
- **`doc/architecture.md`** — the gate's five reasons, why the last two are
  separate words, and the two "What is not built yet" bullets this closes
  are gone.
- **`frontend/doc/architecture.md`** — the gate list, and "What sync says
  about itself" rewritten around the details on the status,
  `RecordAttention`, the three surfaces, and why there is no discard.

Finished tasks' `40-log.md` and `50-result.md` keep the old reason name:
they record what was true when they were written.

## Follow-up

- **Nothing is blocked.** Every acceptance criterion in `10-description.md`
  is met.
- The records screen shows record ids rather than titles, which is ADR-0024
  §9's constraint. If a user ever needs to go from a held record to its
  note, the marker on the card is the route today; a tap-through from the
  screen would need the sync layer to ask a domain for a name, which is the
  coupling ADR-0023 removes.
- `_headlineFor` and `_frozenReasonFor` each end in a defensive sentence for
  a `RecordAttention` that could not be built — unreachable through the two
  lookups. If `RecordAttention` ever gains a constructor that can produce an
  empty one, those become live branches.
