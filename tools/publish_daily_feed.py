"""Generate the One Good Thing RSS feed from the site's dated editions."""

import argparse
from datetime import date, datetime, time, timedelta
from email.utils import format_datetime
from html import escape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo
from urllib.parse import urljoin


ROOT = Path(__file__).resolve().parents[1]
SITE = "https://onegoodthing.dskerr.com/"
FEED = "https://raw.githubusercontent.com/dkerr52/one-good-thing/main/email-feed.xml"
EASTERN = ZoneInfo("America/New_York")
FIRST_AUTOMATIC_EDITION = date(2026, 12, 27)


def edition_date(now):
    eastern_now = now.astimezone(EASTERN)
    if eastern_now.hour == 23:
        return eastern_now.date() + timedelta(days=1)
    return eastern_now.date()


def make_feed(day, editions):
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "One Good Thing"
    ET.SubElement(channel, "link").text = SITE
    ET.SubElement(channel, "description").text = "A small delight for each day."
    ET.SubElement(channel, "language").text = "en-us"
    ET.SubElement(channel, "{http://www.w3.org/2005/Atom}link", {
        "href": FEED, "rel": "self", "type": "application/rss+xml",
    })

    edition = editions.get(day.isoformat())
    if day >= FIRST_AUTOMATIC_EDITION and edition:
        published = datetime.combine(day, time.min, EASTERN)
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = edition["title"]
        ET.SubElement(item, "link").text = SITE
        ET.SubElement(item, "guid", {"isPermaLink": "false"}).text = (
            f"{SITE}editions/{day.isoformat()}"
        )
        ET.SubElement(item, "pubDate").text = format_datetime(published)
        description = "<br>".join(escape(line) for line in edition["text"].splitlines())
        if edition.get("image"):
            image_url = urljoin(SITE, edition["image"])
            image_alt = escape(edition.get("imageAlt", ""), quote=True)
            description = (
                '<p style="text-align:center;margin:0 0 16px;">'
                f'<img src="{escape(image_url, quote=True)}" alt="{image_alt}" '
                'width="113" style="display:inline-block;width:113px;max-width:100%;height:auto;border:0;">'
                "</p>" + description
            )
        ET.SubElement(item, "description").text = description

    ET.indent(rss)
    return ET.tostring(rss, encoding="utf-8", xml_declaration=True) + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=date.fromisoformat)
    parser.add_argument("--output", type=Path, default=ROOT / "email-feed.xml")
    args = parser.parse_args()

    html = (ROOT / "index.html").read_text(encoding="utf-8")
    marker = re.search(r"\bconst\s+messages\s*=\s*", html)
    if marker is None:
        raise ValueError("Could not find the dated editions in index.html")
    editions, _ = json.JSONDecoder().raw_decode(html[marker.end():])
    day = args.date or edition_date(datetime.now(EASTERN))
    args.output.write_bytes(make_feed(day, editions))


if __name__ == "__main__":
    main()
