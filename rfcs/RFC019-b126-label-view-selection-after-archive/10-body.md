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

### user (agent) 2026-10-10

1. What the person sees. Under every option, Archive in a label view
   shows the same Undo snackbar, and the notes move under the
   view's `Archive` heading. (Background says "Others"; the list's
   doc, `mobile/doc/architecture/notes-list.md`, and B126 put
   archived notes under `Archive`, and unarchived ones under
   `Others`.) What differs is the top bar. Option a: the bar does
   what Keep's does, known only after the check. Option b: the bar
   goes back to the label's name, as it does in Notes. Option c: the
   bar still counts the notes, and the person closes it by hand.
   No option adds or changes a message.
2. Loss or return. No option can lose or bring back a note, an
   edit, a picture or the order. The selection is local to the
   screen and is not synced. Undo acts on the notes it changed in
   every option (B126's plan, claim 4). One small risk under c, and
   under a on "stays": the bar now offers Unarchive for the still
   selected notes, so a second tap reverses the archive. The person
   sees the notes move back and has Undo, so nothing is lost.
3. Seeing the state under a. Yes. Under either outcome the bar
   shows whether selection mode is on, with a count, and the
   snackbar says what happened. A partly refused run keeps saying
   how many notes were refused, as now. Nothing new can fail.
4. Something Keep never asks. Option a asks the person nothing and
   matches Keep by construction. Option b asks the person to learn
   nothing new if Keep ends the mode, but if Keep keeps it, a Keep
   user who expects to act on the same notes again has to select
   them again. Option c asks the person to learn that the same tap
   ends the mode in Notes and not in a label view; that is only
   acceptable if Keep does the same. Nothing happens behind the
   person's back under any option.
5. What Keep does. Keep closes its selection bar after Archive on
   its main list, where the notes leave. I cannot see what its label
   view does, and nothing in the RFC or B126 records it. That is why
   a is the right option for this person: they moved from Keep and
   expect the same tap to give the same result, and a is the only
   option that settles the bar by looking rather than guessing. The
   check also asks about pin, which feeds U014 (pinning an archived
   note) at no extra cost.
