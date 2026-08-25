# Plan

## Analysis

### What ADR-0007 is today

`doc/adr/0007-checklists-are-a-view.md` is 40 lines. Two rationale claims
(`r1` empirical - Keep's toggle and that formatting survives it; `r2`
logical - two note kinds splits the data model over a presentation
concern), one alternative, no edges, `built: none`, and a body of two
paragraphs. It says *what* was decided and nothing about the shape that
decision took when it was built.

`cairn adr graph ADR-0007` returns an isolated node: no edge in either
direction, and no task. `cairn adr check` reports no findings, so the record
is well-formed - it is just thin.

### What shipped, and where it is already written down

| Task | What it settled |
|---|---|
| `F008` | the mode; `checkboxes` on the root and `checked` on a line; the box is additive so no node type is introduced; `todo_list` and its four bracket shortcuts dropped; hiding a ticked list asks first |
| `F009` | the drag handle; a line moves among its siblings; the order is node order in the document, so no rank and no wire change |
| `F010` | the sink into a collapsible section; `indent` and `order`; the view order has to be the document order; nesting is flat; hiding drops nesting, order and ticks |

The mechanism is already documented, in full, in
`frontend/doc/architecture/editor-screen.md`: two sections - *Checkboxes are
a mode over the note, not a kind of note* (l. 814) and *A ticked item sinks,
and nests one level* (l. 989) - plus *A checklist line is dragged by its
handle* (l. 1116), and eleven `trap:` blocks under them.
`frontend/doc/architecture/editor.md` already records that ADR-0006's
predicted breaking point was answered without touching the editor.

**So this task adds no mechanism anywhere.** It writes the *decision* -
what was chosen, what was rejected, and what it cost - and points at the
page that carries the how. Everything it needs is in `F008`/`F009`/`F010`'s
descriptions and results and in the two architecture pages.

### The three structural calls, and the edge they force

`F010`'s model is not free, and all three came from something AppFlowy will
not let an embedder do:

```yaml
view order = document order:
    getNodeInOffset binary-searches the root's children assuming their
    rects rise with the index, and SelectionServiceWidget is constructed
    by AppFlowyEditor itself - no seam to replace it through
nesting is flat:
    a ticked child leaves its parent for the checked lines, so it cannot
    be that parent's child in the tree; and a heading and a quote do not
    render children at all
a rank per line:
    "its original place" has to survive the sink, so each line carries a
    rank string and the document is sorted by unticked-then-rank
```

The first two hold *because ADR-0006 keeps the editor*. Reverse ADR-0006
and the constraint evaporates - which is `depends_on`, and ADR-0007 has no
edges at all today.

### What the record must not claim

`rankBetween` is reused, not inherited. ADR-0015 governs the notes list's
ordering: minting, rebalance, a rank on a record the server orders by. A
line's rank is an attribute inside `content_json` and a note has tens of
lines, so ADR-0015's unbuilt rebalance is not owed here. That is a sentence,
not an edge - `00-RULES.md`'s sentence rule leaves out an edge that would
need new reasoning.

### The stale citations

Three doc comments cite `0007-checklists-are-a-view-over-one-content-model.md`,
a filename that has never existed:

```
frontend/lib/notes/domain/checklist_view.dart:7
frontend/lib/notes/presentation/note_editor/note_editor_style.dart:435
frontend/test/notes/note_typing_test.dart:63
```

The five citations that are correct all use `0007-checklists-are-a-view.md`.

### `doc/prototype.md`

The checklist bullet (l. 55-62) was reworded by `F008` and finished by
`F010`, and everything in it is true: the mode, the four commands, the sink
into a collapsible section, the return to place, one level of nesting by a
sideways drag, and a family moving as one. **The one thing it does not say
is what hiding costs**, which is the surprise a reader meets. That is the
only edit it needs.

---

## Implementation Strategy

One pass over `doc/adr/`, then the two small corrections around it.

**ADR-0007 is revised in place, and grows into the shape ADR-0033 has** -
frontmatter that a program can narrow on, then prose that argues. The
rationale goes from two claims to eight; the alternatives from one to four.
The body gains the sections the claims argue, and a `## Relations` paragraph
for ADR-0015, a `## Revisions` entry, and the `depends_on` sentence.

Shapes rejected on the way:

