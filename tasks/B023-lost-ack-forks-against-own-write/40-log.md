# Log

## The resend the plan expected no longer happens, and that is the fix

The plan's implementation strategy said "recognise the echo by change id and
retire the row the ack would have retired", and left open whether the row
would then still be resent. It is not. `_flush` reads before it writes, so
the echo always reaches `_retireDelivered` on the pull *before* `_pushQueued`
runs — there is no client path that pushes without pulling first
(`SyncModule.deliverOnTheWayOut` goes through `SyncScheduler.syncNow`, a
whole flush). A stored-but-unacked row is therefore always settled by its
own version arriving rather than by a second push.

That is inside the goal — "resent, **or** recognised as already delivered" —
but it invalidated an existing assertion:
`a push whose ack was lost is replayed, not duplicated` asserted
`server.pushed.length == 2`. Rewritten as
`a push whose ack was lost is settled by its own version`, asserting one
push, one record on the server and an empty outbox. The `U002` half it also
carried — a row is not dropped before it is known delivered — moved into a
test of its own (`a push that never arrived leaves its row queued`), because
the old test could no longer exercise it: the failure it staged stores the
row first.

The server's own idempotency is untouched and still required — the
wire-contract trap `A stale expectation must not refuse the pusher's own
replay` covers a client that does replay, and this build simply stops being
one.

## The gate-side test stayed where it was

`30-plan.md` left it open whether the assertion lives in
`outbox_gate_test.dart` ("the fake gains a 'store, then fail' flag if the
gate-side assertion lives here"). It does not. The bug only exists once a
pull has moved the head, and that file's fake has no pull worth driving,
while `sync_engine_test.dart` already had `failNextPush` modelling "stored,
then the ack was lost". The gate's own fork tests there were left untouched
and still pass, which is the regression evidence for acceptance criterion 4.

## Two knobs added to the engine test's fake

`loseNextRequest` (throw *before* storing) and `failNextPull`. The first is
the `U002` case, which had no way to be staged — `failNextPush` stores first
by design. The second isolates `records:fetch`: both read paths retire, and
without cutting the pull off, the pull that follows the fetch would retire
the row anyway and the test would pass for the wrong reason.

## Not a finding: `lib/_gen` was stale in this worktree

`http_sync_transport_test.dart`'s `push names the version each record
supersedes` failed before any change was made here. `lib/_gen/` is
gitignored, and this worktree had not run `build_runner` since `B022` added
`expectedSeqByRecordId` to `PushRequestDto`. Regenerating fixed it and
produced no repository diff.
