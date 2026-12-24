# Changelog

Each release names the commit projects pin; nothing installs from `main`. The v0.2 releases were
folded into v0.3.0 when this repository's history was rewritten on Oct 29, 2026, so they have no
commit of their own: pin v0.3.0 or later.

## Release snapshot, Dec 6, 2026

This repository begins here. Its first commit is a release snapshot: the project as it stood on
Dec 6, 2026, with everything the entries below describe. The work was done between Oct 14, 2026 and
Dec 6, 2026 in a development repository, which is kept separately with every commit, branch, tag
and date. The dates in each file's header are from that history. A commit that an entry below
names belongs to that history and is not in this repository, and a pin named there cannot be
installed from here: pin the snapshot's own commit, named below.

Pin: `09047eb2fbe69745b66d4c87968a8f67a2a60fa9`

## Unreleased

Nothing a project installs from here changes, so there is no new commit to pin.

- **The toolkit's own lock:** orjson stays out of `requirements-dev.txt` until it has a mended
  release, as in eeoc-charge-intake and ai-operations. Four advisories against 3.13.0, the newest,
  have no fix (PYSEC-2026-4403 to 4406). Only dlt asks for it, and dlt runs on simplejson when it is
  not installed, so `pyproject.toml` excludes it, and CI installs the lock with `--no-deps`, or pip
  would go and get it. pypdf moves from 6.21.4 to 7.4.0, past an advisory fixed in 7.2.0
  (CVE-2026-150312). The rest moves to the newest releases that were a week old on Dec 23, among
  them mypy 2.5.0, ruff 0.17.7, dlt 1.33.0 and DuckDB 2.0.1. The tests, strict types, the audit and
  the licence list pass on them with no change to the code.
- **The audit ignores one Pillow advisory until a mended release is out.** It names every Pillow up
  to 13.0.0, the newest (CVE-2026-137940): `ImageMath`'s integer divide or modulo of INT32_MIN by -1
  crashes the process. Only `ImageMath` reaches that code, and no package locked here imports it. The
  Makefile gains an `AUDIT_IGNORES` list with this one id and the reason beside it.
- **Dependabot updates the lock with uv.** Its `pip` updater resolves for Python 3.15, which dlt does
  not support yet, so every update of a Python package here has failed since the snapshot, the
  security update of pypdf among them. The `uv` updater, which the other projects use, recompiles the
  lock for the Python its first lines name, 3.12, and reads what `pyproject.toml` leaves out. The
  lock now keeps the extras a package is asked for with, `dlt[duckdb]`: on its first run the updater
  did not find that one's locked version and dropped the whole week's update.
- **CodeQL reads the workflows and the actions other projects take from here,** where it read the
  Python alone.

## v0.8.5, Dec 6, 2026

Pin: `2377aec758c7995a8affabbd64575d6265d4dba8`

The code standard understands a repository that begins with a release snapshot of an existing
project.

- **standards:** when a repository's first commit is the only one with no parent and its subject
  starts "Release snapshot", the history behind it is kept somewhere else, and git there cannot say
  when the files that commit brought were made. Their header dates now stand as written: "Created
  on" always, and "Last modified on" until the file changes again, each a real date no later than
  the snapshot's. From that commit on dates follow git as before, so a later change sets "Last
  modified on" and a file added later is new. `check` and `stamp` agree on it. Without this, a
  snapshot's first check would have asked for every file to be dated the day of the snapshot,
  which would say the work was made that day. In any other repository nothing changes.
- **All packages** move to 0.8.5 together. 219 tests.

## v0.8.4, Dec 6, 2026

Pin: `1dfd621b9d800ad619d9332540b71a3719955ef0`

The project template no longer asks which industry a project serves, and a new project's README
opens with its description alone, where it went on to name an audience: "For legal businesses.",
or "For businesses." when the answer was any. Copier asks five questions now. A project already
made from the template keeps its README as it stands until someone edits it, and its answers file
names an industry no question asks for any more, a line Copier drops at the next update.

- **All packages** move to 0.8.4 together. 216 tests.

## v0.8.3, Dec 6, 2026

Pin: `e952d0f4140e05a131fabb2583c5ce272373012f`

Two mends found by v0.8.2's first run in CI.

- **The toolkit's own lock:** `requirements-dev.txt` moves `filelock` from 4.2.4 to 4.3.2. The
  dependency audit reported 17 advisories against 4.2.4, all published since the last release was
  checked, and all mended by 4.3.0; 4.3.2 is the latest release that has been out a week. No
  package's code or version range changes for it.
