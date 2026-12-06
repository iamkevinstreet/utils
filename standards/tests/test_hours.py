########################################################################
#                                                                      #
#                    standards/tests/test_hours.py                     #
#                                                                      #
########################################################################
"""
Author:            Kevin Street
Created on:        2026-12-06
Last modified on:  2026-12-06

Tests the permitted hours: the restricted window's two edges, in winter
and in summer; weekends; the minutes left, counted as real time across
both clock changes; the verdict for a job that would run into the
window; and the command's statuses, as a subcommand and as a script.
"""

########################################################################
#                                                                      #
#                               Imports                                #
#                                                                      #
########################################################################
# Standard library
from __future__ import annotations

import logging
import runpy
import sys
from datetime import datetime
from pathlib import Path

# Third-party
import pytest

# Local
from kds.standards import cli, hours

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
# log.debug("Sets a Monday in winter, 6:59 AM in Chicago, a minute before the window")
WINTER_BEFORE = "2026-12-07T12:59:00+00:00"
# log.debug("Sets the same Monday at 7:00 AM, the window's first minute")
WINTER_OPEN = "2026-12-07T13:00:00+00:00"
# log.debug("Sets the same Monday at 4:59 PM, the window's last minute")
WINTER_LAST = "2026-12-07T22:59:00+00:00"
# log.debug("Sets the same Monday at 5:00 PM, the first minute after it")
WINTER_AFTER = "2026-12-07T23:00:00+00:00"
# log.debug("Sets a Tuesday in summer, 6:59 AM in Chicago")
SUMMER_BEFORE = "2027-07-06T11:59:00+00:00"
# log.debug("Sets the same Tuesday at 7:00 AM")
SUMMER_OPEN = "2027-07-06T12:00:00+00:00"
# log.debug("Sets the same Tuesday at 4:59 PM")
SUMMER_LAST = "2027-07-06T21:59:00+00:00"
# log.debug("Sets the same Tuesday at 5:00 PM")
SUMMER_AFTER = "2027-07-06T22:00:00+00:00"
# log.debug("Sets the script's path, to run it as a workflow does")
SCRIPT = Path(hours.__file__)


########################################################################
#                                                                      #
#                           Permitted hours                            #
#                                                                      #
########################################################################
# log.debug("Defines how a test names a moment")
def at(text: str = WINTER_BEFORE) -> datetime:
    """Reads a moment written in ISO 8601 with its offset.

    Args:
        text: The moment.

    Returns:
        The moment, with its offset.
    """
    # log.debug("Returns the moment the text names")
    return datetime.fromisoformat(text)


# log.debug("Defines the test: the window's edges in winter")
def test_the_window_opens_at_seven_and_closes_at_five_in_winter() -> None:
    """7:00 AM is inside, 5:00 PM is outside, on standard time."""
    # log.debug("Checks the minute before, the first, the last and the minute after")
    assert [hours.restricted(at(t)) for t in (WINTER_BEFORE, WINTER_OPEN, WINTER_LAST)] == [
        False,
        True,
        True,
    ]
    # log.debug("Checks 5:00 PM itself is permitted")
    assert hours.restricted(at(WINTER_AFTER)) is False


# log.debug("Defines the test: the window's edges in summer")
def test_the_window_follows_daylight_saving_in_summer() -> None:
    """The same edges hold on daylight time, an hour earlier in UTC."""
    # log.debug("Checks the minute before, the first, the last and the minute after")
    assert [
        hours.restricted(at(t)) for t in (SUMMER_BEFORE, SUMMER_OPEN, SUMMER_LAST, SUMMER_AFTER)
    ] == [False, True, True, False]
    # log.debug("Checks one UTC time is inside in summer and outside in winter")
    assert hours.restricted(at("2027-07-06T12:30:00+00:00")) is True
    # log.debug("Checks the winter half of that")
    assert hours.restricted(at("2026-12-07T12:30:00+00:00")) is False


# log.debug("Defines the test: weekends are permitted all day")
def test_weekends_are_permitted_all_day() -> None:
    """Saturday and Sunday at noon in Chicago are outside the window."""
    # log.debug("Checks Saturday noon and Sunday noon")
    assert not hours.restricted(at("2026-12-12T18:00:00+00:00"))
    # log.debug("Checks Sunday noon")
    assert not hours.restricted(at("2026-12-13T18:00:00+00:00"))
    # log.debug("Checks Friday noon is inside, so the days are not off by one")
    assert hours.restricted(at("2026-12-11T18:00:00+00:00"))


# log.debug("Defines the test: the minutes left before the window")
def test_minutes_left_run_to_the_next_weekday_seven() -> None:
    """The count runs to the next weekday's 7:00 AM, weekends too."""
    # log.debug("Checks one minute is left at 6:59 AM")
    assert hours.minutes_left(at(WINTER_BEFORE)) == 1
    # log.debug("Checks nothing is left inside the window")
    assert hours.minutes_left(at(WINTER_OPEN)) == 0
    # log.debug("Checks Monday 5:00 PM leaves the 14 hours to Tuesday 7:00 AM")
    assert hours.minutes_left(at(WINTER_AFTER)) == 14 * 60
    # log.debug("Checks Friday 5:00 PM leaves the 62 hours to Monday 7:00 AM")
    assert hours.minutes_left(at("2026-12-11T23:00:00+00:00")) == 62 * 60


