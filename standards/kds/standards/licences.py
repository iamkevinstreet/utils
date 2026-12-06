########################################################################
#                                                                      #
#                 standards/kds/standards/licences.py                  #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Lists the licence of every dependency, direct and transitive, and
fails when one is outside the allowed list and no person has reviewed
it. Python's are read from the packages installed for the interpreter
that runs this file, so it is run with the project's own environment;
npm's are read from a package-lock.json, which names every package's
licence. The licence is what each package declares about itself: this
reads no licence text and proves nothing about ownership, so a pass
means "nothing new to look at", not "cleared". It uses the standard
library alone, so a workflow can run it as a script.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass, replace
from importlib import metadata
from pathlib import Path

########################################################################
#                                                                      #
#                           Global constants                           #
#                                                                      #
########################################################################
log = logging.getLogger(__name__)

########################################################################
#                                                                      #
#                           Local constants                            #
#                                                                      #
########################################################################
# log.debug("Sets the encoding files are read and written in")
ENCODING = "utf-8"
# log.debug("Names a licence a package does not declare")
UNKNOWN = "UNKNOWN"
# log.debug("Names the four verdicts")
ALLOWED, REVIEWED, WAITING, REVIEW = "allowed", "reviewed", "waiting for review", "needs review"
# log.debug("Names the two kinds of package")
FROM_PYTHON, FROM_NPM = "python", "npm"
# log.debug("Sets the mark between the parts of a classifier")
PART = " :: "
# log.debug("Names the key a lockfile keeps a licence under")
KEY = "license"
# log.debug("Sets the longest License field read as a name; longer ones are licence text")
NAME_LENGTH = 100
# log.debug("Names the folder npm installs packages into, as a lockfile writes it")
NODE = "node_modules/"
# log.debug("Names the classifier prefix that carries a licence")
CLASSIFIER = "License :: "
# log.debug("Lists the licences a dependency may carry without a review, as SPDX names")
PERMITTED = frozenset(
    name.casefold()
    for name in (
        "0BSD", "Apache-2.0", "BlueOak-1.0.0", "BSD-2-Clause", "BSD-3-Clause", "BSD",
        "BSL-1.0", "CC-BY-3.0", "CC-BY-4.0", "CC0-1.0", "CNRI-Python", "HPND", "ISC", "MIT",
        "MIT-0", "MIT-CMU", "MPL-2.0", "OFL-1.1", "PSF-2.0", "Python-2.0", "Unicode-3.0",
        "Unicode-DFS-2016", "Unlicense", "Zlib",
    )
)  # fmt: skip
# log.debug("Maps the names packages write in full to their SPDX names")
ALIASES = {
    "3-clause bsd license": "BSD-3-Clause",
    "apache 2": "Apache-2.0",
    "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache license, version 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0",
    "apache v2": "Apache-2.0",
    "apache-2": "Apache-2.0",
    "apache-2.0 license": "Apache-2.0",
    "bsd 2-clause license": "BSD-2-Clause",
    "bsd 3-clause": "BSD-3-Clause",
    "bsd license": "BSD",
    "bsd-3-clause license": "BSD-3-Clause",
    "isc license": "ISC",
    "isc license (iscl)": "ISC",
    "mit -or- apache license 2.0": "MIT OR Apache-2.0",
    "mit license": "MIT",
    "mit no attribution license (mit-0)": "MIT-0",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
    "new bsd license": "BSD-3-Clause",
    "psfl": "PSF-2.0",
    "python software foundation license": "PSF-2.0",
    "the unlicense (unlicense)": "Unlicense",
}
# log.debug("Matches the word that asks for both licences in an SPDX expression")
AND_RE = re.compile(r"\s+AND\s+", re.IGNORECASE)
# log.debug("Matches the word that offers a choice in an SPDX expression")
OR_RE = re.compile(r"\s+OR\s+", re.IGNORECASE)
# log.debug("Matches the word that adds an exception to a licence")
WITH_RE = re.compile(r"\s+WITH\s+", re.IGNORECASE)
# log.debug("Matches every name in an SPDX expression")
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+-]*")
# log.debug("Lists the words of an expression that are not names")
WORDS = frozenset({"and", "or", "with"})
# log.debug("Lists what a License field says when it names no licence")
PLACEHOLDERS = frozenset({"unknown", "dual license"})
# log.debug("Names the two tables of a reviewed file: decided, and found but not yet decided")
TABLES = ("reviewed", "waiting")
# log.debug("Matches where a note begins after a licence's name")
NOTE_RE = re.compile(r"\s*[(,]")
# log.debug("Says what the command is for, in one line")
HELP = "list every dependency's licence, and fail on one not reviewed"
# log.debug("Sets the columns of the list written out")
COLUMNS = ("kind", "name", "version", "licence", "verdict")


