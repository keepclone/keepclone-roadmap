# Log — D019

- The task was created, planned and executed in one session at the
  lead's request, so its status stays `backlog` as `task new` set it;
  there was no `ready` step and no `task review`. The milestone line
  and the `v2` order entry (after D017) were written by hand, because
  `task place` writes and only `task new` was allowed.
- Titles alone would have sorted wrongly in two directions. A title
  such as "Let a copy say so on its card" is a core task by its
  evidence (the change is a field on the core's reply), and "Refuse to
  delete forever a note that is not in the trash" had a shell half (a
  sentence on the trash screen). The files the closing commit touched,
  read in the checkout with `git log --grep`, decided the finished
  tasks; for the others the Goal and the paths their description and
  plan name.
- A change to `mobile/packages/keepclone_core` and to test fakes and
  fixtures was not counted as a shell half: every core message change
  regenerates the binding and moves the fakes, so counting it would
  have made nearly every core task `[core, mobile]` and the value would
  have answered nothing.
- The tasks finished before F096 were worked in the Dart client in
  `frontend/` — a shell — and stay `mobile`, including those about
  sync and the wire (B003, B010, F042, F043, U002 and the like). The
  core did not exist then.
- T068's `40-log.md` and `50-result.md` changed under the snapshot
  while this ran (its review was being written). Both were left as
  they are; the snapshot diff names them as the only non-components
  lines.
