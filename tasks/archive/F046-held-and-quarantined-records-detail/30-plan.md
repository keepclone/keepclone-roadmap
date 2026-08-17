# Plan

## Analysis

Two things are missing, one under the other.

**The vocabulary is lossy.** `SyncEngine._holdFor` tests two separate
conditions and writes one word for both:

```dart
if (quarantined.contains(recordId) ||
    await _gateway.isFrozen(kind, recordId)) {
  return OutboxHold.frozenByInboundHold;
}
```

The first is a fault — a version arrived and could not be read. The second is
the record's owning domain deliberately holding a version it *could* read,
which today means ADR-0030's live editor and is not a fault at all. Any
surface that has to word the row would be inferring which one it was. Decision
5 splits the reason instead. The freeze stays common to both; only the
recorded fact splits.

**The facts are computed and thrown away.** `SyncStatusTracker` reads
`heldRowDetails()` and `quarantine.details()` together, hands both to
`SyncStatus.from`, and that factory keeps only their lengths. Three surfaces
now need the rows themselves and must agree with the icon — which is the
drift `F001` removed by making the status one value.

So the seam is: **the detail lists ride on `SyncStatus`**, and everything else
is a pure function of it. No second loader, no cubit polling, no count that
can disagree with a list.

Grouping the two lists by record is the one piece of domain logic worth
naming: a record can be held outbound *and* quarantined inbound, and what the
user is told depends on both. That is `RecordAttention`.

**The separation of concerns is already right and must stay that way.** The
live-editor hold is persisted in the notes slice
(`notes/data/held_note_versions_table.dart`), held by `NoteService.holdIfEditing`
and released by `NoteService.endSession`. Sync stores none of it; it asks a
yes/no question through ADR-0023's routing seam — `RecordGateway.isFrozen` →
`RecordHandler.isFrozen`, a virtual defaulting to `false`, exactly like
`heldInstead` inbound. That question is asked at gate time and not
subscribed to, because the gate is about to send bytes and needs an answer
that is true at that instant. **Do not move the hold, and do not add a
stream.** What changes is only which word the gate writes down.

`AppFlowyEditor` takes `editable: false` (confirmed in appflowy_editor 6.2.0,
`editor.dart:30`), which still allows copy and select-all — the right
behaviour for a note the user may read but not write.

## Implementation Strategy

Six steps, bottom-up; each compiles and is testable before the next.

### 1. Split the reason, and revise the ADRs that name it

`OutboxHold`: rename `frozenByInboundHold` → `frozenByQuarantine`, and add
`frozenByOwningDomain` beside it. The `frozenBy…` prefix stays because
"frozen in both directions" is ADR-0024's own term; what changes is that the
suffix now names the actual cause. Tighten the renamed value's doc — drop its
"or one a domain is deliberately holding" clause — and give the new one a doc
saying it is **not** a fault, that the owning domain releases it itself, and
that it is recomputed on every gate pass like the other three.

`SyncEngine._holdFor`, replacing the collapsed test:

```dart
if (quarantined.contains(recordId)) return OutboxHold.frozenByQuarantine;
if (await _gateway.isFrozen(kind, recordId)) {
  return OutboxHold.frozenByOwningDomain;
}
```

**Quarantine wins when both are true**, and the domain is asked only when it
has not — which is what the `||` did, kept deliberately: a record that is
both broken and open in an editor needs the remedy, not the reassurance.

Storage is by name (`textEnum<OutboxHold>()`), schema is at v1 and ADR-0026
records that there is no production data, so no migration is written. A dev
device holding a row under the old name will throw on read; clearing account
data is the answer, and it goes in the log rather than in a migration.

ADRs, all in this pass, per the repo rule that a decision is never changed in
isolation:

- **ADR-0028** — §1's block lists five reasons; a new revision entry makes
  the fifth's argument, mirroring how the fourth was argued.
