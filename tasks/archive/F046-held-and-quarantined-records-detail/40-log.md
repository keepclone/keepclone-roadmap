# Execution Log

## 2026-08-13 — agent — context read, dependency checked

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`, both
`CLAUDE.md` files, ADR-0024 (§2, §6, §9, "What the user sees", both
revisions), ADR-0026 (§2 and its 2026-08-12 revision), ADR-0028 (§1, §5,
§6, §7 and both revisions), ADR-0030, and the code each names: the sync
domain (`outbox_hold`, `quarantined_record`, `unreadable_record`,
`sync_status`, `sync_status_tracker`, `sync_engine`, `record_handler`,
`record_gateway`), `sync_repository`, `sync_module`, the three sync
presentation files, the account screen, the notes list, the note card, the
editor and `LabelChipInput`, plus `test/support/test_harness.dart`.

`F001` is `done`, so the ambient half this builds on top of exists.

**Nothing in the plan turned out to be wrong.** Two details worth
recording before the code:

- `RecordHandler.isFrozen`'s own doc comment names `frozen-by-inbound-hold`
  as well. It is code rather than an ADR, so it is corrected in the same
  pass as the enum; the prompt's "four ADRs and no others" is about
  `doc/adr/`.
- The reason is stored by name (`textEnum<OutboxHold>()`,
  `record_snapshots_table.dart:69`) on a schema still at v1 with no
  production data, so no migration is written. **A dev device holding a row
  under the old name will throw when the outbox is read.** Clearing account
  data is the answer; that is the accepted cost the plan's risk section
  names, and it is here so nobody goes looking for a migration.

**Next:** step 1 — split the reason in `OutboxHold` and
`SyncEngine._holdFor`.

## 2026-08-13 — agent — steps 1, 3 and 4: the vocabulary and the seam

`OutboxHold.frozenByInboundHold` is now `frozenByQuarantine`, with
`frozenByOwningDomain` beside it. `_holdFor` asks the quarantine first and
the domain only when the quarantine has not answered — the `||` kept as two
statements, so the recorded fact is the one that is true and the remedy
outranks the reassurance when both are.

`OutboxHoldDetail` and `QuarantineDetail` gained value equality;
`SyncStatus` now carries `held` and `quarantined` themselves rather than
their lengths, exposes `needingAttention` (everything but
`frozenByOwningDomain`), and derives state, severity and remedy from that
filter. `heldRows` and `quarantinedVersions` survive as getters, so
`sync_status_text.dart` and both existing surfaces were untouched.
Equality uses `listEquals` from `package:flutter/foundation` — not
`package:collection`, which is transitive only and would trip
`depend_on_referenced_packages`.

Tests: `outbox_gate_test.dart` gained a domain-held record (through the
real ADR-0030 path — `beginSession`, `markDirty`, a sibling version) and a
record that is quarantined *and* domain-held, which names the quarantine.
`sync_status_test.dart` gained a group proving a domain-held row reads as
`waiting`, keeps its place in `pendingChanges`, contributes no severity,
and is absent from `needingAttention` while still present in `held` — and
a group proving the status compares by value.

`test/sync/` green: 269 tests.

**Next:** step 2 — the four ADRs and both architecture docs.

## 2026-08-13 — agent — step 2: the decisions, and the docs that describe them

ADR-0028 §1 lists five reasons and gains a 2026-08-13 revision making the
fifth's argument, in the shape the fourth's was made — release rules, plus
the part that is new: one of the five is not a fault. ADR-0024's 2026-08-09
revision names `frozen-by-quarantine` and says what it used to be called;
its 2026-08-12 revision's bullet now separates *whether* a row goes out
(unchanged, common to both holds) from what is said about it (no longer
shared), and a new revision records that "What the user sees" is built.
ADR-0026 and ADR-0030 both had the name in passing; ADR-0030's new revision
says its hold's reason is its own and why that matters to what the shell
does. Nothing in ADR-0028 §5 was touched: no discard action, per decision 3.

**One ADR edit beyond the rename, and it is worth flagging.** ADR-0026's
cost section says its "This note has data from a newer app version…"
sentence is folded into the sync-status surface (`F001`); it is now
rendered per record here, so the section says so and a short revision entry
records it. That is the same file the prompt lists, not a fifth ADR.

Both architecture docs: the root one's gate paragraph lists five reasons,
says why the last two are separate words, and its "What is not built yet"
loses the two bullets this task closes — the per-record view and the
surface that says *which* record needs a newer app. The frontend one's gate
list and "What sync says about itself" are rewritten around the details
riding on the status, `RecordAttention`, the three surfaces, and why there
is no discard.

Finished tasks' logs and results keep the old reason name, as instructed.

## 2026-08-13 — agent — steps 5 and 6: one record's trouble, and its words

`RecordAttention` plus `recordsNeedingAttention` / `attentionFor` in
`sync/domain/`, grouped by insertion order — held rows in outbox order,
then records that are only quarantined in `seq` order — so no second sort
key had to be invented. `record_attention_text.dart` holds the wording
tables verbatim from the plan.

**Three deviations from the plan, all small:**

- **The two `reasonFor` functions are `reasonForRow` and
  `reasonForVersion`.** The plan gives both the same name; Dart has no
  overloading. The plan is corrected.
- **`RecordAttention.isSuperseded` was added.** The acceptance criteria ask
  the list to say in words that a newer row supersedes a held one, and no
  predicate in the plan's sketch answered it. More than one held row for a
  record means the newest supersedes the older ones — that is exactly what
  `SyncRepository.discardSuperseded` does when the newest is delivered.
- **`reasonForVersion` ends in a fallback.** The error types are `String`
  constants rather than an enum, so the switch cannot be exhaustive. It
  names the code it saw rather than inventing a remedy for it, and the test
  covers a constant from an imagined later release.

## 2026-08-13 — agent — steps 7 to 11: the three surfaces

`RecordsNeedingAttentionScreen`, `SystemicHoldBanner`, the account screen
tile, the card marker and the read-only editor. All five read
`SyncModule.status` and load nothing of their own.

**One thing the plan did not name, and it is a hole it would have left.**
The plan disables the title, the body, the label chips, pin and archive on
a frozen note — but the editor's app bar also has a **Labels** button that
pushes `LabelsScreen.select`, where the note's labels can be changed. That
assembles the same snapshot as everything else, so leaving it live would
make "read-only" a lie by exactly one route. It is disabled with the rest.

The card marker uses the warning token rather than `colorScheme.error`: a
held note costs the account one note, which is the severity its own domain
declares, and the icon already renders `local` that way.

The retry test drives the real thing — a real note, a real queue row, the
row held the way the gate holds it — so what it proves is that the button
drops the row and marks the record dirty, not that a fake was called.

## 2026-08-13 — agent — validation

`fvm flutter analyze`: no issues. `fvm dart format .`: 9 files changed,
then clean. `fvm flutter test`: **592 passed, 9 skipped** — the skips are
`test/integration/`, which skips itself when the backend is unreachable.

New tests: `record_attention_test.dart` (15),
`record_attention_text_test.dart` (16),
`records_needing_attention_screen_test.dart` (10),
`systemic_hold_banner_test.dart` (5). Extended:
`outbox_gate_test.dart` (+2, including a record that is quarantined *and*
domain-held), `sync_status_test.dart` (+7), `account_screen_test.dart`
(+3), `note_editor_screen_test.dart` (+7),
`notes_list_screen_test.dart` (+3).

**Left for whoever runs a dev build:** a device holding an outbox row under
`frozenByInboundHold` will throw when the outbox is read, because the
reason is stored by name on a v1 schema. Clearing account data is the
answer; no migration was written, per the plan.