- **Dependency licences:** a `License` field that names no licence (`UNKNOWN`, `Dual License`) now
  gives way to the package's licence classifiers, as a field holding the licence's whole text
  already did. `lockfile`, `isoduration` and `python-dateutil` are read correctly for it.
- **All packages** move to 0.8.3 together. 216 tests.

## v0.8.2, Dec 6, 2026

Pin: `a280c3ee2b6a056d2fdfcde1b29ac733bb61d829`

Three checks every repository now runs. Each is a subcommand of `kds-standards` and an action a
workflow can use before anything is installed, written on Python's standard library alone.

- **Permitted hours:** development, builds, tests, licence scans, deployments and data refreshes
  run only outside weekdays 7:00 AM to 5:00 PM in America/Chicago. `kds-standards hours --minutes N`
  passes only when that window is closed and stays closed for N minutes and a 15-minute reserve,
  counted as real time across both clock changes. The `hours` action runs it as a job's first
  step, and `kds-standards check` has a new rule, `hours`: a workflow job needs a timeout and that
  first step, asking for at least the timeout. A job that calls another workflow, or is marked
  `# hours: exempt` with its reason, is left alone.
- **Dependency licences:** `kds-standards licences` and the `licences` action list the licence of
  every installed Python package and every package an npm lockfile names, and fail on one outside
  the allowed list that no person has reviewed. `config/licences.toml` records the packages
  reviewed and the ones still waiting. It reads what packages declare, not licence texts, and a
  pass is not a finding about ownership.
- **Sign-offs:** `kds-standards dco` and the `dco` action check that each commit in a range ends
  with a `Signed-off-by` line naming its author or committer. The `DCO` file is the Developer
  Certificate of Origin, version 1.1, and the README says what a sign-off is and is not.
- **Project template:** every job in its workflows starts with the hours check, at the toolkit
  commit the project pins, and Dependabot's weekly updates run on Saturday at 6:00 AM in Chicago.
- **This repository:** its own workflows do the same; CI lists its licences, where one package
  waits for review (`jinja2-ansible-filters`, GPL-3.0, which Copier requires); and pull requests
  from other people are checked for sign-offs.
- **All packages** move to 0.8.2 together. 216 tests.

## v0.8.1, Dec 2, 2026

Pin: `e2ee44b8623b73058d999a59641db73f14589a9c`

The project template moves to Snowflake's rewritten connector, now that both projects run on it,
and the toolkit's own lock mends two advisories.

- **Project template:** the `snowflake` dependency group pins Snowflake's connector at 5.2.0, where
  it was held at 4.8.1. Version 5 is Snowflake's rewrite of the connector on a Rust core; dbt's
  Snowflake adapter has allowed it since 1.12.5, the version pinned here, and dlt sets no upper
  bound. Both projects moved first: on Nov 14 the EEOC project's scheduled run and AI operations'
  loaded and built on Snowflake on 5.2.0, every model, seed and test passing, in the time their
  runs of the two days before took on 4.8.1. A project made from an earlier release moves by
  changing that one pin and locking again.
- **Project template:** a new project's industry is one of seven: Legal, Healthcare,
  Manufacturing, Retail, Tech, Consulting or Any business.
- **The toolkit's own lock:** `requirements-dev.txt` moves OpenTelemetry's packages to 1.45.2 and
  `semver`, which dlt brings, to 3.1.3. Those are the releases that mend CVE-2026-126360 and
  CVE-2026-140095, which the dependency audit reported against the versions locked before. No
  package's code or version range changes for it.
- **All packages** move to 0.8.1 together. 188 tests.

## v0.8.0, Nov 10, 2026

Pin: `70d6dd894d6316c93d60de1764b6c63dff321035`

Snowflake, as a third warehouse beside DuckDB and Databricks, with no stored secret for a GitHub
job.

- **pipelines:** `snowflake` is a destination. `PipelineSettings` adds `snowflake_account`,
  `snowflake_database` (`KDS`) and `snowflake_token`, refuses Snowflake without its account, and
  takes an account pasted as its address as `ORGNAME-ACCOUNTNAME`. A refused destination now names
  just the variables it lacks, Databricks' too. A GitHub job signs in as itself, through
  Snowflake's workload identity federation: each load and each dbt run asks GitHub for a fresh OIDC
  token made for the account's address (`github_token()`, `snowflake_audience()`,
  `snowflake_token()`), so the job needs `permissions: id-token: write` and no password or key.
  `SNOWFLAKE_TOKEN`, when set, is used instead, as for a run outside GitHub. `dbt_env()` passes the
  `SNOWFLAKE_*` variables, the token on Snowflake only.
