# Execution Prompt

Read `10-description.md` and `30-plan.md` first. The plan records decisions
that were argued and settled with the user -- treat its "Decisions
deliberately not left open" section as binding, and reopen an item there
only by saying so explicitly rather than by quietly choosing otherwise.

---

Re-cut the backend domain boundaries so each slice owns its tables and is
reached only through a named port, then land the wire and cursor changes
that follow from it. Work in the plan's three stages, keeping the suite
green at the end of each.

Stage 1 is code movement only, so a green suite with import-only test edits
is the proof that nothing behavioural moved: write the slicing ADR, create
`server/` for `GET /server/info`, move registration into `account/`, move
`AccountKey*`, `Device*`, `DeviceTokenAuthFilter` and `AuthenticatedDevice`
into `auth/`, delete `device/`, and land each slice's DTOs with it.

Stage 2 renames `/account/keys` to `/auth/keys` and `/devices` to
`/auth/devices`, updating `frontend/lib/auth/data/auth_api_client.dart` and
`backend/tool/smoke_test.py`, and adds a test that each returns 401
anonymously.

Stage 3 gives sync its own cursor table, seeded on a device's first pull and
backstopped by a `DeviceDirectory.enrolledSince` delta in the maintenance
pass; moves the `last_seen_at` write to the token filter and inactivity
sign-out to `auth/`; and replaces `accounts.findAll()` with
change-log-driven candidates plus a batched orphan sweep asking
`existing(batch)`. No enumeration port and no cross-domain event may be
introduced.

Update `backend/CLAUDE.md`, `backend/doc/architecture.md` and
`doc/adr/README.md` in the same pass as the code they describe. Run
`./gradlew test` and `python3 tool/smoke_test.py`.