- **ADR-0024** — the 2026-08-09 revision names the old reason; and the
  2026-08-12 revision's bullet "which of the two withheld it makes no
  difference on the way out" is exactly what this changes. It stays true of
  the *freeze* and becomes false of the *reason*, and the bullet must say so.
- **ADR-0026**, **ADR-0030** — both cite the name in passing; rename, and
  ADR-0030 gains the note that its hold now has a reason of its own.
- Both architecture docs' sync sections.

Finished tasks' `40-log.md` and `50-result.md` files also carry the old name.
**Leave them.** They record what was true when they were written, and the log
is append-only by rule.

### 2. Carry the details on the status

`SyncStatus` gains `final List<OutboxHoldDetail> held` and
`final List<QuarantineDetail> quarantined`, plus one named filter that every
aggregate reads:

```dart
/// The held rows that are somebody's problem. A row its owning domain is
/// holding is not one: it clears when that domain releases it, which is the
/// user closing the note they are typing in.
List<OutboxHoldDetail> get needingAttention =>
    held.where((row) => row.hold != OutboxHold.frozenByOwningDomain)
        .toList(growable: false);

int get heldRows => needingAttention.length;
int get quarantinedVersions => quarantined.length;
```

`_stateOf`, `_severityOf` and `_remedyOf` all take `needingAttention` rather
than `held`, so a domain-held row contributes nothing to state, colour or
remedy. It still lands in `waiting` on its own merit, because
`pendingChangeCount` counts every outbox row including held ones — so the
shell says "1 change waiting to be sent", which is true, instead of turning
amber. That is the `F001` defect decision 5 closes, and it is a two-line
change once the reason exists.

`SyncStatus.from` already receives both lists — stop discarding them.
`SyncStatus.unknown` takes `const []` for each.

Equality is load-bearing: the tracker republishes every five seconds and both
surfaces rebuild on a change, so the lists must compare by value.

- `OutboxHoldDetail` and `QuarantineDetail` get `==` / `hashCode` over their
  (all scalar) fields.
- `SyncStatus` compares with `listEquals` from
  `package:flutter/foundation.dart` and hashes with `Object.hashAll`. Use
  flutter's, not `package:collection`: `collection` is a transitive
  dependency only, and importing it directly trips
  `depend_on_referenced_packages`.

### 3. `RecordAttention` — one record's trouble, as one value

New `frontend/lib/sync/domain/record_attention.dart`:

```dart
class RecordAttention {
  final String recordId;
  final RecordKind? kind;             // null only for an undecodable version
  final List<OutboxHoldDetail> held;
  final List<QuarantineDetail> quarantined;

  bool get isFrozen;          // this device may not write the record
  bool get hasWaitingEdit;    // held.isNotEmpty
  bool get canRetry;
  bool get isHeldByItsDomain;
  bool get isSuperseded;      // a newer row is waiting behind a held one
}

List<RecordAttention> recordsNeedingAttention(SyncStatus status);
RecordAttention? attentionFor(SyncStatus status, String recordId);
```

Rules, decided — and note that with step 1 done, each reads straight off the
enum with nothing inferred:

- **`isFrozen`** — `quarantined.isNotEmpty`, or a held row with
  `needsANewerWriter`. Never `frozenByOwningDomain`: that record is writable,
  the user is writing it.
- **`isHeldByItsDomain`** — some held row is `frozenByOwningDomain`.
- **`canRetry`** — some held row is `conflict` or `rejectedPermanently`, and
  `quarantined.isEmpty`. Retrying a record whose inbound side is held only
  re-queues a row the next gate pass holds again.
- **`recordsNeedingAttention`** groups `status.needingAttention` and
  `status.quarantined` — so a record held *only* by its owning domain does
  not appear. `attentionFor` groups the full `status.held`, because the
  editor is the one surface that does report that row.
- **Order** — the order the details already arrive in: held rows oldest first
  (outbox `id`), then records that are only quarantined, in `seq` order.
  Predictable, and it needs no second sort key nobody can explain.

