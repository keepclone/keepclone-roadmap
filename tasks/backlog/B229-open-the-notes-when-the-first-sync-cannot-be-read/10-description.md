# Show the notes when the server's answer at launch cannot be read

# Abstract

On every launch the app runs a first sync before it shows any note, and
an answer from the server this build cannot read stops the account from
opening: the person sees "That did not work, and nothing was changed."
with `Try again` and `Sign out`, and cannot read the notes the phone
holds. Example: on a hotel or train Wi-Fi whose login page answers in
the server's place, the person cannot read a shopping list written on
this phone yesterday; Google Keep shows it and syncs later.

# Context

Origin: `B040`'s preparer, as a signal for the lead (`B040`'s
`30-plan.md`, veto row 2 and "Signals for the lead"; `40-log.md`,
2026-10-10). `B040` keeps today's contract on purpose and only makes a
refused `Open` leave a session that still works.

What the code does at `f7f7c30f` (main):

```yaml
enrolment.rs:502-538  Enrolment::open_account: builds the Account, then
                      account.bootstrap(); any error from it becomes
                      EnrolmentError::Sync and the account is dropped
account.rs:269-276    Account::bootstrap: the engine's error, or a
                      failed refresh of the open notes, is an Err; only
                      the PassOutcome cases are outcomes
account.rs:560-573    PassOutcome: Completed, Unreachable,
                      ServerUnavailable, UpgradeRequired, SignedOut;
                      no case for "answered, but not readably"
session.rs:770-800    enrolment_refusal: EnrolmentError::Sync falls to
                      Failure::Internal
mobile/lib/auth/widgets/refusal_text.dart:78
                      Internal reads "That did not work, and nothing
                      was changed."
```

Open's contract (`core/doc/architecture/application-api.md`, "Open
bootstraps"): open and first sync are one command, and an offline or
signed-out first sync is an outcome, not a refusal. An answer that is
neither (an unexpected status, a body this build cannot parse) is
outside that list today, so it refuses `Open`. A pass after the account
is open treats the same answer as a failed attempt and shows it as sync
status (`last_attempt_failed`, "A pass, flush or transfer refused with
an error is a failed attempt"): health at least `Blocked`, with
`SyncNow`. Only the first sync of `Open` turns it into a locked phone.

The first sync runs on every `Open`, not only after joining, so this
hits any launch on such a network, not only a new device.

How Google Keep behaves: it opens on the notes it has on the device and
syncs in the background; a network that answers wrongly shows as "not
synced", never as a screen in front of the notes.

Why it matters beyond reading: the screen offers `Sign out`, which
empties this device's notes and loses edits not yet on the server.
`B205` (v2.1) puts a confirmation in front of it; this task removes the
reason to meet that button at all on a bad network.

Assumption, not checked: that a Wi-Fi login page reaches this path. A
login page that breaks TLS may already read as `Unreachable` (an
outcome, so the account opens). A plain `http://` server, a proxy, or a
reverse proxy's error page answering 200 or 404 with HTML would reach
it. Preparation should find out which real answers land here.

This task needs a design-sparring round before it is prepared. The
question: what the account opens with when the first sync cannot be
read.

It changes a core message. The likely shape is a new outcome of the
first sync (in `PassOutcome` or beside it) carried by
`Reply::Opened { bootstrap }`, so the Flutter bindings are regenerated
and the shell's opening screen and sync status read it.

Placement: no milestone, proposed for `v4` ("finish the surfaces that
make the app pleasant to live in"). `v2.1` takes a found task only if it
loses data or blocks a task already there. This does neither: the notes
stay on the device and come back on another network, the one way to
lose edits from that screen (`Sign out`) is guarded by `B205`, and
`B040` keeps today's contract by its row 2, so nothing in `v2.1` waits
on it. It does match `v2.1`'s goal ("a refusal ... ending in a state the
person can act on"), so the maintainer may choose to admit it there.

# Open questions

- Does the account open on the notes the device has, with the failed
  first sync shown as sync status the way a failed pass is? Or does a
  failure stay a refusal in some cases?
- A device that has just joined holds no notes and no settings record
  yet. Does it open on an empty account, or stay on the opening screen
  until a first sync completes? (`B040`'s row 2 names this case.)
- A failed refresh of the open notes inside the bootstrap is a fault on
  this device, not the server's answer. Does it refuse `Open` as today,
  or open too?
- Which word does the outcome carry: one case for "the server answered
  and this build could not read it", or the error's kind? The shell
  needs only enough to draw the sync status.
- Does `ServerUnavailable` set the bar: is "answered unreadably" just
  another state the next pass can clear, with no action from the person?

# Goal

A first sync that gets an answer this build cannot read does not keep
the person from their notes: the account opens on what the device
holds, and the failed sync shows where every failed sync shows, unless
the design round decides a case where it must not.

# Acceptance Criteria

To be settled by the design round and preparation. Expected shape:

- An `Open` whose first sync meets an unexpected status or an
  unreadable body answers `Opened`, with an outcome that says so, and
  the account is open.
- The sync status after it reads as after a pass that failed the same
  way: `last_attempt_failed`, health at least `Blocked`, `SyncNow`
  offered, until a pass completes.
- On the phone, with a fake server that answers a login page's HTML,
  the notes list appears with its notes and the sync status says the
  last sync failed; no opening screen sentence is shown.
- The decided behaviour for a freshly joined device with nothing on it
  is tested.
- `application-api.md` ("Open bootstraps", the phase diagram) and the
  shell's auth docs say which first-sync answers are outcomes.

# Evidence

- `B040`'s `30-plan.md` (veto row 2, "Signals for the lead") and
  `40-log.md` (2026-10-10)
- `core/crates/keepclone-core/src/enrolment.rs:502-538`
- `core/crates/keepclone-core/src/account.rs:269-276`, `:560-573`
- `core/crates/keepclone-core/src/application/session.rs:770-800`
- `mobile/lib/auth/widgets/refusal_text.dart:78`
- `core/doc/architecture/application-api.md`: "Open bootstraps" and
  "A pass, flush or transfer refused with an error is a failed attempt"
