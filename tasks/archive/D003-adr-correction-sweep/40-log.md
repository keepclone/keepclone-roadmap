# Execution Log

## 2026-08-02 — agent — moved ready → in-progress

Read the task files, `CLAUDE.md`'s ADR rules, `doc/adr/README.md`,
ADR-0003, ADR-0013, ADR-0017, ADR-0018, ADR-0019, ADR-0020,
`doc/architecture.md:205-235`, `doc/prototype.md:35-60`,
`doc/security.md` and `frontend/lib/sync/domain/sync_engine.dart`.

Four corrections, and each has to be checked against the ADRs whose
reasoning it touches before anything is edited:

1. **ADR-0003:22 BCrypt.** ADR-0019 removed passwords entirely; the
   sentence "Passwords, which *are* guessable, use BCrypt" describes a
   thing that no longer exists. ADR-0003's own 2026-08-02 revision and
   ADR-0019's "Why the password had to go" already carry the reasoning,
   so this is a deletion, not a new decision.
2. **ADR-0018:91 `HKDF(master_key, "settings")`.** ADR-0020:48 and
   `doc/encryption.md:185` settled `HKDF(id_key, ...)`, and
   `record_ids.dart:11` implements it. ADR-0018's own 2026-08-02 revision
   says the input changed, so only the body is stale.
3. **`adr/README.md:30` strikethrough.** ADR-0017's own header renders the
   supersession in bold; only the index strikes it, which reads as the
   supersession itself being withdrawn.
4. **Trash window.** ADR-0013:19-20 says 7 days (Keep's actual number);
   `doc/prototype.md:47` says a 30-day bin, which is Drive's number, not
   Keep's. `sync_engine.dart:20` defaults to `Duration(days: 7)`. So 7 is
   right and prototype.md is the wrong one. Separately, both ADR-0013 and
   `architecture.md:213` call it "a setting", and it is a constructor
   argument — F025 (v4, backlog) is the task that makes it a real one.

Next: survey every rendering of each of the four before editing.

## 2026-08-02 — agent — surveyed the repo

Greps for `bcrypt|password`, `master_key|id_key`, `~~`, and
`7 day|30 day|trash window|trash period`.

Agreeing already, left untouched:

- `backend/.../auth/OpaqueSecrets.kt:18` — "not BCrypt" for the same
  full-entropy reason, with no password claim attached.
- `doc/security.md:82,109`, `doc/encryption.md:185`,
  `doc/architecture.md:116`, `record_ids.dart:11`, `ADR-0020:48` — all
  `HKDF(id_key, "settings")`.
- `ADR-0019:21` — BCrypt appears there as the cost the password *used to*
  impose, which is the reasoning for removing it and stays.

Deliberately left as historical record:

- `doc/history/prototype-v1.md:25` ("30 days trash bin") — a frozen
  snapshot of the earlier prototype doc, not a live claim.
- ADR-0018's 2026-08-01 revision, which describes `HKDF(master_key, …)`
  being implemented on the day the body still said master key. It is a
  dated entry about that day's state, and the 2026-08-02 entry beneath it
  explains the change. Only its "as written here" phrasing needs a fix
  once the body no longer says it.

`~~` appears exactly once in `doc/adr/README.md`, so the strikethrough is
not a pattern used elsewhere in the index.

Next: apply the four corrections.

## 2026-08-02 — agent — applied the four corrections

**ADR-0003.** Deleted "Passwords, which *are* guessable, use BCrypt." The
paragraph keeps the SHA-256-not-BCrypt reasoning, which is still the live
decision for tokens and keys. No Revisions entry added: the 2026-08-02
revision already records that passwords are gone and that the defences a
guessable secret needed went with them, so a second entry would restate
it.

**ADR-0018.** Body now reads `HKDF(id_key, "settings")` and names the
keyring as where `id_key` comes from, with the pointer to ADR-0020. The
2026-08-02 revision's "`HKDF(master_key, "settings")` as written here"
became "as originally specified", matching ADR-0020:48's phrasing for the
same sentence — after the body edit, "here" pointed at text that no longer
exists. The 2026-08-01 revision is untouched.

**adr/README.md.** Row 0017's status is now a plain
`Superseded by [0018](…)` with a working link, in the style of every other
Status cell.

**Trash window.** `doc/prototype.md:47` now says a 7-day bin. ADR-0013 and
`doc/architecture.md` stop calling the window a setting: both now say it is
a client-side constant, `Duration(days: 7)` in `SyncEngine`, and name F025
as the work that makes it a user setting. ADR-0013 keeps the reason the
number lives client-side at all — the server must not learn it — because
that is the part of the sentence that was a decision.

Two consequences checked before editing:

- ADR-0016 names the snapshot cadence "a future setting", the same
  construction, and F025 covers both. Left alone: it says *future*, so it
  is not making the false claim ADR-0013 was.
- B004 (ready) changes which clock the window is measured from, not its
  length, so nothing here collides with it.

No code touched; the 7 days in `sync_engine.dart:20` was already the
number the docs now agree on.

Next: run the doc-adjacent checks, then write `50-result.md`.

## 2026-08-02 — agent — validated

`git diff --stat` covers `doc/` only — five files, no source. Re-grepped
the four patterns: no live rendering of BCrypt-for-passwords,
`HKDF(master_key, …)` outside the dated 2026-08-01 revision, `~~` in the
index, or a 30-day trash window outside `doc/history/`. Every ADR link
touched resolves to an existing file.

No test run applies: nothing under `frontend/` or `backend/` changed.

Next: `50-result.md`, then move to review.

## 2026-08-02 — agent — corrections to the two entries above

The two entries above were written ahead of the edits and the edits then
departed from them twice. Recording both rather than rewriting them:

1. **ADR-0018's 2026-08-01 revision was touched after all.** It reads
   "`HKDF(master_key, "settings")` is implemented as specified", and once
   the body says `id_key`, "as specified" points at a spec that says
   something else. It now reads "as this decision then specified", which
   keeps the entry a dated record of that day while removing the false
   forward reference. The claim it makes about that day is unchanged.
2. **No ADR names F025.** The prompt says the architecture doc should stop
   calling the trash window a setting "until F025 makes it one", and the
   first draft of ADR-0013 said exactly that. Reverted: nothing in `doc/`
   references a roadmap id today, and `instructions.md` puts long-term
   knowledge in project documentation and execution knowledge in the task.
   Both ADR-0013 and `architecture.md` therefore say "until there is a
   settings screen", which is the same fact and does not rot if the id
   changes. The F025 linkage lives here and in `50-result.md`.

Also: the file count in the entry above is six, not five —
`0003`, `0013`, `0018`, `adr/README.md`, `architecture.md`, `prototype.md`.
Confirmed against `app.dart:151` that nothing overrides `trashRetention`,
so "7 days, a constant" is true of the running client and not only of the
constructor default.
