# Let the # picker's search ignore accents as the old client did

# Abstract

The `#` picker lists labels by lower-cased substring only, so `#zurich`
does not list "Zürich"; the old client's picker folded accents and `ß`.
The label sheet's filter field has the same gap.

# Context

```yaml
the person:
  has a label "Zürich", types "#zurich" in a note and sees only
  Create "zurich". Keep lists Zürich; the old client did too.
mobile/lib/notes/editor/widgets/inline_label_picker.dart:68-74
  _matches: !trashed, then name.toLowerCase().contains(token), over
  the whole list Labels answered once (labelsOnFile)
mobile/lib/notes/labels/widgets/label_sheet.dart:65-73
  _drawn: the same lower-cased containment over LabelsCarried's rows
frontend/lib/core/util/name_order.dart:61,80 (reference)
  nameContains = foldName(name).contains(foldName(query));
  foldName = removeDiacritics(lower-cased, ß -> ss), diacritic 0.1.6;
  LabelIndex.matching used it for the # picker and the labels filter
core/crates/keepclone-core/src/application/name_order.rs:39
  fold_name: lower-case, ß -> ss, Latin-1 and Latin Extended-A to
  their base letters; pub(super); orders the labels and the titles
```

A search, not a sameness rule: whether two names are one label is the
document crate's fold (accents kept), and `B076` took every sameness
decision out of the shell. What a list *shows* for a typed text is
display, like its order, and the order already comes from
`name_order`'s fold; the old client used one fold for both.

Where it runs follows from `P001` (r3: what a view holds is the
core's): the shell may not fold, so the core answers the matches.
`F129`'s plan rejected a Dart accent fold for the same reason.

# Goal

A `#` search, and the label sheet's filter, list every active label
whose name contains the typed text with case, accents and `ß` folded by
`name_order`'s fold, answered by the core; no fold or containment test
on a label name is written in Dart.

# Acceptance Criteria

- With "Zürich" on file, `#zurich` and `#ZÜR` list it; with "Straße",
  `#strasse` lists it; with "Strasse", `#straße` lists it.
- In the label sheet, typing `zurich` draws the "Zürich" row with its
  mark.
- A label in the label trash is listed by neither.
- The Create offer is what `B076` left it: first, for any non-empty
  token.
- A new read, `LabelsMatching`, answers the active labels whose name
  contains the query by `name_order`'s fold, in the order `Labels`
  answers them; an empty query answers every active label.
- No `toLowerCase` under `mobile/lib/notes/` decides a label search.
- The core and mobile gates in `CLAUDE.md` are clean, and regenerating
  the binding moves nothing further.

# Evidence

- `inline_label_picker.dart:69-72`; `label_sheet.dart:68-71`
- `frontend/lib/core/util/name_order.dart:61-81`;
  `frontend/lib/notes/domain/label_index.dart:129-137`
- `F129`'s `30-plan.md`, "Rejected"; `B076`'s `50-result.md`,
  Follow-up; found preparing `B076` (2026-09-23)
