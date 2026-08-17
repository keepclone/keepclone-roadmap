# Commit

```
test(auth): list the account's keys in the smoke test

GET /auth/keys was the one row of the endpoint table the tool reached
only as a 401, so a list that answered 500, in camelCase, or with
another account's rows would have left it green. The README can now
claim the whole table.
```

# Summary

`backend/tool/smoke_test.py` is what says a deployment works. It drove
fourteen of the fifteen endpoints in `backend/README.md`'s table; the
fifteenth, `GET /auth/keys`, it called once, without a token, expecting a
401. The route is now read back with a valid token, and the README says
what is finally true.

All five new checks passed on the first run. The gap hid no defect — the
route was correct, only unwatched, which is the outcome `10-description.md`
expected and why it forbade production changes.

# Changes

## `backend/tool/smoke_test.py`

Five checks in group 10, using the two accounts and two keys the group
already builds. No new setup, no helper, no change anywhere else in the
file.

After the minted key enrols:

- the list answers 200 and holds both of account A's keys
- the minted key is one of them
- that key carries `created_at` and `last_used_at`

`last_used_at` is *omitted*, not null, for a key that never enrolled
anything (`default-property-inclusion: non_null`), so presence is the
assertion; the never-used case stays in `CredentialManagementApiTest`,
which already covers it. A comment in the file says so, because the next
reader will otherwise write `is not None` and watch it pass for the wrong
reason.

After the revoke:

- the revoked key is gone from the list, which is the first check to read
  the resource `DELETE /auth/keys/{id}` changes rather than infer it from a
  later 401
- the stranger account's list holds its own single key and none of account
  A's, so the isolation the controller takes from the principal is checked
  at the deployed boundary too

The anonymous 401 check and the comment above it are untouched. It guards a
different thing — an `/auth/**` that grew a `permitAll` — and both checks
are worth having.

## `backend/README.md`

The smoke-test paragraph enumerated roughly the run's sequence. It now
claims the property that holds: the tool drives every endpoint in the table
below, and names the areas rather than the order.

# Tests

| Command | Result |
| --- | --- |
| `python3 tool/smoke_test.py` | **65/65 checks passed** (60 before) |

Run against the stack already up on `:8080`, not a fresh
`docker compose up --build -d`: the container has run for 28 hours and the
last commit touching `backend/src` is `6f16b32` (2026-08-12), so the image
is newer than the code it serves. `./gradlew test` was not run — nothing
outside the tool and the README changed, and no production code is
involved.

# Documentation

`backend/README.md` is part of the change, above.

Checked and left alone:

- `backend/doc/architecture/testing.md` names a few of the things the tool
  drives to explain how it divides the wire with `golden_path_check.py`.
  That is an illustration, not a coverage claim, and it is still true.
- `smoke_test.py`'s module docstring narrates the push/pull loop and never
  claimed to enumerate its coverage.
- `backend/CLAUDE.md` already carries the rule this satisfies.

No ADR is affected: nothing here decides anything.

# Follow-up

The README now makes a claim that a future endpoint can falsify. That was
the decision recorded in `10-description.md` — `backend/CLAUDE.md` already
requires a smoke-test check for any new endpoint, and this is the sentence
that makes forgetting it visible. Deliberately, nothing enforces it
mechanically: a list of paths inside the tool would be a second thing to
keep in step with the table.
