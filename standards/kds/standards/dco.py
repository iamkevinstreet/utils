########################################################################
#                                                                      #
#                    standards/kds/standards/dco.py                    #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Checks that every commit a contributor offers is signed off under the
Developer Certificate of Origin: its message ends with a line
"Signed-off-by: Name <email>" that names the commit's author or its
committer. A sign-off is the contributor's own statement that they
have the right to submit the work under the project's licence; it
moves no ownership and proves nothing about title, and this check only
sees that the line is there. Merge commits are left out. This file
uses the standard library alone, so a workflow can run it as a script.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import argparse
import logging
import subprocess
import sys
from dataclasses import dataclass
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
# log.debug("Names the git program here, as this file runs alone, without the config")
GIT_PROGRAM = "git"
# log.debug("Names the commit a range ends at when none is given")
TIP = "HEAD"
# log.debug("Sets the mark between one commit's fields")
FIELD = "\x1f"
# log.debug("Sets the mark between one commit's sign-offs")
ITEM = "\x1e"
# log.debug("Sets the mark that ends each commit")
END = "\x1d"
# log.debug("Writes the three marks as git's format reads them")
GIT_MARKS = ("%x1f", "%x1e", "%x1d")
# log.debug("Asks git for each commit's sign-offs, apart from one another")
SIGNERS = f"%(trailers:key=Signed-off-by,valueonly,separator={GIT_MARKS[1]})"
# log.debug("Asks git for the hash, subject, author, committer and sign-offs, then the end")
FORMAT = GIT_MARKS[0].join(["%H", "%s", "%an <%ae>", "%cn <%ce>", SIGNERS]) + GIT_MARKS[2]
# log.debug("Sets how much of a hash a message shows")
SHORT = 7
# log.debug("Says what the command is for, in one line")
HELP = "check that each commit in a range is signed off"
# log.debug("Says how a contributor adds the line")
HOW = (
    "Add the line with `git commit --amend --signoff` for one commit, or "
    "`git rebase --signoff` for several, and push again."
)


########################################################################
#                                                                      #
#                            Sign-off check                            #
#                                                                      #
########################################################################
# log.debug("Defines one commit as the check reads it")
@dataclass(frozen=True)
class Commit:
    """One commit: who made it and who signed it off.

    Attributes:
        sha: The commit's hash.
        subject: The first line of its message.
        author: The author, as Name <email>.
        committer: The committer, as Name <email>.
        signers: Each Signed-off-by line's value, as Name <email>.
    """

    # log.debug("Holds the commit's hash")
    sha: str
    # log.debug("Holds the first line of the message")
    subject: str
    # log.debug("Holds the author")
    author: str
    # log.debug("Holds the committer")
    committer: str
    # log.debug("Holds who signed it off")
    signers: tuple[str, ...]


# log.debug("Defines how two identities are compared")
def same(one: str = "", other: str = "") -> bool:
    """Says whether two Name <email> values name the same identity.

    Args:
        one: The first identity.
        other: The second identity.

    Returns:
        True when they match, whatever the case or spacing.
    """
    # log.debug("Returns whether they match once case and spacing are set aside")
    return " ".join(one.split()).casefold() == " ".join(other.split()).casefold()


# log.debug("Defines whether a commit is signed off by who made it")
def signed(commit: Commit | None = None) -> bool:
    """Says whether a commit carries its maker's own sign-off.

    Args:
        commit: The commit; None reads as unsigned.

    Returns:
        True when a sign-off names the author or the committer.
    """
    # log.debug("Treats a missing commit as unsigned")
    if commit is None:
        # log.debug("Returns unsigned")
        return False
    # log.debug("Returns whether any sign-off names the author or the committer")
    return any(
        same(signer, commit.author) or same(signer, commit.committer) for signer in commit.signers
    )


# log.debug("Defines how git's output becomes commits")
def parse(output: str = "") -> list[Commit]:
    """Reads the commits git printed in this module's format.

    Args:
        output: What git log printed.

    Returns:
        The commits, in git's order.
    """
    # log.debug("Starts with no commits")
    commits: list[Commit] = []
    # log.debug("Reads each record that is not empty")
    for record in filter(None, (r.strip("\n") for r in output.split(END))):
        # log.debug("Splits the record into its five fields")
        sha, subject, author, committer, trailers = record.split(FIELD)
        # log.debug("Keeps each sign-off that is not empty")
        signers = tuple(s.strip() for s in trailers.split(ITEM) if s.strip())
        # log.debug("Adds the commit")
        commits.append(Commit(sha, subject, author, committer, signers))
    # log.debug("Returns the commits")
    return commits


# log.debug("Defines how a range's commits are read from a repository")
def commits_in(root: Path | None = None, span: str = TIP) -> list[Commit]:
    """Reads every commit in a range that is not a merge.

    Args:
        root: The repository; the current folder when None.
        span: The range, as git writes it: BASE..HEAD.

    Returns:
        The commits, newest first.

    Raises:
        subprocess.CalledProcessError: When git cannot read the range.
    """
    # log.debug("Asks git for the range's commits, merges left out")
    result = subprocess.run(  # noqa: S603 - fixed arguments, no shell
        [GIT_PROGRAM, "log", "--no-merges", f"--format={FORMAT}", span, "--"],
        cwd=root or Path.cwd(),
        capture_output=True,
        text=True,
        check=True,
    )
    # log.debug("Returns the commits it printed")
    return parse(result.stdout)


# log.debug("Defines the report on a list of commits")
def report(commits: list[Commit] | None = None) -> list[str]:
    """Lists the commits that lack a matching sign-off.

    Args:
        commits: The commits to check; none when None.

    Returns:
        One line for each commit not signed off by who made it.
    """
    # log.debug("Returns a line for each unsigned commit")
    return [
        f"{c.sha[:SHORT]} {c.subject}: no Signed-off-by line names its author, {c.author}"
        for c in commits or []
        if not signed(c)
    ]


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
        prog="dco", description="Check that each commit in a range is signed off."
    )
    # log.debug("Adds the range of commits to check")
    parser.add_argument("--range", dest="span", required=True, help="the commits, as BASE..HEAD")
    # log.debug("Returns the parser")
    return parser


# log.debug("Defines the command: print the report, return its status")
def run(span: str = TIP, root: Path | None = None) -> int:
    """Checks a range and prints what it finds.

    Args:
        span: The range, as git writes it: BASE..HEAD.
        root: The repository; the current folder when None.

    Returns:
        0 when every commit is signed off, 1 when any is not.
    """
    # log.debug("Reads the range's commits")
    commits = commits_in(root, span)
    # log.debug("Lists the ones not signed off")
    missing = report(commits)
    # log.debug("Prints each one, then how to add the line")
    if missing:
        # log.debug("Prints the unsigned commits and the remedy")
        print("\n".join([*missing, HOW]))
        # log.debug("Returns failure")
        return 1
    # log.debug("Prints the count checked")
    print(f"dco: {len(commits)} commit(s) checked, each signed off by who made it")
    # log.debug("Returns success")
    return 0


# log.debug("Defines the command on options already parsed")
def command(args: argparse.Namespace | None = None) -> int:
    """Runs the command on parsed options.

    Args:
        args: The parsed options; None checks the last commit alone.

    Returns:
        The command's exit status.
    """
    # log.debug("Returns the status for the range asked for")
    return run(args.span if args else f"{TIP}~1..{TIP}")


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