- **A second record for `F010`'s model.** Put to the user on 2026-08-25 and
  declined: it would leave ADR-0007 the stub this task exists to fix, and
  `binds` routes both readers to the same files either way.
- **Repeating the mechanism in the ADR.** `editor-screen.md` carries it with
  its traps. Two copies of a mechanism is one that drifts; the record names
  the decision and `detail:` points at the page.
- **An edge to ADR-0015.** See *What the record must not claim*.
- **Renaming the ADR file to match the three stale comments.** The record is
  never renumbered, five correct citations point at the current name, and
  the mismatch is in the comments.

**The claim kinds are the load-bearing part of the frontmatter**, because
`00-RULES.md` derives what a later agent may do from them: a `preference`
escalates, an `empirical` is re-measured, anything else is re-derived. Two
of the new claims are user calls and are typed `preference` with
`owner: user`; the Keep observations are `empirical` and carry `evidence`
where a file shows it; the rest are `logical`.

**Hiding is two claims, not one.** Dropping the ticks and the indentation is
Keep, tested 2026-08-21 - `empirical`. Leaving every line where the sinking
put it is the maintainer's call of 2026-08-24 - `preference`. Collapsing
them into one claim would type half of it wrong.

---

## Files to Modify

| File | Why it changes |
|---|---|
| `doc/adr/0007-checklists-are-a-view.md` | the task |
| `doc/adr/0006-appflowy-editor-stays.md` | its predicted breaking point fired and was answered; its revisit trigger is spent |
| `doc/adr/README.md` | ADR-0007's row still reads *not built* |
| `doc/prototype.md` | the checklist bullet does not say what hiding costs |
| `frontend/lib/notes/domain/checklist_view.dart` | doc comment cites a filename that does not exist |
| `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` | same |
| `frontend/test/notes/note_typing_test.dart` | same |

---

## Task Checklist

1. Read `doc/adr/00-RULES.md` and `doc/adr/schema.yml`, and
   `doc/adr/0033-note-colour-is-a-hex-rendered-per-brightness.md` as the
   shape a mature record in this repository takes.
2. Read the two checklist sections of
   `frontend/doc/architecture/editor-screen.md` and the results of `F008`,
   `F009` and `F010`. They are the source; nothing in the ADR may say
   something they do not.
3. Rewrite ADR-0007's frontmatter:
   - `built: none` -> `built: full`; `revised: [<the revision date>]`
   - rationale: keep `r1` and `r2` verbatim; add claims for the additive
     box and the absent node type, the four attributes inside
     `content_json`, the view order being the document order, the flat
     `indent`, and the two halves of what hiding costs
   - alternatives: keep the two-note-kinds entry; add the `todo_list`
     conversion, a rendering order over an unchanged document, and nesting
     as node depth - each with the trade, not the verdict
   - `depends_on: [ADR-0006]`
   - `binds:` add `frontend/lib/notes/domain/checklist_view.dart` and
     `frontend/lib/notes/domain/checklist_order.dart`; keep what is there
   - `detail:` `frontend/doc/architecture/editor-screen.md`
   - leave the two reverse-edge comment lines above `binds:` in place
4. Rewrite ADR-0007's body to argue those claims, in the record's own terms:
   the model and why the box is additive; the four attributes and that none
   of them reaches the wire (linking ADR-0001 and ADR-0011 in prose, without
   edges); why sinking is a real move, naming ADR-0006; why nesting is flat;
   and what hiding costs, naming the amendment to what `F008` was accepted
   on. Add `## Relations` for ADR-0015 and `## Revisions` for this pass.
5. ADR-0006: add one `empirical` claim - the checklist was the breaking
   point this record predicted, and all of it shipped at app layer with no
   packaged service replaced - with `evidence` pointing at
   `editor-screen.md`. Rewrite `## Revisit when` around a live trigger, and
   drop the spent timing clause from both `rejected_because` lines. `r1` and
   `r2` are not edited.
6. `doc/adr/README.md`: ADR-0007's row reads built.
7. `doc/prototype.md`: the checklist bullet gains what hiding costs.
8. Fix the three stale ADR-0007 citations.
9. Run the done gate.

---

## Boundaries

- **`frontend/doc/architecture/editor-screen.md` and `editor.md` are not
  touched.** `F008`, `F009` and `F010` each brought them in line as they
  landed; this task points at them. If the executor finds either wrong,
  report it in `50-result.md` and leave it - a correction there is a
  different change with a different reviewer.
