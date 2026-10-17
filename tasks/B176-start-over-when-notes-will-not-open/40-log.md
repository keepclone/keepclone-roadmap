# Log — B176

- 2026-10-10 prepared from main `7a590648` against the tree B049
  leaves; `depends_on: B049`. Held in backlog. The preparer reported a
  signal on rows 1, 2 and 11: "start over removes the keys. A person
  with no recovery kit and no other signed-in device loses every note."
  Its options: A remove everything, behind the question (the one it
  would take); B keep the file aside; C no button, only point at Clear
  storage. The lead opened RFC020 on it, with the maintainer as
  required reviewer; it blocks this task.
- 2026-10-17 lead: the maintainer accepted RFC020 option b: Start over
  keeps both keys, removes the database and binds the account again,
  with the server address kept in a third secure-store entry. Written
  into the description; the plan is marked as option a's and needs
  re-preparing; ease 4 -> 3, ai_confidence 4 -> 3. Stays at backlog.
- 2026-10-18 re-prepared for RFC020 b against `efe947c0`. The plan
  changed shape: the engineering review's new phase cause and rebind
  command are dropped, because binding from the kept keys needs no
  server call; `start_over` binds the fresh database in the same core
  call, and the next start settles Enrolled as today.
- 2026-10-18 lead: the brief said RFC020 chose a; the preparer read the record (b) and prepared for b, which is right. Lead's decision, not reviewed: the revision on ADR-0008 (row 16, the address entry in secure storage) is drafted in the task under RFC020's accepted answer, which names the kept address, and is named in the result for the maintainer to read at the accept. Ready; needs a slot of its own, after B045's regeneration lands.