########################################################################
#                                                                      #
#                           Licence listing                            #
#                                                                      #
########################################################################
# log.debug("Defines one dependency and its licence")
@dataclass(frozen=True, order=True)
class Package:
    """One dependency, the licence it declares, and the verdict on it.

    Attributes:
        kind: python or npm.
        name: The package's name.
        version: The version installed or locked.
        licence: The licence it declares, as an SPDX name where known.
        verdict: allowed, reviewed, or needs review.
    """

    # log.debug("Holds python or npm")
    kind: str
    # log.debug("Holds the package's name")
    name: str
    # log.debug("Holds its version")
    version: str
    # log.debug("Holds the licence it declares")
    licence: str
    # log.debug("Holds the verdict, until judged the one that asks for a review")
    verdict: str = REVIEW


# log.debug("Defines how a declared licence is written as an SPDX name")
def spdx(text: str | None = None) -> str:
    """Writes a declared licence as its SPDX name, where it has one.

    Args:
        text: What the package declares; None when it declares nothing.

    Returns:
        The SPDX name or expression, or UNKNOWN for nothing.
    """
    # log.debug("Tidies the spacing, and keeps the last part of a classifier")
    tidy = " ".join((text or "").split()).rsplit(PART, 1)[-1]
    # log.debug("Cuts a name off where a bracket or a comma starts a note")
    short = NOTE_RE.split(tidy, maxsplit=1)[0].casefold()
    # log.debug("Returns the SPDX name the text or its start stands for, or the text")
    return ALIASES.get(tidy.casefold()) or ALIASES.get(short) or tidy or UNKNOWN


# log.debug("Defines whether a licence needs no review")
def permitted(licence: str = UNKNOWN) -> bool:
    """Says whether a licence, or an SPDX expression, is on the list.

    Args:
        licence: An SPDX name or expression.

    Returns:
        True when one of its choices is made only of permitted names; a
        licence with an exception is judged by the licence. An
        expression with brackets passes only when every name in it does.
    """
    # log.debug("Asks every name to be permitted when the expression has brackets")
    if "(" in licence:
        # log.debug("Finds every name in it")
        names = [n for n in NAME_RE.findall(licence) if n.casefold() not in WORDS]
        # log.debug("Returns whether all of them are permitted")
        return bool(names) and all(n.casefold() in PERMITTED for n in names)
    # log.debug("Returns whether any choice is made only of permitted licences")
    return any(
        all(
            WITH_RE.split(part)[0].strip().casefold() in PERMITTED for part in AND_RE.split(choice)
        )
        for choice in OR_RE.split(licence)
    )


# log.debug("Defines the licence a Python package declares")
def declared(meta: metadata.PackageMetadata | None = None) -> str:
    """Reads the licence from a Python package's own metadata.

    Args:
        meta: The package's metadata; None reads as nothing declared.

    Returns:
        Its licence expression; failing that its License field, when
        that names a licence and is not the licence's text or a
        placeholder such as UNKNOWN; failing that its licence
        classifiers, all of which must then be permitted.
    """
    # log.debug("Declares nothing when there is no metadata")
    if meta is None:
        # log.debug("Returns unknown")
        return UNKNOWN
    # log.debug("Reads the licence expression and the older License field")
    expression, field = meta.get("License-Expression"), (meta.get("License") or "").strip()
    # log.debug("Prefers the expression")
    if expression:
        # log.debug("Returns the expression")
        return spdx(expression)
    # log.debug("Takes the field when it is one short line that names a licence")
    if (
        field.casefold() not in PLACEHOLDERS
        and 0 < len(field) <= NAME_LENGTH
        and "\n" not in field
    ):
        # log.debug("Returns the field's SPDX name")
        return spdx(field)
    # log.debug("Reads the last part of each licence classifier")
    names = {
        spdx(c.rsplit(PART, 1)[-1])
        for c in meta.get_all("Classifier") or []
        if c.startswith(CLASSIFIER)
    }
    # log.debug("Returns the classifiers' licences together, or unknown")
    return " AND ".join(sorted(names)) or UNKNOWN


