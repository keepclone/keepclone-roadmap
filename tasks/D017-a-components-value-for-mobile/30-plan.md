# Plan — D017

## Analysis

Where the `components` vocabulary is defined, and who reads it:

```yaml
store schema.yml:
  task.required_files.00-meta.yml.required_fields.components:
    the definition. Its description says "backend, frontend, or both"
    and never mentions meta
  epic.required_files.meta.yml.required_fields.components:
    "the union of the components its tasks touch: backend, frontend,
    or meta, or multiple"
store task-meta.schema.json:
  properties.components.items.enum: [backend, frontend, meta]
  the only machine-readable list; editors check 00-meta.yml against it
  (ROADMAP.md: it "follows schema.yml rather than competing with it")
roady:
  reads components (loading.py, listing.py, ordering.py, overview.py)
  and validates nothing about its values. `task check` covers four
  rules: path references, tier, duplicate ids, milestone agreement
cairn:
  no reference to the values. Its skills name `frontend` only as a
  directory in example commands
repository:
  doc/architecture/slices/README.md, "What the word means": equates a
  registry's component (frontend | backend | meta) with the roadmap's
  `components:` field
  frontend/doc/architecture.md line 15: "the client tasks are the ones
  carrying `components: frontend`" — frontend/ is a read-only
  reference (root CLAUDE.md); see Boundaries
  root CLAUDE.md and doc/areas.yml do not name the values
```

So neither roady nor cairn needs a change. Two store files carry the
vocabulary and one repository page makes a claim about it.

What the rewrite meets, counted at store commit `1132b75`:

```yaml
files scanned:   354 tasks/**/00-meta.yml + 16 epics/*/meta.yml
components forms:
  block, "  - frontend":          337 task files + 16 epics
  inline, "components: [frontend]":           3 task files
  inline, "components: [backend, frontend]":  1 task file
  carrying mobile already:        none
frontend elsewhere in those files: only in prose (abstract,
  ai_confidence_reason, title), never a list item under another key
```

## Implementation Strategy

Three parts, in this order, by one agent in one pass.

1. **The vocabulary.** Write the values and the rule into the store's
   `schema.yml` (the definition, and the page `task-create` sends a
   filer to) and mirror the list in `task-meta.schema.json`. The rule
   is written once, in `schema.yml`; the JSON description points there.
   `instructions.md` does not repeat it.
2. **The rewrite.** One script, run from the store's root, renames
   `frontend` to `mobile` inside the `components` field of every task
   in all three tiers and every epic, and writes nothing else.
3. **The repository page.** Correct the one line in
   `doc/architecture/slices/README.md`.

Rejected on the way:

- `sed -i 's/  - frontend/  - mobile/'` over the tree: it is not scoped
  to the field. It happens to be safe today, but a list item under any
  other key would be rewritten silently, and it misses the four inline
  forms.
- A PyYAML load and dump: it reflows every `>-` scalar and reorders
  nothing predictably. roady's own `fields.py` makes the same call.
- Migrating epics by hand, or leaving them: the epic field is defined as
  the union of its tasks' components, so it follows the same rule.
- A `core` value: not part of the decision. See Risks.

### The text for `schema.yml`

Task `components` (replace the current `description`; add `allowed`,
which mirrors the `status` block and which roady's schema loader
ignores):

```yaml
        components:
          type: list<string>
          description: >
            Which part of the system the work touches. One or more of
            the values under `allowed`.
            `mobile` is the Flutter shell, the mobile/ tree. `web` is
            the web shell (F099 and its units). These two are the
            defaults for client work.
            `android` and `ios` are only for work specific to that
            platform; otherwise `mobile` is preferred over both.
            `frontend` is for work that affects every shell at once. It
            should be rare: use it only when a task is really more
            general than one shell.
            `backend` is the sync server, the backend/ tree. `meta` is
            work on how the project is run: the board, the tooling, the
            checks.
          allowed:
            - backend
            - frontend
            - mobile
            - android
            - ios
            - web
            - meta
```

Epic `components` description:

```yaml
            The union of the components its tasks touch, from the
            values the task `components` field allows.
```

`task-meta.schema.json`, `properties.components`:

```json
"description": "Which part of the system the work touches. schema.yml says what each value covers and which are the defaults.",
"items": { "enum": ["backend", "frontend", "mobile", "android", "ios", "web", "meta"] }
```

### The rewrite script

