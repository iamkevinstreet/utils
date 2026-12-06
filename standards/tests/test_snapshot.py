########################################################################
#                                                                      #
#                   standards/tests/test_snapshot.py                   #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Tests a repository that begins with a release snapshot: the dates of
the files that first commit brought stand as their headers write them;
a file changed or added later follows git; a written date after the
snapshot does not stand; a first commit that is no snapshot changes
nothing; and the check and the stamp agree on all of it.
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

# Local
from kds.standards import cli, parsing, stamp
from kds.standards.gitdates import read_history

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
# log.debug("Sets the day the snapshot is committed")
SNAPSHOT_DAY = "2026-12-06"
# log.debug("Sets the day a later commit is made")
LATER_DAY = "2026-12-08"
# log.debug("Sets the dates a file written before the snapshot carries in its header")
WRITTEN = ("2026-10-14", "2026-11-03")
# log.debug("Sets the subject of a release snapshot")
SUBJECT = "Release snapshot of sample as of Dec 6, 2026"
# log.debug("Names the file the snapshot brings")
OLD = "old.py"
# log.debug("Names a file added after the snapshot")
NEW = "new.py"


########################################################################
#                                                                      #
#                            Snapshot tests                            #
#                                                                      #
########################################################################
# log.debug("Defines how a test writes a file with a header")
def _source(path: str = OLD, created: str = WRITTEN[0], modified: str = WRITTEN[1]) -> str:
    """Returns a Python file with the standard header and those dates.

    Args:
        path: The file's path, for the box.
        created: Its Created on date.
        modified: Its Last modified on date.

    Returns:
        The file's text.
    """
    # log.debug("Draws the box and the doc block, then one section the standard asks for")
    return "\n".join(
        [
            "#" * 72,
            "#" + " " * 70 + "#",
            "#" + path.center(70) + "#",
            "#" + " " * 70 + "#",
            "#" * 72,
            '"""',
            "Author:            Kevin Street",
            f"Created on:        {created}",
            f"Last modified on:  {modified}",
            "",
            "Holds nothing, for a test.",
            '"""',
            "",
        ]
    )


# log.debug("Defines how a test commits everything on a day")
def _commit(root: Path | None = None, day: str = SNAPSHOT_DAY, subject: str = SUBJECT) -> None:
    """Commits every change in root on a day, under a subject.

    Args:
        root: The repository; the current folder when None.
        day: The day the commit is dated.
        subject: The commit's subject.
    """
    # log.debug("Dates the commit and names who made it")
    env = os.environ | {
        "GIT_AUTHOR_DATE": f"{day}T12:00:00Z",
        "GIT_COMMITTER_DATE": f"{day}T12:00:00Z",
        "GIT_AUTHOR_NAME": "t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    # log.debug("Stages every change")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)  # noqa: S607 - git from PATH
    # log.debug("Commits it without signing")
    subprocess.run(  # noqa: S603 - fixed arguments, no shell
        ["git", "-c", "commit.gpgsign=false", "commit", "-qm", subject],  # noqa: S607
        cwd=root,
        check=True,
        env=env,
    )


# log.debug("Defines a repository that begins with one file")
def _begun(root: Path | None = None, subject: str = SUBJECT) -> Path:
    """Starts a repository whose first commit brings OLD.

    Args:
        root: The folder to make the repository in; the current one
            when None.
        subject: The first commit's subject.

    Returns:
        The repository's folder.
    """
    # log.debug("Takes the folder, or the current one")
    root = root or Path.cwd()
    # log.debug("Starts the repository")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)  # noqa: S607 - git from PATH
    # log.debug("Writes the file with the dates it had before")
    (root / OLD).write_text(_source(), encoding="utf-8")
    # log.debug("Makes the first commit")
    _commit(root, SNAPSHOT_DAY, subject)
    # log.debug("Returns the repository")
    return root


# log.debug("Defines the test: dates from before a snapshot stand")
def test_dates_a_release_snapshot_brought_stand_as_written(tmp_path: Path) -> None:
    """The header's own dates pass, and the stamp leaves them alone.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Begins a repository with a release snapshot")
    history = read_history(_begun(tmp_path))
    # log.debug("Checks the snapshot is found, and both written dates stand")
    assert (
        history.snapshot,
        history.created_on(OLD, WRITTEN[0]),
        history.modified_on(OLD, WRITTEN[1]),
    ) == (SNAPSHOT_DAY, *WRITTEN)
    # log.debug("Checks the header passes the check as it is")
    assert [f for f in cli.check_file(tmp_path, OLD, history) if f.rule == parsing.RULE] == []
    # log.debug("Checks the stamp changes nothing in it")
    assert stamp.refresh(tmp_path, OLD, history) is False


# log.debug("Defines the test: after the snapshot, dates follow git")
def test_a_file_changed_or_added_after_the_snapshot_follows_git(tmp_path: Path) -> None:
    """A later change dates Last modified; a later file is new.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Begins with a snapshot, then changes the old file and adds a new one")
    (_begun(tmp_path) / OLD).write_text(_source() + "X = 1\n", encoding="utf-8")
    # log.debug("Writes the new file, dated the later day")
    (tmp_path / NEW).write_text(_source(NEW, LATER_DAY, LATER_DAY), encoding="utf-8")
    # log.debug("Commits both on the later day")
    _commit(tmp_path, LATER_DAY, "Change one file and add another")
    # log.debug("Reads the history")
    history = read_history(tmp_path)
    # log.debug("Checks the old file keeps its created date and takes the later change")
    assert (history.created_on(OLD, WRITTEN[0]), history.modified_on(OLD, WRITTEN[1])) == (
        WRITTEN[0],
        LATER_DAY,
    )
    # log.debug("Checks the new file's dates are the later commit's, whatever is written")
    assert (history.created_on(NEW, WRITTEN[0]), history.modified_on(NEW, WRITTEN[1])) == (
        LATER_DAY,
        LATER_DAY,
    )


# log.debug("Defines the test: what does not stand")
def test_a_date_after_the_snapshot_or_no_snapshot_falls_back_to_git(tmp_path: Path) -> None:
    """A written date must be real and not after the snapshot's.

    Args:
        tmp_path: A temporary folder pytest makes for this test.
    """
    # log.debug("Names a folder for each of two repositories")
    first, second = tmp_path / "a", tmp_path / "b"
    # log.debug("Makes the first folder")
    first.mkdir()
    # log.debug("Makes the second folder")
    second.mkdir()
    # log.debug("Begins the first repository with a release snapshot")
    history = read_history(_begun(first))
    # log.debug("Checks a later date, and no date, give way to the snapshot's own")
    assert [history.created_on(OLD, LATER_DAY), history.created_on(OLD, "soon")] == [
        SNAPSHOT_DAY,
        SNAPSHOT_DAY,
    ]
    # log.debug("Begins the second with a first commit that is no snapshot")
    plain = read_history(_begun(second, "First commit"))
    # log.debug("Checks it has no snapshot, and the written dates give way to git's")
    assert (
        plain.snapshot,
        plain.created_on(OLD, WRITTEN[0]),
        plain.modified_on(OLD, WRITTEN[1]),
    ) == ("", SNAPSHOT_DAY, SNAPSHOT_DAY)
