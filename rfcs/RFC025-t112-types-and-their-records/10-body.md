# Which decision records change when a note's fields become types the compiler checks

# Background

T112 (v2.1, "docs and tests that say what the code does") replaces
stringly and optional fields on the core's note model with types: a
pin and an archive flag, a colour, a place (rank), the dates, and the
copy origin (which note a copy was made from, and why). The core's
messages and the Flutter binding do not change. The plan (T112's
30-plan.md) lists every write path and shows what each stores before
and after.

Three decision records describe what the types replace:

- ADR-0039 shows the note's model and says a note is a CRDT document
  of registers; the plan revises its model block to the typed note and
  states one rule per field, and one rule for a broken pulled note (it
  is held, not copied).
- ADR-0015 says every note has a rank in built_note; with a rank type
  the sentence moves into the type.
- ADR-0033 rejected "A NoteColour value type parsed at the data
  boundary" because it would turn an unreadable value into a parse
  failure in three places and still keep the raw string beside the
  parsed one. T112's colour type keeps the raw string and reads an
  unreadable value as a kind of its own, so the cost named there is
  not paid; the record would say so in a dated revision.

The maintainer settled in T112's description that the copy's two
registers are renamed copy_of and copy_cause. The lead had asked the
preparer for "the same bytes stored before and after", a rule of the
lead's own that the milestone does not state; under it the preparer
kept the old names. Nothing has shipped, so the lead withdraws that
rule and the rename stands. T109 (the same edits store the same
bytes) is a sibling and is not taken.

# Discussion

After the first engineering review: ADR-0033's rejected alternative
fails a parse at the data boundary; T112's colour type keeps the raw
string and reads an unreadable value as a kind of its own, so the
entry stays true as written and needs no revision. The rename reaches
ADR-0040 as well (its body names forked_from) and five pages the plan
did not list. Option d records this: revise ADR-0039, ADR-0015 and
ADR-0040, leave ADR-0033. The lead recommends d over a.

The criterion that decides it: may a todo task revise three decision
records in the same pass (a), or must the records wait for a doc task
(b) or stay by narrowing the work (c). The lead recommends a: the
records would otherwise be wrong about the code, and 00-RULES already
asks that a record never change in isolation from the code it
describes. c leaves the one text field a shell sends unchecked, which
is the gap the task closes.

Not in question: the types themselves, which the task's description
settles; the messages and the shell, which do not change; U023 (a
move leaves the edited time alone), which waits for T112 either way.

# Reviews

### engineering (agent) 2026-10-18

