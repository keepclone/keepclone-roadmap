# Execution Prompt

Read `10-description.md` first, then `30-plan.md`. This prompt assumes both
and does not repeat them.

Check `B010`'s result before you start: this task builds on its head
tracking, its conflict-copy path and its notice, and the plan names the
shapes it expects rather than the ones it found. Where they differ, follow
what B010 actually built and record the deviation in `40-log.md`.

Build the rejoin reconciliation:

1. Lift B006's condition in `AuthService._rejoinAfterSignOut`. The pull
   position is forgotten whether or not this device owes the account work;
   `hasUndeliveredChanges()` now decides whether to *mark* the rejoin, not
   whether to skip it. Rewrite the two tests that assert the old behaviour
   (`auth_service_test.dart`, and `a returning device with undelivered work
   keeps its place` in the integration test).
2. Make the marker durable, so an interrupted pull does not lose the pass.
3. Reconcile in `SyncEngine`, between the drained pull and the push, and only
   on a pull that actually drained. Classify each local note against the set
   the pull delivered, using the rules in `10-description.md`. Re-create
   through B010's copy path; drop the queued rows you re-created or found
   agreeing with the deletion.
4. Apply what you pushed and what you re-created to the local tables, so the
   device does not disagree with its own push.
5. Report the count through B010's notice. No modal.

Then the documentation: a revision on ADR-0013 (offers -> restores and says
so), a revision on ADR-0003 (B006's condition lifted), and the two
architecture docs that describe the old behaviour.

Run `fvm flutter analyze` and `fvm flutter test`. The integration test needs
a backend: `cd backend && docker compose up --build -d`, then
`fvm flutter test --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8080`.
Do not report it green off a skipped run.
