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

### engineering (agent) 2026-10-08

1. A changes one record: ADR-0013 gains one sentence in its
   2026-10-07 revision, saying r4's "undoing a delete" is about a
   delete the account took. No slice, trap, wire or schema contract
   changes beyond what B182 already changed (the `DELETE` naming the
   newest applied seq, and its refusal code). C changes nothing more:
   ADR-0013's 2026-10-07 revision is already in without the sentence.
   B changes the core's sync slice (an event when a refused delete is
   fetched back), the core's interface to the shell (the event
   crosses it), the mobile shell (a notice), ADR-0013's 2026-10-07
   revision (its "says nothing" is reversed) and B182's criterion
   "with no notice". B also needs a rule for the sweep's returns.
   B changes no wire contract: the refusal code exists already.
2. Yes for A. The rule (a refused delete is fetched back, and nothing
   is said) lives in the core's per-note delete states and in the
   server's refusal; the shell does nothing for it. B would also keep
   the decision in the core, with only the sentence in the shell.
3. A holds its complexity in one scope: one sentence in one record.
   It adds no dependency, no file and no code. It does split one word
   into two senses: the delete a person asks for on a device and the
   delete the account takes. B182's state names already keep these
   apart ("deleted here" and "gone"), so the sentence should use those
   names and not add a third. B ripples across core sync, the core's
   interface and the shell, and adds a second rule for the sweep.
4. A is a doc sentence, so no test fails if that sentence is wrong.
   The behaviour it describes is held by B182's criteria: the core's
   two-device test (A owes a delete, B restores, A's pass is refused
   and fetches the note back), the criterion that on A "nothing
   distinguishes it from a restore arriving by sync", and backend
   integration tests over Postgres. The core tests run on the host
   with `cargo test`; the backend tests need a Docker daemon, not a
   device. I did not read the tests themselves.
5. Under A, one sentence in ADR-0013 says why r4 and the silent return
   hold together: the account never accepted the delete. It states a
   reason, not how the code works. Going back means removing that
   sentence; if B is chosen later, it means a new ADR-0013 revision
   and a core and shell task, with B182's code left as it is. Under C
   nothing is written and the gap stays for the next reader. Under B
   the core architecture would document the new event, and going back
   means removing the event and the shell notice.

### vision (agent) 2026-10-08

1. Yes for A. A adds only a sentence to ADR-0013; the server side is
   B182's, which compares sequence numbers of rows and never reads
   content (ADR-0001). No key leaves a device. B and C are the same
   here: B's notice would be decided in the core on the device, from
   the refusal the server already sends.
2. A shows no notice, as Keep does by the RFC's reasoning. A departs
   from Keep in one place: the delete reaches the server late, so the
   server has to refuse it to keep the other device's restore. The
   RFC and B182 give the reason: Keep's service holds the one copy, so
   a restore that landed first wins there, and B182 makes the same
   outcome hold here. B departs from Keep with a notice Keep does not
   show; the RFC gives its reason (the person is told) and its why
   not (a rare case, already weighed on 2026-09-29). C behaves as A.
   The Keep behaviour is reasoned in the RFC, not observed; that is
   stated, and it does not change which option matches Keep.
3. Not relevant: no option touches which server, operator or app the
   person uses, or how notes are imported or exported; the question is
   only whether a refused delete is announced on the device.
4. No option does. The refusal compares sequence numbers the server
   already holds for ordering; it reads nothing, links nothing to a
   person and adds nothing an operator could charge for that the
   self-hosted server lacks.

### cost (agent) 2026-10-08

1. A: one sentence added to ADR-0013 by an agent, and the
   maintainer's reading of this RFC; no code. C: nothing to build now,
   but the RFC stays open and costs maintainer time again later.
   B: a new task across core and mobile (an event, its crossing to
   the shell, a notice, its tests), a decision on the sweep's returns,
   an ADR-0013 revision reversing the 2026-10-07 text, and maintainer
   time to reverse an answer given on 2026-09-29.
2. A: the next reader holds one distinction, a delete asked for on a
   device versus a delete the account took, and finds it written next
   to r4. C: the next reader finds a silent return beside a rule
   against silently undoing a delete, with no sentence joining them,
   and has to work out the reading or ask. B: the next reader holds
   when a notice fires, including a separate rule for the sweep.
3. No option loses or leaks data: B182 keeps the note in all three.
   Under A, the failure is a person on the deleting phone surprised by
   a note that came back; it needs a change on another device inside
   the window before the next sync, so it is rare, and the person can
   delete the note again. A notice can be added later with no data
   change. Under C, the likely failure is an agent reading the
   revision against r4 as a violation and filing or building a fix;
   ADR-0013 binds the paths B182 touches, so `cairn context` shows it
   to every agent working there. Under B, the failure is a notice
   after the sweep naming a note the person did not touch, which costs
   trust; removing it later is a code change in two components.
4. Both. A has the cheaper build, and its remaining risk (a rare,
   silent return with nothing lost) is the cheapest to revert: a
   notice task later, if the maintainer wants one. C's risk falls on
   every later reader of ADR-0013, and B's on the person.
5. None: the RFC blocks 0 tasks, and B182 is done. A week of waiting
   costs only C's gap for that week: ADR-0013 carries the 2026-10-07
   revision without the sentence on r4.
