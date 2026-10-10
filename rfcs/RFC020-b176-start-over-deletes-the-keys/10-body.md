# May a phone whose notes will not open offer Start over, which deletes its keys and, without a recovery kit or a second device, the account's notes with them?

# Background

What the person sees today: the app opens to "keepclone could not
open its notes on this phone." with a spinner, and nothing to tap
that helps. The notes database on the phone cannot be read, for
example because the file is corrupt. The phone still holds the
account's two keys (the keyring that decrypts the notes, and the
device token that signs in to the server), but no screen can reach
them.

What B176 adds: a Start over button on that screen, behind a question.
On confirming, the app deletes the database and both keys and starts
as on a fresh install. The person signs in again with their recovery
kit, or from a device that is still signed in, and the notes sync
down from the server. The changes on this phone that never reached
the server are gone under every option: the file cannot be read.

What is the same as today: signing out of an open account deletes the
local copy and its keys in the same way, behind a question
(doc/recovery.md, "What happens when I sign out?").

What is different: an open account can show its recovery kit before
the person signs out. A phone that cannot open its notes cannot. So a
person who never saved the kit and has no other device holds, in the
keys on this phone, the last copy of what opens their notes. Start
over deletes it. doc/recovery.md on losing the only device: "Without
the kit, your notes are gone. Not withheld, not recoverable by the
operator — gone."

Google Keep has no such screen: it has no local store a person can
lose.

# Discussion

The question in B176's plan (row 11) says the loss before the tap:

> Every note on this device is removed, with the keys that open them.
> Notes that reached the server stay there and come back when you
> connect again.
>
> Changes that have not reached the server yet are lost.
>
> Connecting again needs your recovery kit, or a device that is still
> signed in. Without either, your notes cannot be recovered.

The button reads "Start over and delete". It is offered only where
the screen shows the shared "could not open" sentence: not on "a newer
version of keepclone wrote these notes" (install that version) and
not on "no room left" (free space), which B049 adds and which have
another way out.

Option a is the sign-out rule applied to a phone that cannot open:
the person chooses, warned. Option b spends core work so the button
cannot lose an account; it is the only option that removes the loss,
and the one to pick if the maintainer judges a kit-less person on a
corrupt phone likely enough to pay for. Option c leaves the loss where
it is and takes the warning away.

The one criterion: is a person with a corrupt notes file, no recovery
kit and no second device a case the app must protect from their own
confirmed tap, at the price of new core work, or a case the question's
words cover, as they do at sign out?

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
