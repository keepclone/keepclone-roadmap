# Whether the upload restart after a kill may open the account with nobody present

# Background

RFC029 c (accepted 2026-10-18) has the upload job restart after Android
kills the app: the job starts a Flutter engine with no screen, Dart
starts the core as it does under the app, and the core orders every owed
picture again. F158 is that restart. Its preparation (2026-10-18) traced
what the usual start does on a joined device:

- `Open` reads the account's keys from the keyring
  (`core/crates/keepclone-core/src/enrolment.rs`: `open_account` calls
  `opening_reads`, lines 552 and 578-600). No person is present at a restart.
- `Open` bootstraps (`core/crates/keepclone-core/src/account.rs`, lines
  286-294), and every bootstrap ends in a full sync pass
  (`keepclone-sync/src/fetch.rs`, lines 46-56): what is due goes out.
  Edits typed on the phone before the kill go out in that pass, in the
  background.

ADR-0021 r4: "Receiving needs no key and sending does, so an unattended
push needs the account's keys readable with no user present. That makes
scheduled background delivery mutually exclusive with the
platform-enforced form of a biometric gate, and the pair has to be
decided together." Its alternatives list defers a platform-scheduled job
draining the outbox: "adopting it costs the strong form of the biometric
lock permanently."

The upload itself (F157's job while the process lives) needs the device
token and no key: a sealed picture is already ciphertext. The restart is
the first place the keys are read with nobody present.

# Discussion

The criterion that decides it: whether reading the account's keys with
no person present, on a schedule Android sets, is acceptable for this
one case. If yes, a (or b, which reads the keys all the same and only
holds the edits back). If no, c (RFC029 c loses its restart) or d (the
restart reads only the token and sends only the sealed pictures, at the
cost of a second start path in the core). d is the only option that
keeps the picture promise and the strong biometric lock both; the
record does not say whether the core can hand out orders with no
account open, since F156's port (its row V5) ties the hand-out to an
open account today. A design-sparring round would settle that before d
is taken.

a and b differ only in whether the waiting edits go out with the
pictures. Keep sends everything it has as soon as it can; a person who
typed a note and attached a picture before the phone put the app away
expects both on the other device. b buys nothing on the key question
and adds a second open path to the core. The lead recommends a.

Under a, ADR-0021 gains a dated revision: the restart after a kill is
the one scheduled background delivery, it reads the keys unattended,
and a biometric lock on this app can only take the weak form (a screen
in front of the app, as ADR-0021 already describes) unless the restart
is given up. F158's executor drafts it; the maintainer reads it at the
accept.

Not blocked by this RFC: F156 (the core's port) and F157 (the job while
the process lives). F157's plan has a sentence for ADR-0021 saying the
biometric trade does not arise for the job; it holds for the job and
not for the restart, so F157 words it for the live process only and
F158 adds the restart under the answer here.

# Reviews
