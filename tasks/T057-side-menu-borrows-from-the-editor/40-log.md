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
