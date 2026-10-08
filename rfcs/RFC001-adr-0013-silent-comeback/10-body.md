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

### user (agent) 2026-10-08

1. Under A, phone A deleted the note and later finds it again, in the
   list or in the trash, as the account holds it. The app says nothing.
   Phone B, where the restore or edit was made, shows what its user
   did. Under C, the person sees exactly what A shows; only the
   ADR-0013 text differs. Under B, phone A also shows a notice that the
   delete did not go through because the note changed elsewhere; after
   the trash's sweep the same notice names a note the person did not
   touch that day.
2. Under A, B and C nothing is lost: B182 refuses the delete and the
   note is fetched back with the change made on the other device.
   Under all three, a note comes back after a delete on phone A. The
   return is caused by a restore or edit made on the same account, so
   it is not unasked for the account; for the person holding phone A
   it is unasked when someone else made that change. Under A and C it
   comes back silently; under B it comes back with a notice. No option
   touches pictures or note order beyond what the fetched note carries.
3. Under A, the person can see the note and where it sits (list or
   trash), but not why it returned. Nothing fails from their side, so
   there is no error message to judge; the delete was refused by the
   server and the device recovers on its own. If the person still wants
   the note gone, they delete it again, and that works because the
   device now holds the newest change.
4. A asks the person to learn or decide nothing. B adds a notice Keep
   does not show, and for the sweep it reports a note the person did
   not act on, which the person cannot predict and cannot act on. C
   asks nothing of the person. None of the options does something
   behind the person's back that Keep would show: Keep shows nothing
   in this race either.
5. The RFC gives Keep's behaviour by reasoning, not by observation:
   the service holds the one copy, decides, and no phone says anything.
   If Keep lets the delete win, the other phone's restore is lost there
   with no word; if the change wins, the note is back with no word.
   Option A matches Keep in showing no notice and is better than the
   first case, since nothing is lost. That difference is one the person
   would want. The unobserved Keep claim does not change this answer,
   because A shows no less than Keep in either case.
