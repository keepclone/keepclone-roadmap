# Draw no Others heading under Pinned when every note is pinned

# Abstract

When every note a view holds is pinned (and, in a label's view, none
is archived), the list draws `Pinned`, the pinned cards, and then an
`Others` heading with nothing under it. The old client drew no
`Others` in that case, and the list's own header comment says a
heading must not claim a section that is not there.

# Context

Found in `B102`'s review, 2026-09-24. `B102` kept the Notes behaviour
as it was on main on purpose, so this is older than `B102`.

```yaml
mobile, at 7a590648:
  lib/notes/list/notes_list_screen.dart:
    1151-1155 _NotesScrollView.build:
      headsOthers = others.isNotEmpty
          ? pinned.isNotEmpty || archived.isNotEmpty
          : pinned.isNotEmpty && archived.isEmpty;
      // "An empty Others is still headed under Pinned alone, as in
      //  Notes."
    1173 `if (headsOthers) const _SectionHeader('Others')`
    1200-1202 _SectionHeader's doc: "a header over the only section
      claims there is another"
  doc/architecture/notes-list.md:392-397: "Others is headed ... - as
    in Notes - under a Pinned with nothing else, where it is empty"
  test/notes/list/notes_list_screen_test.dart:310-351: Pinned and
    Others with one pinned of three; no header with nothing pinned;
    no test with everything pinned
  test/notes/list/notes_list_selection_test.dart:1271-1360: the label
    view's heading cases B102 added; none with every note pinned
frontend (read-only reference):
  lib/notes/presentation/notes_list/notes_list_screen.dart:536-552
    _sections: 'Others' only `if (others.isNotEmpty)`; "with
    everything pinned there is no second group, and a header over an
    empty grid would say the list has more in it than it does"
  F052's test: "a list with everything pinned shows no others header"
```

Google Keep is the reference: on Keep's phone app, with every note
pinned, the list shows a `Pinned` heading and no `Others` heading.

Decided: the empty heading has no reason to stay. It came in with the
first list (`344a02b3`, F112), whose commit and task give no reason
for it. `B102`'s log says the rule it wrote keeps Notes "as on main",
which kept B102 inside its scope, not a choice for the empty heading.
Nothing reads the heading: the `Others` `MasonrySection` is built
whether or not it is headed, and a drag reads only its own section's
layout (`notes-list.md`, "over the other section, or its header, it
aims at the nearest end of its own").

# Goal

A view whose notes are all pinned draws `Pinned` and no `Others`
heading, as the old client did and as Keep does.

# Acceptance Criteria

- With every note pinned and none archived, no `Others` heading is
  drawn, in Notes and in a label's view.
- The other heading cases still hold: Pinned and Others with notes in
  both; no heading with nothing pinned; in a label's view Pinned,
  Others and Archive; pinned and archived with no others; only
  archived; live and archived.
- `mobile/doc/architecture/notes-list.md` and the comments in
  `notes_list_screen.dart` say what the code does.

# Evidence

- Source: `B102`'s review, 2026-09-24 (its `50-result.md`, Findings to
  file: "Notes on main already draws an empty `Others` heading under
  `Pinned` when every note is pinned").
- `mobile/lib/notes/list/notes_list_screen.dart:1151-1155, 1173,
  1200-1202` (at 7a590648)
- `mobile/doc/architecture/notes-list.md:392-397`
- `mobile/test/notes/list/notes_list_screen_test.dart:310-351`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:536-552`
- `B102`'s `40-log.md`, review round, F1: "so Notes still heads an
  empty Others under Pinned alone, as on main"