- **Project template:** a `snowflake` dbt target, signed in the same way; a `snowflake` dependency
  group (`dbt-snowflake` 1.12.5 and `dlt[snowflake]`, with Snowflake's connector held at 4.8.1, the
  last release before its rewrite); `[snowflake] database` in `config/config.toml`; and the account
  in `config/.env.example`. A new test keeps each dbt
  target reading only the variables the pipelines command sets for its warehouse.
- **All packages** move to 0.8.0 together, so a project moving to this release changes its `kds-*`
  ranges to `>=0.8.0,<0.9`. 188 tests.

## v0.7.2, Nov 10, 2026

Pin: `9259063ff5eeaaf0a1d6b2c9e11022a937ed6609`

Two small fixes: one AI operations needs before it counts a cost per answer, and one for the code
standard.

- **llm and evals:** a trace now tells a model's grading of an answer from the answer itself.
  `kds.llm.spans.evaluator()` runs a block as an evaluator span, which Langfuse shows as one, and
  every model call made inside it carries `kds.llm.purpose = "judge"`; `kds.evals.judge.judge()`
  grades inside one. A judged case's cost and time then split between making the answer and grading
  it, which AI operations needs before it reports a cost per answer for Grounded's judged runs.
- **standards:** a file renamed since the last commit keeps the date its old name was created,
  whether git moved it (`git mv`) or it was moved by hand, its text at least half like the old
  file's, as git's own rename detection judges. Its Created on had to be the day of the rename, and
  `kds-standards stamp` wrote that day. A rename already committed was followed as before.
- **All packages** move to 0.7.2 together. 181 tests.

## v0.7.1, Nov 9, 2026

Pin: `8613c8c38471e2d87b1946692cdf16b659c00e51`

The template now fits an app's repository too, as the EEOC project needs.

- **Project template:** a sixth question, the folder, puts the data layers in a folder of an app's
  repository, such as `warehouse/` beside `backend/` and `frontend/`. Copier then leaves out the
  files the repository's root already holds (CI, license, notice, changelog, security policy, and
  the pre-commit, YAML, editor and git attribute settings), the folder's Makefile leaves the code
  standard to the root, the package and the DAGs' home variable are named for the folder, and its
  README links the root's changelog and license. Its closing message lists what the repository
  then adds. The template's test renders it both ways.
- **standards:** a top-level folder that is a project of its own, with its own `pyproject.toml`,
  may nest one folder deeper, as `frontend/` and `backend/` may, so a folder's dbt models fit.
- **All packages** move to 0.7.1 together. 176 tests.

## v0.7.0, Nov 9, 2026

Pin: `970e7cd8073c11f2b942ad1f32174414092ace0d`

The project template: every project now starts from the same files, and the data layers every
project shares are a package of their own.

