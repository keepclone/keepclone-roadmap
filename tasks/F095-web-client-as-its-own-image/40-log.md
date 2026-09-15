# Log — F095

## Baseline, before the first edit

Every mechanical line of the done gate, run at `2c66677`:

```text
cd backend  && ./gradlew test                        BUILD SUCCESSFUL (see below)
cd frontend && fvm flutter analyze                   No issues found
cd frontend && fvm flutter test                      All tests passed
cd frontend && fvm dart format --set-exit-if-changed exit 0
cairn arch check                                     no findings
cairn adr check                                      no findings
roady task check                                     no findings
```

The greps and file tests show the shape this task removes, which is what
they are for — none of them is a pre-existing hit that would be mine to
explain:

```text
grep WebClientPaths backend/src backend/doc doc       17 hits
grep spring.web.resources backend/src/main/resources   2 hits
grep -iE flutter|build/web backend/Dockerfile         10 hits
grep CrossOriginOpenerPolicy backend/src/main/kotlin    2 hits
docker-compose.yml        absent      backend/docker-compose.yml  present
frontend/Dockerfile       absent      backend/.dockerignore       absent
.dockerignore             present     .env.example                absent
                                      backend/.env.example        present
grep "backend/docker-compose.yml" *.md                 0 hits (already)
grep "cd (../)backend && docker compose"              10 hits
grep web-client.md                                     7 hits
docker compose config | grep published                published: "8080"
```

Docker Compose here is v5.4.0, which is what the Risks table's nested
default was measured on.

## The branch was cut from this worktree's HEAD, not from `main`

The skill says `git switch -c … main`. `main` is `1f3598b` and this
worktree sits one commit ahead of it at `2c66677`, which is F095's own
preparation commit — the ADR-0037 r4 revision the plan requires to be
already written. Cutting from `main` would have dropped it and left the
plan's step 9 editing a record that does not yet say what it must say.
`2c66677` contains `main`, so `roady task accept` still fast-forwards.

## The version header is spelled out in the CORS policy, not imported

The preflight has to allow `Keepclone-Api-Version`, and the constant for it
is `com.keepclone.backend.server.API_VERSION_HEADER`. Importing it would
have added a symbol to the `config → server` entry in
`backend/doc/slices/config/meta.yml`, and the plan's Boundaries say the
registry loses an entry here and gains none. So the string is written out
in `SecurityConfig.kt` with the reason beside it. It is a matcher, not the
wire spelling — `CorsConfiguration` compares allowed headers
case-insensitively — but it is still a second copy, and the comment is
what stops the next reader "tidying" it into the import the boundary
refuses.

## Two files the plan's table does not name

- `frontend/test/auth/default_server_url_web_test.dart`. Step 6 claims a
  `config.json` body prefills the field and an unparsable one leaves it
  empty, and A4 says the body-to-URL step is a pure function *so a VM test
  can drive it*. There was no such test to modify.
- `backend/doc/slices/config/config.md` gained a paragraph. The slice's
  page lists the files in the slice and what a change there obliges; a new
  properties class and a CORS policy that only works because it runs ahead
  of both filters is exactly what that page is for.

`package:test` is not a dependency of this project, despite
`frontend/CLAUDE.md` naming it for unit tests: every VM test here imports
`package:flutter_test`, and the new one does too.

## The smoke test now holds two addresses

`Api` is built around one `base_url`, and section 12 is about files on the
other port. Rather than teach `Api` a second address, `main()` builds a
second `Api` for the web image and `run()` takes both — `--web-url` is
also the origin the CORS section expects the API to allow, since that is
what `KEEPCLONE_WEB_URL` names.

## The browser leg found something the toolbox claimed was not there

`doc/toolbox.md`'s browser row said a cold load makes no request to
another host. It does: `fonts.gstatic.com`, for Roboto, because CanvasKit
falls back there for a family the build does not carry and
`--no-web-resources-cdn` governs CanvasKit itself and nothing else. It
predates this change and is out of scope, so the row was corrected to say
what is actually true rather than the claim being repaired in code, and
the finding is in `50-result.md` under Follow-up.