# log.debug("Defines the list of Python packages installed")
def python_packages() -> list[Package]:
    """Lists every package installed for the running interpreter.

    Returns:
        Each package once, with the licence it declares, in order.
    """
    # log.debug("Returns each installed package once, sorted")
    return sorted(
        {
            Package(FROM_PYTHON, d.metadata["Name"], d.version, declared(d.metadata))
            for d in metadata.distributions()
        }
    )


# log.debug("Defines the list of npm packages a lockfile names")
def npm_packages(lock: Path | None = None) -> list[Package]:
    """Lists every package an npm lockfile names, with its licence.

    Args:
        lock: The package-lock.json; no packages when None.

    Returns:
        Each locked package once, in order; the project itself left out.
    """
    # log.debug("Lists nothing without a lockfile")
    if lock is None:
        # log.debug("Returns no packages")
        return []
    # log.debug("Reads the lockfile's packages, each under its install path")
    entries = json.loads(lock.read_text(encoding=ENCODING)).get("packages", {})
    # log.debug("Returns each installed package once, sorted, named by its last folder")
    return sorted(
        {
            Package(
                FROM_NPM,
                where.rsplit(NODE, 1)[-1],
                str(entry.get("version", "")),
                spdx(entry[KEY] if isinstance(entry.get(KEY), str) else None),
            )
            for where, entry in entries.items()
            if NODE in where
        }
    )


# log.debug("Defines how the reviewed and waiting packages are read")
def notes_in(path: Path | None = None) -> tuple[dict[str, str], dict[str, str]]:
    """Reads the packages a person has reviewed, and those waiting.

    Args:
        path: A TOML file with a [reviewed] and a [waiting] table, each
            of name = "reason"; both are empty when None or not there.

    Returns:
        The reviewed packages, then the waiting ones: each a name in
        lower case and its reason.
    """
    # log.debug("Reads nothing without a file")
    if path is None or not path.is_file():
        # log.debug("Returns two empty tables")
        return {}, {}
    # log.debug("Reads the file")
    data = tomllib.loads(path.read_text(encoding=ENCODING))
    # log.debug("Puts each table's names in lower case with their reasons")
    reviewed, waiting = (
        {str(name).casefold(): str(why) for name, why in data.get(table, {}).items()}
        for table in TABLES
    )
    # log.debug("Returns the two tables")
    return reviewed, waiting


# log.debug("Defines the verdict on one package")
def verdict_on(
    package: Package | None = None,
    reviewed: dict[str, str] | None = None,
    waiting: dict[str, str] | None = None,
) -> str:
    """Decides one package's verdict.

    Args:
        package: The package; None needs a review.
        reviewed: The packages a person has decided on.
        waiting: The packages found and not yet decided on.

    Returns:
        allowed, reviewed, waiting for review, or needs review.
    """
    # log.debug("Asks for a review when there is no package")
    if package is None:
        # log.debug("Returns the verdict that fails")
        return REVIEW
    # log.debug("Allows a permitted licence")
    if permitted(package.licence):
        # log.debug("Returns allowed")
        return ALLOWED
    # log.debug("Takes the package's name in lower case")
    name = package.name.casefold()
    # log.debug("Returns reviewed, waiting, or the verdict that fails")
    return REVIEWED if name in (reviewed or {}) else WAITING if name in (waiting or {}) else REVIEW


# log.debug("Defines the report printed for a run")
def report(
    packages: list[Package] | None = None,
    reviewed: dict[str, str] | None = None,
    waiting: dict[str, str] | None = None,
) -> list[str]:
    """Writes what was listed and every package not simply allowed.

    Args:
        packages: The judged packages; none when None.
        reviewed: The packages a person has decided on, with reasons.
        waiting: The packages not yet decided on, with reasons.

    Returns:
        The report's lines: the coverage, a count for each licence,
        one line for each package reviewed, waiting or needing a
        review, and one for each note whose package is gone.
    """
    # log.debug("Takes empty lists when nothing is given")
    listed, notes = packages or [], (reviewed or {}) | (waiting or {})
    # log.debug("Counts the packages of each kind")
    kinds = Counter(p.kind for p in listed)
    # log.debug("Opens with what was covered")
    lines = [
        f"licences: {kinds[FROM_PYTHON]} Python package(s) installed here and "
        f"{kinds[FROM_NPM]} npm package(s) locked, each by the licence it declares"
    ]
    # log.debug("Adds a count for each licence, the most common first")
    lines += [f"  {n:>4}  {name}" for name, n in Counter(p.licence for p in listed).most_common()]
    # log.debug("Adds each package that is reviewed or waiting, with its reason")
    lines += [
        f"{p.verdict}: {p.kind} {p.name} {p.version}: {p.licence} ({notes[p.name.casefold()]})"
        for p in listed
        if p.verdict in (REVIEWED, WAITING)
    ]
    # log.debug("Adds each package that needs a review")
    lines += [
        f"{REVIEW}: {p.kind} {p.name} {p.version}: {p.licence}"
        for p in listed
        if p.verdict == REVIEW
    ]
    # log.debug("Finds the names still listed and not simply allowed")
    kept = {p.name.casefold() for p in listed if p.verdict != ALLOWED}
    # log.debug("Adds each note whose package is gone or is now allowed")
    lines += [f"no longer needed in the notes: {name}" for name in sorted(set(notes) - kept)]
    # log.debug("Returns the lines")
    return lines


