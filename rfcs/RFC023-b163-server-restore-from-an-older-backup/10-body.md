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
