# Which three perspectives review an RFC, and what does each ask?

# Background

An RFC asks the maintainer a question with options. Before it reaches
them, one agent may review it from named perspectives: a short file per
perspective in the repository, under `doc/perspectives/`, saying what
that stance cares about and three to five questions a review must
answer. The agent answers each question under the RFC's `# Reviews`
and records one verdict per perspective.

keepclone has no such file. RFC001, RFC002 and RFC003 name engineering
(and RFC001 also user) as agent reviewers; the one review agent
launched refused on the missing file and recorded nothing. The rule in
cairn's reference is that a project's first set comes as an RFC the
maintainer accepts, because what a perspective asks decides what every
later review looks for.

# Discussion

The drafts under option A are on branch `doc/perspectives-first-set`
in keepclone, three files:

- `doc/perspectives/vision.md`: first drawn from `doc/prototype.md`,
  then reworded on the maintainer's words of 2026-10-08: the vision is
  data sovereignty, open source and a fair business model; a hosted
  service is in it; several people editing one note is built and in
  scope; sharing between accounts is a maybe. `doc/prototype.md` still
  lists collaborative editing as out of scope and a hosted service as
  not planned, and follows once this is accepted.
- `doc/perspectives/user.md`: a former Keep user on a phone, often
  offline, sometimes with a second device; the questions ask what they
  see, what can be lost or come back, what they must learn, and what
  Keep does in the same situation.
- `doc/perspectives/engineering.md`: P001 (rules in the core, pixels
  in the shell), the slices and records an option touches, a host test
  that can fail, and the cost of going back.

Cost is left out on purpose: the server is run by the person for
themselves, and the cost of waiting is already asked by `blocks:`.

The criterion that decides it: whether a review that answers these
questions would have changed anything in RFC001 to RFC003. The user
questions would have made RFC001 say what the person sees when a
refused delete comes back; the engineering questions would have made
RFC002 name the five files and the test. Option B's generic questions
would not.

Once accepted, the branch lands on main as one doc commit and the next
lead launches the reviews of RFC001 to RFC003.

# Reviews
