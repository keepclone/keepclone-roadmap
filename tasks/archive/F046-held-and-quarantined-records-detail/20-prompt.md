# Execution Prompt

Implement `F046` in `frontend/`. Read, in this order:

1. `10-description.md` — why this exists, the four decisions, the acceptance
   criteria you will be reviewed against.
2. `30-plan.md` — the seam, the wording tables, the file list, the checklist.
3. `frontend/CLAUDE.md` and the root `CLAUDE.md`.
4. ADR-0024 ("What the user sees", §6, §9), ADR-0026 (§2 and "Escalation, not
   lockdown"), ADR-0028 (§5, §6, §7), ADR-0030.

## What to build

A vocabulary fix, one seam, three surfaces — in the order the plan's
checklist gives:

- **Split `frozenByInboundHold`** into `frozenByQuarantine` and
  `frozenByOwningDomain`, revise the four ADRs that name it and both
  architecture docs, and let a row held only by its owning domain read as
  `waiting` rather than `attention`.
- **A records screen** in `sync/presentation`, listing every held outbox row
  and every quarantined version with its record, kind, reason and error code,
  offering retry where it can work and a copyable payload-free detail always.
- **The way in**: a tile on the account screen when something is held, and a
  banner in the notes list when the severity is systemic.
- **The note**: a marker on its card, and a read-only editor for a note this
  device may not write, saying it is showing this device's own last version.

## Rules that are not negotiable here

- **The wording tables in `30-plan.md` are the copy.** They were argued
  against the ADRs; do not paraphrase them. ADR-0026 §2's sentence in
  particular is quoted from the ADR.
- **No discard action.** Decision 3 in `10-description.md` explains why, and
  it is a decision, not an omission. Do not add one, and do not edit
  ADR-0028.
- **Change the label, never the hold.** The live-editor hold belongs to the
  notes domain: its table, its write, its release. Sync asks a yes/no
  question through ADR-0023's routing seam and asks it at gate time, because
  the gate is about to send bytes. Do not move that state into sync, do not
  turn it into a stream, and do not make the queue skip assembly while a
  record is held — ADR-0030 §2 deliberately materialises buffered edits into
  rows the gate can see. All that changes is which word the gate records.
- **A domain-held row is not a fault.** It is not `attention`, gets no
  marker, does not make the editor read-only, and is not listed on the
  records screen. Its one report is the editor's own strip, and it stays
  inside `pendingChanges` so the shell says an edit is waiting rather than
  looking synced.
- **Nothing shows note content.** Neither detail type has a field that could
  carry a payload; keep it that way, and prove it in a test that uses a
  distinctive note body as a fixture.
- **One value.** The detail lists ride on `SyncStatus`; no surface loads them
  itself, and nothing keeps a second copy. Value equality on the status is
  what stops the five-second tick rebuilding the tree.

## Definition of done

- Every acceptance criterion in `10-description.md` is met.
- `fvm flutter analyze` clean; `fvm dart format .` leaves nothing changed;
  `fvm flutter test` green, with failures reported as output rather than
  summarized.
- Tests use `package:checks` and hand-written fakes, and are named after the
  behaviour.
- ADR-0028, ADR-0024, ADR-0026 and ADR-0030 revised in the same pass as the
  code, per the plan's step 1, and both architecture docs with them. Those
  four and no others: if you find a fifth whose reasoning the change touches,
  stop and say so rather than editing it. Finished tasks' `40-log.md` and
  `50-result.md` keep the old reason name — they are history.
- `40-log.md` appended as you go; `50-result.md` written at the end with a
  Conventional Commit proposal.
