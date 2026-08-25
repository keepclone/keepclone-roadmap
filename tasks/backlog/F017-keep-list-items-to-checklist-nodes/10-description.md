# Map Keep list items to checklist nodes

# Abstract

listContent carries text and checked state per item

# Context

A Keep checklist arrives as listContent, an ordered array of items each with
text and isChecked, optionally indented under a parent.

# Goal

Map it to the model v2 built, preserving order, checked state and one
nesting level. Without `F010`'s indentation a nested list flattens, which is
data loss of the quiet kind - the text survives, the structure does not.

## The model this maps into, as it actually shipped

Corrected twice, and the second correction is the larger one.

**On 2026-08-21, against `F008`.** This task said `F008` introduced a node
type, which was never true of what shipped. A checklist is ordinary lines:
the document root carries `checkboxes`, each line carries `checked`, and
every line keeps whatever block type it already had. So an imported item is
a paragraph with `checked` on it, not a `todo_list` node - and an imported
list turns the flag on for the note.

**On 2026-08-25, against `F010` and `F062`**, both of which shipped after
this task was last read. Three things follow, and the third is the one an
importer would otherwise get wrong:

```yaml
indent:  a flat attribute on a line that is always a child of the root,
         one level, never node depth (ADR-0007 r7, r8)
markers: "* ", "- " and "1. " are text on the line now (F062). There is
         no bulleted or numbered block to map an item onto, and the
         "* " to "•" transform is a typing behaviour the importer
         never runs
order:   a ticked line SINKS below every unticked one, so the document
         order is the reading order, and a line carries a rank saying
         where unticking returns it (ADR-0007 r5, r6)
```

**The sink is the trap.** Takeout hands over an ordered array with
`isChecked` per item; this app moves a ticked line to the bottom and
remembers its home in `order`. An importer that writes the items in archive
order with `checked` set produces a document whose order contradicts the
model the editor reads it back with. Whether the archive even carries the
pre-tick position is one of the questions `U004` opens a real archive to
answer - and this task's criteria are written to hold either way.

# Acceptance Criteria

- `listContent` maps to lines carrying `checked`, under a note whose
  document root has `checkboxes` set, preserving order, checked state and
  one level of nesting.
- A nested list does not flatten: the structure survives, not only the text.
  Nesting is written as `indent` on a root child, one level - not as node
  depth.
- **A ticked item lands below every unticked one**, and `order` records
  where unticking returns it. If the archive carries only the display
  order, no rank is minted and that is lossless, because Keep did not carry
  the position either; `U004` says which case holds.
- **Marker characters in an item's text stay literal.** An item reading
  `* milk` imports as those characters with a box in front of it, per
  `F062`. Nothing in the import infers markup from text.
- Hiding the boxes drops the indentation and the order for good (`F010`).
  That is Keep's own behaviour, so it is not a loss `F019`'s report names -
  stated here so nobody later reads it as a defect in the import.

# Evidence

- ADR-0007 - the four attributes, the sink, and why the indent is flat
- Google Takeout listContent schema
- F008, and its `30-plan.md` for the model that shipped
- F010, for what one level of nesting means here and what hiding costs
- F062 `50-result.md` - a list marker is text, so there is no list block

# Dependencies worth naming

`U004` is the only unsatisfied one. `F008`, `F010` and `F062` are all done
and are listed because they are what this task must be read against, not
because they block it.
