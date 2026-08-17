# Show which records are held or quarantined, and act on them

# Abstract

The icon says something is wrong; nothing says which record or offers the
retry

# Context

Split out of `F001` on 2026-08-12. `F001` builds the ambient half: one sync
status in the sync layer, an app bar icon showing synced / waiting /
attention, coloured by the severity the owning domain declares, and one
sentence naming the remedy. What it deliberately does not do is name a
record or act on one.

Both resiliency ADRs ask for the half that is left, and they ask for it in
almost the same words:

- **ADR-0024 "What the user sees"** — a frozen record is shown read-only
  rather than hidden and says whose version it is; an edit already queued for
  it is described as waiting, not silently dropped; "a retry action is
  offered with the sanitized detail beside it".
- **ADR-0028 §5** — the offered actions are retry (re-assemble from the
  domain tables and try again), discard when superseded, and report with the
  sanitized detail per ADR-0024 §9: record id, kind, reason, error type,
  never the payload.
- **ADR-0026 §2** — a record on the read-only rung needs "this note has data
  from a newer app version; it is preserved and needs an update to be shown",
  which is the per-record form of the client-wide banner `F044` built.

Every read path and every action already exists on `SyncModule`:
`heldOutboxRows`, `heldOutboxDepth`, `quarantinedRecords`, `quarantineDepth`,
and `retryHeldRecord(recordId, kind)`. The detail types are constructed so
they cannot carry a payload — `OutboxHoldDetail` and `QuarantineDetail` have
no field one could hide in, which is what makes them safe to put in front of
a user who is expected to report their own bugs.

Prepared on 2026-08-13. The four questions the split left open were put to
the user and answered; they are recorded below as decisions, and they widen
this task from one surface to three. Preparing it surfaced a fifth question
about the reason vocabulary, argued and settled the same day — decision 5.

# Goal

Give the attention state somewhere to lead: which records are held or
quarantined, why, what it costs, and the action that clears it — and put the
same fact where the user meets the record, on its card in the list and in its
editor, so ADR-0024's "What the user sees" is built whole rather than in
halves. Where the reason vocabulary cannot express what the surface has to
say, fix the vocabulary rather than have the surface guess.

# Decisions

Settled with the user on 2026-08-13; each closes one of the questions the
split left open.

1. **The detail is a screen of its own**, pushed from the account screen's
   Sync tile the way "Devices and keys" pushes `DevicesScreen`. The account
   screen stays the incumbent `F001` left it, plain `Navigator` keeps
   ADR-0009 intact, and the entry is absent when nothing is held.

2. **A systemic hold raises an app-level banner**, in the notes-list stack
   beside `UpdateRequiredBanner` and `RecoveryKitBanner`, with an action
   opening that screen. This is ADR-0026's "Escalation, not lockdown"
   verbatim — "a held settings record is systemic and escalates to an
   app-level banner" — and the split of severity from loudness that ADR-0024
   §6 and ADR-0028 §6 set up. It hides while `updateRequired` is true, so the
   two banners never say the same thing twice.

3. **No discard button.** ADR-0028 §5's "discard when superseded" is already
   built and is not a user action: the gate lets a newer row past a
   permanently rejected one (`SyncEngine._gate`), and delivery drops the
   superseded held rows (`SyncEngine._pushQueued` →
   `SyncRepository.discardSuperseded`). Retry is the safe superset — it drops
   every held row for the record and re-assembles from the domain tables — so
   a manual discard could only cancel an undelivered edit while the icon went
   green over a stale server copy, which is the loss ADR-0024's "What the
   user sees" exists to prevent. Where a newer row exists the list says so in
   words instead. **Nothing in ADR-0028 changes**; §5's rule is satisfied by
   the engine rather than by a button, and this task is where that is written
   down.

4. **The per-note marker and the read-only editor are in scope**, which is
   the rest of ADR-0024's "What the user sees": a marker on the note's card,
   the frozen note opened read-only and saying it is showing this device's
   own last version, and a queued edit for it described as waiting.

5. **`frozenByInboundHold` splits into two reasons, in this task.** One word
   is written for two opposite facts: a version arrived and could not be read
   (a fault), and the record's owning domain is deliberately holding a
   version it could read perfectly well (ADR-0030's live editor, not a
   fault). `SyncEngine._holdFor` already tests them as two separate
   conditions and collapses the answers. The row is therefore missing the
   fact ADR-0028 §1 says a row must record — "a reason is a fact about the
   row, recorded on the row" — and every surface downstream would have to
   re-derive it by cross-referencing the quarantine, which is inference that
   is correct only while exactly two things can set the reason.

   So: `frozenByQuarantine` and `frozenByOwningDomain`. The freeze itself
   stays common to both, which is what ADR-0024's 2026-08-12 revision
   decided; only the recorded reason splits.

   **This widens ADR-0028 §1 from four reasons to five, and that is
   intended.** It is the same argument that decision's own 2026-08-12
   revision used to give `needs-a-newer-writer` its own reason rather than
   folding it into the third: the release rules are opposite — a repair or an
   upgrade there, the user closing an editor here — and "update this device"
   reads differently from "you are editing this". Four ADRs name the old
   reason and are revised in the same pass: ADR-0028 (§1 and a new revision
   entry), ADR-0024 (the 2026-08-09 revision names the reason, and the
   2026-08-12 revision's "which of the two withheld it makes no difference on
   the way out" is what this changes), ADR-0026 and ADR-0030 (both cite the
   name).

   It also settles a defect `F001` left behind: `SyncStatus` calls any held
   row an attention state, so a version arriving under an open editor turns
   the app-bar icon amber today. With the reason distinguished, that row is
   `waiting` — "something is outstanding and time alone will clear it",
   which is what `F001` defined `waiting` to mean.

