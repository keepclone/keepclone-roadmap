# Execution Log

## 2026-08-09 — agent — started execution

Moved `ready → in-progress`. No dependencies to verify (`depends_on: []`).

Inventoried the occurrences with

```bash
grep -rni "materiali" doc frontend backend --include='*.md' --include='*.dart'
```

19 in `frontend/lib` + `frontend/test`, 21 in `doc/` outside
`doc/roadmap/tasks/`. Two sites the plan did not list turned up and need a
ruling before the sweep:

- `frontend/test/notes/document_repository_test.dart:59,70` — a test name
  and a comment, both the outbound direction. In scope: they are prose, no
  identifier changes, and a test *name* is documentation the reviewer reads
  first.
- `doc/history/architecture-v1.md:100` — a `## Matererialized State`
  heading in an archived document. Out of scope on the same reasoning that
  excludes `doc/roadmap/tasks/**` and `## Revisions`: it is history, and a
  history document that no longer says what was written is worthless.

Next: sweep `frontend/lib/sync/`, then `frontend/lib/notes/`, then the docs.

## 2026-08-09 — agent — the per-site rulings

Swept 21 occurrences and kept 11. The judgements worth a reviewer's time,
since the rule decides the rest mechanically:

**Kept, inbound apply path.** `sync_repository.dart:23` and
`frontend/doc/architecture.md:383` both describe applying a *pulled* record
("writes materialized rows"), which is the one direction the word is
accurate for. Likewise ADR-0024 §1 (`:39`, `:45` — the whole section is
about apply atomicity) and ADR-0027 `:24`, `:26`, `:74`, `:76`, where every
occurrence sits in a pull or a conflict-copy being turned into rows.
ADR-0027 `:26` ("its materialized note now shows t2") was the closest call:
the word is doing distinguishing work there — the applied note versus the
frozen queue row — and it follows a pull, so it stays.

**Kept, ADR-0001's different sense.** `doc/security.md:19` ("no
materialised copy of a note") is the *server* having no readable copy, not
a projection. Same sentence as the ADR the rule protects, so it stays for
the same reason, and `doc/architecture.md` needed no edit either — its one
occurrence (`:339`, a conflict copy materialising) is the inbound sense.

