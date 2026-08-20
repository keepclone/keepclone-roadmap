# Log

## Starting point

`B008` is done, so `_termsFor` is already a term list per order and
`title_folded` is on the row. `NoteSortOrder.manual` does not exist —
`F026` is still in the backlog — so checklist step 7 is a no-op and no
exclusion was built for a value that is not there.

## The plan's default direction was wrong, and had to become null

The plan had `watchNotes` take
`NoteSortDirection direction = NoteSortDirection.descending`, reasoning
that this is `lastEdited`'s natural direction and so leaves every existing
caller unchanged. It does not. A caller that names an *order* and no
direction — `watchNotes(order: NoteSortOrder.title)`, which is the list's
own call and the whole of `note_service_test.dart`'s title group — would
have got a Z-to-A query nobody asked for. The title tests fail on it
immediately; on the screen it would have been silent.

The parameter is `NoteSortDirection?`, resolved as
`direction ?? order.naturalDirection`. There is no one direction natural
to all three orders, so the default could not be a constant. "Unqualified
means the way that order always ran" is also the honest reading, and a
test asserts it for all three.

## What was not built

`NoteSortOrder.manual` does not exist — `F026` is still in the backlog —
so checklist step 7 is a no-op, exactly as the plan allowed. No exclusion
was written for a value that is not there.

The plan's file list names
`frontend/lib/_gen/notes/presentation/notes_list/notes_list_state.freezed.dart`
as a file to modify. `frontend/.gitignore` excludes `_gen/`, so it is
regenerated but never appears in a diff.

## The live-backend integration tests fail here, and did before this task

`test/integration/live_backend_sync_test.dart` fails eleven times on
`ApiException(401): request to /account/key-material failed with 401`.
They are written to skip themselves when the backend is unreachable, and
one *is* reachable on this machine — `:8080` answers `/server/info` with
200 — so they run against an account state they cannot authenticate
against instead of skipping.

Confirmed pre-existing by stashing the change, regenerating, and running
that file alone: same eleven, same 401. Worth knowing for whoever runs
the gate next — a `flutter test` here is red for reasons that have
nothing to do with the task in hand, and "skips when unreachable" is not
the same as "skips when useless".