Save it as `rewrite_components.py` in a scratch directory, outside the
store and outside the checkout, and run it from the store's root. It
refuses a file with no `components:` line or two of them, and a file
that would end up carrying `mobile` twice. A refusal stops the run
after the files already written; a second run changes nothing it has
already done, so fixing the file and running it again finishes the
job.

```python
"""Rename `frontend` to `mobile` in the `components` field, and nowhere else.

Run from the store's root. Touches tasks/**/00-meta.yml and
epics/*/meta.yml; within each file, only the `components:` line and the
list items directly under it. Everything else is written back as read.
"""
import pathlib, re, sys

ITEM = re.compile(r"^(\s+-\s+)frontend(\s*)$")
INLINE = re.compile(r"^(components:\s*\[)(.*)(\].*)$")

def rewrite(text):
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith("components:")]
    if len(starts) != 1:
        raise SystemExit(f"not exactly one components line")
    i = starts[0]
    inline = INLINE.match(lines[i])
    if inline:
        items = [v.strip() for v in inline.group(2).split(",")]
        if "mobile" in items and "frontend" in items:
            raise SystemExit("carries both frontend and mobile")
        items = ["mobile" if v == "frontend" else v for v in items]
        lines[i] = inline.group(1) + ", ".join(items) + inline.group(3)
        return "\n".join(lines)
    j = i + 1
    while j < len(lines) and re.match(r"^\s+-\s", lines[j]):
        j += 1
    items = [line.strip() for line in lines[i + 1:j]]
    if "- mobile" in items and "- frontend" in items:
        raise SystemExit("carries both frontend and mobile")
    for k in range(i + 1, j):
        lines[k] = ITEM.sub(r"\1mobile\2", lines[k])
    return "\n".join(lines)

root = pathlib.Path(".")
paths = sorted(root.glob("tasks/**/00-meta.yml")) + sorted(root.glob("epics/*/meta.yml"))
changed = 0
for path in paths:
    before = path.read_bytes().decode("utf-8")
    try:
        after = rewrite(before)
    except SystemExit as error:
        sys.exit(f"{path}: {error}")
    if after != before:
        path.write_bytes(after.encode("utf-8"))
        changed += 1
print(f"{changed} of {len(paths)} files changed")
```

Measured on a copy of the store at `1132b75`: `357 of 370 files
changed`, a second run `0 of 370 files changed`, and a recursive diff
of the copy against the original holds exactly these lines:

```text
353  "  - frontend"                     -> "  - mobile"
  3  "components: [frontend]"           -> "components: [mobile]"
  1  "components: [backend, frontend]"  -> "components: [backend, mobile]"
```

The counts move if tasks are filed before execution. What must hold is
the shape: every changed line is one of these three pairs, and the
number of changed files equals the number of files that carried
`frontend` at the baseline.

### The line in `doc/architecture/slices/README.md`

In "What the word means", replace:

```yaml
C4 container:  a `component` here — frontend | backend | meta, which is
               also what the roadmap's `components:` field means
```

with:

```yaml
C4 container:  a `component` here — one registry each: backend, core,
               frontend, mobile. The roadmap's `components:` field is
               a separate list, defined in the store's schema.yml
```

The four names are the four registries in the table at the top of the
same page. `meta` has no registry and leaves the line.

## Files to Modify

```yaml
store (the lead commits it; carries `Closes D017`):
  schema.yml:              task and epic components descriptions, the
                           allowed list
  task-meta.schema.json:   the enum and the description
  tasks/**/00-meta.yml:    the components field, where it holds
                           frontend (341 files at 1132b75)
  epics/*/meta.yml:        the same (16 files)
  D017's own 40-log.md and 50-result.md
repository (one commit on the task branch; names D017 in the body
            without a keyword):
  doc/architecture/slices/README.md:  the one yaml line above
not changed:
  roady, cairn:           they do not hold the vocabulary
  instructions.md:        the rule has one home, schema.yml
  root CLAUDE.md, doc/areas.yml: they do not name the values
  frontend/doc/architecture.md:   see Boundaries
```

## Task Checklist

1. Baseline, before any edit. In the store: record
   `git status --short`, and copy `tasks/` and `epics/` to a scratch
   directory as the snapshot the diff proof compares against. Count the
   files carrying `frontend` in `components`.
2. Edit `schema.yml` and `task-meta.schema.json` with the text above.
3. Run the rewrite script from the store's root. Run it a second time;
   it must report `0 of N files changed`.
