"""Read the calendar published on a GitHub profile."""

from dataclasses import dataclass
from datetime import date, timedelta
from html.parser import HTMLParser
import json
import re
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class CalendarSnapshot:
    days: tuple[tuple[date, int], ...]
    total: int
    daily_total: int

    def as_json(self):
        return (
            json.dumps(
                {
                    "total": self.total,
                    "daily_total": self.daily_total,
                    "first_date": self.days[0][0].isoformat(),
                    "last_date": self.days[-1][0].isoformat(),
                    "levels": [level for _, level in self.days],
                },
                indent=2,
            )
            + "\n"
        )


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tooltips = {}
        self.tooltip = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            key = attrs.get("id")
            level = int(attrs["data-level"])
            if not key or key in self.cells or not 0 <= level <= 4:
                raise ValueError("Unexpected calendar cell or contribution level")
            self.cells[key] = date.fromisoformat(attrs["data-date"]), level
        elif tag == "tool-tip":
            self.tooltip = attrs.get("for")
            if self.tooltip:
                self.tooltips[self.tooltip] = []

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None

    def handle_data(self, data):
        if self.tooltip:
            self.tooltips[self.tooltip].append(data)


def parse_calendar(html):
    parser = CalendarParser()
    parser.feed(html)
    days = tuple(sorted(parser.cells.values()))
    if not 365 <= len(days) <= 372 or any(
        day != days[0][0] + timedelta(days=offset)
        for offset, (day, _) in enumerate(days)
    ):
        raise ValueError("Expected a complete, consecutive GitHub calendar")

    daily = 0
    for key, (_, level) in parser.cells.items():
        tooltip = "".join(parser.tooltips.get(key, ()))
        match = re.search(r"\b(No|[\d,]+)\s+contributions?\b", tooltip)
        if not match:
            raise ValueError("GitHub did not return every daily contribution count")
        value = match.group(1)
        count = 0 if value == "No" else int(value.replace(",", ""))
        if bool(level) != bool(count):
            raise ValueError("Contribution level does not match the daily count")
        daily += count

    summary = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    if not summary:
        raise ValueError("GitHub did not return the displayed contribution total")
    # GitHub can report a different headline even with a complete set of daily cells.
    return CalendarSnapshot(days, int(summary.group(1).replace(",", "")), daily)


def fetch_calendar():
    url = "https://github.com/users/tnaw04/contributions"
    request = Request(
        url,
        headers={
            "User-Agent": "tnaw04-profile-calendar",
            "Accept": "text/html",
            "Cache-Control": "no-cache",
        },
    )
    with urlopen(request, timeout=30) as response:
        html = response.read(2 * 1024 * 1024 + 1)
    if len(html) > 2 * 1024 * 1024:
        raise ValueError("GitHub calendar response exceeds the expected size")
    return parse_calendar(html.decode("utf-8"))
