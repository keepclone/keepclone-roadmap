# Log: F077

## Baseline (main at 713ecdc, before the first edit)

```yaml
build_runner: wrote 0 outputs
dart format: clean
flutter analyze: No issues found
flutter test: 2488 passed, 0 failed
cairn arch check: no findings
cairn adr check: no findings
grep "'account_full'" frontend/lib: nothing (the code never names it)
grep SyncRemedy.freeSpace frontend/lib: nothing
grep refusedTooLargeAt frontend/lib: nothing
grep "Until it lands" wire-contract.md: line 207
grep built_note 0028-outbox-gate.md: line 8
grep "import '.*notes/" frontend/lib/sync: nothing
grep blob golden_path_check.py: nothing
```

The first line's expectation is about the end state; today the refusal is
not named anywhere because every push refusal but `record_version_moved`
is held permanently without looking at its reason.

## Where the plan changed

- **"Sync now" reads storage after its flush, not beside it.** The plan had
  `tryOnce()` clear the state and read. Racing the read against the flush
  let a 401 on the read sign the device out before the flush reported
  `SyncSessionRejected` (`sync_module_test`: "a refused token signs the
  device out, once" saw `SyncSkipped`, then two rejections). `tryOnce()` now
  only clears; `SyncScheduler.syncNow` reads once the flush is over, and not
  when that flush met a refused session or the stack is gone.
- **An answer to `GET /account/storage` that does not parse is a read that
  did not come back** (`UnreadableStorageFigure`). The plan named only
  unreachable, timeout and 5xx; the module test's fake server answers every
  path with a pull body, and an unawaited read threw a `TypeError` into the
  zone. Caught the way `RecordHandler.readPayload` catches a payload it
  cannot read (`FormatException`, `TypeError`), in the HTTP transport.
- **`SyncModule.recordsHoldingTooLargeUploads`, not
  `notesHoldingTooLargeUploads`.** Sync names no note; the answer carries
  each record's kind from the handler that answered, and the screen labels
  it with `kindLabelFor`.
- **A full account also ends the transfer pass's uploads** (`uploadsStopped`)
  rather than asking storage again before every download of a long backlog;
  the engine's flush is what reads once a minute.
- **The bounded live run checks the full account and nothing else.** Every
  other case would meet a 4096-byte ceiling first, so the file registers
  either the ordinary cases or the full-account case, chosen by
  `KEEPCLONE_STORAGE_LIMIT_BYTES`, and both runs start with a case that
  asserts the stack's limit is exactly the one the run was told. Pointed
  at the other kind of stack, each run fails there. 4096 left room for the
  filler note; the plan's figure stands.

## Found on the way

- The gate's `refusedTooLargeAt` grep also hits drift's generated
  `lib/_gen/database/app_database.g.dart`, which the line does not except.
- A trap was written: a request sent beside the flush can sign the device
  out before the flush says why (`sync-scheduler.md`).
