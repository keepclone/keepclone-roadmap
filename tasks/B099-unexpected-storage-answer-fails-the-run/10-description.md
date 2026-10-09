# Keep an unexpected storage answer from failing the whole transfer run

# Abstract

When the account is full, the app asks the server from time to time how
much storage is used, to see whether room came back. The code's comment
says an answer it cannot use changes nothing, but an answer with a
status the app does not recognise ends the whole run with an error, so
the other pictures in that transfer are not downloaded. No test can make
local storage fail in the middle of a run either, so failure paths like
this one are only read from the code, never tested.

# Context

Found in `B092`'s preparation (the lead's note of 2026-09-23). Read
again at `4fcbb59f`:

```yaml
core/crates/keepclone-sync/src/push.rs:332-357 storage_answered:
  doc: "A read that does not come back changes nothing."
  code: record_answer_of(answer)? - a status the record classifier
    does not know (http.rs:161, anything but 2xx, 401, 426, 429, 5xx,
    400, 409, 413, 422) is SyncError::UnexpectedStatus and ends the
    pass. Unreachable, a 5xx, a refusal and an unparsable body already
    change nothing and let the pass go on
three callers, all while the account is full:
  transfer.rs:320  Out::StorageRead - the read after an upload's 507
  pass.rs:368      Out::RoomRead   - a full account's push, once a
                   minute or on Sync now
  pass.rs:374      Out::FullRead   - after a push refused account_full
precedent: limits.rs:64-93 - the transfer's other side read (the byte
  cap) changes nothing on any answer that is not a usable 200
```

What the person sees today, on a full account whose storage read comes
back with such a status: the transfer stops after the upload's 507 and
downloads nothing more in that run; a record pass stops before it
pushes the checkpoints a full account may still send. The status already
reads the account full (broken, "free space", ADR-0032), so the error
adds nothing the person can see.

**Google Keep.** One picture that fails to upload or download does not
stop the others. A side read that only asks "has room come back?"
should not stop them either.

Decided (by the preparer's default, open to veto in `30-plan.md`): the
storage read changes nothing on any answer that carries no figure, an
unrecognised status included, in all three callers, and the pass goes
on. A storage fault on this device still ends the pass with an error.

`B092` used this answer as the only way a test could make a transfer
end in an error. Its tests move onto the new local-storage fault, which
also lets a test show what `B092` left "by construction": a transfer
that fails after a picture landed still announces that picture.

# Goal

The storage read does what its doc says, and the failure paths of a
transfer pass can be tested.

# Acceptance Criteria

- A storage read answered with a status nothing recognises changes
  nothing: the account stays as it was, and the transfer goes on to its
  downloads; the record pass goes on to what a full account still
  sends.
- A fault in this device's storage during a transfer still ends it as
  `Refused`, a failed attempt that is not offline.
- A test support path makes local storage fail during a pass. `B092`'s
  refused-transfer claims hold on it, and one more: a transfer that
  fails after a picture landed announces that picture.
- The docs that name the storage read's failure say the new behaviour.
- No message, binding or migration change; the core gates in
  `core/CLAUDE.md` are clean.

# Evidence

- `B092`'s `10-description.md`, `30-plan.md` and `50-result.md`
  (Follow-up: the download-then-error claim untested for want of a
  storage fault)
- `core/crates/keepclone-sync/src/push.rs:332-357`, `http.rs:138-163`,
  `transfer.rs:320`, `pass.rs:368-377`, `push.rs:75-90`,
  `limits.rs:64-93` at `4fcbb59f`
- `core/crates/keepclone-core/tests/application_sync.rs:2167-2330,
  2414-2430` and `keepclone-sync/tests/attachments.rs:623-652`: every
  test that reaches the error through `answer_storage_reads_with`
