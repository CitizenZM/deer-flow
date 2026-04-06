"""
Apple Calendar Tools — interact with macOS Calendar.app via AppleScript.
"""

import json
import logging
import subprocess
from datetime import datetime, timedelta

from langchain.tools import tool

logger = logging.getLogger(__name__)


def _run_applescript(script: str) -> str:
    """Execute an AppleScript and return stdout."""
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            logger.error(f"AppleScript error: {result.stderr}")
            return json.dumps({"error": result.stderr.strip()})
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return json.dumps({"error": "AppleScript timed out"})
    except Exception as e:
        logger.error(f"Failed to run AppleScript: {e}")
        return json.dumps({"error": str(e)})


def _escape(text: str) -> str:
    """Escape special characters for AppleScript strings."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


@tool("apple_calendar_add_event", parse_docstring=True)
def apple_calendar_add_event(
    title: str,
    start_date: str,
    end_date: str,
    location: str = "",
    notes: str = "",
    calendar_name: str = "",
) -> str:
    """Add an event to Apple Calendar.

    Args:
        title: Event title / subject.
        start_date: Start date-time in ISO 8601 format, e.g. "2026-04-10T14:00:00".
        end_date: End date-time in ISO 8601 format, e.g. "2026-04-10T15:00:00".
        location: Optional location string.
        notes: Optional notes / description for the event.
        calendar_name: Name of the calendar. Leave empty to use the default calendar.
    """
    if calendar_name:
        cal_target = f'calendar "{_escape(calendar_name)}"'
    else:
        cal_target = "first calendar"

    script = f'''
tell application "Calendar"
    tell {cal_target}
        set startDate to current date
        set year of startDate to {_parse_iso(start_date, "year")}
        set month of startDate to {_parse_iso(start_date, "month")}
        set day of startDate to {_parse_iso(start_date, "day")}
        set hours of startDate to {_parse_iso(start_date, "hour")}
        set minutes of startDate to {_parse_iso(start_date, "minute")}
        set seconds of startDate to 0

        set endDate to current date
        set year of endDate to {_parse_iso(end_date, "year")}
        set month of endDate to {_parse_iso(end_date, "month")}
        set day of endDate to {_parse_iso(end_date, "day")}
        set hours of endDate to {_parse_iso(end_date, "hour")}
        set minutes of endDate to {_parse_iso(end_date, "minute")}
        set seconds of endDate to 0

        set newEvent to make new event with properties {{summary:"{_escape(title)}", start date:startDate, end date:endDate, location:"{_escape(location)}", description:"{_escape(notes)}"}}
        return "Event created: " & summary of newEvent & " on " & (start date of newEvent as string)
    end tell
end tell
'''
    result = _run_applescript(script)
    return result or json.dumps({"status": "success", "message": f"Event '{title}' created"})


@tool("apple_calendar_list_events", parse_docstring=True)
def apple_calendar_list_events(
    from_date: str,
    to_date: str,
    calendar_name: str = "",
) -> str:
    """List events from Apple Calendar within a date range.

    Args:
        from_date: Start date in ISO 8601 format, e.g. "2026-04-10".
        to_date: End date in ISO 8601 format, e.g. "2026-04-12".
        calendar_name: Specific calendar name to search. Empty searches primary calendars only (Work, Home, Calendar, personal accounts).
    """
    # Only search key calendars to avoid timeout on 30+ subscription calendars
    if calendar_name:
        cal_filter = f'set calsToSearch to {{calendar "{_escape(calendar_name)}"}}'
    else:
        cal_filter = 'set calsToSearch to {first calendar, calendar "Work", calendar "Home"}'

    script = f'''
set output to ""
set eventCount to 0

tell application "Calendar"
    set startDate to current date
    set year of startDate to {_parse_iso(from_date, "year")}
    set month of startDate to {_parse_iso(from_date, "month")}
    set day of startDate to {_parse_iso(from_date, "day")}
    set hours of startDate to 0
    set minutes of startDate to 0
    set seconds of startDate to 0

    set endDate to current date
    set year of endDate to {_parse_iso(to_date, "year")}
    set month of endDate to {_parse_iso(to_date, "month")}
    set day of endDate to {_parse_iso(to_date, "day")}
    set hours of endDate to 23
    set minutes of endDate to 59
    set seconds of endDate to 59

    {cal_filter}

    repeat with cal in calsToSearch
        try
            set evts to (every event of cal whose start date >= startDate and start date <= endDate)
            repeat with anEvent in evts
                set output to output & "---" & return
                set output to output & "Calendar: " & name of cal & return
                set output to output & "Title: " & summary of anEvent & return
                set output to output & "Start: " & (start date of anEvent as string) & return
                set output to output & "End: " & (end date of anEvent as string) & return
                try
                    set loc to location of anEvent
                    if loc is not missing value then set output to output & "Location: " & loc & return
                end try
                try
                    set desc to description of anEvent
                    if desc is not missing value then set output to output & "Notes: " & desc & return
                end try
                set eventCount to eventCount + 1
            end repeat
        end try
    end repeat
end tell

if eventCount = 0 then
    return "No events found between {from_date} and {to_date}"
else
    return output
end if
'''
    result = _run_applescript(script)
    if not result:
        return json.dumps({"events": [], "message": "No events found in range"})
    return result


@tool("apple_calendar_list_today", parse_docstring=True)
def apple_calendar_list_today() -> str:
    """List all events scheduled for today from Apple Calendar."""
    today = datetime.now().strftime("%Y-%m-%d")
    return apple_calendar_list_events.func(
        from_date=today, to_date=today, calendar_name=""
    )


@tool("apple_calendar_list_upcoming", parse_docstring=True)
def apple_calendar_list_upcoming(days: int = 7) -> str:
    """List upcoming events from Apple Calendar for the next N days.

    Args:
        days: Number of days to look ahead. Default is 7.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    end = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    return apple_calendar_list_events.func(
        from_date=today, to_date=end, calendar_name=""
    )


def _parse_iso(iso_date: str, part: str) -> int:
    """Extract year/month/day/hour/minute from ISO date string."""
    try:
        if "T" in iso_date:
            dt = datetime.fromisoformat(iso_date)
        else:
            dt = datetime.fromisoformat(iso_date)
    except ValueError:
        dt = datetime.now()

    parts = {
        "year": dt.year,
        "month": dt.month,
        "day": dt.day,
        "hour": dt.hour,
        "minute": dt.minute,
    }
    return parts.get(part, 0)
