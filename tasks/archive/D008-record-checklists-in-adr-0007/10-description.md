# Record the checklist implementation in ADR-0007

# Abstract

The ADR states the model, not the mechanics

# Context

ADR-0007 settles that checklists are a view and says why the two-note-kinds
design is wrong, but says nothing about how the view is achieved. It is two
paragraphs, two rationale claims and one alternative, and it still carries
`built: none` after three tasks shipped the feature.

`F008`, `F009` and `F010` are all done, and the mechanics turned out to be
the opposite of what this task was drafted expecting: **no node type carries
a checklist**. The document root carries `checkboxes`, each line carries
`checked`, `indent` and `order`, every line keeps its own block type and
rendering, and AppFlowy's `todo_list` is not used at all. So there is no
conversion, which is why deltas survive - and no such thing as a note that
mixes the two, which is what this task used to ask the ADR to explain.

`F010` also forced three structural calls that nothing in `doc/adr/` records:
the view order has to *be* the document order, nesting cannot be node depth,
and the note therefore carries a rank per line. Each was forced by something
AppFlowy will not let an embedder do, so each rests on ADR-0006 keeping the
editor - an edge ADR-0007 does not have.

`frontend/doc/architecture/editor-screen.md` already carries the mechanism in
full, under two sections and eleven traps. What is missing is the record: the
decision, its alternatives, and what it cost.

# Goal

Revise ADR-0007 into the record of what was decided, and update every record
whose reasoning that revision touches.

Settled with the user on 2026-08-25:

```yaml
one record:    all of it goes into ADR-0007, including `F010`'s three
               structural calls. A second record would leave ADR-0007 the
               stub this task exists to fix, and `binds` routes both
               readers to the same files either way
ADR-0006:      gains an empirical claim that its own predicted breaking
               point fired and was answered at app layer, and a live
               revisit trigger in place of the spent one
stale paths:   three Dart doc comments cite an ADR-0007 filename that has
               never existed; they are fixed in this pass
```

# Acceptance Criteria

**ADR-0007**

- Its rationale carries, as claims of the right kind: the box is additive
  and no node type is introduced, which is what keeps a line's delta and its
  block type intact across the toggle; the four attributes that carry the
  whole feature and that all of them sit inside `content_json`; that the
  view order has to be the document order, and why; that nesting is a flat
  attribute on a root-level line rather than node depth, and why; and what
  hiding costs.
- **What hiding costs is two claims, not one.** That hiding drops the ticks
  and the indentation is Keep's behaviour, tested 2026-08-21, and is
  `empirical`. That every line then stays where the sinking put it - the
  order the reader last saw is the order they keep - is the maintainer's
  call of 2026-08-24, and is `preference` with `owner: user`. It also names
  that this amends what `F008` was accepted on: "turning the mode off leaves
  every line exactly as it was" holds for text and formatting and stops
  holding for indentation and order.
- Its alternatives carry the shapes that were rejected on the way, each with
  the trade rather than the verdict: converting a line to AppFlowy's
  `todo_list` node, a rendering order over an unchanged document, and
  nesting as node depth. The existing two-note-kinds entry stays.
- `depends_on: [ADR-0006]`, and a sentence in the body shows it: sinking is
  a real move *because* the selection service cannot be replaced from
  outside and ADR-0006 keeps the editor.
- `built: full`, `revised:` carries the revision date, and a `## Revisions`
  entry says what changed and why.
- `binds:` names the two domain files that now hold the model, and `detail:`
  points at the architecture page that carries the mechanism.
- `doc/adr/README.md`'s row reads built rather than not built.
- **No edge to ADR-0015.** The record reuses `rankBetween` without being
  governed by ADR-0015, and a `## Relations` sentence says so; an edge there
  would need reasoning the record does not make.

**ADR-0006**

- Gains one `empirical` claim: the checklist was the breaking point this
  record predicted, and all of it shipped at app layer with no packaged
  service replaced. `r1` and `r2` are not edited.
- Its `## Revisit when` names a live trigger. The checklist one is spent,
  and both alternatives lose the timing clause that ties a spike to it.

**The rest of the pass**

- `doc/prototype.md`'s checklist bullet says what hiding costs. Everything
  else in that bullet is already true and is not rewritten.
- The three Dart comments citing
  `doc/adr/0007-checklists-are-a-view-over-one-content-model.md` cite the
  file that exists. That path appears nowhere in the repository afterwards.
- `cairn adr check` reports no findings.

# Evidence

- ADR-0007, ADR-0006
- `doc/adr/00-RULES.md` and `doc/adr/schema.yml` - the record format, the
  four edges, the sentence rule, and what an agent may change
- `F008`, `F009`, `F010` - their descriptions and results carry the
  decisions, the user tests of 2026-08-21 and the user decisions of
  2026-08-23 and 2026-08-24
- `frontend/doc/architecture/editor-screen.md` - the mechanism, already
  written down, which this record points at rather than repeats
- User decisions, 2026-08-25: one record rather than two, how far ADR-0006's
  edit goes, and the stale paths
