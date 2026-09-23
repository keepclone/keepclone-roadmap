# Result — D019

## Commit

Store — proposed for the lead's batch commit, not committed:

```text
chore(roadmap): give the board a word for the core

The core had no components value, so a core task took frontend and
D017 then wrote mobile on it, and the board could not tell the core's
tasks from the phone shell's. The vocabulary gains core; frontend is
the shells' UI layer across every shell. Every task that said mobile
was judged: 72 now say core, 26 say core and mobile, and the web
shell's four say web. The epics follow their tasks.

Closes D019
```

## Summary

- `schema.yml` lists eight values under `allowed:`, and the task
  `components` description says what `core` covers, that a task of
  both halves carries both, and that `frontend` is the shells' UI
  layer across every shell. D017's sentence "a core task reaches every
  shell, so it takes `frontend`" is gone.
- `task-meta.schema.json` enumerates the same eight values.
- A line-scoped script sorted `mobile` into `core`, `core, mobile` or
  `web` in the tasks it names, and set each epic's `core`, `mobile`
  and `web` to the union of its tasks'.

## Changes

```yaml
schema.yml:              task components description, allowed list
task-meta.schema.json:   the enum
tasks 00-meta.yml:       102, one components block or line each
epics meta.yml:          11 gain core (E01 E02 E03 E04 E07 E08 E09
                         E10 E11 E14 E15); E04 and E14 also gain web.
                         No epic lost mobile
milestones/v2-checklists/meta.yml: D019 after D017
D019:                    00-meta.yml, 10-description.md, 30-plan.md,
                         40-log.md, 50-result.md
```

Counts, of the 341 tasks that carried `mobile`:

```yaml
became core:             72
became core and mobile:  26
became web:               4   # F099 F092 F095 B036
left as mobile:         239
  of them in doubt:      29   # the table below; the rest are shell work
```

Changed lines against the snapshot: 98 `  - core` added, 74
`  - mobile` removed, 2 `  - web` added, and two inline lines
(`[mobile]` to `[web]`, `[backend, mobile]` to `[backend, web]`).

The ids, as the script carries them:

```yaml
core: [B037, B038, B040, B047, B050, B051, B065, B077, B078, B080,
  B082, B085, B086, B087, B088, B089, B090, B091, B092, B093, B098,
  B099, F060, F096, F097, F098, F101, F103, F104, F105, F107, F108,
  F109, F122, F123, F125, F126, F130, T023, T024, T026, T027, T028,
  T030, T032, T033, T034, T035, T036, T037, T038, T039, T040, T044,
  T045, T046, T048, T049, T050, T051, T052, T053, T054, T055, T061,
  T064, T072, T074, U010, U012, U014, U015]
core_and_mobile: [B041, B043, B049, B068, B075, B076, B081, B084,
  B094, F100, F106, F110, F124, F127, F128, F131, F133, F139, F142,
  F144, T031, T043, T056, T068, U007, U008]
web: [F099, F092, F095, B036]
```

Left as `mobile` in doubt:

| Id | Title (short) | Why it stayed |
| --- | --- | --- |
| B039 | Green the binding package's vector test | the Dart binding package in `mobile/packages`; the core's binding, or the shell's? |
| B045 | Keep the field from holding a line the note does not | fix may be in the shell's field or in the core's split |
| D014 | Write down the hold reasons the core has | a doc for the shell to read, about the core |
| D016 | Say how to run the second device by hand | the example lives in `core/bindings/flutter`, the row in the toolbox for the shell |
| F037 | Bring the Flutter shell to iOS | also the core as an `.xcframework`; `ios` is not this task's call |
| F138 | Let a dropped device discard what it holds | the core already accepts SignOut; may be shell only |
| F145 | Let a signed-out device remove its notes | as F138 |
| T047 | Walk more of the app in the golden path | a Dart fixture recorded from a real core session |
| U011 | Decide on a cleartext http:// server | a core reachability fact, decided for the enrolment screen |
| F016-F020, T012, U004 | Keep import | unprepared; the mapping and the importer may sit in the core |
| F021, F022 | Search | unprepared; client-side search may sit in the core |
| F028, F088, F089 | Version history | unprepared; history is the sync engine's, the browsing the shell's |
| F032, F033 | Sharing, key rotation | unprepared; key hierarchy work is the core's |
| F034, F040 | Live delivery, background outbox | unprepared; the engine's, plus a platform job |
| F036 | Encrypt the local database | unprepared; the storage crate is the core's |
| F045 | Back up to a file | unprepared |
| F102 | Delete the account | unprepared; backend and a core command |
| U005 | Detect a host that withholds or reorders | unprepared; the sync engine's |

Also left, as a class, not counted in the 29: every task finished
before the core existed (before F096). They were worked in the Dart
client in `frontend/`, a shell, even where they were about sync or the
wire.

Other agents' files — T068 is at review and its reviewer ran during
this task:

```yaml
T068/00-meta.yml:   components only (mobile -> core, mobile); its
                    commit 597f41c touches core/ and mobile/lib
T068/40-log.md:     modified by T068's agents after the snapshot; untouched here
T068/50-result.md:  modified by T068's agents after the snapshot; untouched here
```

The lead commits only the components hunk of T068's `00-meta.yml` in
this batch, or commits after T068's owners.

## Tests

The plan's done gate, from the store's root:

```yaml
1 value outside the eight:  371 files, 0 findings
2 diff against snapshot:    only components lines, except D019's own
                            files and T068's 40-log.md and 50-result.md
                            (another agent's)
3 second run:               0 of 371 files changed (first run: 113)
4 web tasks:                F099 [web], F092 [backend, web],
                            F095 [backend, web], B036 [web]
5 roady roadmap status:     exit 0
  roady task check:         no findings (run from the checkout; it
                            refuses the store directory)
```

## Documentation

- Updated: the store's `schema.yml`, the rule's one home, and its JSON
  mirror.
- Left alone: `instructions.md`, the repository (the slices README
  already points at the store's schema.yml since D017), roady and
  cairn (neither validates the values).

## Follow-up

- The 29 doubtful tasks are the maintainer's to veto or confirm.
- The unprepared features left as `mobile` should be re-judged when
  each is prepared: `task-prepare` is where the core and shell halves
  become visible.