Pure functions over a value object, so the whole table is testable without a
database, a widget or a clock — the shape `SyncStatus.from` is tested in.

### 4. The words

New `frontend/lib/sync/presentation/record_attention_text.dart`, beside
`sync_status_text.dart` and for the same reason: one place, so the card's
tooltip, the screen's row and the editor's banner cannot drift.

`String kindLabelFor(RecordKind? kind)` → `Note` / `Labels` / `Settings` /
`Devices` / `Record of an unknown type`. In presentation, not on the enum:
`RecordKind`'s doc says it is "a name and nothing else".

`String reasonForRow(OutboxHoldDetail row)` (the plan first called both of
these `reasonFor`; Dart has no overloading, so the two are named for the
side they answer for):

| hold | sentence |
|---|---|
| `conflict` | This change is waiting behind a newer version of the record. It goes out once the two are reconciled. |
| `rejectedPermanently` | The server would not accept this change. *(append `Reason: <errorType>.` when non-null; `refused-whole-request` reads "The server refused the whole batch this change was in.")* |
| `frozenByQuarantine` | This change is waiting for a version of this record that this app could not read. |
| `frozenByOwningDomain` | This change goes out when you finish editing this note. |
| `needsANewerWriter` | This record was written by a newer version of the app. Update this app to edit it. |

The `frozenByOwningDomain` line is rendered **only by the editor** — the
records screen filters those rows out — but the switch is exhaustive over the
enum, so the branch exists and is tested.

`String reasonForVersion(QuarantineDetail version)`:

| errorType | sentence |
|---|---|
| `newer-payload-generation` | This record has data from a newer app version. It is preserved and needs an update to be shown. |
| `unknown-kind` | This is a kind of record this app version does not know. Update the app to see it. |
| `undecryptable-envelope` | This device does not have the key for this version yet. It applies once the key arrives. |
| `behind-a-held-version` | Waiting for an earlier version of the same record. |
| `malformed-envelope` | This version does not say what format it is in. It looks corrupt — please report it. |
| `malformed-payload` | This version could not be read at all. It looks corrupt — please report it. |
| `unreadable-payload` | This app could not make sense of this version. Please report it. |

The first is ADR-0026 §2's own wording, kept verbatim; that is the line the
ADR's cost section says is owed.

`String reportTextFor(RecordAttention)` composes the copyable detail from the
two types' `toString()`s plus `appVersion`. Payload-freedom is by
construction — neither type has a field that could carry one — and the test
asserts it against a fixture whose note body is a distinctive string.

### 5. The records screen, the entry and the banner

- `frontend/lib/sync/presentation/records_needing_attention_screen.dart` —
  `Scaffold` + `ValueListenableBuilder<SyncStatus>` over
  `recordsNeedingAttention(status)`. One `Card` per record: title
  `<kind> · <first 8 chars of record id>`, the reason lines beneath it, a
  `Retry` button when `canRetry`, and a `Copy detail` button always. Retry
  calls `SyncModule.retryHeldRecord(recordId, kind)`, then `refreshStatus()`,
  then a snackbar. Empty state: "Nothing is held. Everything this device has
  typed has reached the server." A record with a superseding row says so
  (decision 3) instead of offering an action.
- `account_screen.dart` — a `ListTile` under `_SyncTile`, rendered only when
  `status.needingAttention.isNotEmpty || status.quarantined.isNotEmpty`,
  pushing the screen exactly as the devices tile does. A note you are typing
  in must not put it there.
- `frontend/lib/sync/presentation/systemic_hold_banner.dart` — a
  `MaterialBanner` shown when `state == attention && severity == systemic &&
  !updateRequired`, with a "See what is held" action pushing the screen.
  Mounted in `notes_list_screen.dart` **after** `UpdateRequiredBanner` and
  before `RecoveryKitBanner`: it explains less than the update banner and
  more than the kit reminder. Both live in `sync/presentation`, so it pushes
  the screen itself rather than taking an injected callback — the injection
  on `SyncStatusIcon` exists only because its target is auth's.

