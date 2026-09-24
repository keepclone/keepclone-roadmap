# Log — T077

## Baseline (main, 5a3a02b)

```text
cairn arch check        10 findings (unused), all core/doc notices; no error
grep sync/ imports      note_pictures.dart, note_editor_screen.dart,
                        widgets/editor_bottom_bar.dart, picture_source.dart
test ! -e relative_time exit 1 (present)
grep "slice: sync"      pictures/meta.yml:19, editor/meta.yml:61
grep "each other"       sync.md:74
fvm dart format         0 changed
fvm flutter analyze     No issues found!
fvm flutter test        +1411: All tests passed!
```

The first baseline test run was started in the background and overlapped
the first edits (the move of `relative_time_test.dart` among them); it
reported `+1404 -1`, the one failure in `note_checklist_body_test.dart`'s
drop tests. Not trusted: the count above is a clean re-run at 5a3a02b
(a WIP commit on the branch, a detached switch, then back).

## The plan, reconciled

The lead's flip of 2026-09-24 (the port is a named interface in
`lib/core/`, not `ValueListenable<Status?>`) was in Strategy step 1
only. Files to Modify, the checklist, a Boundary and the first Risk
still described `ValueListenable` (`value`, `delivery_mark.dart` reading
`.value`); those lines now follow the flip. `delivery_mark.dart` needed
no change: it reads `.status` off `PictureSource`. The veto alternative
still names `ValueListenable`, as it should. `00-meta.yml`'s abstract
and `10-description.md` still say `ValueListenable<Status?>`; left as
the lead's to change.

## Where the port is named in the registry

`lib/core/**` is already the `via` of both `editor -> core` and
`pictures -> core`, so the port needed no new `via`; the two edges'
`why` now say what crosses as `StatusPresence`.

## Done gate (branch)

```text
cairn arch check        10 findings (unused), the same core/doc notices; no error
grep sync/ imports      nothing (exit 1)
test ! -e relative_time exit 0
grep "slice: sync"      nothing (exit 1)
grep "each other"       nothing (exit 1)
git diff --stat test    mobile/test/{sync => notes/editor}/relative_time_test.dart | 2 +-
fvm dart format         Formatted 211 files (0 changed)
fvm flutter analyze     No issues found!
fvm flutter test        +1411: All tests passed!
```
