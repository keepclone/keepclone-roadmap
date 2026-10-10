# Let the app recover when opening the account fails once

# Abstract

When opening the account fails part-way (the keychain answers late after
the phone boots, or the first sync meets an answer it cannot read), the
core is left holding no database. Every later action then fails with an
internal error, `Try again` and `Sign out` included, while the app still
shows the account as set up, until the app is restarted. Nothing on disk
is damaged, so a retry should simply work.

# Context

The session (`application/session.rs`) holds either the lifecycle
(`Enrolment`, which owns the database handle `Storage`) or the open
account. Moving between them takes the value out and leaves the
placeholder `Held::Moving` until the next one is put back. Every step
of the way in consumes what it was handed, so a step that fails drops
the database handle and the placeholder stays. At `d212fdda`:

```yaml
session.rs:62-75     Held::Moving, documented as where a failed
                     transition "ends up"
session.rs:396-420   open: mem::replace(.., Held::Moving), then
                     Err(error) => refused(..) with nothing put back
enrolment.rs:502-538 Enrolment::open_account(self, ..): reads the
                     keyring and the token, builds the Account, runs the
                     first sync; any `?` drops the Storage
account.rs:143-181   Account::open_with(storage, ..): a keyring that
                     does not decode, or SyncEngine::new failing
                     (keepclone-sync engine.rs:487-), drops it too
session.rs:587-615   closing: the way back builds Enrolment::new, which
                     migrates and can fail; Held::Moving => Err(lost())
session.rs:740-747   lost(): Internal "the session is holding no
                     database"
```

The phase stays `Enrolled`, so the opening screen
(`mobile/lib/auth/opening_screen.dart`) offers `Try again` and
`Sign out`. Both answer `Internal` from then on: `Open` meets the
placeholder, and `SignOut` goes through `closing`, which meets it too.
The person sees "That did not work" and "Signing out did not finish"
until they kill the app. The database file, the keychain entries and
the token are intact, and a restart opens the account normally.

Google Keep, when it cannot reach its data on launch, does not stop on
a screen: it shows the notes it last had and keeps trying in the
background. This app cannot show notes without the keychain, so the
closest it can do is what its start screen already does for a slow
keychain (`mobile/doc/slices/app/app.md`, "A start the keystore did not
answer is sent again"): try again on its own, quietly, before asking.

Decided (defaults, open to veto in `30-plan.md`):

- Every step of the way in hands the `Storage` back when it fails; the
  session does not re-open the file by path.
- A first sync that fails with an error (not offline, not signed out)
  still refuses `Open`, and the account is closed again with its
  database handed back. Whether it should open the notes instead is a
  separate question, reported to the lead.
- After an `Open` refused because the keyring or the token entry is
  missing, the phase is read again from what the device holds and
  announced if it moved. Other refusals leave it `Enrolled`.
- The opening screen sends `Open` again on its own after a keychain
  that did not answer, with the start screen's two pauses, before it
  shows the sentence.
- `B205` (a confirmation before `Sign out` on the opening screen) lands
  first: this task makes that button work after a failed open, and
  today it fails there by accident.

# Goal

A failed `Open` leaves a session that still works: the database is
still held, the next command is answered on its own merits, and the
phase the shell reads is the phase the device is really in. On the
phone, a keychain that answers late is tried again before the person is
asked to.

# Acceptance Criteria

- After any refused `Open`, the next command on the same session —
  another `Open`, `SignOut`, `Start`, `Phase` — is answered as it would
  be on a session that never tried; none answers `Internal` "the
  session is holding no database".
- That holds for each way `Open` can fail: the keychain not answering
  or refusing, the keyring or token entry missing, a keyring that does
  not decode, the database refusing while the account is built, and a
  first sync that ends in an error.
- After a refused `Open` the reported phase is the one the device's
  holdings give; a phase that moved is announced by exactly one
  `PhaseChanged`, and one that did not move by none.
- A sign-out or a server's drop from an open account never leaves the
  session holding nothing.
- On the opening screen, an `Open` refused because the keychain did not
  answer is sent again on its own, twice, with the start screen's
  pauses and a line saying it is still trying; only a third refusal
  shows the sentence, `Try again` and `Sign out`. Every other refusal
  shows them at once, as today.
- No core message (`Command`, `Reply`, `Failure`, `CoreEvent`) changes,
  and the Flutter bindings are not regenerated.
- The core's and the shell's docs say what a refused `Open` leaves, and
  no doc or comment says a failed transition leaves the session empty.

# Evidence

- `T026`'s `50-result.md` and `40-log.md` — the review that found it
- `core/crates/keepclone-core/src/application/session.rs:62-75`,
  `:396-420`, `:587-615`, `:740-747` at `d212fdda`
- `core/crates/keepclone-core/src/enrolment.rs:502-538`
- `core/crates/keepclone-core/src/account.rs:143-181`
- `mobile/lib/auth/opening_screen.dart:45-86`
- `mobile/doc/architecture/auth.md:403` — the row that names this task
  as not fixed
- `B205` — the confirmation the working `Sign out` needs first