### 6. The note: marker and read-only editor

- `note_card.dart` takes `final String? attentionMessage`. Non-null renders a
  small `Icons.sync_problem` in the title row, tooltipped and
  `Semantics`-labelled with the message. **A plain string, not
  `RecordAttention`**: notes' presentation has no business importing sync's
  domain types, and the widget test stays a widget test.
- `notes_list_screen.dart` — `_NotesBody`'s `GridView.builder` is wrapped in
  a `ValueListenableBuilder<SyncStatus>`; each card gets its message from
  `recordsNeedingAttention`, so a note held only by its own domain carries no
  marker.
- `note_editor_screen.dart` — wrap the built `Scaffold` in a
  `ValueListenableBuilder<SyncStatus>` and resolve
  `attentionFor(status, widget.noteId)` once. When `isFrozen`:
  `AppFlowyEditor(editable: false)`, `TextField(readOnly: true)` for the
  title, `LabelChipInput(enabled: false)`, and `onPressed: null` on pin and
  archive — every one of them assembles the same snapshot, so a pin that
  quietly queues a row the gate holds would make "read-only" a lie. Above the
  title, a banner: the reason sentence, plus "You are seeing this device's
  own last version of this note." When `hasWaitingEdit` and not frozen, the
  same strip says the edit is waiting, in one line and without the alarm
  colour — and that is where a `frozenByOwningDomain` row is reported, the
  one place it is true and actionable.
- `label_chip_input.dart` gains `this.enabled = true`: the add field is
  hidden and the chips lose their delete handle when false.

## Files to Modify

**New**

| file | what |
|---|---|
| `frontend/lib/sync/domain/record_attention.dart` | `RecordAttention` and the two pure lookups |
| `frontend/lib/sync/presentation/record_attention_text.dart` | the wording tables, `kindLabelFor`, `reportTextFor` |
| `frontend/lib/sync/presentation/records_needing_attention_screen.dart` | the list and its actions |
| `frontend/lib/sync/presentation/systemic_hold_banner.dart` | the escalation ADR-0026 asks for |
| `frontend/test/sync/record_attention_test.dart` | the grouping, the four predicates |
| `frontend/test/sync/record_attention_text_test.dart` | every hold and every error type; the report's payload-freedom |
| `frontend/test/sync/records_needing_attention_screen_test.dart` | rows, retry, copy, empty state |
| `frontend/test/sync/systemic_hold_banner_test.dart` | shown, hidden under `updateRequired`, and its action |

**Changed — the vocabulary**

| file | what |
|---|---|
| `frontend/lib/sync/domain/outbox_hold.dart` | the rename, the fifth value, both docs; `==` / `hashCode` |
| `frontend/lib/sync/domain/sync_engine.dart` | `_holdFor` writes the reason that is true |
| `doc/adr/0028-outbox-gate.md` | §1 lists five; a revision entry argues the fifth |
| `doc/adr/0024-unapplicable-records-are-quarantined.md` | both revisions: the freeze is common, the reason is not |
| `doc/adr/0026-payload-format-versioning.md`, `doc/adr/0030-versions-arriving-under-a-live-editor.md` | the name, and ADR-0030's hold now has its own |
| `frontend/test/sync/outbox_gate_test.dart`, `sync_engine_test.dart` | the split, both branches, and quarantine winning when both hold |

**Changed — the rest**

