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

Where the sentence is: ADR-0013's body section "The fresh pull is the
only evidence there is" (lines 192 to 194), not a dated entry. The
ADR's own precedent (its 2026-09-14 entry) names an earlier sentence
and leaves it as written. Revisions are appended in date order; an
entry opens with the date in bold, a dash, the claim in bold and the
task id.

Proposed words for the entry, corrected by the engineering review to
match B162's plan rows 4 to 6 and r5, for the maintainer to accept,
change or replace:

> **<B162's landing date>** — **A note pushed without an answer is one
> the account may have** (`B162`). "A record it has never seen on the
> server is a note made here and not yet pushed", above, is left as
> written. The records this device knows the account had are those it
> imported, or whose push the server answered as stored. Also included
> are those with a push that got no answer: no status, a gateway's 502
> or 504, or a process that ended first. A note made here is outside
> the subtraction only if no push of it reached the server, or every
> push that did was answered as not stored. A note inside it that the
> re-read does not deliver ends as a purged note with an owed edit
> does. It becomes a copy under a new id and the user is told (r4),
> unless it is in this device's trash (r5). The cost: a note whose push
> never arrived comes back as a copy whose notice says it was deleted
> elsewhere.

The architecture page doc/architecture/sync-loop.md ("A device that
rejoins starts the log over") ends "only those the account stored",
which is as false after B162; that page is a doc, not an ADR, and the
lead added it to B162's files.

# Reviews

### engineering (agent) 2026-10-11

1. Option a changes one record, ADR-0013: one dated entry in its
   Revisions list and the date in its `revised:` field. It changes no
   slice, no wire or schema contract, and not r4 or r5. Option b
   changes no record; it leaves ADR-0013's sentence false against the
   code. Option b also names a page B162's plan does not touch:
   `doc/architecture/sync-loop.md` is not in B162's Files to Modify,
   and its rejoin section ends "only those the account stored", which
   is as false after B162 as the ADR's sentence. Under either option
   that page needs the same fix in B162 (00-RULES: architecture docs
   change in the same pass).
2. Option a: not relevant as a placement question; it changes a
   document, not code. The rule it records is in the core
   (`store::await_reread`, `push.rs`), and no shell is involved
   (B162 Boundaries).
3. Option a holds in one place, the end of ADR-0013's Revisions
   list. Two corrections to where the RFC puts it:
   - The sentence it corrects is not in the 2026-08-19 entry. It is
     in the body section "The fresh pull is the only evidence there
     is" (line 192-194). The 2026-08-12 entry repeats the set
     difference (line 289-292) without the sentence.
   - An entry does not go "under the 2026-08-19 entry". Revisions
     are in date order and appended. The ADR's own precedent
     (2026-09-14) names the earlier sentence and leaves it as
     written. An entry opens with the date in bold, a dash, the claim
     in bold and the task id, not one bold run holding the date.
   It adds no dependency and no second name for a concept.
4. Not a code test: the entry is prose. `cairn adr check` (in
   B162's Definition of done) catches a malformed `revised:` field.
   It does not catch wrong words. Whether the words match the code is
   a reading of B162's rejoin tests, which run on the host against
   the fake server.
5. The proposed words are not true to what B162 builds in three
   places:
   - "those the server delivered to it" leaves out notes whose push
     the server answered as stored. `await_reread` marks every note
     with `delivered_version`, which an import or an ack sets
     (store.rs 278).
   - "pushed and refused is outside" is too narrow. Plan row 4
     clears the flag on any 2xx or 4xx, 500, 503 or 507. It is also
     too wide: a note with `delivered_version` from an earlier push
     is inside, whatever its later push was answered.
   - "never pushed" leaves out a push that made no connection, which
     restores the flag (row 6). "Pushed into silence" is a metaphor.
     "Ends as r4 says" leaves out r5: a note in this device's trash
     gets no copy.
   Words that match the plan, in the ADR's form:

   > **<B162's landing date>** — **A note pushed without an answer
   > is one the account may have** (`B162`). "A record it has never
   > seen on the server is a note made here and not yet pushed",
   > above, is left as written. The records this device knows the
   > account had are those it imported, or whose push the server
   > answered as stored. Also included are those with a push that got
   > no answer: no status, a gateway's 502 or 504, or a process that
   > ended first. A note made here is outside the subtraction only if
   > no push of it reached the server, or every push that did was
   > answered as not stored. A note inside it that the re-read does
   > not deliver ends as a purged note with an owed edit does. It
   > becomes a copy under a new id and the user is told (r4), unless
   > it is in this device's trash (r5). The cost: a note whose push
   > never arrived comes back as a copy whose notice says it was
   > deleted elsewhere.

   To go back, delete one entry and one date. Nothing in code
   depends on it.
