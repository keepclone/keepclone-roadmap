# Execution Log

## 2026-08-10 — design, before any code

Read the description, prompt, plan, ADR-0022/0023/0024, and the code the
task names. Modelled the change before implementing it, at the user's
request; the model is the source for what follows.

### What the code actually looks like now

- `SyncRepository.applyRemote` switches on `payload.kind` and carries
  `_applyLabels`, `_applySettings`, `_applyDevices` (notes already delegate
  since `T004`).
- Only two modules exist: `AuthModule` and `SyncModule`. `notes/` and
  `settings/` have none, so "each feature registers through its `Module`"
  means creating `NotesModule` and `SettingsModule`.
- Both existing modules **take** their dependencies rather than building
  them (`AuthModule` takes `AuthService`, `SyncModule` takes
  `SyncRepository`); repositories are built in `main.dart`.

### The shape decided

- `sync/domain/record_router.dart`: `RecordRouter` (register / handlerFor /
  requireEveryKindRegistered) plus `RecordHandler`, an entry class rather
  than a function so B010, F042, F043 and open question 2 each get a member
  without reopening the registry.
- One handler per kind in the owning feature's `domain/`.
- Id adoption moves *into* `LabelRepository.applyRemote` and
  `DeviceNameRepository.applyRemote`, which already hold
  `SettingsRepository`; both gain the record id as their first argument,
  matching `NoteRepository.applyRemote`.
- The republish rule: `SettingsRepository` announces that its labels
  pointer moved; `LabelRepository.scheduleFullPush` is subscribed to that
  by `NotesModule`. Awaited listeners, not a stream — the push half of the
  same flush follows immediately, and a microtask-later republish would
  miss it.
- Errors are `StateError`, never `FormatException`: `SyncEngine` swallows
  the latter to skip an unreadable record, and a wiring mistake must not
  look like one.
- The router is built in `main.dart` (because `SyncRepository` needs it),
  filled by the modules in `App.initState`, and asserted complete there.

### Corrections to the plan

- **`30-plan.md` claims "the existing test pins" the once-per-divergence
  property of the labels republish. There is no such test** — nothing under
  `test/` references `scheduleFullPush`. The rule is unpinned today. It
  will be pinned against current behaviour before the move, not after.

### Raised for decision rather than taken silently

1. Whether the new modules publish their repositories as providers
   (recommended: yes) or register handlers only.
2. Whether the new modules build their repositories (ADR-0022 read
   literally) or take them like the two existing modules do
   (recommended: take, for this task).
3. The predicate `previous != null && previous != snapshot.labelsRecordId`
   fires a full label republish for a settings snapshot carrying **no**
   labels pointer, even though `applyRemote` keeps this device's own
   pointer in that case. Recommended: fix it while moving it, with a test
   naming the case.

Model published for review; implementation held until those three are
settled.

## 2026-08-10 — the design was widened, and the task was rewritten

The first draft above was reviewed and rejected on four counts, all of them
right:

1. **The registry only routed inbound.** The outgoing direction had no task
   anywhere on the board (84 checked) and the same fault with a worse
   symptom — `SnapshotQueue` reads five feature tables.
2. **Settings and labels are not coupled at the application layer.** Every
   pointer read in `lib/` exists to feed the queue an id. The coupling is
   addressing, and it disappears once the glue resolves the address.
3. **A router call does not belong in a repository.** `SyncRepository`
   should lose `applyRemote` entirely rather than gain a lookup.
4. **A handler should sit under a service, not over a repository.** The
   client has no business-logic layer; the repository is standing in for
   one.

Settled with the user over several rounds:

- `RecordGateway` owns the registry and both directions. One
  `RecordHandler<P>` per kind, in the feature that owns the kind.
- Outbound is `markDirty()` — a trigger, not a payload — with assembly
  called back when the quiet ends. Design A (payload at the call site) was
  argued and rejected: it would serialise the whole label set per rename
  and leave the dirty row with nothing to recover from.
- The service binds `apply` and `assemble` in one call, which inverts the
  dependency and removes the cycle; a `RecordPublisher` handle was proposed
  and withdrawn once that inversion made it unnecessary.
- `RecordKind` stays an enum in `sync/`: a closed set is what makes the
  launch-time completeness check possible, and both tables store it.
  `keepsOnlyNewestVersion` moves off it onto the handler.
