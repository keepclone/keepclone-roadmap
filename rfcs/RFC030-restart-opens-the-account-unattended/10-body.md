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
  (`core/crates/keepclone-sync/src/fetch.rs`, lines 46-56): what is due goes out.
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

### engineering (agent) 2026-10-18

1. **Records and contracts.** No option changes the wire or the schema.
   a changes no core code and no port: F156 stays as planned, and the
   only record edit is ADR-0021's dated revision (F158 V11). b adds a
   command to `Command`, a rule in the phase table
   (`application/session.rs`, lines 241-250), its bindings and tests,
   and still needs the same ADR-0021 revision, because it reads the
   keyring too. c cancels F158, reopens RFC029's answer and changes no
   record. d adds a start path that serves orders with no account open:
   a new phase or command in the same phase table, a change to F156's
   V5 ("orders exist only from an open account in this process"), and
   the bindings. ADR-0021 stays as written under d.
2. **Rule in the core.** a: yes. Which pictures are owed, and when they
   are handed out, stays in the core's open account (F156 V3). The shell
   only starts an engine and sends the commands `main` already sends
   (F158 V3, V6). The same Dart function serves an iOS relaunch. d also
   keeps the rule in the core. But the hand-out depends on more than
   the blob rows: which notes name an address (`note_index`) and whether
   the account is full or stopped. Today that is read inside the open
   engine, so d has to call it from a second place or factor it out.
3. **Where the complexity sits.** a keeps it in one scope: the Android
   job and one new Dart file (F158's plan). It adds no dependency and
   no second name. b and d each add a second way into the core that has
   to keep the same rules as `Open`. That change reaches the session's
   phases, the port's acceptance rule and the bindings, and d also
   reaches the hand-out code. c removes code that does not exist yet.
4. **Tests.** Under a, the core's part is the existing `Open` and
   `bootstrap`, already tested on the host. F158's Dart start path runs
   against the shared fake core on the host (V12). If it skipped `Open`,
   skipped the report or settled too early, a host test fails. The
   Kotlin restart is checked on the emulator only, under every option
   but c. d would add core tests on the host for the new path. That is
   good, but it is new work on a path whose feasibility the record
   leaves open (its Discussion asks for a design-sparring round first).
5. **Docs and going back.** a needs one dated revision to ADR-0021. It
   says why the restart reads the keyring with nobody present, and that
   a platform-enforced lock would make the restart fail into "the next
   open". F157's V17 line has to be worded for the live process only.
   Going back is cheap: no data or wire format depends on it. A later
   strong lock fails safe, and the revision is superseded by a new one.
   b and d would leave a second start path to remove. Under d it would
   also leave a port rule to put back.

Verdict: accept a. It costs no core change and no port change, keeps
the rule in the core, and is tested on the host where the core is
involved. b costs a second open path and gains nothing on the key
question. d is the only option that keeps the strong lock possible,
but engineering-wise it needs a second start path, a port change and
an unproven hand-out with no account open. Whether that is worth it is
a security question, not an engineering one.
