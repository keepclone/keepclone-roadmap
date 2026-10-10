# May a phone whose notes will not open offer Start over, which deletes its keys and, without a recovery kit or a second device, the account's notes with them?

# Background

What the person sees today: the app opens to "keepclone could not
open its notes on this phone." with a spinner, and nothing to tap
that helps. The notes database on the phone cannot be read. After
B049 that sentence covers a corrupt file, a crash of the core's own
thread while it opens, and any other open or migration error except
the three B049 names (a newer version wrote the notes, no room left,
unsafe storage). Some of those an app update would cure. The phone
still holds the account's two keys (the keyring that decrypts the
notes, and the device token that signs in to the server), intact and
readable, but no screen can reach them.

What B176 adds: a Start over button on that screen, behind a question.
Its plan deletes the database and both keys and starts as on a fresh
install. The person signs in again with their recovery kit, or from a
device that is still signed in, and the notes sync down from the
server. The changes on this phone that never reached the server are
gone under every option: the file cannot be read.

What is already in the app: signing out deletes the local copy and
its keys in the same way, behind a question (doc/recovery.md, "What
happens when I sign out?"). The opening screen, shown when the
account fails to open after the core started, offers that Sign out
too (02de26ec, B205), and its question does not mention the kit. So
deleting the keys from a screen that cannot show the kit has a
precedent in the app.

What is at stake: a person who never saved the kit and has no other
device holds, in the keys on this phone, the last copy of what opens
their notes. Deleting the keys deletes it. doc/recovery.md on losing
the only device: "Without the kit, your notes are gone. Not withheld,
not recoverable by the operator — gone." Keeping the keys and deleting
only the database loses nothing that reached the server, as Google
Keep loses nothing on Clear storage or a reinstall. Keep has no local
store a person can lose; here the keys are one.

# Discussion

The question in B176's plan (row 11), with the review's two word
fixes ("sign in again" as the sign-out question and doc/recovery.md
say; the condition in the same sentence as the promise):

> Every note on this device is removed, with the keys that open them.
> Notes that reached the server stay there and come back when you sign
> in again with your recovery kit, or from a device that is still
> signed in.
>
> Changes that have not reached the server yet are lost.
>
> Without your recovery kit or another signed-in device, your notes
> cannot be recovered.

The button reads "Start over and delete". It is offered only where
the screen shows the shared "could not open" sentence: not on "a newer
version of keepclone wrote these notes" (install that version) and
not on "no room left" (free space), which B049 adds and which have
another way out.

Option a is the sign-out rule applied to a phone that cannot open: the
person chooses, warned, as on the opening screen today. Option b spends
about four days of core work so the button cannot lose an account: the
keys stay, the database goes, and the core binds the account again
from the keys and the server address. The address lives only in the
database today, so b also decides where it lives afterwards: a third
secure-store entry written at enrolment and removed at sign out (the
engineering review's estimate assumes this), or the person types it
again. Option c leaves the loss where it is and takes the warning away.

The lead recommends b. The milestone's goal names "nothing lost or
stuck for good"; the keys are intact, so the loss under a is one the
app chooses, not one the broken file forces. Under b, Start over on a
failure an update would have cured costs the unsynced changes only,
which every option costs. The user review rejects a on these grounds;
the engineering review accepts a as the cheaper build and does not
dispute b's shape.

The one criterion: is about four days of core work worth never
deleting a key the phone still holds, for a person with no kit and no
second device, or is the question's warning enough, as it is at sign
out today?

If a is chosen, the opening screen's sign-out question and this one
should say the same about the kit; that is a small follow-up, not part
of B176.

# Reviews

### user (agent) 2026-10-10

1. What the person sees.
   - a: under "keepclone could not open its notes on this phone.", a
     Start over button; the question (plan row 11); then the connect
     screen of a new phone. They come back only with the recovery kit
     (server address, API key, recovery code) or from a device still
     signed in, which can show the kit again.
   - b: the same button and a question that loses only the unsynced
     changes. After it, the notes download with nothing typed, or with
     the server address alone: the address lives in the database, not
     in either key (`core/.../device.rs`, `server_base_url`), so b has
     to keep it somewhere else or ask for it. The RFC does not say
     which.
   - c: the sentence and nothing to tap. The person has to find
     Android's Clear storage on their own, which deletes the same keys
     and warns about nothing.
2. What can be lost.
   - All three lose the changes that never reached the server, since
     the file cannot be read.
   - a and c also lose every note for good for a person with no kit
     and no second device. b does not.
   - The RFC calls the case "a corrupt SQLite file". After B049 the
     shared sentence also covers `Stopped`, which is the core's thread
     crashing while it opens, and every `CannotOpen` other than the
     three B049 splits off, such as a migration that fails on valid
     data (`core/bindings/flutter/src/api.rs`, B049 plan row 8). A bug
     like that can be cured by the next app update. Under a, the button
     is offered there too, so a person can delete their keys over a
     failure that was not permanent. Under b that costs only the
     unsynced changes.
3. Under a the state is clear and the question says the cost before
   the tap. Three things in the words:
   - The first paragraph says the notes "come back when you connect
     again", and the condition comes only in the last paragraph. A
     person reading quickly gets the promise without the condition.
     Put the condition in the same sentence: "come back when you
     connect again with your recovery kit, or from a device that is
     still signed in".
   - The plan says the words are built on the sign-out question, but
     that question says "sign in again", and so does doc/recovery.md
     ("sign back in"). The words should agree with one of the two.
   - The RFC says the difference from signing out is that an open
     account can show its kit first. The opening screen
     (`mobile/lib/auth/opening_screen.dart`, `_signOut`) already
     deletes the keys from an account that would not open, so it
     cannot show the kit either. Its question has no kit sentence. So
     a's question warns more than the precedent already in the app.
     The two should match.
4. a asks the person to decide something Keep never asks: whether
   they hold a kit or a second device, with all their notes on the
   answer. b asks only what Keep asks on a reinstall. c does something
   behind their back that the app could have said: Clear storage
   deletes the keys without a word.
5. Google Keep: clearing the app's storage, or reinstalling, loses
   nothing that reached Google's server. The notes come back on the
   next sign-in. b matches that. a differs: for a person without a
   kit or second device, the account is gone. No person would want
   that difference, and the end-to-end encryption does not force it
   here, because the keys are still on the phone and readable. Only
   the database is broken.

Verdict: reject. Answers 2 and 5: under a, a confirmed tap can lose
every note, including after a failure an update would have cured.
Under b it loses only what every option loses.

### engineering (agent) 2026-10-10

What b needs, read against `7a590648`. The RFC says the core would
need "a path that rebuilds the account's rows from the keyring and
device token alone". That is wrong in both directions. The rows are
three `meta` rows (`core/crates/keepclone-core/src/device.rs`), and
the path nearly exists already as `Enrolment::bind` (`enrolment.rs`):

```yaml
account_settings_id: derived from the keyring alone
  (settings_id(&keyring.id_key)), the first line of bind
device_id: not needed to sync; own_device_id already answers None
  for a database that lost it. The server's device list marks the
  current device, so it can be read back with the token if wanted
server_base_url: in neither key. It lives only in the database, so
  b cannot work from the keys "alone": the person types the address
  again, or the core keeps it outside the database from enrolment on
everything else: an empty database bound to the account is what a
  fresh enrolment leaves; Open's bootstrap then downloads every
  note. A token the server no longer honours ends in the existing
  drop path (session.rs, the_server_signed_this_device_out)
```

Estimate of b over a, by someone who has not built it:

| work | days |
|---|---|
| core: a phase cause for "no database, keys kept" (`phase_holding` today answers `NoAccount { cause: None }`), a command that binds again from the kept keys, tests over the in-test store and fake HTTP | 1.5 |
| core: where the server address comes from (a third secure-store entry written by `bind` and removed by `sign_out`, or a typed address under ADR-0044's http:// rule) | 0.5 |
| binding regenerated; shell: the new cause in the phase route, a screen or spinner for it, widget tests | 1-1.5 |
| docs: recovery.md, core account.md, the storage.rs comment about stranding an account | 0.5 |

About 3.5 to 4 days more than a. a's own plumbing (the removal
outside the actor, the slot guard, the root swap) is reused by b, and
b's removal is simpler: the files only, no keystore step and no order
between steps (plan row 6).

1. What each option changes.
   - a: the storage crate (remove a database and its side files), the
     facade (`start_over` beside `sign_out`), the Flutter binding
     (`start_over`, `CoreStartOverError`, regenerated), and in the
     shell the core seam, `start_screen.dart`, `main.dart`, and a new
     edge from the app slice to `shared` for `confirmStep`. No wire
     contract with the server, no schema, no ADR. The storage.rs rule
     that a shell may not empty the database while the keyring stays
     holds, because a removes both.
   - b: all of a's binding and shell plumbing, plus the phase enum
     (a new cause, a binding-generated type), a new command, possibly
     a third secure-store entry (what doc/encryption.md and
     doc/security.md say the device holds), and the storage.rs
     comment, which b deliberately breaks and must rewrite.
   - c: nothing.
2. Yes for a. Which keystore entries go, which SQLite files exist in
   WAL mode, and the order are in the core (plan rows 4 and 6). The
   shell holds the button, the question and the swap to a new client.
   b keeps this split too.
3. a ripples through about ten hand-written product files over four
   scopes (storage
   crate, facade, binding, shell), but each change is small and has
   one job, and the plan reuses `confirmStep` rather than adding a
   second yes-or-no question. No new dependency or large file. One
   naming nit: the question says "connect again" while the sign-out
   question says "sign in again"; one concept, two names.
4. On the host: the facade test of the removal order and of the
   untouched entries (plan step 3), the actor test that a start after
   start over over a corrupt file settles `NoAccount` and that
   `CoreRunning` removes nothing (step 4), and the widget tests that
   only `noCore` offers the button (step 7). All run without a device.
   Missing: no test pins which binding kinds reach `noCore`. After
   B049 that is still `Stopped` (the core thread crashed while
   opening, a bug in this build) and any `CannotOpen` other than the
   three B049 splits off, such as a migration error. Deleting the file
   over a bug is not a corrupt-file case, so if a is chosen the
   offered kinds should be decided and tested, not inherited.
5. Docs for a: doc/recovery.md gets the section the plan names, and
   it must say why the keys go (no screen can reach them, plan row 2).
   The app slice page and bindings.md say why start over runs outside
   the actor. To go back after a lands: nothing has shipped, so
   moving from a to b later costs b's estimate and removes a's
   keystore step. Nothing in the code is irreversible; what cannot be
   undone is a person's account once a ships with the keys going.

Verdict: accept. a puts the rule in the core and is tested on the
host; it fails nothing here that b avoids. b is not the open-ended
core work the RFC describes: about 3.5 to 4 days more, most of it
already in `bind`, with the server address as its one real gap.

### user (agent) 2026-10-10

Second round, on the reworked RFC. The recommendation is now b.

1. What the person sees.
   - b: the same Start over button, a question, then the notes
     downloading. If the server address is kept in a third
     secure-store entry, nothing is typed. If it is typed again, the
     person sees an address field first. A person who never saved the
     kit may not remember the address, so the third entry is the
     variant that keeps b's promise for them. The RFC leaves this
     choice open; the user perspective prefers the third entry.
   - The RFC gives the question's words only for a. Under b the
     question changes: no keys go, so the kit paragraph does not
     apply. It must still say that changes not yet on the server are
     lost, and that the notes come back from the server. The words are
     B176's to write, so this does not block the choice.
   - a and c: as in the first round. The RFC now has a's words with
     both fixes ("sign in again", the condition in the same sentence).
2. What can be lost.
   - b: only the changes that never reached the server, which every
     option loses. That is also true when the cause is a bug an update
     would cure.
   - If the server no longer accepts the kept token (the device was
     revoked meanwhile), b ends on the existing signed-out state. The
     kept keyring then opens the account's keys without the recovery
     code (`open_stored` in `enrolment.rs`), so the person needs only
     an API key, from another device or the kit. Nothing is lost.
   - a and c: every note for a person with no kit and no second
     device, as before.
3. Under b, the screen says why the notes will not open (B049), the
   question says the cost, and the person lands on their notes. A
   failure of the removal is said on the screen (B176 plan row 13).
   One open point is b's own: what the screen says while it binds the
   account again and downloads. The existing opening screen
   ("Opening your account…") would fit, and needs no new words.
4. b asks nothing Keep does not ask: no kit, no decision about a
   second device. It does nothing behind the person's back: the
   question says what goes.
5. Google Keep: Clear storage or a reinstall loses nothing that
   reached the server. b matches that. a would differ in a way no
   person would want.

Facts still wrong in the RFC:
- The title asks whether Start over may delete the keys, which is a's
  shape. Under the recommendation, the keys are not deleted. The
  title should ask which of the two Start over does.
- Option b's summary says "the notes sync down with nothing else".
  That holds only for the third secure-store entry; with a typed
  address, the person types it first.

Verdict: accept. Answer 2: under b a confirmed tap loses only the
changes every option loses, and the person needs no kit and no second
device, as with Google Keep.
