########################################################################
#                                                                      #
#                   standards/kds/standards/hours.py                   #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Says whether work may start now. Development, builds, tests, scans,
deployments and data refreshes run only outside the restricted window:
weekdays from 7:00 AM until 5:00 PM in America/Chicago. A job names
the minutes it may take; the check passes only when the window is
closed and stays closed for those minutes and a reserve after them,
so a job that starts can end, and be checked or undone, before the
window opens. The zone's own rules decide daylight saving. This file
uses the standard library alone, so a workflow can run it as a script
before anything is installed.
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
import sys
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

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
# log.debug("Names the zone whose clock and daylight saving rules decide")
ZONE_NAME = "America/Chicago"
# log.debug("Loads the zone's rules once")
ZONE = ZoneInfo(ZONE_NAME)
# log.debug("Sets the hour the restricted window opens, 7:00 AM")
OPENS_AT = 7
# log.debug("Sets the hour the restricted window closes, 5:00 PM")
CLOSES_AT = 17
# log.debug("Counts Monday to Friday as the days the window opens")
WORKDAYS = 5
# log.debug("Sets the minutes kept free after a job, to check or undo it")
RESERVE = 15
# log.debug("Sets how many days ahead the next opening is looked for")
SEARCH_DAYS = 8
# log.debug("Counts the seconds in a minute")
MINUTE = 60
# log.debug("Counts the hours on a twelve-hour clock")
HALF_DAY = 12
# log.debug("Names the window in words, for every message")
WINDOW = f"weekdays 7:00 AM to 5:00 PM, {ZONE_NAME}"
# log.debug("Sets the status for a moment given without its offset")
USAGE_ERROR = 2
# log.debug("Says what the command is for, in one line")
HELP = "say whether work may start now, outside the restricted hours"


########################################################################
#                                                                      #
#                           Permitted hours                            #
#                                                                      #
########################################################################
# log.debug("Defines how a moment is put on Chicago's clock")
def local(moment: datetime | None = None) -> datetime:
    """Returns a moment on Chicago's clock.

    Args:
        moment: The moment, with its offset; the present when None.

    Returns:
        The same instant, in America/Chicago.
    """
    # log.debug("Takes the present when no moment is given")
    moment = moment or datetime.now(UTC)
    # log.debug("Returns the instant on Chicago's clock")
    return moment.astimezone(ZONE)


# log.debug("Defines whether a moment is inside the restricted window")
def restricted(moment: datetime | None = None) -> bool:
    """Says whether a moment is inside the restricted window.

    Args:
        moment: The moment, with its offset; the present when None.

    Returns:
        True on a weekday from 7:00 AM until 5:00 PM in Chicago.
    """
    # log.debug("Puts the moment on Chicago's clock")
    here = local(moment)
    # log.debug("Returns whether it is a weekday inside the window's hours")
    return here.weekday() < WORKDAYS and OPENS_AT <= here.hour < CLOSES_AT


# log.debug("Defines when the restricted window next opens")
def opens(moment: datetime | None = None) -> datetime:
    """Finds the next time the restricted window opens.

    Args:
        moment: The moment, with its offset; the present when None.

    Returns:
        The first weekday 7:00 AM in Chicago after the moment.

    Raises:
        RuntimeError: When no opening is found in the days searched.
    """
    # log.debug("Puts the moment on Chicago's clock")
    here = local(moment)
    # log.debug("Looks at each day from the moment's own")
    for ahead in range(SEARCH_DAYS):
        # log.debug("Takes that day's 7:00 AM, by the zone's rules for the day")
        opening = datetime.combine(
            here.date() + timedelta(days=ahead), time(OPENS_AT), tzinfo=ZONE
        )
        # log.debug("Returns the first one on a weekday that is still to come")
        if opening.weekday() < WORKDAYS and opening.astimezone(UTC) > here.astimezone(UTC):
            # log.debug("Returns that opening")
            return opening
    # log.debug("Stops, as a week always holds a weekday")
    raise RuntimeError("no weekday found in the days searched")


