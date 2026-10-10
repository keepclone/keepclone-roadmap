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