- Payload types move into their domains. `sync/domain/labels_snapshot.dart`
  importing `notes/domain/label_entry.dart` was the tell.
- Sealed `RecordKind` subtypes and a kind type parameter were both
  proposed and dropped: sealed subtypes cannot live outside the declaring
  library, and the type parameter is erased exactly where the wire boundary
  would need it.

Three calls the user made explicitly on 2026-08-10: the layering task
reaches reads as well as writes; the absent-pointer republish is corrected
here rather than filed; `T006` and `T007` are deprecated as absorbed.

ADR pass done first: ADR-0023 rewritten for both directions, with revisions
to 0022 (the service layer), 0018 (payload types, and the republish's
owner) and 0016 (the dirty set, and the transaction's owner). Both
architecture docs updated, and `frontend/doc/record-gateway.svg` added.

`T016` was cut ahead of this task and this one now depends on it. Rewrote
`10-description.md`, `20-prompt.md` and `30-plan.md` against the settled
design; re-scored ease 4 → 2 and impact 7 → 8. Status stays `ready`;
nothing under `lib/` has been touched.

## 2026-08-10 — preparation compliance pass

- **Actor:** execution agent, at the user's request.
- **Action:** audited this task and `T016` against
  `doc/roadmap/skills/task-prepare.md` and `instructions.md`, and fixed
  four violations.
- **Reasoning:**
  - `ready → deprecated` is not an allowed transition. `T006` and `T007`
    were moved straight there; redone as `ready → backlog → deprecated`.
  - "Preserve existing knowledge" — the rewrite of `10-description.md`
    dropped reasoning that is still valid: why the vocabulary stays
    `record` and not `message`, why the routing key must never become a
    wire field outside the payload, and why there is one handler and one
    binding per kind. Restored as settled decisions rather than as the
    open questions they used to be.
  - The `E07` epic description carries a task table nobody updated: it
    still named this task by its old title and did not list `T016`.
  - Editing `T005`'s Goal left its own prompt and plan naming
    `NoteRepository`, and `T001`'s note left the same drift. Both
    reconciled, and all three cross-referenced tasks (`T005`, `T001`,
    `T013`) scored rather than left blank, since the rules require a
    re-score whenever a definition changes.
- **Next planned step:** phase 3, implementation, starting with `T016`.
  Nothing under `lib/` has been touched.

## 2026-08-11 — re-prepared against the code `T016` shipped

**Actor:** preparation agent (`task-prepare.md`).
**Action:** re-grounded the description, prompt and plan against `lib/` as it
stands after `T016`; no design decision reopened and nothing removed except
statements that had become false.
**Reasoning:** `T016` moved every rule this task routes up a layer, so the
task named classes that no longer hold what it said they held. An executor
would have gone looking for `LabelRepository`'s `SettingsRepository` and not
found it.

### What was false, and now is not

- `SyncRepository` imports four feature **services**, not repositories.
- The pointer coupling is `LabelService`/`DeviceNameService` →
  `SettingsService`. Still three call sites, still pure addressing, still
  entirely this task's to remove — only the layer changed.
- `SnapshotQueue` reads **six** domain tables, not five. Its five
  `_assemble*` methods and two feature imports are unchanged.
- The zone rail now exists: `Transactor.inTransaction`, built by `T016`.
  `requireTransaction` is a thin rail over it rather than something to
  invent.

### Added, because an executor would otherwise rediscover it

- Every `SnapshotQueue.schedule*` call site with line numbers — that list is
  exactly the set of calls `markDirty()` replaces — and the note that
  `flush`/`flushAll` are cadence and stay.
- `keepsOnlyNewestVersion`'s definition and both its readers.
- `NotesModule` builds two services, so it registers two handlers.
- `test/support/test_services.dart` is shared wiring for ten test files and
  has to register the handlers too, or a test passes against a registration
  the app never performs.
- `LabelService.purge` queues note records. It is `T005`'s to close and must
  not pull the note handler into `LabelService`.

### Left alone deliberately

`snapshot_queue.dart:190-193` still describes the outgoing direction as
"`T015`'s open question", which ADR-0023's rewrite settled. It is source, not
a task file, and this skill may not touch source; it is recorded in Evidence
so it goes with the method it documents.

### Score

`ai_confidence` 5 → 4. The acceptance criteria were edited, which resets it,
and the re-grounding in this same pass is what earns the 4 back. The one
judgement taken without asking is named in `ai_confidence_reason`.

### Next planned step

Execution, once `T016` leaves review.

### One call taken during this pass, rather than left open

The criterion said "the service binds `apply` and `assemble` and unbinds on
dispose". After `T016` no service has a `dispose()` — `SettingsModule` and
`NotesModule` dispose empty, and nothing else in those features has a
lifetime. Rather than leave the executor to invent one, the criterion now
says the **module** holds the unbind closure and calls it in its own
`dispose`, which is what `core/module.dart` already contracts for. It is a
consequence of the module shape, not a new design branch, but it is named
here because it was not settled with the user.

## 2026-08-11 — implementation

**Actor:** execution agent (`task-execute.md`).
**Action:** built the gateway and moved both directions onto it. `ready →
in-progress → review`.
**Reasoning and what it cost is below; the summary is `50-result.md`.**

### The republish was pinned first, as the prompt required

Four tests written against `SyncRepository.applyRemote` as it stood, run
green before anything moved: a moved pointer republishes to the new id, it
fires once per divergence, an unchanged pointer republishes nothing, and a
device with no labels of its own republishes nothing. Then the fifth — an
incoming snapshot naming *no* pointer republishes nothing — which failed
against the old predicate exactly as expected, and is the one behaviour this
task changes. All five now drive `RecordGateway.receive` instead, and two
more cover the devices recovery that never existed.

Comparing the stored pointer *across* the apply rather than against the
payload is what makes the corrected predicate self-explaining: the apply
already keeps this device's pointer when the incoming record names none, so
"before == after" is precisely "nothing moved".

### Five decisions taken during execution, none of them reopening the design

1. **`RecordGateway`'s constructor takes the queue and installs the
   assembler on it.** The two genuinely need each other. Tying them in one
   place beats a queue that can be built half-wired and fails at the first
   flush rather than at startup.
2. **`receive` runs the whole apply in one transaction.** ADR-0024 asks for
   it, and the republish is a write that must commit with the settings record
   that caused it. Recorded as a revision on ADR-0024, whose decision 1 named
   the two kinds that were not yet atomic.
3. **The tombstone branch and the purge ledger stayed in `SyncEngine`.** Both
   are sync's own bookkeeping, and the ledger is written from the push side
   too, so moving either into the gateway would have split one concern in
   half. `receive` returns the kind it routed to, which is all the engine
   needs to ask `keepsOnlyNewestVersion`.
4. **`RecordHandler.knownAddress` was added** — one member beyond the five
   the criteria list, with a null default. Without it `SyncEngine` keeps
   `SettingsService` for bootstrap's two addresses, and "`sync/` imports no
   feature code" stays false for the reason the task did not name.
5. **`SettingsService.settingsRecordId` moved to `SettingsRecordHandler`.**
   It was a service naming a record id, which the criteria forbid; deriving
   it is addressing, and addressing is the handler's. `SettingsService` no
   longer holds `RecordIds` at all.

### What did not move, deliberately

- `sync/` still imports `auth`'s `Session` and `Keyring` — in `sync_module`,
  `record_ids` and `sync_codec`. Those are the session and the account keys,
  not a record shape, and no ADR or task names them as a fault. Stated in
  `50-result.md` rather than silently counted as done.
- `LabelService.purge` still marks *note* records dirty. `T005`'s, as the
  plan said; the note handler was not pulled into `LabelService`.
- `scheduled_snapshots` keeps its name. No schema change was allowed, and the
  table is still what it says: records whose next snapshot has not been taken.

### Documentation touched beyond the component doc

`frontend/doc/architecture.md`'s figure note flips from decided to built, and
the two flow descriptions gained addressing, the three arrival reactions and
the startup assert. Four ADRs carry factual corrections where this change
made a sentence about the code false — 0016 (`schedule*` → `markDirty`, and
"five repositories", which `T016` had already made wrong), 0017
(`SyncRepository.applyRemote` registering labels), 0018 (the republish's
mechanism, and devices getting it too) and 0024 (a revision noting decision
1's prerequisite is met). ADR-0023 goes `unbuilt → built`, in the file and in
the index. No decision was changed.

**Next planned step:** review.