- **Project template:** `copier copy --vcs-ref <commit> gh:iamkevinstreet/utils <folder>` starts a
  project from `template/` (see [starting a project](README.md#starting-a-project)): the settings,
  kept equal to their file by a test; `python -m pipelines`; the dbt project's layers, with
  profiles for DuckDB and Databricks; the Airflow defaults and a build DAG that runs when any raw
  schema changes; and CI, CodeQL, Dependabot and the workflow that lands its updates. Of its five
  questions, it refuses a repository name GitHub would change, a description that would break
  `pyproject.toml`, and a pin that is not a full commit SHA. A test renders it, commits it, and
  runs the code standard, ruff and the rendered project's own tests on it.
- **pipelines (new):** `kds-pipelines`, what every project's data layers run on, taken from
  ai-operations, which moves to it next. `PipelineSettings` holds the warehouse, dlt's state, dbt
  and Databricks, and refuses Databricks half set up; `load()` runs any dlt source into one DuckDB
  file or Databricks, with dlt's usage reports off; `run_dbt()` runs dbt over the same warehouse,
  making the DuckDB file's folder first, so a build before any load starts clean; and
  `run_command()` is the `python -m pipelines` a project's Makefile, CI and DAGs call.
- **standards:** `stamp` and `check` work in a repository with no commit yet, where every file is
  new, so a project copied from the template is stamped before its first commit. A `template/`
  folder at the root is skipped, and the docs rule no longer reads Markdown in a skipped folder.
- **Dependency updates land by themselves.** Dependabot groups each week's updates into one pull
  request per kind, and the new `dependency-updates` workflow lands them every weekday: it applies the
  oldest open one to `main` as an ordinary commit, refreshes the dates in the headers it changes, runs
  the whole of CI on that commit, and moves `main` to it only when every check passes. One whose checks
  fail is labelled "needs a person" and waits. CI can now be called for a given commit, which is how the
  workflow checks one before it lands.
- **All packages** move to 0.7.0 together. 172 tests.

## v0.6.2, Nov 9, 2026

Pin: `6758307bdeca745d04ac4e3f21e5782bca3d12dd`

- **evals:** a case's `latency_ms` is the system's time alone. The clock used to stop after the
  scorer, so a scorer that calls a model, such as an LLM judge, added its call to every case: in
  Grounded Q&A's judged run of Nov 9 the run file's median was 4.3 s with keyword search and 3.8 s
  with hybrid, where the answers' own spans show 2.9 s and 2.3 s and the judge's call a median of
  1.7 s. The case's span still covers the scoring. A test with a scripted clock covers it.
- **All packages** move to 0.6.2 together. 154 tests.

## v0.6.1, Nov 7, 2026

Pin: `97157184471beb28ed129eb52086c36f76ef3e55`

- **llm:** the Anthropic SDK's own spans are off. Since version 1.14 the SDK opens a span for every
  API call, under the adapter's `chat` span. That span repeats the call, tokens included, so
  Langfuse listed each call twice, and it carries the account's organization and workspace ids, so
  a kept spans file held them. The client is now built with the SDK's spans off and its trace
  headers off too, so no trace id leaves with a request. `kds-llm` needs `anthropic>=1.14`, where
  that option arrived. Two tests cover it: a plain client still records its own span, and the
  provider records only the chat span.
- **All packages** move to 0.6.1 together. 153 tests.

## v0.6.0, Nov 7, 2026

Pin: `ced00794e546f06796e294c82e09d55780fdfb20`

Spans: every project's work can now be traced with OpenTelemetry and read in Langfuse or any other
tracing tool. Spans stay off, at no cost, until they have somewhere to go.

- **logs:** `setup_spans()` turns spans on when Langfuse's keys are set (`LANGFUSE_PUBLIC_KEY` and
  `LANGFUSE_SECRET_KEY` in `config/.env`; an empty key, as CI sets a secret it does not have, counts
  as unset), when the standard `OTEL_EXPORTER_OTLP_ENDPOINT` names a tool, or when `[spans] keep`
  asks for a run's own file. `step()` runs a block as one span, records
  a failure by its type and never its message, and redacts text as log lines are. Each span carries
  its request id, and each log line written inside a span carries the span's `trace_id` and
  `span_id`. `session()`, `collect()` and `write_spans()` let a run share one session and keep its
  spans. The request id moves to `kds.logs.request`; `kds.logs` still exports it.
- **llm:** every model call runs in a `chat <model>` span and every embedding call in an
  `embeddings <model>` span, retries as events, with the provider, models, tokens, cost and stop
  reason named as the OpenTelemetry GenAI conventions name them (their repository's commit `e6658f1`,
  Nov 6, 2026; the names live in `config.py`). `agent()`, `tool()` and `retrieval()` open the spans a
  project's own agents, tools and searches need. Prompts, answers, tool text and queries are
  recorded only with `[spans] content`.
- **evals:** each case runs in its own `eval <case id>` span that records its scores, also as GenAI
  evaluation results; a run's cases share one session, and with `[spans] keep` the run writes
  `<name>-<time>.spans.jsonl` beside its results. A score is a number, a yes or no, or a word: a list
  or a table a scorer returns beside its scores is the case's detail, which the results file keeps
  and the span leaves off, since it may hold what the documents say.
- **settings:** `[spans] keep`, `content` and `public`, `[langfuse] base_url`, and the two Langfuse
  keys as secrets.
- **standards:** an MCP server's tools, resources and prompts keep parameters without defaults, as
  FastAPI's routes do, since a tool's signature is the schema its caller sees. A test covers it.
- **Dependencies:** `kds-logs` needs `opentelemetry-api`, `opentelemetry-sdk` and
  `opentelemetry-exporter-otlp-proto-http` 1.45 or later; `kds-llm` and `kds-evals` need the API.
  `requirements-dev.txt` is recompiled with uv, the command its header names.
- **All packages** move to 0.6.0 together and name each other as `>=0.6,<0.7`; a project moves its
  kds requirements to `>=0.6.0,<0.7` with the new pin. 151 tests.

## v0.5.2, Nov 5, 2026

Pin: `4cff45d3fb22d2359ee61de49c652b04cae1c246`

- **Dependencies:** `requirements-dev.txt`, the hashed lockfile every package is tested against,
  moves to pydantic 2.14.2 (with pydantic-core 2.50.2) and openai 3.42.1. Nothing had to change
  for them: the tests, strict mypy, the code standard and the audit pass as they were. The
  packages still ask a project for `pydantic>=2.8` and `openai>=1.50`, so no project has to move.
- **All packages** move to 0.5.2 together.

## v0.5.1, Nov 3, 2026

Pin: `e57de0e97d1c41616af1a98873f6beeecc74c99f`

- **standards:** the TypeScript logger-line rule now sees the statements inside a function whose
  signature wraps and ends `): Type {`, and inside a bare `catch {`; both read as values before.
  Two tests cover them.
- **All packages** move to 0.5.1 together.

## v0.5.0, Nov 3, 2026

Pin: `fcac0477e1caadccf1e2d7580ce648258c5a79fa`

The box every file opens with, and every section banner, is five lines tall now: a border, a blank
walled line, the title, another blank walled line, and a border. The old three-line box is no
longer accepted.

- **standards:** `kds-standards check` asks for the five-line box in the header and in every
  banner. `kds-standards stamp` brings a file's old three-line boxes to the new form, so one run
  over a repository migrates it. The header code is split in two: `header` draws, `parsing`
  reads and checks. The dotfiles that take `#` comments (`.editorconfig`, `.gitattributes`,
  `.gitignore`, `.gitleaksignore`, `.prettierignore`, `.dockerignore`) carry a header like a
  Makefile, and are checked and stamped like one.
- **standards:** a TypeScript import written over more than nine lines, one name per line as
  Prettier writes a long one, is read to its end, so its source is known: its label is checked and
  the names it takes from the config count as config values. Before, it was cut off after nine
  lines.
- **All packages** move to 0.5.0 together and name each other as `>=0.5,<0.6`. 127 tests.

## v0.4.2, Oct 29, 2026

Pin: `62a38c5a3ecf667e3e227b18412abd77759c38d5`

- **standards:** the `functions` rule now flags a Python function that runs more than 60 lines
  below its doc block, counting every line: logger lines, comments and blanks too. With no doc
  block, the count starts at the comments above the first statement. The README's table lists
  every rule the checker has. Two tests cover it; 124 tests in all.
- **All packages** move to 0.4.2 together.

## v0.4.1, Oct 29, 2026

Pin: `a8e96e31d30b98415cd842a5fa4bbc96f259bc07`

- **standards:** the `docs` rule treats Markdown under `src/content/`, where a site keeps the text of
  its pages, as data, the way it treats `data/`: it may stay, and its links are not checked. Four
  logger lines that named a parameter without saying what it holds now say it.
- **All packages** move to 0.4.1 together.

## v0.4.0, Oct 29, 2026

Pin: `74142bcad36446dd53b66f462b8e3a8b3bc3fe56`

Every package now follows the code standard's new file layout, and one package joins them.

- **The file layout.** Each file opens with a box that holds only its path, then a doc block (the
  module docstring in Python) with the author, the dates and a description. After it come the
  Imports (standard library, third-party and local, each under a label), the Global constants (the
  logger, then the values the file takes from its package's config), the Local constants, and one
  section for the file's own job, each under a banner. Values two modules of a package share live in
  that package's `config.py`.
- **Functions show their whole contract.** Every parameter has a type and a default, `None` where
  there is no natural one; a function that cannot work without a value takes it with `required()`
  (or, for a union type, a guard that raises `missing()`), and every function's doc block lists each
  argument and what comes back. Library overrides keep their library's signature.
- **New: `kds-args`.** `required()` and `missing()`: the arguments a function cannot do without,
  named in the error the way Python names a missing argument.
- **settings:** values come from `config/config.toml` and secrets from `config/.env`, so everything a
  project configures lives in one folder. `config/.env.example` lists the secret names.
- **standards:** `kds-standards check` enforces the new layout: the title box and doc block, the
  banners and their order, the import labels, every function's defaults and doc block (and that
  `Required.` in a doc block matches `required()` in the body), and constants that two files of one
  project share. `stamp` also recentres every banner and puts the import labels back in place after
  a sort. A TypeScript doc block may sit between a function and its logger line.
- **llm:** the first retry waits up to the 0.5 s the docs promise, not 1 s. A missing key's message
  points at `config/.env`.
- **Docs:** the README describes the repository as the workshop every project draws from: tools
  collected over time, of which each project takes what it needs. Its flow diagram shows how a
  project uses them. Everything specific to model calls (the steps of a call, its settings, its log
  lines and what is next) is in the llm package's README, and each package's README lists the
  settings it reads. Package docstrings say "project" where they said "prototype".
- **All packages** move to 0.4.0 together and name each other as `>=0.4,<0.5`. 122 tests.

## v0.3.0, Oct 29, 2026

Pin: `1b67de07d6de8006f4d6f0ee7ea5668277e411f7`

- **standards:** `kds-standards check` no longer asks each repository for a copy of the standard. A
  new `docs` rule checks what a repository publishes: README.md files, a root CHANGELOG.md and a root
  SECURITY.md, and no other Markdown outside `data/`. Every relative link or image in them must
  resolve to a file or folder the repository holds, so nothing a visitor reads points at a private
  or removed file. Five tests cover it.
- **All packages** move to 0.3.0 together and name each other as `>=0.3,<0.4`.

## v0.2.3, Oct 29, 2026

- **llm:** when a model calls several tools in one turn, the Anthropic provider now sends their
  results back in one user turn, as the Messages API asks, instead of one user turn per result.
  A test covers it.

## v0.2.2, Oct 29, 2026

- **standards:** the TypeScript logger-line rule no longer mistakes the lines of a union written one
  member per line (`| { kind: 'a' }`) for statements, or an object that opens on its own line inside
  a call or array for a code block. A callback's body inside a call is still checked. The rule now
  has its own tests (ten), which it lacked.

## v0.2.1, Oct 29, 2026

- **Typed for callers.** Every package ships a `py.typed` marker (PEP 561), so a project that runs
  mypy checks its calls into `kds` against the type hints instead of skipping them. A test keeps
  every package marked and all seven at one version.

## v0.2.0, Oct 29, 2026

Every package now follows one code standard, and two packages join them.

- **New: `kds-standards`.** `kds-standards check .` enforces the standard: the header box, a logger
  line above every statement, file length, folder depth, required files and ignore rules. `stamp`
  keeps header dates true to git; `trace on|off` switches the logger lines.
- **New: `kds-diagrams`.** Draws README architecture and flow diagrams as SVG in one house style, and
  refuses text that would overflow its box.
- **settings:** values come from `config/settings.toml` (grouped by section) as well as the
  environment; secrets are refused in that file; settings are frozen once built; `describe()`
  gives the startup summary with secrets masked. New settings: `llm_max_tokens`, `llm_temperature`,
  `llm_max_retries`, `llm_timeout_s`, `log_level`, `log_trace`. The Entra settings moved to the
  intake agent, the one project that uses them.
- **logs:** `setup_logging()` is called once at startup instead of on import; turned-on logger lines
  print as `HH:MM:SS - what happened`.
- **llm:** retries only failures that can succeed later (connection errors, 408, 409, 429, 5xx) with
  capped, jittered backoff, and the SDKs no longer retry underneath it; a dated model name is priced
  by its longest matching base name, so `gpt-4.1-mini-...` is no longer priced as `gpt-4.1`.
- **evals:** the summary and Markdown report moved to `summary.py`; `judge()` takes the case as one
  dict; `changelog_line()` takes the two runs as a pair.
- **Installing:** packages name each other by version range, and projects pin every kds package to
  one commit through `[tool.uv.sources]` and `uv.lock`, instead of following `main`.
- **Repository:** strict mypy, a hashed lockfile, `pip-audit`, CodeQL, Dependabot, Actions pinned to
  commit SHAs, a checksum-verified gitleaks, `SECURITY.md`, and README diagrams.

## v0.1.0, Oct 13, 2026

Five utilities: settings, logs, llm, evals, synthetic. 22 tests. CI installs each folder in dependency
order, runs its tests, lints the tree and scans history for secrets.