# log.debug("Defines how many whole minutes remain before the window opens")
def minutes_left(moment: datetime | None = None) -> int:
    """Counts the whole minutes left before the restricted window opens.

    Args:
        moment: The moment, with its offset; the present when None.

    Returns:
        The minutes left, counted as real time; 0 inside the window.
    """
    # log.debug("Puts the moment on Chicago's clock")
    here = local(moment)
    # log.debug("Leaves nothing when the window is open")
    if restricted(here):
        # log.debug("Returns no minutes")
        return 0
    # log.debug("Measures to the next opening in UTC, so a clock change cannot skew it")
    gap = opens(here).astimezone(UTC) - here.astimezone(UTC)
    # log.debug("Returns the whole minutes in that gap")
    return int(gap.total_seconds() // MINUTE)


# log.debug("Defines how a moment reads in a message")
def clock(moment: datetime | None = None) -> str:
    """Writes a moment as a day and a twelve-hour time in Chicago.

    Args:
        moment: The moment, with its offset; the present when None.

    Returns:
        The moment, such as Mon Dec 7, 6:40 AM.
    """
    # log.debug("Puts the moment on Chicago's clock")
    here = local(moment)
    # log.debug("Picks the half of the day")
    half = "AM" if here.hour < HALF_DAY else "PM"
    # log.debug("Returns the day, then the hour on a twelve-hour clock")
    return f"{here:%a %b} {here.day}, {here.hour % HALF_DAY or HALF_DAY}:{here:%M} {half}"


# log.debug("Defines how a number of minutes reads in a message")
def span(minutes: int = 0) -> str:
    """Writes a number of minutes as hours and minutes.

    Args:
        minutes: The minutes to write.

    Returns:
        The span, such as 31 h 45 min, or 20 min under an hour.
    """
    # log.debug("Splits the minutes into hours and what is left")
    hours, rest = divmod(minutes, MINUTE)
    # log.debug("Returns the hours only when there are any")
    return f"{hours} h {rest} min" if hours else f"{rest} min"


# log.debug("Defines the verdict on starting a job now")
def verdict(
    minutes: int = 0, reserve: int = RESERVE, moment: datetime | None = None
) -> tuple[bool, str]:
    """Decides whether a job may start, and says why.

    Args:
        minutes: The most minutes the job may take.
        reserve: The minutes kept free after it, to check or undo it.
        moment: The moment, with its offset; the present when None.

    Returns:
        Whether the job may start, and one sentence saying why.
    """
    # log.debug("Puts the moment on Chicago's clock")
    here = local(moment)
    # log.debug("Writes when it is, for every message")
    now = f"it is {clock(here)} in Chicago"
    # log.debug("Refuses inside the window")
    if restricted(here):
        # log.debug("Returns the refusal, and when to try again")
        return False, (
            f"Not started: {now}, inside the restricted window ({WINDOW}). "
            "Run it again from 5:00 PM."
        )
    # log.debug("Counts the minutes left before the window opens")
    left = minutes_left(here)
    # log.debug("Writes what the job asks for")
    asks = f"This job may take {span(minutes)} and keeps {span(reserve)} in reserve"
    # log.debug("Refuses a job that could still be running when the window opens")
    if left < minutes + reserve:
        # log.debug("Returns the refusal, and when to try again")
        return False, (
            f"Not started: {now}, and the restricted window ({WINDOW}) opens in "
            f"{span(left)}. {asks}. Run it again from 5:00 PM."
        )
    # log.debug("Returns the go-ahead, with the time left")
    return True, (
        f"Permitted: {now}. The restricted window ({WINDOW}) opens in {span(left)}. {asks}."
    )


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
        prog="hours", description=f"Refuse work inside the restricted window: {WINDOW}."
    )
    # log.debug("Adds the most minutes the job may take")
    parser.add_argument("--minutes", type=int, default=0, help="the most minutes the job takes")
    # log.debug("Adds the minutes kept free after the job")
    parser.add_argument("--reserve", type=int, default=RESERVE, help="minutes kept free after it")
    # log.debug("Adds a moment to judge in place of the present, for tests")
    parser.add_argument("--now", default=None, help="a moment with its offset, in ISO 8601")
    # log.debug("Returns the parser")
    return parser


# log.debug("Defines the command: print the verdict, return its status")
def run(minutes: int = 0, reserve: int = RESERVE, now: str | None = None) -> int:
    """Prints the verdict and returns the command's exit status.

    Args:
        minutes: The most minutes the job may take.
        reserve: The minutes kept free after it.
        now: A moment in ISO 8601 with its offset; the present when
            None.

    Returns:
        0 when the job may start, 1 when it may not, 2 on a bad option.
    """
    # log.debug("Reads the moment when one is given")
    moment = datetime.fromisoformat(now) if now else None
    # log.debug("Refuses a moment without an offset, or minutes below zero")
    if (moment is not None and moment.tzinfo is None) or minutes < 0 or reserve < 0:
        # log.debug("Says what was wrong")
        print("hours: --now needs an offset, and the minutes cannot be negative")
        # log.debug("Returns the status for a bad option")
        return USAGE_ERROR
    # log.debug("Reaches the verdict")
    allowed, message = verdict(minutes, reserve, moment)
    # log.debug("Prints the sentence")
    print(message)
    # log.debug("Returns success only for a go-ahead")
    return 0 if allowed else 1


# log.debug("Defines the command on options already parsed")
def command(args: argparse.Namespace | None = None) -> int:
    """Runs the command on parsed options.

    Args:
        args: The parsed options; the defaults when None.

    Returns:
        The command's exit status.
    """
    # log.debug("Takes the defaults when no options are given")
    args = args or add_arguments().parse_args([])
    # log.debug("Returns the command's status")
    return run(args.minutes, args.reserve, args.now)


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
