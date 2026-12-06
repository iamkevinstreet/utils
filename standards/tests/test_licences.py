########################################################################
#                                                                      #
#                   standards/tests/test_licences.py                   #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Tests the licence listing: names packages write in full become SPDX
names; an expression passes on a permitted choice; a Python package's
licence is read from its expression, its field or its classifiers; an
npm lockfile gives every package but the project; and a package off
the list fails until a person reviews it or marks it as waiting.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import json
import logging
from email.message import Message
from importlib import metadata
from pathlib import Path
from typing import cast

# Third-party
import pytest

# Local
from kds.standards import licences
from kds.standards.licences import Package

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
# log.debug("Sets a lockfile: the project, two packages, one nested, one with no licence")
LOCK = {
    "packages": {
        "": {"name": "app", "version": "1.0.0", "license": "Apache-2.0"},
        "node_modules/left": {"version": "1.2.3", "license": "MIT"},
        "node_modules/left/node_modules/@scope/right": {"version": "2.0.0", "license": "GPL-3.0"},
        "node_modules/bare": {"version": "0.1.0"},
    }
}
# log.debug("Sets a notes file: one package decided on, one still waiting")
NOTES = (
    '[reviewed]\n"@scope/right" = "a build tool, not shipped"\n\n[waiting]\nbare = "found Dec 6"\n'
)


########################################################################
#                                                                      #
#                           Licence listing                            #
#                                                                      #
########################################################################
# log.debug("Defines how a test makes a Python package's metadata")
def meta(**fields: str | list[str]) -> metadata.PackageMetadata:
    """Builds package metadata from field names and values.

    Args:
        **fields: Each field, with underscores for hyphens; a list
            gives the field more than once.

    Returns:
        The metadata.
    """
    # log.debug("Starts an empty message")
    message = Message()
    # log.debug("Adds each field, once for each of its values")
    for name, value in fields.items():
        # log.debug("Adds each value under the field's name")
        for one in [value] if isinstance(value, str) else value:
            # log.debug("Adds this value")
            message[name.replace("_", "-")] = one
    # log.debug("Returns the message as package metadata")
    return cast(metadata.PackageMetadata, message)


# log.debug("Defines the test: full names become SPDX names")
def test_names_written_in_full_become_spdx_names() -> None:
    """A classifier's last part, a name with a note, and nothing."""
    # log.debug("Checks an alias, a classifier, a name with a note, an SPDX name, nothing")
    assert [
        licences.spdx("MIT  License"),
        licences.spdx("License :: OSI Approved :: MIT License"),
        licences.spdx("BSD license (see license.txt for details), Copyright (c) 2000"),
        licences.spdx("Apache-2.0 OR MIT"),
        licences.spdx(None),
    ] == ["MIT", "MIT", "BSD", "Apache-2.0 OR MIT", "UNKNOWN"]


# log.debug("Defines the test: which expressions pass")
def test_an_expression_passes_on_a_permitted_choice() -> None:
    """OR needs one side, AND both, and brackets every name."""
    # log.debug("Checks a name, a choice, a pair, an exception and a bracketed expression")
    assert [
        licences.permitted("mit"),
        licences.permitted("GPL-3.0-only OR MIT"),
        licences.permitted("MIT AND GPL-3.0-only"),
        licences.permitted("Apache-2.0 WITH LLVM-exception"),
        licences.permitted("MPL-2.0 AND (Apache-2.0 OR MIT)"),
        licences.permitted("MIT AND (Apache-2.0 OR GPL-3.0-only)"),
        licences.permitted("UNKNOWN"),
    ] == [True, True, False, True, True, False, False]


