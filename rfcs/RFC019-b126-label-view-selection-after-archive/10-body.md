# Does Keep's label view end selection mode after Archive, where the archived notes stay in the view?

# Background

What the person sees: in the notes list, long-press a note to select
it, select more, tap Archive. In Notes the notes leave the view and
the bar at the top goes back to normal: selection mode has ended. Open
a label from the drawer and do the same: the archived notes move down
to the Others section of that view and stay selected. The bar still
counts them. The mode ends only when the person taps the close control
or presses back.

Why the views differ: a label's view shows every live note with that
label, archived or not. Selection mode ends today only because the
selected notes disappear from the view; nothing ends it on purpose.

What the task says: B126 asks that a clean Archive or Unarchive end
the mode in a label's view too. Its plan (written, held in backlog,
dependent on T061, which rewrites the list's batch) ends the mode in
every view by one rule: after a clean run the selection holds exactly
the refused notes, which is none. Pin and colour keep the selection,
as now. A partly refused run still holds the refused notes, as now.

What is unknown: whether Google Keep, whose label view also holds
archived notes, ends selection mode after Archive there. Keep ends it
on its main list, where the notes leave. Nobody on this side has
looked at the label view.

# Discussion

The two outcomes of the check lead to opposite work. "Ends": the plan
runs, a code change with widget tests. "Stays": the plan is replaced
by one test that pins the selection staying, and the docs keep their
sentence. Writing the code first and letting a later look decide would
either throw the code away or leave the app differing from Keep on
every batch in a label view.

## The check (the maintainer, on a phone, one minute)

```yaml
do:
  - in Google Keep, give two notes one label; archive one of them
  - open that label from the drawer
  - long-press the live note, then the three-dot menu, then Archive
look at: the top bar right after the tap
outcomes:
  ends:  the bar shows the label's name again, nothing selected
  stays: the bar still counts a selected note
also, while there (feeds U014, not B126):
  - select the archived note and tap the pin: does the mode end?
```

Record the outcome in the verdict's comment, one word is enough. The
lead writes it into B126's Context and, on "stays", rewrites its goal.

# Reviews
