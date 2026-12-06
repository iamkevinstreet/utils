########################################################################
#                                                                      #
#                  standards/tests/test_workflows.py                   #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Tests the workflow hours rule: a job needs a timeout and, as its first
step after any checkout, the permitted-hours check asking for at least
that timeout; a job that calls another workflow, a job marked exempt
and a file that is not a workflow are left alone.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import logging

# Local
from kds.standards import workflows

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
# log.debug("Names a workflow file")
PATH = ".github/workflows/ci.yml"
# log.debug("Sets the lines every sample workflow opens with")
HEAD = "name: ci\non:\n  push:\njobs:\n"
# log.debug("Sets a job in order: timeout, checkout, then the check for the same minutes")
GOOD = (
    "  checks:\n"
    "    runs-on: ubuntu-latest\n"
    "    timeout-minutes: 15\n"
    "    steps:\n"
    "      - uses: actions/checkout@0123456789abcdef0123456789abcdef01234567  # v7\n"
    "      - uses: iamkevinstreet/utils/hours@0123456  # v0.9.0\n"
    "        with:\n"
    "          minutes: 15\n"
    "      - run: make check\n"
)
# log.debug("Sets the same job with the check run as a command")
AS_COMMAND = GOOD.replace(
    "      - uses: iamkevinstreet/utils/hours@0123456  # v0.9.0\n"
    "        with:\n"
    "          minutes: 15\n",
    "      - run: node scripts/hours.mjs --minutes 15\n",
)


########################################################################
#                                                                      #
#                         Workflow hours rule                          #
#                                                                      #
########################################################################
# log.debug("Defines how a test reads the rule's findings")
def problems(body: str = GOOD, path: str = PATH) -> list[tuple[int, str]]:
    """Checks a workflow made of the usual opening and the given jobs.

    Args:
        body: The jobs' text.
        path: The file's path.

    Returns:
        Each finding's line and message.
    """
    # log.debug("Returns the line and message of each finding")
    return [(f.line, f.message) for f in workflows.check_hours(path, HEAD + body)]


# log.debug("Defines the test: a job in order has no finding")
def test_a_job_that_checks_first_has_no_finding() -> None:
    """A timeout, then the check for the same minutes, is in order."""
    # log.debug("Checks the job in order")
    assert problems() == []
    # log.debug("Checks the same job with the check run as a command")
    assert problems(AS_COMMAND) == []


# log.debug("Defines the test: a job without a timeout is a finding")
def test_a_job_without_a_timeout_is_a_finding() -> None:
    """Nothing stops a job with no timeout running into the window."""
    # log.debug("Checks the job with its timeout taken out")
    assert problems(GOOD.replace("    timeout-minutes: 15\n", "")) == [
        (5, f"checks: {workflows.NO_TIMEOUT}")
    ]


# log.debug("Defines the test: work before the check is a finding")
def test_a_step_before_the_check_is_a_finding() -> None:
    """Only a checkout may come before the check."""
    # log.debug("Puts an install step in front of the check")
    late = GOOD.replace(
        "      - uses: iamkevinstreet", "      - run: make install\n      - uses: iamkevinstreet"
    )
    # log.debug("Checks the job is told to check first")
    assert problems(late) == [(5, f"checks: {workflows.NO_CHECK}")]
    # log.debug("Checks a job with no check at all is told the same")
    assert problems("  build:\n    timeout-minutes: 5\n    steps:\n      - run: make\n") == [
        (5, f"build: {workflows.NO_CHECK}")
    ]


# log.debug("Defines the test: a check for too few minutes is a finding")
def test_a_check_for_fewer_minutes_than_the_timeout_is_a_finding() -> None:
    """The check must cover the whole time the job may take."""
    # log.debug("Checks a 15-minute job whose check asks for 10")
    assert problems(GOOD.replace("minutes: 15\n      - run", "minutes: 10\n      - run")) == [
        (5, f"checks: {workflows.TOO_FEW}")
    ]
    # log.debug("Checks a check that asks for more than the timeout is in order")
    assert problems(GOOD.replace("minutes: 15\n      - run", 'minutes: "45"\n      - run')) == []


# log.debug("Defines the test: calls, exempt jobs and other files are left alone")
def test_calls_exempt_jobs_and_other_files_are_left_alone() -> None:
    """A called workflow checks its own jobs; an exempt job says why."""
    # log.debug("Sets a job that calls another workflow, and an exempt scan")
    body = (
        "  check:\n"
        "    uses: ./.github/workflows/ci.yml\n"
        "  analyze:  # hours: exempt, a security scan\n"
        "    timeout-minutes: 20\n"
        "    steps:\n"
        "      - run: scan\n"
    )
    # log.debug("Checks neither is a finding")
    assert problems(body) == []
    # log.debug("Checks a file outside the workflows folder is not read")
    assert problems("  build:\n    steps:\n      - run: make\n", "docs/ci.yml") == []


# log.debug("Defines the test: each job is judged alone, on its own line")
def test_each_job_is_judged_alone() -> None:
    """A job in order does not cover for the one after it."""
    # log.debug("Checks a good job followed by one with no check")
    assert problems(
        GOOD + "  deploy:\n    timeout-minutes: 5\n    steps:\n      - run: ship\n"
    ) == [(14, f"deploy: {workflows.NO_CHECK}")]
