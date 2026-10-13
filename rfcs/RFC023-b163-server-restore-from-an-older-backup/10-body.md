# After the server is restored from an older backup, which side detects it, and over what wire change?

# Background

What the person sees today, with a phone and a tablet signed in while
the server goes back to last night's backup (B163, traced at d4d93c9b,
not run):

- The tablet stops receiving the phone's new changes, with no message.
  Once enough is written it receives the later ones; the ones in
  between never arrive.
- Notes written yesterday stay on the two devices and are gone from
  the server. A device that signs in afterwards never sees them.
- Edits made after the restore to notes edited yesterday cannot be
  applied on the other device, because they build on history the
  server lost. Some edits are refused by the server for good.
- Once the server's log has grown past the phone's old place, a
  checkpoint from the phone (a full copy of one note) deletes the
  tablet's newer edits of that note from the server.

Why it happens. The server keeps one log of changes per account, each
numbered in order. A device remembers how far it has read (its
cursor). After a restore the log ends lower than the cursors the
devices hold, and the server answers a cursor above its end as if
nothing were wrong. A device that signs in again reads the log from
the start (B158) and forgets every note the log does not name, which
is what `doc/recovery.md` describes today; a device that stays signed
in is described nowhere.

Why the server cannot find it alone. Everything the server could
remember is in the database the restore replaced. Only the devices
hold evidence: a position the server handed out that is now above the
log's end. The log's last number never goes down otherwise, so such a
position means a restore.

Google Keep has no restore a person sees. What it promises is that a
note a device holds is not lost; option a with the put-back keeps that
promise.

# Discussion

Option a is the smallest mechanism that tells every device, not only
the first. The first device to sync after the restore shows a position
above the log's end; the server replaces the account's log identity
and refuses the call. That device reads the log again from the start
and puts back a checkpoint of every record it holds. Every other
device names the old identity on its next call and is refused too, so
it finds the restore even if the log has grown past its old place in
the meantime.

Option b needs no server state, but finds the restore only on a device
whose old place is still above the log's end. The first device's
put-back is one row per record, which usually passes the second
device's old place, so the second device misses rows silently.

Option c builds nothing and loses every note written between the
backup and the restore, on every device.

The lead recommends a.

**The one criterion:** must a second device that syncs after the first
has put its notes back still find the restore? If yes, only a does it.

B163's plan (`30-plan.md`, rows 4 to 19) holds the details under a:
the identity is random and per account, a refused call writes nothing,
the device's highest seen position survives a sign-in again, and
pictures are left to a follow-up task.

# Questions for the maintainer beside the option

- **Put back or drop.** After a restore, does a device put back what
  it holds (recommended: nothing is lost, and a note deleted forever
  after the backup comes back once), or drop what the restored log
  does not name, as a device signing in again does today (every note
  written between the backup and the restore is lost on every device)?
- **Is a restore supported?** Recommended: yes, and the operator
  documentation says what it does to devices. `doc/security.md`
  already tells operators to back up the database and restore the log
  together with the account's keys.
- **A new decision record.** Recommended: a new ADR for the mechanism
  that refines ADR-0012 (what the server stores, and what breaks
  without it) and ADR-0013 (after a restore, a note missing from the
  log is not a deletion). It is argued with the maintainer before it is
  written (`doc/adr/00-RULES.md`).

# Reviews

### engineering (agent) 2026-10-13

Read against the checkout at d7080225.

1. **What each option changes.** Option a: the backend's `sync/` slice
   (a new table, its repository, a Flyway migration, the check in
   `SyncService` and `SyncController`), `config/` (two names on the
   CORS allow list in `SecurityConfig`), the wire contract (two request
   headers, `log_id` on the pull answer, 409 `log_restarted` with
   `log_id` in the body; the 426 `api_version_too_old` body already
   carries fields beside `error`, so the shape has a precedent), the
   core's `keepclone-sync` and one storage migration. Records: a new
   ADR refining ADR-0012 and ADR-0013; `positionFault`'s doc ("the
   account's last sequence only grows") becomes "outside a restore";
   ADR-0029 is untouched, because an absent header behaves as today.
   On ADR-0012: the server stores a value it made, not one a device
   asserted, and the RFC names what breaks without it. But the mint is
   triggered by a number a device asserts: any device of an account can
   make every device of that account read the log again and put back
   everything. The harm stays inside the one account; the ADR should
   say so. Option b changes one answer of pull and the core's pass, no
   record but the same `positionFault` doc. Option c changes
   `doc/recovery.md` and the operator docs only.
2. **Core or shell.** Option a puts the rule in the core: the restart,
   Seen and the headers are in `keepclone-sync`, and the plan changes
   no shell (row 14). One improvement: the plan reads `log_restarted`
   at four call sites (pull, push, delete, fetch). `http.rs`'s
   `record_answer_of` already turns 401 and 426 into an end of the pass
   in one place; classifying `log_restarted` there means no call site
   can misread it. A site that misreads it today holds a push as
   refused for good, or reads a delete's 409 as `record_changed`.
3. **Where the complexity sits.** Option a reaches every `/sync/` call
   on both sides; that is what a per-call check costs. It stays small
   if the backend checks once, before any service method, and the core
   classifies once (answer 2). The largest new scope is the core's
   restart transaction (plan row 11), which touches many tables; it
   belongs in one module beside `rejoin.rs`, as planned. No new crate
   or Gradle dependency (`gen_random_uuid()` is built into Postgres
   13+). One name each: `log_id` / `Keepclone-Log-Id` and Seen /
   `Keepclone-Log-Seen`; `log_restarted` keeps clear of "restore",
   which the wire contract already uses for a note taken back from the
   trash.
4. **Which test fails if it is built wrong.** The plan says the refusal
   is mapped "as `record_changed` is". `record_changed` is a
   `RuntimeException` thrown from a `@Transactional` method, which rolls
   the transaction back. Thrown the same way, the new identity is rolled
   back with the call, and option a quietly becomes option b. The
   plan's backend test "a call naming the old identity is refused after
   the log has grown past every position it names" fails exactly then,
   and the core's second-device test on the fake server fails if b was
   built. Both run on the host (Testcontainers, the fake server); the
   live case needs a stack of one's own, no device.
5. **Docs and the way back.** The ADR says why the server cannot find a
   restore alone, why the identity is per account, and the one gap. Two
   traps belong in it or beside it: the mint must commit while the call
   is refused (answer 4); and `accounts.last_seq` must never go down
   outside a restore, while `Account.lastSeq` is a writable JPA field
   (only `RegistrationService` saves an `Account` today; a later save of
   a loaded one could write an old value back and restart every
   device). Going back is cheap before release: absent headers behave
   as today, so dropping the table and the check strands no client.
   One cost the RFC understates: B230's threshold is not measured
   (its own description says the per-record cost grows with the records
   before it), and B230 and B231 both have no milestone. Every device
   puts back one checkpoint per live record in one push, with its queued
   edits folded in; if that push outlasts the 10 s bound it is resent
   whole on every pass and never lands, on an account of unknown size,
   not only a very large one. This is the same under b, so it does not
   change the choice.

Verdict: accept, option a.
