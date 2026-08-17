# Execution Prompt

Read `10-description.md` for why this exists and what was decided, then
`30-plan.md` for how. This prompt repeats neither; it says what to hold on to
while executing.

---

Build the sync-status surface: one value held in the sync layer, an icon in
the notes list app bar next to the account, and the account screen's Sync
tile reading the same value. Follow `30-plan.md` — the types, the derivation
tables, the wording and the file list are all settled there.

**The decisions in `10-description.md` are settled with the user.** One
durable "last successful sync" rather than separate push and pull; offline
quiet for 24 hours and `attention` after; three states; severity declared by
the domains and rendered as colour. If executing turns up a reason one of
them cannot hold, stop and say so — do not quietly pick the other branch.

**Scope.** The per-record detail view, the retry / discard / report actions
and any new banner are `F046`. This task says *that* something needs
attention, how loud it is, and the one thing to do about it. Resist widening
it: every one of those three has a read path already built, and using one
here is how this task turns into two.

**Watch for:**

- `RecordHandler.holdSeverity` is abstract with no default, so it will break
  the build until all four handlers and the three test stubs answer. That is
  the point of it having no default.
- Dispose the tracker before the scheduler; the scheduler owns the
  `updateRequired` notifier the tracker listens to.
- `NotesListState` is `@freezed` — re-run
  `fvm dart run build_runner build --delete-conflicting-outputs` after
  removing `pendingSyncCount`.
- Read the teardown comment in `test/support/test_harness.dart` before adding
  anything with a lifetime to the widget tree.
- No ADR edits. This builds ADR-0024 §6 and ADR-0028 §6 rather than changing
  them; if one looks wrong, raise it instead of editing it.

**Done means:** `fvm dart format .`, `fvm flutter analyze` clean,
`fvm flutter test` green, and both architecture docs updated in the same pass
— `frontend/doc/architecture.md` where it says F001 will do this, and
`doc/architecture.md`'s "What is not built yet", which now points at `F046`
for the per-record half.