**Changed, though not about tables.** Three sites used the word for
*reification*, not for the domain tables: `sync_activation.dart:3`
("materialized as a value"), `sync_module.dart:28` ("materializes on the
authentication state"), and `frontend/doc/architecture.md:323` ("The
preconditions are materialized, not polled"). Neither the defect nor the
rule reaches them — but the acceptance criterion is categorical, plainer
English costs nothing here, and leaving the word ambient is how it spread.
Rewritten as "as one value rather than a poll", "follows the
authentication state" and "arrive as a value, not a poll", keeping the code
and the doc phrased alike.

**The idiom.** `"materialize, then queue"` in `NoteRepository._write` and
`LabelRepository._write` is the inversion in miniature — the row is
primary. Both become `"write the row, then queue"`; it is the same two
steps named in the order they happen.

Comment re-flows were kept to the paragraphs whose lines the new wording
moved, so the diff stays readable.

**Validation.** `fvm flutter analyze` — "No issues found!".
`fvm flutter test` — 264 passed, 6 skipped (the `test/integration/` suite,
which self-skips with "no backend at http://localhost:8080"; that is its
documented behaviour, not a failure). No identifier changed, which is what
those two results are evidence of.

Next: `50-result.md`, then `in-progress → review`.

## 2026-08-09 — user + agent — ADR-0027 overturned, and the three sync tasks carried

The user changed ADR-0027 `:24` and `:26` to domain-table language,
overturning the "kept, inbound apply path" ruling above. Agreed, and the
earlier ruling was the weaker reading: those two sentences are not about
which way a derivation runs, they are about *which store moved*. The whole
paragraph contrasts the tables a pull updates with the outbox row it does
not, so naming the store is the sentence's job — keeping "materialized"
sends the reader to think about derivation instead.

Refined the wording twice while keeping the user's direction: `:24`
"domain table rows ... the frozen row" put two different "rows" in one
sentence, so it became "updates the domain tables and leaves the frozen row
exactly as it was"; `:26` "its domain table note" called a note a table,
and the paragraph is already written in display language ("D1 shows t2"),
so it became "its own note now shows t2".

Remaining borderline, deliberately not changed: ADR-0024 `:45`, the
scare-quoted `"reset all materialized state"` recovery. By the reasoning
that moved `:24`, this one is worse than vocabulary — it asserts the local
state is re-derivable, and it is not: resetting the domain tables drops
every unpushed edit. `"reset all local state"` would keep the claim and
lose the false implication. Left for the user, because it brushes what a
recovery *is* rather than only how it is spelled.

Then carried the rule into `B010`, `F042` and `F043` at the user's
instruction. `B010`'s Context said "updates materialized rows"; now "the
domain tables", mirroring the ADR sentence it paraphrases. `B010`'s one
other occurrence — "the frozen payload materializes as a new record" — is
the conflict-copy sense and stays. `F042` had none; `F043` already said
"re-assembles from the domain tables" in both places.

Each of the three prompts gained a **Vocabulary** paragraph naming the rule
and pointing at the direction sentence, since all three edit files this
task swept. `updated` set on `B010` and `F042`; `ai_confidence` left at 5
on all three, as no Goal or Acceptance Criteria moved.

Status stays `review`.

## 2026-08-09 — user + agent — F021, and ADR-0024 resolved

The user took the ADR-0024 `:45` change: the recovery is now `"reset all
local state"`. That was the last inversion left in ADR prose, and the one
where the word was making a false claim rather than only an inaccurate one.

Fixed `F021` (backlog, local full-text search) on the user's instruction.
Its Goal and one acceptance criterion both said the FTS index is
"maintained by the same write funnel that **materialises** notes" — the
plain inversion, and a load-bearing one: the whole design of that task is
that the index hangs off the funnel *writing* the domain tables, so the
sentence describing it pointed the wrong way. Both now read "the same write
funnel that updates the domain tables", which is the same funnel and the
same requirement, described in the direction it runs. `updated` set.

This is a Goal and Acceptance Criteria edit, so the `ai_confidence` reset
rule was checked: `F021` has no `ai_confidence`, predating the field, and
`instructions.md` forbids backfilling one. Left absent.

Also checked and left alone: `F013` ("materialised as a conflict copy",
"materialise as a new note" — a payload from retained history turned into
rows, the correct sense) and `B003` ("a throw leaves materialized rows" —
ADR-0024 §1's sentence verbatim, inbound apply). Both correct as written.

Status stays `review`.

## 2026-08-09 — agent — closed the last gap, emptied Follow-up

The user asked whether any follow-ups remain. Checking the question rather
than answering it found one real gap: there is no glossary anywhere in the
repo, and "domain tables" was used ten times without ever being defined —
including `frontend/doc/architecture.md:231`, "the domain tables above",
which points back at a table listing that never used the phrase. The term
was introduced *after* its first use, in the direction sentence under
`## Sync`.

Closed it in the persistence section: the first five rows named as the
domain tables, the four below as sync's bookkeeping, with a forward
reference to `## Sync` for the direction. That splits the two jobs cleanly
— the persistence section says what they are, `## Sync` says which way the
derivation runs — and it is inside this task's acceptance criterion that
`frontend/doc/architecture.md` read consistently with the rule.

Rewrote `50-result.md` accordingly. The old Follow-up section was not
follow-ups at all: it recorded which unexecuted tasks were edited, which a
reviewer needs but which belongs under Changes. Moved there; Follow-up is
now genuinely empty. Also corrected that section's ADR list, which named
0016, 0024 and 0028 but not 0027.

Nothing was re-run: this entry changed markdown only, and the analyze/test
results above still stand.

Status stays `review`.
