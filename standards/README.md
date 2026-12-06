# kds.standards

`kds-standards` holds a repository to one code standard. It runs in pre-commit and CI and exits
non-zero on any finding, so the standard is checked by a tool rather than by memory.

## Install

Pin a commit of this repository (see [installing](../README.md#installing-a-package)). It has no dependencies beyond Python 3.12 and git.

```sh
pip install "kds-standards @ git+https://github.com/iamkevinstreet/utils@<commit>#subdirectory=standards"
```

## Use

```sh
kds-standards check .                # every rule below
kds-standards stamp [files]          # rewrite header titles, dates, banners and import labels
kds-standards header <file> --description "What the file is for."   # add a header
kds-standards trace on <path>        # turn the logger lines on in a working copy
kds-standards trace off <path>       # and off again before committing
kds-standards hours --minutes 30     # may a 30-minute job start now, outside the restricted hours?
kds-standards licences --reviewed config/licences.toml   # every dependency's licence
kds-standards dco --range main..HEAD # is each commit signed off by who made it?
```

`hours`, `licences` and `dco` use Python's standard library alone, so a workflow can also run each
as an action, before anything is installed: `iamkevinstreet/utils/hours`, `licences` and `dco`.

```text
backend/src/grounded_qa/answer.py:42: logger-line: needs a logger line directly above it
backend/src/grounded_qa/answer.py:1: header: Last modified on must be 2026-10-29; run kds-standards stamp
.gitignore:0: layout: must ignore *.pfx
```

## What it checks

| Rule | Finding |
| --- | --- |
| `header` | the box holding the file's path is missing or malformed, or the doc block's author, dates or description are missing or wrong |
| `sections` | a banner is malformed, missing or out of order: Imports, Global constants, Local constants, then one for the file's job |
| `imports` | an import sits under the wrong label: standard library, third-party or local |
| `functions` | a Python parameter has no default, a doc block is missing or incomplete, `Required.` and `required()` disagree, or a function runs over 60 lines below its doc block |
| `constants` | a constant two files of a project share is not in the config |
| `logger-line` | a statement has no commented logger line above it, one sits above `else`, or a file with logger lines has no logger |
| `trace-off` | a logger line was left switched on |
| `width` | code over 99 characters, or a comment or docstring over 72 |
| `literal` | a string or number repeats inside functions instead of being a named constant |
| `layout` | a file is over 500 lines or too deep; a required file, folder README or ignore rule is missing |
| `hours` | a workflow job has no `timeout-minutes`, or its first step, after any checkout, is not the permitted-hours check asking for at least that long; a job that calls another workflow, or is marked `# hours: exempt` with its reason, is left alone |
| `docs` | a Markdown file other than a README.md, the root CHANGELOG.md and SECURITY.md, or data under `data/` or a site's `src/content/`; a link in a published file to something the repository does not hold |

Dates come from git, following renames: "Created on" is the first commit that held the file, "Last
modified on" its latest, and a file changed since then must show today. A rename not yet committed
counts too, whether git moved the file or it was moved by hand: a new file at least half like a
deleted one, as git's own rename detection judges, keeps the deleted one's "Created on". In a
repository with no commit yet, every file is new, so `stamp` and `check` run before the first
commit.

A repository may begin with a release snapshot of an existing project: a first commit, the only
one with no parent, whose subject starts "Release snapshot". The history behind that commit is
kept somewhere else, so git here cannot say when its files were made. For a file that commit
brought, "Created on" stands as the header writes it, and so does "Last modified on" until the
file changes again; each must be a real date no later than the snapshot's. From that commit on,
dates follow git as in any repository: a later change sets "Last modified on", and a file added
later is new.

No rule reads vendored or built folders (`vendor/`, `node_modules/`, `dist/`), files `.gitattributes`
marks `linguist-generated`, or a project template in `template/` at the root, which is checked once
rendered.

## Develop

```sh
make test     # from the repository root
make check    # the checker also runs on itself
```