1. **What each option changes.** All three change the document,
   sync and core slices alike (T112's plan); no wire or message
   contract changes, and the note index's JSON is device-local.
   Records:
   - a: ADR-0039, ADR-0015, ADR-0033 as listed, and one it misses:
     the rename reaches **ADR-0040**, whose body
     (line 232, "What the client does differently") names
     `forked_from` as the copy's register. ADR-0027 names it only in
     dated revision entries, which stay as written. Architecture
     docs the plan's step 7 does not list but the rename reaches:
     `doc/architecture/records.md:12`, `doc/architecture/sync-loop.md:298,328`,
     `core/doc/architecture/sync.md:1065,1129,1144,1177`,
     `core/doc/architecture/application-api.md:473,2315`, and the
     doc comment at `keepclone-core/src/application/rows.rs:101`.
   - b: the same records, later. Its cost is real for ADR-0015,
     whose `built_note` says "the core's rank is optional … (T112)"
     and would be false the day T112 lands, and for ADR-0039 and
     ADR-0040 once the copy's registers are renamed. It is not real
     for ADR-0033 (see 3) and weak for ADR-0039's model block, which
     describes the stored document, still a map of registers. b also
     breaks T112's own acceptance criterion, which asks for the
     ADR-0039 revision in the task.
   - c: ADR-0039 and ADR-0015, plus ADR-0040 for the rename.
2. **Rule in the core (a).** Pin, archive, rank, dates, copy: yes,
   each rule sits in the document crate's Loro adapter, one place.
   Colour: not shown. Under the plan the shell still gets
   `colour: Option<String>` and V7 stores any string, so the core's
   `Hex`/`Unreadable` split is read by no core reader, and the
   `#RRGGBB` check would live twice, in the core's type and in
   `note_palette.dart`'s resolution. It is in the core alone only if
   the core hands the shell nothing for `Unreadable` (cards.rs:42,
   editor.rs:1025), so the shell's "anything else: nothing" row
   goes. The RFC does not say which; that decides question 3 and
   whether ADR-0033 changes at all.
3. **Scope and a second name (a).** The plan holds the register
   names in one private module of `src/loro/`, which is the right
   scope; the churn (about 45 files) is the cost of removing the
   map, not a ripple of the design. No new dependency (`loro` as a
   dev-dependency at the crate's pin). On ADR-0033's three costs:
   the raw string is kept inside the type, not beside it (avoided);
   an unreadable value is a variant, not a failure (avoided); "plus
   ceremony" is avoided only if a core reader uses the split (see
   2). Option c's stated cost is not real either way: a
   `colour: Option<String>` field with a `SetColour(Option<String>)`
   write is as checked by the compiler as `Colour`. The rename
   removes a second name: the model's `copy.of` and the stored
   `copy_of` become one name across layers; `forked_from` survives
   only in the frozen `frontend/`.
4. **Tests (a).** The plan's adapter tests per field, the hold
   tests in `keepclone-sync`, and the stored-operations baseline all
   run on the host under `cargo test`. Nothing tests the records;
   a wrong ADR shows only in review. A stale `forked_from` in a doc
   is found by grep, not by a test.
5. **Docs, and going back (a).** ADR-0015: only `built_note` drops
   the "not built … T112" clause; the 2026-10-03 revision already
   states the target, so no new entry: target, not transition.
   ADR-0039: a dated entry stating the typed registers, absent flag
   reads `false`, the one rule for a broken note, and the model
   block gaining `copy_of`, `copy_cause` (missing today): target,
   provided it names no task's progress. ADR-0033: "no longer costs
   what it was rejected for" narrates a change of mind about a type
   that is not the rejected one (the rejected one fails a parse).
   Target wording keeps the alternative as written and states in
   the body where the readable check lives and that the stored
   string is kept whole. Going back costs one revert per record and
   per doc; nothing has shipped, so the rename costs no data.

Verdict: questions. Where does the `#RRGGBB` check live once the
core has `Colour`: core alone (the shell gets nothing for an
unreadable value; ADR-0033 gains a real target) or both (the split
is the ceremony ADR-0033 named, and ADR-0033 should not change)?
And ADR-0040 joins the records the rename revises.

### engineering (agent) 2026-10-18

The second row, on option d as added after the first review.

1. **What d changes.** The same slices as a; no wire or message
   contract. Records: ADR-0039, ADR-0015 and ADR-0040, which are the
   three the change makes false; ADR-0033 stays, and stays true:
   its rejected alternative fails a parse, and its body's "the raw
   string, nothing normalises it" still holds because `Colour` keeps
   the string whole. The pages the rename reaches are in d's gains.
   Nothing true is left unrevised, and nothing is revised to say a
   view changed.
2. **Rule in the core (d).** Pin, archive, rank, dates and copy:
   yes, in the Loro adapter. Colour: the paint rule stays in the
   shell (pixels), and the core holds a `Hex`/`Unreadable` split that
   no core reader uses while the messages carry `Option<String>`. d
   names this as a cost. Its wording "as today" is not exact: today
   the core has no check; after T112 it has one that copies the
   shell's. That copy can drift from `note_palette.dart` (case, `#`,
   length) with no test that compares them. Small, and inside
   ADR-0033's table, which both copies read.
3. **Scope and a second name (d).** Register names held in one
   private module of `src/loro/`; no new dependency; the rename
   leaves one name for the copy origin across model and storage.
   The one second copy is the hex rule in (2).
4. **Tests (d).** The adapter's per-field tests, the hold tests and
   the stored-operations baseline run on the host under
   `cargo test`. The records and the doc sweep have no test; a
   leftover `forked_from` outside `frontend/` and ADR revision
   entries is found by grep, which the executor should run before
   the result.
5. **Docs, and going back (d).** ADR-0015: `built_note` alone.
   ADR-0039: a dated entry and the model block with the typed
   registers, `copy_of` and `copy_cause`, and the broken-note rule:
   target, as long as it names no task's progress. ADR-0040: one
   register name in its body, no revision entry needed beyond the
   date if 00-RULES asks for one. Going back is a revert per file;
   nothing has shipped, so the rename costs no data.

Verdict: accept d. It revises exactly the records the change makes
false and leaves ADR-0033 true as written. The one residual cost is a
second copy of the hex rule in the core, which d's cost line should
read as new rather than "as today".
