from argparse import ArgumentParser
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from .calendar_source import fetch_calendar, parse_calendar
from .render_ufo import H, THEMES, W, draw_card

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
SNAPSHOT = Path(__file__).with_name("calendar_snapshot.json")
IMAGE_NAMES = tuple(
    f"contributions-{theme}.{extension}"
    for theme in THEMES
    for extension in ("gif", "png")
)


def main():
    parser = ArgumentParser(
        description="Regenerate the UFO from the GitHub profile calendar."
    )
    parser.add_argument(
        "--calendar-html", type=Path, help="Use a saved calendar response for testing."
    )
    args = parser.parse_args()
    snapshot = (
        parse_calendar(args.calendar_html.read_text())
        if args.calendar_html
        else fetch_calendar()
    )
    data = snapshot.as_json()
    print(
        f"GitHub reports {snapshot.total:,} contributions through {snapshot.days[-1][0]}."
    )
    if snapshot.daily_total != snapshot.total:
        print(
            f"GitHub's daily cells sum to {snapshot.daily_total:,}; using the site headline."
        )
    if (
        SNAPSHOT.is_file()
        and SNAPSHOT.read_text() == data
        and all(
            (ASSETS / name).is_file() and (ASSETS / name).stat().st_size
            for name in IMAGE_NAMES
        )
    ):
        print("Calendar is unchanged.")
        return

    # Keep the current artwork if parsing or any render fails.
    with TemporaryDirectory(dir=ASSETS) as temporary:
        output = Path(temporary)
        for theme, colors in THEMES.items():
            draw_card(theme, colors, snapshot.days, snapshot.total, output)
        for name in IMAGE_NAMES:
            with Image.open(output / name) as image:
                if image.size != (W, H):
                    raise ValueError(f"Unexpected dimensions in {name}")
                if image.format == "GIF" and (
                    image.n_frames < 2 or image.info.get("loop") != 0
                ):
                    raise ValueError(f"Missing animation in {name}")
        (output / SNAPSHOT.name).write_text(data)
        for name in IMAGE_NAMES:
            os.replace(output / name, ASSETS / name)
        os.replace(output / SNAPSHOT.name, SNAPSHOT)
    print("Refreshed light and dark UFO images.")


if __name__ == "__main__":
    main()