# Acceptance Criteria

**The reason vocabulary**

- `frozenByQuarantine` and `frozenByOwningDomain` are separate reasons, each
  written by the condition that is true, and the gate asks the domain only
  when the quarantine has not already answered.
- A record held only by its owning domain reads as `waiting`, not
  `attention`: no amber icon, no banner, no entry on the records screen.
- ADR-0028 §1, ADR-0024's two revisions, ADR-0026 and ADR-0030 are revised in
  the same pass, and so are both architecture docs. Finished tasks' logs and
  results keep the old name — they record what was true when written.

**The records screen**

- Every held outbox row and every quarantined version is listed with its
  record, kind, reason and — where the server named one — its error code.
- A held row's reason is said in the user's terms, not the protocol's, and
  every `OutboxHold` reason and every quarantine error type is
  distinguishable: an edit waiting behind a conflict, a record needing a
  newer app, a record the server refused, a version that would not open.
- A row held by its owning domain is not listed here. It is not a fault, and
  it is reported where it is true — in the editor of the note it belongs to.
  It stays counted in `pendingChanges`, so the shell still says an edit is
  waiting to be sent rather than looking synced.
- Retry is offered where it can work — a `conflict` or `rejectedPermanently`
  row — and calls `SyncModule.retryHeldRecord`. It is not offered where the
  remedy is elsewhere, which is every other hold and every quarantined
  version.
- The report detail is copyable and provably free of payload content.
- A record needing a newer app says so with that remedy, distinctly from a
  record that is corrupt and wants a bug report.
- Nothing here shows note content: this list is about records, and the
  detail types have no field that could carry one.
- Where a newer row supersedes a held one, the row says so, and no discard
  action is offered (see decision 3).

**The shell**

- The account screen's Sync tile leads to the screen when, and only when,
  something is held or quarantined.
- A systemic-severity attention state raises the banner, which links to the
  screen; it stays down while `updateRequired` already explains the same
  thing.

**The note**

- A note with a held row or a quarantined version is marked on its card,
  with the reason on the marker rather than only in colour.
- A note this device may not write — it has a quarantined version, or its
  outbox is held `needsANewerWriter` — opens read-only: title, body, labels,
  pin and archive all refuse the edit, and the screen says the user is
  seeing this device's own last version and why.
- A note held only under ADR-0030's live-editor rule is **not** read-only and
  is not marked as a fault; that hold is the editor's own and clears when the
  session ends. Its editor says the edit goes out when the note is closed —
  the one place that row is worth reporting.
- A note with an undelivered edit says the edit is waiting, whether or not it
  is also read-only.

# Evidence

- `frontend/lib/sync/sync_module.dart:158-232` — the read paths and the
  retry, each documented as built for a surface that does not exist yet.
- `frontend/lib/sync/domain/outbox_hold.dart:53-83` — `OutboxHoldDetail`, the
  payload-free shape meant to be shown and copied.
- `frontend/lib/sync/domain/quarantined_record.dart:37-65` —
  `QuarantineDetail`, the same construction on the inbound side.
- `frontend/lib/sync/domain/unreadable_record.dart:33-77` — the error types a
  quarantined version can carry, each already written with what the user
  should be told about it.
- `frontend/lib/sync/domain/sync_engine.dart:563` and `:660-687` — the gate
  releasing a newer row past a rejected one, and delivery discarding what it
  supersedes: decision 3's evidence.
- `frontend/lib/sync/domain/sync_engine.dart:735-738` — the two conditions
  already separate, collapsed into one reason: decision 5's evidence.
- `frontend/lib/sync/domain/outbox_hold.dart:28-34` — the reason's own doc
  comment admitting it covers both causes, and citing both ADRs for it.
- `frontend/lib/notes/domain/note_service.dart:230-259` — `holdIfEditing` and
  `isHolding`: the hold is persisted in the notes slice
  (`notes/data/held_note_versions_table.dart`) and released by the domain
  that owns it. Sync asks through ADR-0023's routing seam and stores none of
  it, which is why this task changes the label and not the mechanism.
- `frontend/lib/sync/data/record_snapshots_table.dart:69` — `textEnum`, so
  the reason is stored by name and the rename is a data change on a schema
  still at v1.
- ADR-0024 "What the user sees", §6 and §9; ADR-0028 §5, §6 and §7; ADR-0026
  §2, its "Escalation, not lockdown" section and its cost section; ADR-0030
  for the hold that is not a fault.
- `doc/architecture.md:497-517` — "What is not built yet" names both halves;
  after `F001` the per-record half is this task.
