########################################################################
#                                                                      #
#                 standards/kds/standards/workflows.py                 #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Checks that every job in a GitHub workflow keeps to the permitted
hours. A job must set its timeout, and its first step, after any
checkout, must be the permitted-hours check, asking for at least that
timeout: the check refuses a start the window would catch, and the
timeout stops a job that overruns. A job that only calls another
workflow is left to that workflow's own jobs, and a job marked
"# hours: exempt" with its reason, such as a security scan, is left
alone. The files are read as text, so no YAML package is needed.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import logging
import re

# Local
from kds.standards.findings import Finding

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
# log.debug("Names the rule in a finding")
RULE = "hours"
# log.debug("Names the folder workflows live in")
WORKFLOWS = ".github/workflows/"
# log.debug("Sets the mark that leaves a job out, followed by its reason")
EXEMPT = "# hours: exempt"
# log.debug("Matches the line that opens the jobs")
JOBS_RE = re.compile(r"^jobs:[ \t]*$", re.MULTILINE)
# log.debug("Matches a job's own line, two spaces in")
JOB_RE = re.compile(r"^  ([A-Za-z0-9_-]+):[ \t]*(?:#.*)?$", re.MULTILINE)
# log.debug("Matches a job that calls another workflow")
CALL_RE = re.compile(r"^    uses:\s", re.MULTILINE)
# log.debug("Matches a job's timeout and takes its minutes")
TIMEOUT_RE = re.compile(r"^    timeout-minutes:\s*(\d+)", re.MULTILINE)
# log.debug("Matches the start of a step")
STEP_RE = re.compile(r"^      - ", re.MULTILINE)
# log.debug("Matches a checkout, the one step allowed before the check")
CHECKOUT_RE = re.compile(r"uses:\s*actions/checkout@")
# log.debug("Matches the permitted-hours check, as an action or as a command")
CHECK_RE = re.compile(r"uses:\s*\S*/hours(?:@\S+)?\s|hours\.mjs|kds-standards hours")
# log.debug("Takes the minutes the check asks for, as an input or as an option")
MINUTES_RE = re.compile(r"minutes[:= ]\s*\"?(\d+)")
# log.debug("Says a job has no timeout")
NO_TIMEOUT = "set timeout-minutes, so the job cannot run into the restricted hours"
# log.debug("Says a job does not start with the check")
NO_CHECK = "the first step, after any checkout, must be the permitted-hours check"
# log.debug("Says the check asks for less time than the job may take")
TOO_FEW = "the permitted-hours check must ask for at least the job's timeout-minutes"


########################################################################
#                                                                      #
#                         Workflow hours rule                          #
#                                                                      #
########################################################################
# log.debug("Defines what is wrong with one job, if anything")
def job_problem(block: str = "") -> str | None:
    """Finds what keeps one job from holding to the permitted hours.

    Args:
        block: The job's text, from its own line to the next job's.

    Returns:
        What to fix, or None when the job is in order or left out.
    """
    # log.debug("Leaves out a job that calls another workflow, or is marked exempt")
    if CALL_RE.search(block) or EXEMPT in block:
        # log.debug("Returns no problem")
        return None
    # log.debug("Finds the job's timeout")
    timeout = TIMEOUT_RE.search(block)
    # log.debug("Asks for a timeout when there is none")
    if timeout is None:
        # log.debug("Returns the missing timeout")
        return NO_TIMEOUT
    # log.debug("Finds the first step that is not a checkout")
    first = next((s for s in STEP_RE.split(block)[1:] if not CHECKOUT_RE.search(s)), "")
    # log.debug("Asks for the check when that step is something else")
    if not CHECK_RE.search(first):
        # log.debug("Returns the missing check")
        return NO_CHECK
    # log.debug("Finds the minutes the check asks for")
    minutes = MINUTES_RE.search(first)
    # log.debug("Asks for more when the check covers less than the timeout")
    if minutes is None or int(minutes.group(1)) < int(timeout.group(1)):
        # log.debug("Returns the short check")
        return TOO_FEW
    # log.debug("Returns no problem")
    return None


# log.debug("Defines the check of one workflow file")
def check_hours(path: str = "", text: str = "") -> list[Finding]:
    """Checks every job of one workflow against the permitted hours.

    Args:
        path: The file's path from the repository root.
        text: The file's text.

    Returns:
        One finding for each job out of order; none for other files.
    """
    # log.debug("Finds where the jobs begin")
    jobs = JOBS_RE.search(text)
    # log.debug("Leaves out files that are not workflows, or have no jobs")
    if not path.startswith(WORKFLOWS) or jobs is None:
        # log.debug("Returns no findings")
        return []
    # log.debug("Finds each job's own line")
    starts = list(JOB_RE.finditer(text, jobs.end()))
    # log.debug("Starts with no findings")
    found: list[Finding] = []
    # log.debug("Looks at each job, to the next job or the end of the file")
    for job, following in zip(starts, [*starts[1:], None], strict=True):
        # log.debug("Takes the job's text")
        block = text[job.start() : following.start() if following else len(text)]
        # log.debug("Finds what is wrong with it")
        problem = job_problem(block)
        # log.debug("Keeps a finding on the job's line, naming the job")
        if problem:
            # log.debug("Adds the finding")
            found.append(
                Finding(path, text.count("\n", 0, job.start()) + 1, RULE, f"{job[1]}: {problem}")
            )
    # log.debug("Returns the findings")
    return found
