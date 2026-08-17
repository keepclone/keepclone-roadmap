# List the account's keys in the smoke test

# Abstract

GET /auth/keys is the only endpoint never called with a token

# Context

`backend/tool/smoke_test.py` is the check that runs against a deployed
stack: `docker compose up --build -d` brings up Postgres and the backend,
and the tool drives a real socket, the real security filter chain and a
real Flyway-migrated schema. `backend/CLAUDE.md` asks for a check there for
any new endpoint or guarantee, and the tool honours that for fourteen of
the fifteen rows in `backend/README.md`'s endpoint table.

`GET /auth/keys` is the exception. The tool's key group mints a key, enrols
a device with it, revokes it, proves the revoked key no longer enrols and
proves that listing keys anonymously is refused — but never lists them with
a valid token. The single call it makes to that route expects a 401.

The route is therefore exercised only as a rejection. A list that answered
500, that answered with camelCase field names, or that answered with
another account's rows would leave the smoke test green.
`CredentialManagementApiTest` covers all three, which is why this is a gap
in the deployment check rather than an untested route, and why the fix is
small — but those tests drive MockMvc, so nothing today reads that list
back out of a running deployment.

It is also why the smoke-test paragraph in `backend/README.md` enumerates
what the tool checks instead of saying it covers the endpoint table: the
shorter, stronger sentence is not true yet.

# Goal

Give `GET /auth/keys` an authenticated check in `backend/tool/smoke_test.py`,
so that every row of the endpoint table has one, and let
`backend/README.md` say so.

# Acceptance Criteria

- The key group in `tool/smoke_test.py` lists the account's keys with a
  valid token and checks that the call answers 200, that the minted key is
  in the list before it is revoked and gone from it afterwards, and that a
  row carries `id`, `created_at` and — for a key that has enrolled a device
  — `last_used_at`, in that snake_case spelling.
- Listing with the stranger account's token returns only that account's own
  key, so the isolation the controller gets from the principal is checked at
  the deployed boundary too.
- The anonymous 401 check stays as it is. It guards something else — an
  `/auth/**` that grew a `permitAll` — and the comment above it says so.
- `backend/README.md`'s smoke-test paragraph says the tool drives every
  endpoint in the table, and names the areas it covers rather than
  enumerating the sequence.
- `python3 tool/smoke_test.py` passes against a stack from
  `docker compose up --build -d`, with a check count raised by the new
  checks and no existing check removed.
- No production code changes. If a check fails, that is a defect to report,
  not something this task fixes.

# Decisions

- **The README makes the whole-table claim** once it is true, with one
  sentence naming what the tool covers instead of the current enumeration.
  The claim is a thing every future endpoint has to keep true, which is
  what `backend/CLAUDE.md` already asks for.
- **No machinery to keep it true.** A tool that asserted its own coverage
  against a list of paths would be a second list to maintain in lockstep
  with the table. The rule in `backend/CLAUDE.md` and review are what
  catch a new endpoint with no check.

# Evidence

- `backend/tool/smoke_test.py:464` — the only `GET /auth/keys` call in the
  tool, passing `None` as the token and asserting 401
- `backend/tool/smoke_test.py:421-467` — the key group around it: mint,
  enrol, revoke, re-enrol refused, devices listed *with* a token
- `backend/README.md:72` — the table row this leaves unchecked;
  `backend/README.md:43-48` — the paragraph that stops short of a
  whole-table claim
- `backend/CLAUDE.md:113` — "Add a `tool/smoke_test.py` check for any new
  endpoint or guarantee"
- `backend/src/main/kotlin/com/keepclone/backend/auth/AccountKeyController.kt:27`
  — the route, and the account coming from the principal
- `backend/src/test/kotlin/com/keepclone/backend/auth/CredentialManagementApiTest.kt:33-58,127-135`
  — the MockMvc coverage that already exists
- `doc/roadmap/tasks/D004-status-and-api-doc-sweep/50-result.md` — the
  follow-up this task comes from
