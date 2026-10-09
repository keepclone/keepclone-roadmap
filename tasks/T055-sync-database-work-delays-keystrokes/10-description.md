# Stop sync's database work delaying the next keystroke

# Abstract

While a sync runs, the core saves each keystroke on the same thread
that does the sync's database work, so a keystroke typed at that moment
is saved late: by 7.5 to 21 ms when it meets the emptying of the
database's write log at the end of a sync, and by about 87 ms per
full-size picture when sync splits a note into a copy and re-encrypts
its pictures. The character still appears at once, since the editor
draws it before the core answers; what comes late is the save and any
automatic change, such as "* " turning into "• ". The figures predate
the sync being cut into steps, so this task measures them again and
changes code only where a keystroke's answer comes 50 ms or more late.

# Context

## What a keystroke waits on

The phone's core is one thread with one inbox (the "actor",
`core/bindings/flutter/src/actor.rs:389-430`). It serves one envelope
at a time: a command such as `Edit`, or the answer to a sync's network
call, which runs the sync's next step. A keystroke that arrives while a
step runs waits in the inbox until that step returns. It never waits
on a lock: there is one connection (`keepclone-storage/src/lib.rs:36`)
and nothing else uses it.

Since F150 and F151 (2026-09-26) a sync is a series of steps with the
network between them, and only the step running when the keystroke
arrives delays it, not the whole sync.

```yaml
the log's emptying:
  runs in:  the step that ends the record pass (the sync of notes and
            labels), after that step's own work
  path:     keepclone-sync/src/pass.rs:311-320 after_record_step
            -> pass.rs:402-404 empty_the_log
            -> keepclone-storage/src/lib.rs:167-177 checkpoint,
               PRAGMA wal_checkpoint(TRUNCATE)
  then:     the next write, usually the keystroke, starts the log again
            and pays for it (~4 ms): SQLite syncs the log's header to
            disk when a log is reused after a checkpoint
the re-encryption ("re-seal"):
  runs in:  the step that applies a pulled page whose rows split a
            note into a copy ("fork": a device back after the horizon,
            or a note deleted for good elsewhere while this device
            still owes it an edit)
  path:     keepclone-sync/src/apply.rs:272 and :425
            -> fork.rs:175-204 keep_as_copy
            -> fork.rs:236-260 reseal_shared_pictures: every shared
               picture opened and sealed again inside the page's
               transaction
```

## Where the figures come from

```yaml
checkpoint 6.5-32 ms:   T024, editor_write_cost (host) and the browser
                        check (OPFS); commit be482b78, 2026-09-21
checkpoint 7.5 ms at N = 20 and 13-21 ms at N = 100; the restart
3.5-4 ms; the first keystroke after a tick 3.6-5.1x a steady one at
N = 1:
                        B117's preparation and review, the tick arms of
                        keystroke_over_a_session, with the checkpoint
                        switched off as scaffolding; commit 26eabe0e,
                        2026-09-25 - before F151, when a whole pass held
                        the thread
87 ms per picture:      a_forked_copy_reseals_a_capped_picture_inside_
                        the_pulls_transaction (keepclone-sync
                        tests/attachments.rs:2353): one 10 MiB picture,
                        the whole pass timed against a 64-byte one;
                        commit c841439f, 2026-09-20
"a third of a second":  four times 87 ms, worked out, never measured
```

## Why not a second connection

The fix `attachments.md:1103-1110` and `storage.md:158-164` name — a
second database connection for reads — does not reach a keystroke:

- An `Edit` is a write, and a second connection for reads frees no
  write.
- The connection is used by one thread. A second connection on that
  thread still waits for the step; a thread of its own is what
  ADR-0038 rejects ("A sync thread with its own connection, on the
  phone"; "One writer, and what it serialises").
- In the browser the file is held by one exclusive handle, and a second
  connection is refused (`storage.md`, ADR-0038).

So both pages state a fix ADR-0038 already ruled out, and this task
corrects them. The criteria that asked for a read connection and for
its meaning on wasm are replaced below; the change is intended.

## What the person sees

The editor field is optimistic: it draws the character and sends the
edit without waiting (`mobile/doc/architecture/editor.md`, "No
keystroke waits for the core"). A late answer shows as a late automatic
change, and as the save happening later. It does not drop a frame.

Decided under the lead, open to veto (`30-plan.md`): no second
connection; the checkpoint stays `TRUNCATE` at the end of a pass
(`storage.md` says why); a code change is made only for a piece whose
own delay to a keystroke's answer is 50 ms or more, measured on today's
code.

# Goal

A keystroke's answer is not delayed 50 ms or more by sync work that is
not its own, and the docs say what a keystroke waits on and why.

# Acceptance Criteria

- The delay each piece adds to a keystroke's answer is known on today's
  code (after F151): the log's emptying and the restart after it at
  N = 1, 20 and 100 closed notes, on a file; the re-seal with one and
  four pictures, at a phone photo's size and at the size cap.
- A piece whose delay is under 50 ms is left as it is, and its figures
  and the reason are written where its cost is described.
- A piece whose delay is 50 ms or more is either brought under 50 ms or
  goes back to the maintainer with its figures; it is not left
  unreported.
- `core/doc/architecture/storage.md` and `attachments.md` say what a
  keystroke waits on (one step on the core's thread) and no longer
  name a second connection as the fix.
- The measurements are re-runnable from `doc/toolbox.md`'s rows.

# Evidence

- `keepclone-storage/src/lib.rs:36`, `:131-145`, `:167-177`;
  `keepclone-sync/src/pass.rs:311-320`, `:402-404`;
  `keepclone-sync/src/fork.rs:175-260`; `apply.rs:272`, `:425`
- `core/bindings/flutter/src/actor.rs:1-40`, `:389-430` — one thread,
  one inbox, one envelope at a time
- `doc/adr/0038-*.md` — the two rejected options with a second
  connection, and "One writer, and what it serialises"
- `core/doc/architecture/attachments.md:1061-1110`,
  `core/doc/architecture/storage.md:148-164`
- `mobile/doc/architecture/editor.md:46-70` — the field does not wait
- `B117`'s `40-log.md` ("The first keystroke's remaining excess is the
  checkpoint's") and `50-result.md` (Findings) — the checkpoint and
  restart figures
- `T024`'s `50-result.md` Follow-up — the checkpoint on the editor's
  thread
