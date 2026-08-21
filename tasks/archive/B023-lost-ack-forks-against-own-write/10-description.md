# Stop a lost ack forking a device against its own write

# Abstract

One lost push ack, and the device makes a conflict copy of its own text

# Context

A push whose ack never came back leaves the row in the outbox on purpose:
`U002` settled that the outbox deletes on ack rather than before it, and
wrote down why that is safe — *"a lost ack leaves the row queued, and the
server dedupes the resend on `client_change_id`."* The server holds up its
half: a replayed push stores nothing new and consumes no sequence.

**`B010` put a gate in front of that resend, and the resend no longer gets
there.** The device did not hear the ack, so `_ownSequences` never learned
which sequence its write occupied; the cursor did not advance either. The
next pull therefore hands the device its own version back, it applies it
like anybody else's, and `record_heads` moves to that version's change id —
while the queued row that produced it still names the *previous* version as
its parent. The gate compares the two, and they differ:

```text
flush n    push v2 (parent v1)  -> stored at seq 2, ack lost
                                   row stays queued, cursor unmoved

flush n+1  pull -> seq 2 comes back. _ownSequences is filled only from an
                   ack, so there is nothing to suppress it: the device
                   applies its own v2 and the head becomes v2.
           gate -> the queued row's parent is v1, the head is v2
                -> conflict -> keep-both -> a copy of its own text
```

Reproduced against the real engine with the existing fakes — a first version
from a sibling, a linear edit on top of it, and a push that stores and then
throws:

```text
PROBE head before: sibling-change-1
PROBE head after:  local-change-1 seq=2
PROBE rows left:   0
PROBE hold:        null
PROBE log:         [1/…/sibling-change-1, 2/…/local-change-1]
PROBE notes:       [1b4e28ba:typed here, f355dca6:Conflicted copy: typed here]
```

The existing test `a push whose ack was lost is replayed, not duplicated`
does not catch it because `queueLocalSnapshot` writes rows with **no
parent** — a root, which by definition cannot fork. Every edit to a note
that already has a version on the server has one.

What this costs is not data — both notes carry the same text and neither is
lost — it is the meaning of a conflict copy. ADR-0027 has one appear when
two devices edited one note; here one packet went missing, and the user is
told a story about a second device that does not exist.

Found while preparing `B022`, which needs the server side of this same
guarantee: a replayed push must not be refused for naming a stale version.
The two are independent. `B022` is the server refusing a genuine race; this
is the client manufacturing a fork that never happened.

# Goal

A push whose ack was lost is resent, or recognised as already delivered —
either way the device does not fork against its own write and does not mint
a conflict copy.

# Acceptance Criteria

- A linear edit whose push stored and whose ack was lost does **not**
  produce a conflict copy on the next flush.
- The note keeps exactly one record, and the outbox ends empty.
- Nothing is deleted before it is known delivered, so a push that genuinely
  failed still leaves its row queued (`U002`).
- A *real* fork is still caught: a queued row whose parent is a version
  another device replaced still resolves to keep-both
  (`doc/adr/0027-fork-detection-and-resolution.md`).
- A chain of this device's own queued rows still leaves the outbox together
  and is still linear by construction.
- The regression test drives a **non-root** version, since the existing
  lost-ack test cannot fail on this.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- `frontend/lib/sync/domain/sync_engine.dart` — `_isFork` (`:841`), the
  comparison that fires; `_ownSequences` (`:108`, `:212`, `:626`), filled
  only from an ack, which is why the echo is not suppressed; `_pushQueued`
  (`:573`), where `forgetDelivered` never ran.
- `frontend/test/sync/sync_engine_test.dart` — `a push whose ack was lost is
  replayed, not duplicated` (`:345`) and the `failNextPush` fake behind it,
  which already models "stored, then the ack was lost".
- `frontend/test/sync/outbox_gate_test.dart` — `queueEdit` takes a
  `parentChangeId`, which is what the reproduction needed.
- `U002` — the property this relied on: a lost ack leaves the row queued and
  the server dedupes the resend.
- `doc/adr/0027-fork-detection-and-resolution.md` §2 — the fork rule and the
  two exemptions it names (a root, and this device's own queued chain); a
  row that is already the head is a third case it does not consider.
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt`
  `store` — the server's half, which works: a replay is found and its
  sequence returned unchanged.
