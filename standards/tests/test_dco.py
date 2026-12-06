########################################################################
#                                                                      #
#                     standards/tests/test_dco.py                      #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Tests the sign-off check: a commit passes when a Signed-off-by line
names its author or its committer, whatever the case; a commit with no
line, or with someone else's, is reported; and in a real repository
the command reads a range, leaves merges out and returns its status.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path

# Third-party
import pytest

# Local
from kds.standards import dco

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
# log.debug("Names a contributor")
PAT = "Pat Doe <pat@example.com>"
# log.debug("Names someone else")
SAM = "Sam Roe <sam@example.com>"


########################################################################
#                                                                      #
#                            Sign-off check                            #
#                                                                      #
########################################################################
# log.debug("Defines how a test makes a commit record")
def made(author: str = PAT, committer: str = PAT, *signers: str) -> dco.Commit:
    """Builds a commit as the check reads one.

    Args:
        author: The author, as Name <email>.
        committer: The committer, as Name <email>.
        *signers: Each sign-off, as Name <email>.

    Returns:
        The commit.
    """
    # log.debug("Returns the commit with a fixed hash and subject")
    return dco.Commit("0123456789abcdef", "Fix the date", author, committer, signers)


# log.debug("Defines how a test runs git in a folder")
def git(root: Path | None = None, *args: str) -> None:
    """Runs git as Pat, without signing, in a folder.

    Args:
        root: The repository's folder; the current one when None.
        *args: The git command and its arguments.
    """
    # log.debug("Names who makes the commits")
    env = os.environ | {
        "GIT_AUTHOR_NAME": "Pat Doe",
        "GIT_COMMITTER_NAME": "Pat Doe",
        "GIT_AUTHOR_EMAIL": "pat@example.com",
        "GIT_COMMITTER_EMAIL": "pat@example.com",
    }
    # log.debug("Runs git with signing off, so no key is needed")
    subprocess.run(  # noqa: S603 - fixed arguments, no shell
        ["git", "-c", "commit.gpgsign=false", *args],  # noqa: S607 - git from PATH
        cwd=root,
        check=True,
        env=env,
        capture_output=True,
    )


# log.debug("Defines the test: the author's own sign-off passes")
def test_a_sign_off_by_the_author_or_the_committer_passes() -> None:
    """Either name will do, and case and spacing do not matter."""
    # log.debug("Checks the author's sign-off, in another case")
    assert dco.signed(made(PAT, SAM, "pat doe  <PAT@example.com>"))
    # log.debug("Checks the committer's sign-off")
    assert dco.signed(made(PAT, SAM, SAM))


# log.debug("Defines the test: no sign-off, or another person's, is reported")
def test_a_commit_without_its_makers_sign_off_is_reported() -> None:
    """No line at all, or a line naming someone else, does not pass."""
    # log.debug("Checks a commit with no sign-off, one with a stranger's, and none at all")
    assert [dco.signed(made()), dco.signed(made(PAT, PAT, SAM)), dco.signed(None)] == [
        False,
        False,
        False,
    ]
    # log.debug("Checks the report names the commit and its author")
    assert dco.report([made(), made(PAT, PAT, PAT)]) == [
        f"0123456 Fix the date: no Signed-off-by line names its author, {PAT}"
    ]


# log.debug("Defines the test: git's output is read into commits")
def test_git_output_is_read_into_commits() -> None:
    """Fields, several sign-offs and the end mark are all read."""
    # log.debug("Writes two records as git prints them")
    output = (
        dco.FIELD.join(["a" * 40, "One", PAT, PAT, f"{PAT}{dco.ITEM}{SAM}"])
        + dco.END
        + "\n"
        + dco.FIELD.join(["b" * 40, "Two", SAM, PAT, ""])
        + dco.END
        + "\n"
    )
    # log.debug("Reads them")
    first, second = dco.parse(output)
    # log.debug("Checks both sign-offs of the first, and none on the second")
    assert (first.signers, second.signers, second.author) == ((PAT, SAM), (), SAM)


# log.debug("Defines the test: the command on a real repository")
def test_the_command_reads_a_range_and_leaves_merges_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Signed commits pass; an unsigned one fails; a merge is not asked.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
        capsys: Pytest's capture of what the command prints.
    """
    # log.debug("Starts a repository with one commit on main")
    git(tmp_path, "init", "-q", "-b", "main")
    # log.debug("Makes the base commit")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "base")
    # log.debug("Branches, and makes one signed commit there")
    git(tmp_path, "checkout", "-q", "-b", "work")
    # log.debug("Signs the commit off as its author")
    git(tmp_path, "commit", "-q", "--allow-empty", "--signoff", "-m", "signed")
    # log.debug("Moves main on, then merges it into the branch without a sign-off")
    git(tmp_path, "checkout", "-q", "main")
    # log.debug("Makes main's own commit")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "main moves")
    # log.debug("Returns to the branch")
    git(tmp_path, "checkout", "-q", "work")
    # log.debug("Merges main in, as a merge commit")
    git(tmp_path, "merge", "-q", "--no-ff", "-m", "merge main", "main")
    # log.debug("Checks the branch's own commits pass, the merge left out")
    assert dco.run("main..work", tmp_path) == 0
    # log.debug("Checks it says one commit was checked")
    assert capsys.readouterr().out.startswith("dco: 1 commit(s) checked")
    # log.debug("Adds a commit with no sign-off")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "unsigned")
    # log.debug("Checks the command now fails")
    assert dco.run("main..work", tmp_path) == 1
    # log.debug("Reads what it printed")
    printed = capsys.readouterr().out
    # log.debug("Checks it names the unsigned commit and says how to sign")
    assert "unsigned: no Signed-off-by line names its author, Pat Doe" in printed
    # log.debug("Checks the remedy is the last thing printed")
    assert printed.strip().endswith("and push again.")