# log.debug("Defines the test: where a Python package's licence is read from")
def test_a_python_licence_comes_from_expression_field_or_classifiers() -> None:
    """The expression first; a long field is licence text, skipped."""
    # log.debug("Checks the expression wins over the field")
    assert licences.declared(meta(License_Expression="MIT", License="BSD License")) == "MIT"
    # log.debug("Checks a short field is read")
    assert licences.declared(meta(License="Apache Software License")) == "Apache-2.0"
    # log.debug("Checks a field of licence text gives way to the classifiers")
    assert (
        licences.declared(
            meta(
                License="Permission is hereby granted, free of charge...\n" * 5,
                Classifier=["License :: OSI Approved :: MIT License", "Topic :: Software"],
            )
        )
        == "MIT"
    )
    # log.debug("Checks a field that names no licence gives way to the classifiers too")
    assert (
        licences.declared(
            meta(License="UNKNOWN", Classifier=["License :: OSI Approved :: ISC License (ISCL)"])
        )
        == "ISC"
    )
    # log.debug("Checks nothing declared, and no metadata, are unknown")
    assert [licences.declared(meta(Name="x")), licences.declared(None)] == ["UNKNOWN"] * 2


# log.debug("Defines the test: what a lockfile gives")
def test_a_lockfile_gives_every_package_but_the_project(tmp_path: Path) -> None:
    """Nested packages keep their names; no licence reads as unknown.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Writes the lockfile")
    (tmp_path / "package-lock.json").write_text(json.dumps(LOCK), encoding="utf-8")
    # log.debug("Checks the three packages, sorted, the project left out")
    assert licences.npm_packages(tmp_path / "package-lock.json") == [
        Package("npm", "@scope/right", "2.0.0", "GPL-3.0"),
        Package("npm", "bare", "0.1.0", "UNKNOWN"),
        Package("npm", "left", "1.2.3", "MIT"),
    ]
    # log.debug("Checks no lockfile gives no packages")
    assert licences.npm_packages(None) == []


# log.debug("Defines the test: the command's verdicts, report and file")
def test_the_command_fails_until_a_package_is_reviewed_or_waiting(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Off the list fails; reviewed or waiting passes, and says why.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
        capsys: Pytest's capture of what the command prints.
    """
    # log.debug("Writes the lockfile and the notes")
    (tmp_path / "lock.json").write_text(json.dumps(LOCK), encoding="utf-8")
    # log.debug("Writes the notes beside it")
    (tmp_path / "notes.toml").write_text(NOTES + 'gone = "left the lockfile"\n', encoding="utf-8")
    # log.debug("Sets the options every run here shares")
    base = ["--no-python", "--npm-lock", str(tmp_path / "lock.json")]
    # log.debug("Checks the run with no notes fails, and names both packages")
    assert licences.main(base) == 1
    # log.debug("Checks both are asked about")
    assert capsys.readouterr().out.count("needs review: npm") == 2
    # log.debug("Checks the run with the notes passes, and writes the list")
    assert (
        licences.main(
            [*base, "--reviewed", str(tmp_path / "notes.toml"), "--csv", str(tmp_path / "all.csv")]
        )
        == 0
    )
    # log.debug("Reads what it printed")
    printed = capsys.readouterr().out
    # log.debug("Checks each note's reason is printed with its verdict")
    assert "reviewed: npm @scope/right 2.0.0: GPL-3.0 (a build tool, not shipped)" in printed
    # log.debug("Checks the waiting package and the note with no package")
    assert "waiting for review: npm bare 0.1.0: UNKNOWN (found Dec 6)" in printed
    # log.debug("Checks the stale note is pointed out")
    assert printed.strip().endswith("no longer needed in the notes: gone")
    # log.debug("Checks the file lists all three packages under its header")
    assert (tmp_path / "all.csv").read_text(encoding="utf-8").splitlines() == [
        "kind,name,version,licence,verdict",
        "npm,@scope/right,2.0.0,GPL-3.0,reviewed",
        "npm,bare,0.1.0,UNKNOWN,waiting for review",
        "npm,left,1.2.3,MIT,allowed",
    ]


# log.debug("Defines the test: this environment's own packages are read")
def test_the_installed_packages_are_listed_with_their_licences() -> None:
    """The test runner is installed here, and declares MIT."""
    # log.debug("Finds pytest among the installed packages")
    found = [p for p in licences.python_packages() if p.name.casefold() == "pytest"]
    # log.debug("Checks it is listed once, as a Python package under MIT")
    assert [(p.kind, p.licence) for p in found] == [("python", "MIT")]
