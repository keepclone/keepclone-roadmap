# Execution Prompt

Read `10-description.md` first: this prompt assumes its context, its
decisions and its evidence, and does not repeat them.

---

Add the missing authenticated check for `GET /auth/keys` to
`backend/tool/smoke_test.py`, in the existing group 10 ("keys, isolation and
authentication"), and nowhere else. Stdlib only, and match the surrounding
style: `check("<what is true>", <condition>, <detail on failure>)`.

Three places in that group, in order:

1. After "the minted key enrols", list with `token_a`: 200, two keys, the
   minted id among them, and that key carrying `created_at` and — because
   `dev-c` just enrolled with it — `last_used_at`. The account's original
   key is the other row; `list` orders by `created_at` ascending.
2. After "revoking a key does not sign out its devices", list again: the
   minted id is gone and one key is left. This is what makes the revoke
   above visible in the resource it changed rather than only in a later
   401.
3. Directly after that, list with the stranger's token (`x["token"]`):
   exactly its own one key, and none of the ids account A just saw. The
   controller takes the account from the principal; this is that guarantee
   at the deployed boundary. It goes here rather than beside the existing
   isolation check at the top of the group, because that is before any key
   has been minted.

Leave the anonymous 401 check and the comment above it exactly as they are —
it guards an `/auth/**` that grew a `permitAll`, which is a different thing.

`last_used_at` is absent, not null, on a key that never enrolled anything
(`default-property-inclusion: non_null`), so assert presence rather than
comparing to null.

Then rewrite the smoke-test paragraph in `backend/README.md` to claim what
is now true — the tool drives every endpoint in the table below — with one
sentence naming the areas rather than the current sequence. Change nothing
else in that file. Update the module docstring in `smoke_test.py` only if
its narration is now wrong.

No production code changes. If one of the new checks fails, report it as a
finding in `50-result.md` and stop; do not fix the backend under this task.

Verify:

```bash
cd backend && docker compose up --build -d && python3 tool/smoke_test.py
```

Every check passes, and the printed total rises by exactly the number of
checks you added — it stood at 60 when `D004` ran the tool on 2026-08-14.
`./gradlew test` is unaffected; run it only if you touched anything outside
the tool.