| file | what |
|---|---|
| `frontend/lib/sync/domain/sync_status.dart` | the two lists, `needingAttention`, value equality; the three derivations read the filter |
| `frontend/lib/sync/domain/quarantined_record.dart` | `==` / `hashCode` on `QuarantineDetail` |
| `frontend/lib/auth/presentation/account_screen.dart` | the tile that leads to the screen |
| `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` | the banner, and the status around the grid |
| `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart` | `attentionMessage` and its marker |
| `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` | read-only, and the strip that says why |
| `frontend/lib/notes/presentation/note_editor/widgets/label_chip_input.dart` | `enabled` |
| `frontend/test/sync/sync_status_test.dart` | a domain-held row reads as `waiting`, and contributes no severity |
| `frontend/test/auth/account_screen_test.dart` | the new tile, present and absent |
| `frontend/test/notes/…/note_card` and editor tests | marker, read-only, waiting edit |
| `frontend/doc/architecture.md` §"What sync says about itself" | the detail lists, `RecordAttention`, the five reasons, the three surfaces |
| `doc/architecture.md:497-517` | the first "What is not built yet" bullet is now built; and the reason list in the sync section |

## Task Checklist

1. Split the reason in `OutboxHold` and `SyncEngine._holdFor`; update
   `outbox_gate_test.dart` and `sync_engine_test.dart`, including a record
   that is quarantined *and* domain-held.
2. Revise ADR-0028, ADR-0024, ADR-0026, ADR-0030 and both architecture docs.
   Leave finished tasks' logs and results alone.
3. `OutboxHoldDetail` / `QuarantineDetail` value equality, with tests.
4. `SyncStatus` carries both lists, exposes `needingAttention`, and the three
   derivations read it. Prove a domain-held row is `waiting`, not
   `attention`. Existing status and tracker tests stay green.
5. `RecordAttention` + the two lookups, table-driven test.
6. `record_attention_text.dart` and its test — every `OutboxHold`, every
   error constant in `unreadable_record.dart`, and a `reportTextFor` case
   asserting a note body fixture appears nowhere in the output.
7. `RecordsNeedingAttentionScreen` and its widget test: a held row, a
   quarantined version, a record that is both, a domain-held row that is
   **absent**, retry calling through, copy, and the empty state.
8. The account screen tile, shown and hidden.
9. `SystemicHoldBanner`, mounted, with the `updateRequired` suppression.
10. `LabelChipInput.enabled`, then the editor's read-only path and its strip.
11. The card marker and the notes-list wiring.
12. `fvm flutter analyze` clean, `fvm dart format .`, whole suite green.

## Risks

- **This task is now four things: a vocabulary change, a seam, and three
  surfaces.** The user chose that deliberately (decisions 2, 4 and 5), and
  `ease` is scored down for it. If it has to be cut, the split lines are
  clean: step 1-2 is the vocabulary and could stand alone as a `T` task,
  steps 3-5 are the sync surface, steps 6 and 10-11 are the notes half.
- **Renaming an enum stored by name is a data change.** No migration is
  written because the schema is at v1 with no production data, but a dev
  device carrying a held row under the old name will throw when it is read.
  Say so in `40-log.md`, and clear account data rather than reaching for a
  migration.
- **The ADR edits are the risky part, not the code.** ADR-0024's 2026-08-12
  revision argues that the outward freeze is common to both holds; that
  sentence stays true and the one about the reason does not. Revise the
  bullet rather than deleting the paragraph — the record of why the freeze is
  shared is the part worth keeping.
- **Widening `SyncStatus` widens what rebuilds.** Every surface holding a
  `ValueListenableBuilder` on it now rebuilds when a *row* changes, not only
  when a count does. Value equality is what keeps the five-second tick from
  rebuilding anything when nothing moved; get it wrong and `F001`'s defect
  returns as needless rebuilds.
- **A retry that cannot help.** `retryHeldRecord` succeeds even when the
  record is quarantined; the row is simply held again on the next pass.
  `canRetry` is what keeps the button off those rows, so it is worth its own
  test rather than only a UI check.
- **The screen shows record ids, not titles**, so "which note is this?" is
  answered by the marker on the card rather than by the list. That is
  ADR-0024 §9's constraint and the reason step 6 is in scope at all.