4. Prove the rewrite (Definition of done, lines 3-5).
5. Edit `doc/architecture/slices/README.md` in the checkout.
6. Run the done gate.
7. Write `40-log.md` and `50-result.md`. The result proposes two
   commit messages, one per repository, and lists the store files that
   were already modified at the baseline (step 1) — the lead has to
   commit only the components hunk of those, or commit after their
   owner has.

## Boundaries

- **Only the `components` field changes in a meta file.** No other line
  in any `00-meta.yml` or epic `meta.yml`, not even the `frontend/`
  mentions in prose fields — those name a directory, not the value.
  Not `updated:` either: the migration is not a change to any task's
  definition.
- **No per-task judgement.** A core task, a backend-and-client task, a
  task that is really about every shell: each becomes `mobile` where it
  said `frontend`. The maintainer decided that.
- **Do not touch roady or cairn.** They do not hold the vocabulary. If
  it turns out one of them validates the values after all, stop and
  report; do not edit them.
- **Do not edit `frontend/`.** It is a read-only reference (root
  CLAUDE.md). `frontend/doc/architecture.md` line 15 becomes wrong after
  the migration; that is reported to the lead in the result, not fixed
  here.
- **Do not commit, stage or push**, in either repository. The lead
  commits the store batch. Another agent's task directory is shared
  ground: the rewrite changes one line in it and nothing else, and the
  executor never reverts, stages or reformats anything else there.
- **Do not add a `core` value** or any value beyond the seven.
- **No friction or rule text in `instructions.md`.** One home for the
  rule.

## Definition of done

Run from the store's root unless the line says otherwise. `<snapshot>`
is the copy taken in step 1.

```sh
# 1. no components field holds frontend, in any tier or epic
grep -rE '^  - frontend$|^components: \[.*frontend' tasks epics
#    -> no output
# 2. every file that held frontend now holds mobile
grep -rlE '^  - mobile$|^components: \[.*mobile' tasks epics | wc -l
#    -> the baseline count of files carrying frontend
# 3. only components lines differ from the snapshot
diff -r <snapshot>/tasks tasks | grep '^[<>]' \
  | grep -vE '^[<>] (  - (frontend|mobile)|components: \[.*\])$'
#    -> no output. D017's own plan, if edited during execution, and a
#    file another agent changed since the snapshot are the only
#    allowed exceptions; name each one in the result.
# 4. no file was created or removed by the rewrite
diff -rq <snapshot>/tasks tasks | grep -v '^Files .* differ$'
diff -rq <snapshot>/epics epics | grep -v '^Files .* differ$'
#    -> no output, except D017's own 40-log.md and 50-result.md
# 5. the rewrite is idempotent
python3 <scratch>/rewrite_components.py   # -> 0 of N files changed
# 6. the JSON schema is valid JSON and allows the seven values
python3 -c 'import json; print(json.load(open("task-meta.schema.json"))["properties"]["components"]["items"]["enum"])'
#    -> ['backend', 'frontend', 'mobile', 'android', 'ios', 'web', 'meta']
# 7. schema.yml still loads and the board still reads
roady roadmap status > /dev/null            # exit 0
# 8. the board's rules hold (from a checkout of the repository)
roady task check                            # clean
# 9. the repository page no longer equates the two words
grep -n "also what the roadmap" doc/architecture/slices/README.md
#    (in the checkout) -> no output
cairn arch check                            # clean (in the checkout)
```

## Risks

- **A running executor overwrites the line.** An agent that writes its
  whole `00-meta.yml` from a copy it read before the rewrite puts
  `frontend` back. roady writes status and milestone as line edits, so
  its own transitions are safe. Gate line 1, run again just before the
  lead commits, shows it.
- **Another agent commits the line first.** `roady task ready` commits
  one task's directory; if it runs between the rewrite and the lead's
  commit, that task's components line lands in its commit instead. The
  result is the same tree, and the D017 commit is one file smaller.
- **Files already dirty at the baseline** (at preparation: `T073`'s
  `00-meta.yml`, and its untracked `40-log.md`). The lead must not
  sweep another agent's edit into the D017 commit. The result names
  these files.
- **Core tasks read as mobile.** The migration writes `mobile` on every
  core task that said `frontend`, and the vocabulary has no word for
  `core/`. That follows the decision; it is recorded here so nobody
  reads it as a mistake.
