# Biometric lock

# Abstract

Lock the notes without signing the device out

# Context

The keyring and the token are separate keychain entries and clear
independently, which is the storage half of locked but still syncing.

Locked is a third state, and the client has only two. Today a live session
with no keyring means *not enrolled*: the gate in `app.dart:82-85` sends
that combination to the login screen, because the only way it can arise is
a keychain that lost the keyring, and the recovery kit is the way back.
This task makes the same combination deliberate and routine, so the gate has
to tell "locked, keys withheld" apart from "enrolled but unreadable" rather
than treating a null keyring as one answer.

Three integration points follow, all in components other tasks build first:

- **The sync scheduler (`T002`).** Whether a flush may start while the
  keyring is out of memory is a precondition, and after `T002` preconditions
  live in the scheduler rather than in a widget. `T002` leaves a whole-flush
  keyring guard behind — correct for v1, and explicitly marked as the one
  this task splits: pull proceeds without the keyring and quarantines what
  it cannot open, push waits, because sealing needs keys.
- **The codec's hold on the keyring.** `Aead1SyncCodec` is built from a
  non-null keyring when the sync stack is constructed (`app.dart:91`), so
  "drop the keyring from memory" is not achievable while the codec keeps a
  reference to it. It has to reach for the keyring per operation, or be
  rebuilt across lock and unlock.
- **A revocation arriving while locked (`T014`).** After `T014` the API
  boundary clears the session whenever the server rejects the token, and
  under this task the pull is still running while locked — so that can now
  happen with the UI locked. Clearing the session is right; it must not
  unlock anything, and it must not read as data loss, since the local notes
  and the keychain entry both survive.

# Goal

With B003's quarantine in place the behaviour half becomes safe to build: on
lock, drop the keyring from memory, keep pulling, quarantine what cannot be
read, and re-run the quarantine when biometrics unlock it. Fix the comments
D006 corrected in the same pass, since this is the state they were written
for.

# Acceptance Criteria

- On lock the keyring leaves memory while sync keeps pulling.
- What cannot be read is quarantined and re-read when biometrics unlock the
  keyring.
- Locked is distinguishable from not-enrolled: a live session with the
  keyring withheld shows the lock, not the sign-in gate.
- The scheduler's keyring precondition is split rather than dropped — pull
  runs locked, push does not — and stays an explicit precondition of the
  component `T002` created.
- Nothing keeps the keyring in memory across a lock, the sync codec
  included.
- A token rejected while the app is locked clears the session without
  unlocking anything and without touching local notes or the keychain.
- The comments corrected earlier describe this state accurately, since it is
  the state they were written for.
- The prose that records the behaviour as not built is updated in the same
  pass: `doc/security.md`'s keychain paragraph, which says the client does
  not use the separation yet, `doc/encryption.md`'s locked-but-syncing
  paragraph, and `doc/architecture.md`'s biometric-lock entry under what is
  still missing. ADR-0020's revision points at that status and stops being
  true with them.

# Evidence

- encryption.md:216-224
- ADR-0008
- ADR-0020 "Unlocking is an enrolment-time step", and its Revisions entry
- doc/security.md, the token-and-keyring paragraph closing "Authentication"
- doc/architecture.md, "A biometric lock" under what is not built
- D006, which reworded all of the above to say *possible* rather than
  *shipped*
- `frontend/lib/app.dart:82-85` — the gate that reads a null keyring as
  not-enrolled
- `frontend/lib/app.dart:91` — the codec built from a non-null keyring
- `T002`, whose keyring precondition this task splits; `T014`, which makes
  a revocation while locked possible