# log.debug("Defines the test: the count across the clocks going forward")
def test_minutes_left_are_real_time_when_the_clocks_go_forward() -> None:
    """Saturday 11:00 PM to Monday 7:00 AM is 31 hours in March."""
    # log.debug("Checks the hour the clocks skip is not counted")
    assert hours.minutes_left(at("2027-03-14T05:00:00+00:00")) == 31 * 60
    # log.debug("Checks the opening found is 7:00 AM on daylight time")
    assert hours.opens(at("2027-03-14T05:00:00+00:00")).isoformat() == "2027-03-15T07:00:00-05:00"


# log.debug("Defines the test: the count across the clocks going back")
def test_minutes_left_are_real_time_when_the_clocks_go_back() -> None:
    """Saturday 11:00 PM to Monday 7:00 AM is 33 hours in November."""
    # log.debug("Checks the hour the clocks repeat is counted")
    assert hours.minutes_left(at("2027-11-07T04:00:00+00:00")) == 33 * 60
    # log.debug("Checks the opening found is 7:00 AM on standard time")
    assert hours.opens(at("2027-11-07T04:00:00+00:00")).isoformat() == "2027-11-08T07:00:00-06:00"


# log.debug("Defines the test: a job needs its minutes and the reserve")
def test_a_job_starts_only_with_its_minutes_and_the_reserve_left() -> None:
    """A 30-minute job starts at 6:15 AM and is refused at 6:16."""
    # log.debug("Checks 6:15 AM, with exactly 45 minutes left, is allowed")
    assert hours.verdict(30, 15, at("2026-12-07T12:15:00+00:00"))[0] is True
    # log.debug("Reaches the verdict a minute later")
    allowed, message = hours.verdict(30, 15, at("2026-12-07T12:16:00+00:00"))
    # log.debug("Checks it is refused, and told how long is left")
    assert (allowed, "opens in 44 min" in message) == (False, True)
    # log.debug("Checks the refusal names the time and when to try again")
    assert "Mon Dec 7, 6:16 AM" in message and message.endswith("Run it again from 5:00 PM.")


# log.debug("Defines the test: nothing starts inside the window")
def test_nothing_starts_inside_the_window() -> None:
    """Even a job that asks for no time is refused at 9:00 AM Monday."""
    # log.debug("Reaches the verdict at 9:00 AM")
    allowed, message = hours.verdict(0, 0, at("2026-12-07T15:00:00+00:00"))
    # log.debug("Checks it is refused, with the window named")
    assert (allowed, "inside the restricted window" in message) == (False, True)


# log.debug("Defines the test: how moments and spans read")
def test_moments_and_spans_read_plainly() -> None:
    """Noon is 12:00 PM, and 1,905 minutes are 31 h 45 min."""
    # log.debug("Checks noon and just after midnight on a twelve-hour clock")
    assert [hours.clock(at(t)) for t in ("2026-12-12T18:00:00+00:00", WINTER_BEFORE)] == [
        "Sat Dec 12, 12:00 PM",
        "Mon Dec 7, 6:59 AM",
    ]
    # log.debug("Checks five past midnight")
    assert hours.clock(at("2026-12-12T06:05:00+00:00")) == "Sat Dec 12, 12:05 AM"
    # log.debug("Checks a span over an hour and one under")
    assert [hours.span(1905), hours.span(20)] == ["31 h 45 min", "20 min"]


# log.debug("Defines the test: the command's statuses")
def test_the_command_returns_zero_one_or_two(capsys: pytest.CaptureFixture[str]) -> None:
    """0 when the job may start, 1 when not, 2 on a bad option.

    Args:
        capsys: Pytest's capture of what the command prints.
    """
    # log.debug("Checks a permitted moment, a restricted one and one with no offset")
    assert [
        hours.main(["--minutes", "30", "--now", WINTER_AFTER]),
        hours.main(["--now", WINTER_OPEN]),
        hours.main(["--now", "2026-12-07T13:00:00"]),
        hours.main(["--minutes", "-1", "--now", WINTER_AFTER]),
    ] == [0, 1, 2, 2]
    # log.debug("Checks the first sentence printed is the go-ahead")
    assert capsys.readouterr().out.startswith("Permitted: it is Mon Dec 7, 5:00 PM in Chicago.")


# log.debug("Defines the test: the standards command carries it")
def test_the_standards_command_has_an_hours_subcommand() -> None:
    """kds-standards hours gives the same statuses."""
    # log.debug("Checks a permitted moment and a restricted one")
    assert [
        cli.main(["hours", "--minutes", "30", "--now", WINTER_AFTER]),
        cli.main(["hours", "--now", WINTER_OPEN]),
    ] == [0, 1]


# log.debug("Defines the test: the file runs alone, as a workflow runs it")
def test_the_file_runs_as_a_script(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run by its path, with nothing installed, it exits as main does.

    Args:
        monkeypatch: Pytest's fixture, to set the script's arguments.
    """
    # log.debug("Gives the script a restricted moment as its arguments")
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--now", WINTER_OPEN])
    # log.debug("Runs the file as a script and catches its exit")
    with pytest.raises(SystemExit) as stopped:
        # log.debug("Runs it by its path")
        runpy.run_path(str(SCRIPT), run_name="__main__")
    # log.debug("Checks it exited with the refusal's status")
    assert stopped.value.code == 1
