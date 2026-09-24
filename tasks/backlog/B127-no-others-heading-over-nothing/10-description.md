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
mobile, at 0cddf6b:
  lib/notes/list/notes_list_screen.dart:
    1060-1064 _NotesScrollView.build:
      headsOthers = others.isNotEmpty
          ? pinned.isNotEmpty || archived.isNotEmpty
          : pinned.isNotEmpty && archived.isEmpty;
      // "An empty Others is still headed under Pinned alone, as in
      //  Notes."
    1081 `if (headsOthers) const _SectionHeader('Others')`
    1108-1110 _SectionHeader's doc: "a header over the only section
      claims there is another"
  doc/architecture/notes-list.md:218-223: "Others is headed ... - as
    in Notes - under a Pinned with nothing else, where it is empty"
  test/notes/list/notes_list_screen_test.dart:261-284: Pinned and
    Others with one pinned of three; no header with nothing pinned;
    no test with everything pinned
frontend (read-only reference):
  lib/notes/presentation/notes_list/notes_list_screen.dart:540-552
    _sections: 'Others' only `if (others.isNotEmpty)`; "with
    everything pinned there is no second group, and a header over an
    empty grid would say the list has more in it than it does"
```

Google Keep draws no heading over an empty group (unverified; the
finding says so, and the old client's comment argues the same).

## Open questions

- Why the empty heading was kept. `B102`'s review notes it as "kept as
  it is", with no reason. It is not a drop target: the `Others`
  `MasonrySection` is built whether or not it is headed (1082-1090),
  and a drag stays in its own section (1050-1051, "a drag in one stays
  in it"). Preparation confirms nothing else reads the heading.

# Goal

A view whose notes are all pinned draws `Pinned` and no `Others`
heading, as the old client did.

# Acceptance Criteria

- With every note pinned and none archived, no `Others` heading is
  drawn, in Notes and in a label's view.
- The other heading cases `B102` pinned (Pinned, Others and Archive;
  pinned and archived with no others; only archived; live and
  archived) still hold.
- A widget test for the all-pinned case, seen red first.
- `mobile/doc/architecture/notes-list.md` says what the code does.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `B102`'s review, 2026-09-24 (its `50-result.md`, Findings to
  file: "Notes on main already draws an empty `Others` heading under
  `Pinned` when every note is pinned").
- `mobile/lib/notes/list/notes_list_screen.dart:1060-1064, 1081,
  1108-1110` (at 0cddf6b)
- `mobile/doc/architecture/notes-list.md:218-223`
- `mobile/test/notes/list/notes_list_screen_test.dart:261-284`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:540-552`