- **ADR-0006's `r1` and `r2` are not edited.** `r1` is `empirical`, and
  `00-RULES.md` says re-measure before proposing a change to one. Nothing
  here re-measures whether AppFlowy covers Keep's formatting. The claim
  being added is a new one.
- **No new ADR, and no new `area` value.** Settled with the user on
  2026-08-25; `client` stands.
- **ADR-0007's file is not renamed and not renumbered.** The three stale
  comments are fixed at the citation.
- **No edge to ADR-0015, ADR-0001 or ADR-0011.** Each is named in prose and
  none of their reasoning changes. An edge would need reasoning ADR-0007
  does not make.
- **No behaviour change in `frontend/lib`.** The three Dart edits change the
  ADR path inside a doc comment and nothing else - no rename, no signature,
  no test logic, no other line of those files.
- **`doc/prototype.md` gains one clause and loses nothing.** The rest of the
  checklist bullet is true. The stale `roadmap/` link at the foot of that
  file is a different subject and stays.
- **No task file outside this one is edited**, and `F008`, `F009` and `F010`
  are archived and read-only here. The amendment to `F008`'s contract is
  recorded in ADR-0007, which is the point of the task.

---

## Definition of done

```sh
cairn adr check                                    # no findings

# ADR-0007 carries the decision, not a stub
grep -n "^built: full"        doc/adr/0007-checklists-are-a-view.md
grep -n "^depends_on: \[ADR-0006\]" doc/adr/0007-checklists-are-a-view.md
grep -n "^revised:"           doc/adr/0007-checklists-are-a-view.md
grep -n "owner: user"         doc/adr/0007-checklists-are-a-view.md
grep -n "^## Revisions"       doc/adr/0007-checklists-are-a-view.md
grep -n "^## Relations"       doc/adr/0007-checklists-are-a-view.md
grep -c "^  - id: r"          doc/adr/0007-checklists-are-a-view.md   # >= 8
grep -c "^  - name:"          doc/adr/0007-checklists-are-a-view.md   # >= 4

# the edge is data, and its reverse is computed
cairn adr graph ADR-0007      # depends_on names ADR-0006
cairn adr graph ADR-0006      # depended on by names ADR-0007

# the new binds entries reach the model
cairn adr for frontend/lib/notes/domain/checklist_view.dart   # lists ADR-0007
cairn adr for frontend/lib/notes/domain/checklist_order.dart  # lists ADR-0007

# ADR-0006's spent timing clause is gone -- the Revisit-when paragraph
# and the "spike when checklists fight us" half of both alternatives
grep -n "fight" doc/adr/0006-appflowy-editor-stays.md   # nothing (3 hits today)

# the index agrees
grep -n "0007-checklists" doc/adr/README.md   # the row reads built

# the filename that never existed is gone from the repository
grep -rn "0007-checklists-are-a-view-over-one-content-model" .   # nothing

cd frontend && fvm dart format .      # 0 changed
cd frontend && fvm flutter analyze    # No issues found!
cd frontend && fvm flutter test       # all green
```

The Flutter three are a regression gate on a comment-only edit, not a claim
about new behaviour. Establish the baseline before the first edit: `cairn
adr check` reports no findings today and `fvm flutter test` was at 1625 when
`F010` landed, so a moved number is this task's.

---

## Risks

- **The ADR turns into a second copy of `editor-screen.md`.** It is the
  likeliest failure and it is invisible at review - the record reads well
  and drifts a month later. What shows it: a `trap:`-shaped fact in the
  record, or a sentence a reader could act on without opening the code. The
  record argues; the page explains.
- **A claim typed wrong changes what a later agent may do with it.** A
  maintainer's call recorded as `logical` invites an agent to re-derive it;
  a Keep observation recorded as `logical` invites it to argue against
  something nobody re-tested. The two hiding claims are where this bites.
- **`depends_on: [ADR-0006]` without a sentence supporting it.**
  `00-RULES.md`'s sentence rule: the edge exists only where a sentence in
  the record shows it. `cairn adr check` will not catch a missing sentence.
- **A `binds:` glob matching no path is an error, not a plan.** Both new
  entries are files that exist today; `cairn adr check` is what shows it.
- **The prototype bullet gets rewritten rather than extended.** It is true
  and `F010` wrote it deliberately; a rewrite risks trading a correct
  sentence for a shorter one.