# log.debug("Defines how the whole list is written out")
def write_csv(path: Path | None = None, packages: list[Package] | None = None) -> None:
    """Writes every package and its verdict as a CSV file.

    Args:
        path: The file to write; nothing is written when None.
        packages: The judged packages; none when None.
    """
    # log.debug("Writes nothing without a path")
    if path is None:
        # log.debug("Returns without writing")
        return
    # log.debug("Opens the file for writing")
    with path.open("w", encoding=ENCODING, newline="") as out:
        # log.debug("Writes the header row")
        writer = csv.writer(out)
        # log.debug("Names the columns")
        writer.writerow(COLUMNS)
        # log.debug("Writes one row for each package")
        writer.writerows((p.kind, p.name, p.version, p.licence, p.verdict) for p in packages or [])


# log.debug("Defines the options the command takes")
def add_arguments(parser: argparse.ArgumentParser | None = None) -> argparse.ArgumentParser:
    """Adds the command's options to a parser.

    Args:
        parser: The parser to add them to; a new one when None.

    Returns:
        The parser, with the options added.
    """
    # log.debug("Makes a parser when none is given")
    parser = parser or argparse.ArgumentParser(
        prog="licences", description="List every dependency's licence; fail on one unreviewed."
    )
    # log.debug("Adds each npm lockfile to read")
    parser.add_argument("--npm-lock", action="append", default=[], help="a package-lock.json")
    # log.debug("Adds the file of reviewed packages")
    parser.add_argument("--reviewed", default=None, help="a TOML file of reviewed packages")
    # log.debug("Adds where to write the whole list")
    parser.add_argument("--csv", default=None, help="write every package to this CSV file")
    # log.debug("Adds the switch that leaves the Python packages out")
    parser.add_argument("--no-python", action="store_true", help="read no installed packages")
    # log.debug("Returns the parser")
    return parser


# log.debug("Defines the command: list, judge, print, return the status")
def command(args: argparse.Namespace | None = None) -> int:
    """Lists and judges the dependencies and prints the report.

    Args:
        args: The parsed options; the defaults when None.

    Returns:
        0 when nothing needs a review, 1 when something does.
    """
    # log.debug("Takes the defaults when no options are given")
    args = args or add_arguments().parse_args([])
    # log.debug("Reads the reviewed and the waiting packages")
    reviewed, waiting = notes_in(Path(args.reviewed) if args.reviewed else None)
    # log.debug("Lists the Python packages unless asked not to")
    listed = [] if args.no_python else python_packages()
    # log.debug("Adds each lockfile's npm packages")
    for lock in args.npm_lock:
        # log.debug("Adds this lockfile's packages")
        listed += npm_packages(Path(lock))
    # log.debug("Judges every package")
    judged = [replace(p, verdict=verdict_on(p, reviewed, waiting)) for p in listed]
    # log.debug("Prints the report")
    print("\n".join(report(judged, reviewed, waiting)))
    # log.debug("Writes the whole list when asked")
    write_csv(Path(args.csv) if args.csv else None, judged)
    # log.debug("Returns failure when anything needs a review")
    return 1 if any(p.verdict == REVIEW for p in judged) else 0


# log.debug("Defines the script's entry point")
def main(argv: list[str] | None = None) -> int:
    """Runs the command on its own arguments.

    Args:
        argv: The command's arguments; the process's own when None.

    Returns:
        The command's exit status.
    """
    # log.debug("Returns the command's status on the parsed arguments")
    return command(add_arguments().parse_args(argv))


# log.debug("Runs main when the file is run as a script")
if __name__ == "__main__":
    # log.debug("Exits with main's status")
    sys.exit(main())
