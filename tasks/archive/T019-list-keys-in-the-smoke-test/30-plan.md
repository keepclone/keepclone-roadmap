# Analysis

Position 49 of 49 in the v1 execution order, and the last thing v1 needs.

Group 10 of `tool/smoke_test.py` already holds every fact this check needs.
By the time it has run "the minted key enrols", account A owns two keys —
the one `POST /accounts` returned, which enrolled `dev-a` and `dev-b`, and
the minted one, which just enrolled `dev-c` — and both have been used. A
stranger account with exactly one key is in scope as `x`. Nothing has to be
set up; the list call reads state the group has already built.

`AccountKeyService.list` orders by `created_at` ascending, so the minted key
is the last row. `default-property-inclusion: non_null` means `last_used_at`
is *absent* on a key that never enrolled anything, not null — the check
asserts presence, and the negative case (a never-used key) is already
covered by `CredentialManagementApiTest` and is not worth minting a second
key here for.

## What the new checks add over the integration tests

`CredentialManagementApiTest` covers the list through MockMvc: the shape,
`last_used_at`, and the cross-account refusal. What it cannot cover is the
deployed stack — a real socket, the security filter chain as `docker
compose` assembles it, and the Jackson configuration that turns `lastUsedAt`
into `last_used_at`. That is the whole reason the tool exists, and why
adding a check here is not duplicating a test.

## Why the revoke re-list is in scope

`DELETE /auth/keys/{id}` is checked today by its 204 and by a later enrol
that fails. Neither reads the resource the delete changed. Listing after the
revoke is one line and closes that: it proves the row is gone rather than
merely inert.

# Implementation Strategy

Five checks in one existing group, in the file's own idiom, plus the README
paragraph the coverage finally earns. Sketch:

```python
    status, keys = api.get("/auth/keys", token_a)
    check("the account's keys are listed", status == 200 and len(keys) == 2,
          f"status={status} keys={json.dumps(keys)}")
    listed = next((k for k in keys if k["id"] == minted["id"]), None)
    check("the minted key is one of them", listed is not None, json.dumps(keys))
    check("a key that has enrolled a device says when",
          listed is not None and "created_at" in listed and "last_used_at" in listed,
          json.dumps(listed))
```

and after the revoke:

```python
    _, remaining = api.get("/auth/keys", token_a)
    check("the revoked key is gone from the list",
          [k["id"] for k in remaining] == [k["id"] for k in keys if k["id"] != minted["id"]],
          json.dumps(remaining))
    _, theirs = api.get("/auth/keys", x["token"])
    check("an account sees only its own keys",
          len(theirs) == 1 and not {k["id"] for k in theirs} & {k["id"] for k in keys},
          json.dumps(theirs))
```

Names are the behaviour, not the call, per the root testing rules.

# Files to Modify

| File | Change |
|---|---|
| `backend/tool/smoke_test.py` | five checks in group 10 (around l.427-441); module docstring only if its narration becomes wrong |
| `backend/README.md` | the smoke-test paragraph (l.43-48): claim every endpoint in the table, name the areas |

Checked and needing no change: `backend/CLAUDE.md`, where the rule this
satisfies is already written; `backend/doc/architecture/testing.md`, which
names a few of the things the tool drives to say how it divides the wire
with `golden_path_check.py` — an illustration, not a coverage claim, and
still true; `AccountKeyController` and its tests, since no production code
changes.

# Task Checklist

- [ ] Add the three list checks after "the minted key enrols".
- [ ] Add the post-revoke re-list check.
- [ ] Add the stranger-account list check beside it.
- [ ] Leave the anonymous 401 check and its comment untouched.
- [ ] Rewrite the smoke-test paragraph in `backend/README.md`.
- [ ] `docker compose up --build -d && python3 tool/smoke_test.py` — all
      checks pass, total up by five.
- [ ] `50-result.md` records the new total and the paragraph's new claim.

# Risks

- **A check fails.** Then the gap hid a real defect, and the task's job is
  to report it, not to fix it under a `T` that promised no production
  change. `10-description.md` says so; keep to it.
- **The README claim outliving its truth.** The next endpoint added without
  a check makes the paragraph wrong. Accepted deliberately: that is the
  point of a claim over an enumeration, and `backend/CLAUDE.md` already
  requires the check that keeps it true.
- **Scope creep into the rest of the tool.** Group 10 is where the keys
  live; nothing else in the file needs touching, and a tidy-up pass here
  would obscure a five-line change.
