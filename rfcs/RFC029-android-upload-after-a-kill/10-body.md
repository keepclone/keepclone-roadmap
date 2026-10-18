# Whether a picture upload handed to Android survives the process being killed

# Background

RFC011 d chose a hand-written Android job for picture uploads. Its costs
line names "restart after a kill, the queue and the token" as part of
the shell's work. F155's plan, prepared 2026-10-18, takes row V6: no
restart, an in-memory queue, no written token. The plan's reasoning and
the measurements of how often such a job is killed are in the task.

# Discussion

The criterion that decides it: whether a picture handed to Android must
reach the server even when Android kills the process while the app is
away. If yes, b, with the token stored a second time under the keys'
protection. If a late upload after the next open is acceptable for that
rare case, a.

The lead recommends a for the first landing: it keeps the token in one
place and the Kotlin half small; b can follow as its own task if the
kill proves common on real phones.

# Reviews
