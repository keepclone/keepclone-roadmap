# Keep an unexpected storage answer from failing the whole transfer run

# Abstract

When the account is full, the app asks the server from time to time how
much storage is used, to see whether room came back. The code's comment
says an answer it cannot use changes nothing, but an answer with a
status the app does not recognise ends the whole transfer run with an
error; which of the two is intended is open. No test can make local
storage fail in the middle of a run either, so failure paths like this
one are only read from the code, never tested.

# Context

Found in `B092`'s preparation (the lead's note of 2026-09-23):

```yaml
core/crates/keepclone-sync/src/push.rs:200-228 read_storage:
  doc: "A read that does not come back changes nothing."
  code: `answer.await?` propagates an Err from exchange; an offline
    answer and an unparsable body return Ok(()) and change nothing
B092's description, :23 and :51:
  an unclassified status on the storage read ends the pass as Err
```

Two things, in one area:

1. The doc and the code disagree. Either the read swallows any answer
   it cannot use (the doc's reading), or the doc says that an
   unclassified answer refuses the pass. Which one is intended is open.
2. A test gap, also from `B092`: no test can put a local storage fault
   in the middle of a pass, so failure paths like this one are read
   from the code and not pinned.

Depends on `B092`, which rewrites what a refused transfer pass announces
and edits the same files.

**Checked on 2026-10-03, at 19ac8049.** The storage read runs in the
transfer pass, not the record pass: `storage_answered` is written in
`push.rs` (:316), but only `transfer.rs` calls it (:318), after an
upload the server refused for space. The line numbers above are older.
The gap this task is about still stands: `record_answer_of(answer)?`
returns an error for a status it does not know, and that ends the run.

# Goal

The storage read does what its doc says, and the failure paths of a
transfer pass can be tested.

# Acceptance Criteria

- The intended behaviour is chosen and the doc and code agree.
- A core test answers the storage read with an unclassified status and
  checks the chosen behaviour; it is seen red first if the code changes.
- A test support path can make local storage fail during a pass, with
  one test using it.
- The core gates in `CLAUDE.md` are clean.

# Evidence

- `B092`'s `10-description.md` and `30-plan.md`
- `core/crates/keepclone-sync/src/push.rs:200-228`
