# Result

A shell hands the core its lifecycle and draws what it is told. When a
pass is due, what the app says about sync, what is held back and why,
the copies a fork kept, and the settings, labels and devices are the
core's answers now — typed, already classified, and reached through the
one command vocabulary.

## What changed

```yaml
the engine observes (keepclone-sync):
  status.rs   SyncStatus gains queued_records and last_pull_at; PassMoved
  engine.rs   meta / set_meta, owes_uploads, owes_edits, last_pass_moved,
              retry_rejected_record
  pass.rs     the received and sent counters, cleared at the top of a
              pass and of the exit flush
  apply.rs    apply_pulled answers "work this device did not write"
  observations.rs  10 tests, one per addition
the facade (keepclone-core):
  account.rs  AccountState, RecordKind, RowKind and HoldReason restated
              here, so HeldRow and QuarantinedRow carry no Strings;
              AccountStatus gains queued_records, last_pull_at and
              has_undelivered_work; typed settings accessors over
              keepclone_document::Settings; pass-throughs for the
              engine's new observations
the vocabulary (application/messages.rs, additive):
  Command  +23  Status Schedule Lifecycle TransferPass HeldRows
                RetryHeld Notices AcknowledgeNotice Settings
                SetTrashWindowDays SetSnapshotCadenceSeconds
                MarkRecoveryKitSaved SetNoteSort TrashDueUnder Labels
                CreateLabel RenameLabel TrashLabel RestoreLabel
                PurgeLabel Devices RenameDevice RevokeDevice
  Reply    +10  Status Schedule TransferFinished HeldRows Notices
                Settings TrashDueUnder Labels LabelCreated Devices
  Failure   +8  NoHeldRow NoSuchNotice NoSuchLabel LabelNameEmpty
                LabelNameInUse NoSuchDevice ThisDeviceCannotBeRevoked
                OutOfRange
  CoreEvent +1  NoticeRaised — and StatusChanged, declared by F107, is
                raised here
  new types     LifecycleEvent Schedule Transfer Status Activity Health
                Loudness Severity Remedy AccountState HeldRow
                QuarantinedRow RecordKind RowKind HoldReason Notice
                NoticeCause Settings AccountSettings DeviceSettings
                Label Device
the surface (application/, six new files):
  sync.rs      the schedule rule, the lifecycle command, the transfer
               pass, record_pass, restate()
  status.rs    health, severity, loudness, the two remedies, the
               activity latch and its floor, stale and stuck,
               watching_since, next_status_change_at
  rows.rs      HeldRows, RetryHeld, Notices, AcknowledgeNotice,
               raise_notices, and the row conversions
  settings.rs  both halves, the bounds, the note sort, TrashDueUnder
  labels.rs    the six label commands
  devices.rs   the three device commands
```

`F107`'s and `F108`'s variants were not renamed, reshaped or reordered,
and `T026`'s were kept whole through the rebase onto it.

## The claims, and what pins each

```yaml
the schedule is the core's and the timer the shell's:
  tests/application_sync.rs — a pass is due five seconds after the last
  and not sooner; none is due while signed out, below the API floor or
  in the background; the core holds no timer, which the test shows by
  moving the fixture's clock and asking again
lifecycle is a command, and each of the three means something:
  foreground makes one due now; background and going away each seal and
  send what is owed; going away leaves the schedule as it stands
a status that says synced when it is not — the permanent failure:
  a pass that pulled a page and then failed answers Blocked and not
  Downloading; last_synced_at moves only when the pull drained; an
  account with rows queued never answers a status a shell could draw as
  everything is synced. has_undelivered_work is three questions, not
  one: a queued row, an edit not sealed yet, a picture not uploaded
a label operation that loses a name — the permanent failure:
  a_label_operation_loses_no_name_and_brings_none_back. Rename, trash,
  restore and purge, each across two devices, each followed by the same
  question. A purge cuts the labels record's history, so the name is in
  no row the account keeps (B037), and asking for it again makes a new
  label rather than resurrecting the purged one
a device revoked by mistake — the permanent failure:
  a_device_revoked_by_mistake_is_refused_and_nothing_is_revoked.
  Revoking this device is ThisDeviceCannotBeRevoked; a row the account
  does not hold, and the device id where the row id belongs, are both
  NoSuchDevice — and the account still has both devices afterwards
the held rows and the quarantine:
  each reason typed, the record kind typed beside it, no field that
  could carry a payload, can_retry true only for a rejected-permanently
  row, a retry on a record holding none refused
the notices:
  a horizon copy raises one NoticeRaised, acknowledging it takes it off
  the list, acknowledging twice is refused, and a notice the engine
  wrote before a restart still reaches the next shell
the settings:
  the type says which half is the account's; an account setting reaches
  the other device after a pass and the note sort does not; a value
  outside the bounds is refused and writes nothing; choosing the value
  in force writes nothing, so an account that never chose has no
  settings record; TrashDueUnder counts nothing under the window in
  force
a restarted shell:
  it is told the status and every unacknowledged notice without waiting
  for a change, and an acknowledged one is not offered twice
```

