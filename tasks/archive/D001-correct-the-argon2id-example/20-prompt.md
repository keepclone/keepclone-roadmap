# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Read doc/encryption.md around the key-material example and ADR-0020:205-217.
Change the example's Argon2id parameters to m=65536, t=2, p=1 so it matches
PassphraseCost in frontend/lib/core/crypto/crypto_suite.dart, and move the
`p must stay 1` warning (spawned isolates hang flutter_test and do not exist
on web) next to the example instead of 80 lines below it. Grep the repo for
any other rendering of these parameters and fix those too. Docs only, no
code change.
