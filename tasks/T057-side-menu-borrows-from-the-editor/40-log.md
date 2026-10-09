# Log: T057

## Preparation, 2026-10-09 (at b2bd3f89)

- The task was filed as a widget being borrowed. At b2bd3f89 the list
  takes a dialog function (`sayItIsNotBuiltYet`) and a constant
  (`notDeletedOverAnUnreadChange`) from `say_why_disabled.dart`, through
  two files: the drawer and `trash_actions.dart`. The description was
  rewritten to say so, and the title changed from "a widget" to
  "words".
- T063 added `confirm_trash.dart` and `confirm_delete_forever.dart` to
  the same editor entry with a written reason. The original criterion
  "one port for the editor: the screen" would override it, so it is
  left to the lead as a signal (plan, row 1), and the plan is written
  on keeping them.
- Probe on a `git archive` copy of b2bd3f89 in a scratch directory,
  deleted afterwards: with the `say_why_disabled.dart` `via` line
  removed, `cairn arch check` reported a finding for each of the two
  imports and exited non-zero. So the check can fail on the old import
  once the entry is gone; no cairn change is needed here.

- 2026-10-09 lead: readied. Rows 1 to 8 are the lead's decisions, open to veto. Row 1: the two question dialogs T063 put on the editor entry (confirm_trash.dart, confirm_delete_forever.dart) stay there and the rule beside the entry is reworded to name them as ports, so T063's decision (a question's words stay with the slice that asks it) stands; only the two borrowed pieces that are not the editor's move to shared. Not an RFC: no written rule is broken under this and no user is affected.

## Execution, 2026-10-10

Branch `refactor/T057-side-menu-borrows-from-the-editor`, cut from
b2bd3f89 as the lead's brief said (not from `main`'s tip). The lead's
brief took over: the status changes (no `roady task start` or `review`
run here), the store commit, and the commit in the repository, which
this session made with the lead's permission.

The plan's assumptions, checked on the tree before the first edit:

- held: `say_why_disabled.dart` is imported from the list only at
  `notes_drawer.dart:6` and `trash_actions.dart:7`; no file under
  `mobile/test/` names it (grep).
- held: `sayItIsNotBuiltYet` is called only at `notes_drawer.dart:251`
  and `editor_bottom_bar.dart:199`, `:278`.
- held: `notDeletedOverAnUnreadChange` is read only in
  `say_why_disabled.dart` and at `trash_actions.dart:114`.
- held: the editor's and the list's `meta.yml` both reach `shared`
  through `mobile/lib/shared/**`.
- held: `notes_drawer_test.dart` has no test of `Help & feedback`; its
  screen-tile loop covers Edit, Create new label and Settings only.

- `editor_bottom_bar.dart` keeps its `say_why_disabled.dart` import: it
  still uses `SayWhyDisabled`. It gains the `not_built_yet.dart` one.
- The moved constant's doc comment ended "The trash's own Delete
  forever says it too.", which read from the editor's side. In
  `shared_words.dart` it says both say it alike; no product word
  changed. It takes `const String`, as the file's other constants do.
- `list.md` said `editor` and `sync` are reached "through one screen or
  widget each". Neither was true (sync has two hosted surfaces); the
  sentence now names the editor's three ports and sync's two surfaces.
- `fvm dart format .` warned that `flutter_lints` could not be resolved
  until `fvm flutter pub get` had run in this fresh worktree; it
  formatted the two new tests either way.
- Branch tip `ea74b9fa`.
