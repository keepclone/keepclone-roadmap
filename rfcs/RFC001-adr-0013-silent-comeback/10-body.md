# Does the rule against silently undoing a delete cover a delete the server refused?

# Background

What the person sees. Phone A deletes a note forever (or its trash
empties itself). Phone A is offline, so the delete reaches the server
at its next sync. Before that, phone B restores or edits the same
note. B182 (decided 2026-09-29, option B) makes the server refuse A's
delete, because the note has a change A never saw, and A fetches the
note back. The maintainer answered the same day that the note comes
back with no notice.

The rule. ADR-0013 claim r4, a preference owned by the user, reads:
"Neither silently discarding a returning device's edits nor silently
undoing a delete is acceptable, so an edit for a purged note is
re-created as a note of its own and the user is told."

The gap. Under B182, phone A deleted the note locally and now sees it
again, silently. Whether that is "silently undoing a delete" depends
on what r4 means by a delete: one the account accepted, or one the
person asked for. B182's preparer drafted the ADR-0013 revision with
the first reading in one sentence: "The account never accepted that
delete, so nothing it accepted is undone: r4's 'silently undoing a
delete' is about a delete the account took." A reading of a user-owned
rule is the maintainer's to give. The preparer flagged it; this RFC
carries it.

Keep, for reference, by reasoning and not observed: the service holds
the one copy, so a note deleted forever on one phone while another
phone changed it is whatever the service decided, and no phone says
anything. Keep does not let a trashed note's text be edited, so the
race may be narrower there than here.

# Discussion

The code is the same under A and C, and B182 goes on: the delete is
refused, the note is fetched back, nothing is lost. What differs is
the ADR text and, under B, a notice that would be a new task (a core
event and a shell sentence; the sweep's returns would need a rule of
their own).

The criterion that decides it: is r4 a rule about what the account
holds, or about what the person did? ADR-0013's section "Why
convergence must not depend on the purge" argues from the account's
log ("the fresh pull is the only evidence there is"), which points to
the first reading, A.

If the maintainer picks B, B182's work stands as built; the notice is
a follow-up task filed from this RFC. The lead's instruction to the
executor meanwhile: apply the ADR-0013 revision as drafted but without
the sentence on r4; the sentence goes in when A is accepted.

# Reviews

No agent review was recorded on 2026-10-07: `roady rfc perspective`
needs `doc/perspectives/<name>.md` in the repository, and keepclone has
none. The agent rows stay pending; the question goes to the maintainer
as the required reviewer. The reviewing agent's reading, not a verdict:
ADR-0013's section "Why convergence must not depend on the purge"
argues from what the account holds, which supports A.
