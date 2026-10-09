# Document the three reasons the core holds a change back

# Abstract

The live sync page names the three reasons the core holds a change back,
but it says only one way a row is refused for good, and it never says what
is not a hold: a full account, a signed-out device, a conflict. Nothing in
`cairn context` on the code that branches on a reason leads to that page,
so a developer building a sync screen finds the frozen old client's page
first, with five reasons, and writes branches that can never fire.

# Context

A held row is an outbox row the core will not send, with a typed reason
on it (`ADR-0028`). The outbox is the table of this device's sealed
changes waiting to go out. On main (f3c63e77) the core has three reasons:

```yaml
defined:
  core/crates/keepclone-sync/src/status.rs:68     enum HoldReason
  core/crates/keepclone-core/src/account.rs:725   the facade's copy
set:
  frozen-by-quarantine:  seal.rs:460, gate_hold — a row of the record from
                         the server is quarantined (not missing-history)
  needs-a-newer-writer:  seal.rs:465, gate_hold — the record's newest
                         applied row has min_write above GENERATION
  rejected-permanently:  push.rs:273 a record refused for good;
                         push.rs:292 a whole request refused;
                         push.rs:151 record_deleted the pull did not end
cleared:
  the first two:         seal.rs:74, gate, recomputed every pass
  rejected-permanently:  engine.rs:1220 retry_rejected,
                         engine.rs:1235 retry_rejected_record,
                         seal.rs:415 superseding_base (the next edit)
read by:
  core/crates/keepclone-core/src/application/status.rs:345   the remedy
  mobile/lib/sync/sync_words.dart:235   reasonForHeldRow, one line each
```

Where they are documented today:

```yaml
doc/architecture/sync-loop.md "The outbox gate":
  the three reasons and how each clears, since 2026-09-17 (610dc761)
core/doc/architecture/sync.md step 9:  one line naming the three
doc/adr/0028-outbox-gate.md:  decision 1 and the 2026-09-17 revision
frontend/doc/architecture/outbox-gate.md:  five reasons; frozen, read
  only, never edited (F117)
```

What is missing on the live page:

- Only one of the three ways into `rejected-permanently` is named there
  (`record_deleted`). The whole-request refusal is in the core page's
  status classification; the per-record refusal is implied.
- Nothing says which states are not a hold. A full account, a pass that
  ends signed out, needing an upgrade or unreachable, and a rejoin's
  re-read waiting all leave rows queued with no reason on them. A
  concurrent edit merges, and a device behind the horizon forks into a
  copy and a notice (`ADR-0040`, `ADR-0027`).
- `cairn context` on `status.rs`, `account.rs`, `application/status.rs`
  or `sync_words.dart` does not name the page. `ADR-0028`'s `binds:`
  names code only, and its `detail:` names the index
  `doc/architecture.md`.

Decided: `frozen-by-owning-domain` is gone and the record already says
so. `ADR-0030`, which introduced it, is superseded by `ADR-0040`, and
`ADR-0028`'s 2026-09-17 revision says "no domain holds a version". No
task is owed for it. The page states the present fact and does not name
the old reason.

Decided: `F115` is done and its screen has three branches, one per
reason. This task no longer guards that screen. It serves the next shell
(`F099`, the web client) and anyone changing the gate.

Decided: the page is `doc/architecture/sync-loop.md`, not a new page
under `core/doc/architecture/`. The gate's reasons span the push contract
and the screen, and the sync model is described once at the root.

# Goal

A developer building a sync screen reaches one page from the code that
branches on a hold reason, and that page says the three reasons, how a
row gets each and loses it, and what is not a hold.

# Acceptance Criteria

- `doc/architecture/sync-loop.md`'s gate section says, for each of the
  three reasons, every way a row gets it and every way a row loses it.
- The same section lists the states that are not a hold — a concurrent
  edit, a fork past the horizon, a full account, a pass that ends before
  pushing, a rejoin's re-read — each saying where the row is meanwhile.
- `cairn context` on the files that define or branch on a hold reason
  names that section.
- `core/doc/architecture/sync.md` and `mobile/doc/architecture/sync.md`
  point at that section rather than restate the reasons.
- `ADR-0028`'s `binds:` and `detail:` name `doc/architecture/sync-loop.md`.
- `cairn adr check` and `cairn arch check` are clean.

# Evidence

- `doc/architecture/sync-loop.md` "The outbox gate", read on f3c63e77
- `core/crates/keepclone-sync/src/status.rs:61-96`, `seal.rs:72-87,
  452-469`, `push.rs:150-163, 270-300`, `engine.rs:1217-1255`
- `cairn context` on `status.rs` and `sync_words.dart`: no line names the
  gate section
- `ADR-0028` (2026-09-17 revision), `ADR-0030` (superseded), `ADR-0040`
- `frontend/doc/architecture/outbox-gate.md:55-90` — frozen (`F117`)
