# Does ADR-0013 get a dated revision saying that a note pushed without an answer is not one the server has never seen, as B162 makes true?

# Background

What the person sees today (B162): a note deleted for good on one
phone comes back on every device after another device signs in again.
The order of events is rare: that other device pushed the note, the
server stored it but the answer never arrived, the device was signed
out, the note was deleted for good elsewhere and its tombstone was
collected, and the device then signed in again and pushed the note as
new.

What B162 does: the core marks each record before a push and clears
the mark only when an answer says stored or refused. On a rejoin, a
record still marked is treated as one the server may have held, so it
is not pushed as new; it ends as ADR-0013 r4 says for any purged note
with an edit owed: a copy under a new id, with the "deleted elsewhere"
notice. Nothing changes on the wire or the server.

What ADR-0013 says: in its 2026-08-19 entry on the rejoin, "the
records it knows the account had, minus the records the re-read
delivered. A record it has never seen on the server is a note made
here and not yet pushed, and is not in that subtraction at all". After
B162, a record pushed without an answer is also in the subtraction.
The sentence is false for that case.

The rule: an ADR changes only on the maintainer's word
(doc/adr/00-RULES.md). The lead took the revision out of B162's plan.
B162's work stands either way: the fix follows r4, which this RFC does
not touch.

# Discussion

Option a corrects the one sentence with a dated entry, in the ADR's
own form, on B162's landing. Option b leaves the ADR as written and
lets the architecture page carry the rule. The one criterion: whether
a decision record may state a mechanism the code no longer follows.

Proposed words for the entry, for the maintainer to accept, change or
replace:

> **2026-10-11 — what the rejoin's subtraction counts.** The records
> this device knows the account had are those the server delivered to
> it and those it pushed without an answer (B162). A note made here
> and never pushed, or pushed and refused, is outside the subtraction;
> a note pushed into silence is inside it, and if the re-read does not
> deliver it, it ends as r4 says: a copy under a new id, and the user
> is told.

# Reviews
