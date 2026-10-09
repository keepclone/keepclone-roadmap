# How does a picture that can never arrive stop holding every other device off 'Everything is synced'?

# Background

What the person sees. Phone A attaches a 30 MB photo to a note. The
server refuses it as too large; A's tile says "Too large to upload"
and the note syncs without the bytes. Phone B gets the note, asks the
server for the picture and is told it is not there. Under F153 (ready,
not landed) B's sync screen then reads "Your changes are on the
server. Some pictures are not on this device yet.", lists the note
under "Pictures not on this device yet", and never again says
"Everything is synced" while the note keeps that picture. The same
happens when A is lost or wiped before its picture went up.

The rules. ADR-0032's 2026-10-06 revision: no surface says "synced"
while a picture is missing, and a picture that can never arrive must
not hold that off. ADR-0014 section 6: the server's 404 for a picture
means "not yet, never gone", so B cannot tell a picture still on its
way from one that will never come.

Why it is an RFC. Every default F153 could take breaks ADR-0032's
sentence or guesses: a is true but holds "synced" off for good; b
guesses; c changes the note format (ADR-0034). F153's plan builds a
and its shape does not depend on the answer, so this RFC blocks
nothing: b or c is a task of its own after F153.

# Discussion

The criterion that decides it: whether a device may say something it
cannot know. Under a every device says only what it knows, and the
cost is a headline held off by another device's refusal. Under b a
device gives up after a number of long waits, which is the same
guess for a slow uploader and for a refused one. Under c the device
that knows (the one whose upload was refused) tells the others
through the note, which is how B172 handles a deletion; the lost
device stays an open case under every option.

Keep, for comparison, shows the picture's tile as loading and never
says the account is out of sync over one picture; it has no "synced"
headline to hold off.

If a is chosen, ADR-0032's sentence stays as it is and the gap is
named in F153's result for the next task. If c is chosen, the task
that builds it revises ADR-0034 and ADR-0032 on the maintainer's
word.

# Reviews