## Two interactions with T026, found rather than merged

`Session::start` ran the application's `Start` for its refusal and then
threw its events away, so the announcement reached nothing — the
`Session` is the entry point a shell holds. And `says_signed_out` saw
`PassFinished { SignedOut }` but not a transfer pass ending the same
way, so a 401 on a picture upload left the session holding a token the
server had stopped honouring. Both are fixed in `session.rs` and pinned
by a test each; `40-log.md` has the detail.

## The gate

Run from the worktree root on the final tree; every line clean.

```text
cd core && cargo fmt --check                                  clean
cd core && cargo clippy --all-targets -- -D warnings          clean
cd core && cargo test                                         all green
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                          clean
cd core && cargo test -p keepclone-core --test application_sync     30
cd core && cargo test -p keepclone-core --test application_rows      8
cd core && cargo test -p keepclone-core --test application_account  20
cd core && cargo test -p keepclone-core --test application          38
cd core && cargo test -p keepclone-core --test application_editor   27
cd core && cargo test -p keepclone-core --test session              35
cairn arch check                                              exit 0
```

The mechanical lines print what they are specified to print: the greps
over `messages.rs` and `src/application/` print nothing except the
three `enum` lines, both `git diff --name-only` lines over the bindings
and the manifests print nothing, and `tests/support/mod.rs` is unmoved.

Two files the plan asked to leave alone were edited, minimally and for
a reason recorded in `40-log.md`: `tests/application.rs` (one assertion
read through the existing `view_events` filter, because `StatusChanged`
follows every write — the plan's own two requirements contradict each
other here) and `tests/session.rs` (the sanctioned extension of
`account_commands()`, plus one filtered assertion and the two new
interaction tests).

## The live run

Taken against a stack of this branch's own, never the machine-wide one:

```sh
WEB_PORT=9091 BACKEND_PORT=8091 \
    docker compose -p keepclone-f109 up --build -d backend
cd core && KEEPCLONE_SERVER_URL=http://localhost:8091 \
    cargo test -p keepclone-core --test live_sync --test live_convergence \
    --test live_account --test live_attachments --test live_session \
    -- --ignored
docker compose -p keepclone-f109 down -v
```

33 tests, every file passing unchanged — which is what says the new
surface disturbed nothing on the wire. Taken down with `-v`.

**The three tests that fail against the machine-wide stack are green
here.** `a_label_deleted_for_good_leaves_no_copy_of_its_name` and the
two horizon tests pass on a fresh stack, so what they report against
the shared one is that stack's accumulated state rather than a defect
in the code. Nothing to fix and nothing to file.

## The pages made true in the same commit

`core/doc/architecture/application-api.md` (the schedule, the status
and its ladder, what is not moving, the settings, the labels, the
devices, the event order, what a `Start` re-announces, and two `trap:`
blocks — the activity reported after the pass, and the two name folds
that must not be confused), `core/doc/architecture/sync.md` (what a
pass says it did, and the step the pass list was missing),
`core/doc/architecture.md`, `core/doc/slices/application/application.md`,
and the `binds:` lines of `ADR-0032`, `ADR-0028` and `ADR-0024`.
`ADR-0038` is three ports, not four: `Lifecycle` is a command, with a
dated revision saying why.

`du -sh core/target`: 16G.

## Proposed commit message

```text
feat(core): let the core say when to sync and how it is going

A sync surface a shell draws was still rule state in Dart: 438 lines of
scheduler with no twin here, and two axes classified on the far side of
the bridge. Both are the core's now. It answers when it wants to be
asked again and holds no timer and no thread; the shell runs the timer
and feeds lifecycle back as an ordinary command, which is why the
Lifecycle port is gone — a trait for it would be a callback into a
shell.

The status arrives already classified on ADR-0032's two axes, with the
loudness and the remedy derived beside them, so no shell re-derives
them and two surfaces cannot disagree. Undelivered work is three
questions rather than one: a queued row, an edit the cadence has not
sealed, a picture not yet uploaded. Without the second of those a note
somebody is still typing reads as delivered.

With it the rest of what a sync screen lists: the outbox gate's three
reasons and the quarantine as typed rows carrying nothing that could be
a payload, the copies a device behind the horizon kept, and typed
settings, labels and devices — so no shell reaches past the API, and no
setting is reached by a string key.

Closes F109
```
