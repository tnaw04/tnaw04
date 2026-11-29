from dataclasses import dataclass
from collections import Counter
import math

from PIL import Image, ImageDraw, ImageFont

from .render_rounds import write_rounds
from .window_frame import THEMES as WINDOW_THEMES, artwork, transform

W, H = 1080, 342
X, Y, STEP = 65, 168, 18
MIN_SHIP, MAX_SHIP = 45, 110
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

THEMES = {
    "light": dict(
        bg="#effbff",
        bar="#d9f3ff",
        border="#86c3dc",
        ink="#153d55",
        muted="#395c70",
        accent="#126a58",
        beam=(29, 202, 160),
        levels=("#deedf3", "#b7e8d7", "#76d3b6", "#39a78d", "#116b5b"),
    ),
    "dark": dict(
        bg="#102235",
        bar="#183c54",
        border="#3c657d",
        ink="#dff8ff",
        muted="#a6cad7",
        accent="#8deac6",
        beam=(106, 251, 204),
        levels=("#253a4c", "#2c655f", "#388d7d", "#58ba9e", "#a6f7dc"),
    ),
}


@dataclass(frozen=True)
class Encounter:
    kind: str
    start: int
    weeks: int


def encounters(weeks, occupied):
    """Give short gaps a flyby, and reserve duels for the two longest gaps."""
    boundaries = [-1, *sorted(occupied), weeks]
    gaps = [
        (left + 1, right - left - 1) for left, right in zip(boundaries, boundaries[1:])
    ]
    long_gaps = sorted(
        (gap for gap in gaps if gap[1] >= 4), key=lambda gap: (-gap[1], gap[0])
    )[:2]
    scenes = [
        Encounter("asteroids", start, length)
        for start, length in gaps
        if 1 <= length <= 3
    ]
    scenes.extend(Encounter("duel", start, length) for start, length in long_gaps)
    return {
        week: scene
        for scene in scenes
        for week in range(scene.start, scene.start + scene.weeks)
    }


@dataclass(frozen=True)
class Pose:
    week: int
    position: float
    size: int
    beam: float
    duration: int
    pulse: bool = False
    encounter: Encounter | None = None
    phase: float = 0
    dialogue: tuple[str, str] | None = None
    pickup_finished: bool = False


def column_collected(pose, column):
    return pose is not None and (
        column < pose.week or (column == pose.week and pose.pickup_finished)
    )


def dialogue_at(phase):
    if 0.28 <= phase < 0.43:
        return "rival", "fuckkkk"
    if 0.46 <= phase < 0.64:
        return "pilot", "ừ hứm"
    if 0.86 <= phase < 1:
        return "pilot", "ezz gameeee"
    return None


def flight(weeks, occupied):
    """Each active week pulls at the current scale, then grows after the beam stops."""
    size = MIN_SHIP
    completed = 0
    poses = [Pose(-1, -0.8, size, 0, 320)]
    scenes = encounters(weeks, occupied)
    line_holds = {
        event: Counter(
            dialogue_at(frame / (event.weeks * 6)) for frame in range(event.weeks * 6)
        )
        for event in set(scenes.values())
        if event.kind == "duel"
    }
    for week in range(weeks):
        event = scenes.get(week)
        if event:
            for frame in range(6):
                position = week - 0.48 + frame / 6
                phase = ((week - event.start) * 6 + frame) / (event.weeks * 6)
                dialogue = dialogue_at(phase) if event.kind == "duel" else None
                duration = 46 if event.kind == "duel" else 41
                if dialogue:
                    duration = max(
                        duration, 10 * math.ceil(56 / line_holds[event][dialogue])
                    )
                poses.append(
                    Pose(
                        week,
                        position,
                        size,
                        0,
                        duration,
                        encounter=event,
                        phase=phase,
                        dialogue=dialogue,
                    )
                )
            continue
        poses.append(Pose(week, week - 0.48, size, 0, 55))
        if week not in occupied:
            poses.append(Pose(week, week, size, 0, 55))
            continue
        for amount in (0.34, 0.72, 1.0):
            poses.append(Pose(week, week, size, amount, 65))
        completed += 1
        target = round(MIN_SHIP + (MAX_SHIP - MIN_SHIP) * completed / len(occupied))
        poses.append(
            Pose(
                week,
                week,
                round((size + target) / 2),
                0,
                65,
                pulse=True,
                pickup_finished=True,
            )
        )
        poses.append(Pose(week, week, target, 0, 65, pickup_finished=True))
        size = target
    poses.append(Pose(weeks, weeks - 1, size, 0, 1050))
    return poses


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def ship_art():
    image = Image.new("RGBA", (220, 116))
    d = ImageDraw.Draw(image)
    d.ellipse((83, 67, 137, 111), fill="#132c43")
    d.ellipse((90, 74, 130, 102), fill="#4a9d9d")
    d.ellipse((96, 80, 124, 95), fill="#c7ffe8")
    d.ellipse((8, 47, 212, 96), fill="#142e43")
    d.ellipse((13, 48, 207, 88), fill="#416c87")
    d.ellipse((8, 41, 212, 79), fill="#254b64")
    d.ellipse((14, 45, 206, 73), fill="#8ab8c8")
    d.arc((18, 47, 202, 73), 185, 354, fill="#e1f9f8", width=3)

    # The tinted glass and pilot sit behind the ship's front rim.
    d.pieslice((57, 4, 163, 99), 180, 360, fill="#18384f")
    d.pieslice((62, 9, 158, 95), 180, 360, fill="#468d9f")
    d.pieslice((69, 12, 151, 91), 180, 360, fill="#6bbac2")
    d.ellipse((92, 32, 128, 64), fill="#285b62")
    d.ellipse((88, 21, 132, 53), fill="#173b4a")
    d.ellipse((91, 22, 129, 50), fill="#a9f5ba")
    d.ellipse((95, 26, 107, 39), fill="#12273b")
    d.ellipse((113, 26, 125, 39), fill="#12273b")
    d.ellipse((97, 27, 100, 30), fill="#ffffff")
    d.ellipse((115, 27, 118, 30), fill="#ffffff")
    d.arc((105, 38, 116, 44), 5, 175, fill="#3c6365", width=2)
    d.arc((67, 11, 153, 94), 200, 325, fill="#d9ffff", width=3)
    d.ellipse((75, 21, 84, 25), fill="#b5ffff")
    d.line((62, 53, 158, 53), fill="#23495e", width=5)
    d.arc((18, 45, 202, 75), 5, 172, fill="#b2dedf", width=2)
    for x, y in (
        (30, 64),
        (55, 71),
        (82, 75),
        (110, 76),
        (138, 75),
        (165, 71),
        (190, 64),
    ):
        d.ellipse((x - 4, y - 3, x + 4, y + 3), fill="#d1f1aa")
    return image


def enemy_art():
    image = Image.new("RGBA", (132, 66))
    d = ImageDraw.Draw(image)
    d.ellipse((4, 26, 128, 63), fill="#29203b")
    d.ellipse((8, 28, 124, 58), fill="#6b4f85")
    d.ellipse((5, 23, 127, 50), fill="#9e78a9")
    d.arc((10, 24, 122, 47), 180, 355, fill="#f6bdc8", width=3)
    d.pieslice((31, 4, 101, 55), 180, 360, fill="#452951")
    d.pieslice((36, 8, 96, 50), 180, 360, fill="#89628f")
    d.arc((41, 10, 92, 45), 198, 315, fill="#ffd1ca", width=3)
    d.ellipse((55, 14, 76, 31), fill="#31243c")
    d.ellipse((58, 15, 72, 27), fill="#f5b2ac")
    d.line((59, 20, 69, 22), fill="#503455", width=2)
    for x, y in ((20, 43), (39, 48), (66, 52), (93, 48), (112, 43)):
        d.ellipse((x - 3, y - 2, x + 3, y + 2), fill="#f9b289")
    return image.resize((66, 33), Image.Resampling.LANCZOS)


def rock_art():
    image = Image.new("RGBA", (42, 40))
    d = ImageDraw.Draw(image)
    d.polygon(
        [(3, 15), (12, 4), (26, 3), (36, 11), (40, 24), (30, 36), (17, 38), (5, 30)],
        fill="#34475b",
    )
    d.polygon(
        [(6, 15), (14, 6), (26, 5), (35, 12), (36, 25), (28, 33), (17, 35), (8, 28)],
        fill="#7893a2",
    )
    d.polygon([(8, 14), (14, 7), (24, 6), (28, 9), (15, 15), (11, 23)], fill="#b8c9c9")
    d.ellipse((20, 11, 33, 23), fill="#577080")
    d.arc((20, 11, 33, 23), 10, 190, fill="#9eb0b6", width=2)
    d.ellipse((11, 24, 20, 31), fill="#506777")
    return image


def rival_position(x, phase):
    return max(37, min(W - 37, x + 123 - 245 * phase)), 87 + 13 * math.cos(
        2 * math.pi * phase + 0.22
    )


def speech_bubble(image, x, y, speaker, words, theme):
    d = ImageDraw.Draw(image)
    face = font(14, True)
    width = math.ceil(d.textlength(words, font=face)) + 18
    place_right = x < W * 0.76
    left = max(
        10, min(W - width - 10, round(x + 24 if place_right else x - width - 24))
    )
    top = 53 if y >= 85 else 107
    bottom = top + 25
    accent = "#8b577a" if speaker == "rival" else "#479284"
    fill = (
        ("#faeff6" if speaker == "rival" else "#edf9f5")
        if theme == "light"
        else ("#412b46" if speaker == "rival" else "#263d41")
    )
    ink = "#19364b" if theme == "light" else "#f2f8fa"
    tail_x = left + 8 if place_right else left + width - 8
    tail_y = bottom if top < y else top
    tip = (round(x + 11 if place_right else x - 11), round(y - 5 if top < y else y + 7))
    d.polygon(
        (tip, (tail_x - 4, tail_y), (tail_x + 5, tail_y)), fill=fill, outline=accent
    )
    d.rounded_rectangle(
        (left, top, left + width, bottom), radius=8, fill=fill, outline=accent, width=1
    )
    d.text((left + width / 2, top + 12), words, font=face, fill=ink, anchor="mm")


def action_layer(image, x, y, pose, opponent, rock):
    d = ImageDraw.Draw(image)
    t = pose.phase
    fade = min(t * 8, (1 - t) * 8, 1)
    if pose.encounter.kind == "asteroids":
        origin = int(x + 71 - 139 * t)
        for i in range(1 if pose.encounter.weeks == 1 else 2):
            px = max(21, min(W - 21, origin + i * 31))
            py = 79 + i * 21 + 13 * t
            for distance in (12, 20, 30):
                d.line(
                    (px + distance, py - 3, px + distance + 7, py - 4), fill="#8ca7ad"
                )
            sprite = rock.resize((22 - i * 7, 21 - i * 7), Image.Resampling.LANCZOS)
            sprite = sprite.rotate(
                round(110 * t + i * 30), Image.Resampling.BICUBIC, expand=True
            )
            sprite.putalpha(
                sprite.getchannel("A").point(lambda value: round(value * fade))
            )
            image.paste(
                sprite,
                (round(px - sprite.width / 2), round(py - sprite.height / 2)),
                sprite,
            )
        return
    enemy_x, enemy_y = rival_position(x, t)
    span = max(0, min(1, fade))
    dash = ImageDraw.Draw(image)

    def shot(a, b, travel, color, core):
        ax, ay = a
        bx, by = b
        p = lambda u: (ax + (bx - ax) * u, ay + (by - ay) * u)
        head = min(0.87, travel * 0.82 + 0.12)
        tail = max(0.11, head - 0.28)
        dash.line((*p(tail), *p(head)), fill=color, width=4)
        dash.line((*p(tail + 0.025), *p(head)), fill=core, width=2)
        bx, by = p(head)
        dash.ellipse((bx - 2, by - 2, bx + 2, by + 2), fill=core)

    for start, end, enemy_fires in (
        (0.13, 0.29, True),
        (0.30, 0.43, False),
        (0.61, 0.75, True),
        (0.76, 0.90, False),
    ):
        if start <= t < end and abs(enemy_x - x) > 30:
            progress = (t - start) / (end - start)
            if enemy_fires:
                shot((enemy_x, enemy_y), (x, y), progress, "#ae526f", "#ffd0d6")
            else:
                shot((x, y), (enemy_x, enemy_y), progress, "#2abfa0", "#d2fff1")
    sprite = opponent.rotate(
        round(11 * math.sin(2 * math.pi * t)), Image.Resampling.BICUBIC, expand=True
    )
    sprite.putalpha(sprite.getchannel("A").point(lambda value: round(value * span)))
    image.paste(
        sprite,
        (round(enemy_x - sprite.width / 2), round(enemy_y - sprite.height / 2)),
        sprite,
    )


def draw_card(theme, colors, days, total, output):
    first, last = days[0][0], days[-1][0]
    cells = [(*divmod((day - first).days, 7), level) for day, level in days]
    occupied = {col for col, _, level in cells if level}
    poses = flight(cells[-1][0] + 1, occupied)
    canvas = Image.new("RGB", (W, H), colors["bg"])
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, W - 1, H - 1), outline=colors["border"], width=2)
    d.rectangle((2, 2, W - 3, 44), fill=colors["bar"])
    d.line((2, 45, W - 3, 45), fill=colors["border"], width=2)
    for x in (23, 35, 47):
        d.rectangle(
            (x, 20, x + 6, 26), fill=colors["accent"] if x == 23 else colors["border"]
        )
    d.text(
        (67, 23),
        "activity / orbit",
        font=font(16, True),
        fill=colors["ink"],
        anchor="lm",
    )
    d.text(
        (1048, 23),
        "GITHUB CONTRIBUTIONS",
        font=font(13),
        fill=colors["muted"],
        anchor="rm",
    )
    d.text(
        (X, 309), f"{total:,} contributions", font=font(17, True), fill=colors["ink"]
    )
    d.text(
        (W - X, 315), last.isoformat(), font=font(13), fill=colors["muted"], anchor="rm"
    )
    months = set()
    for day, _ in days:
        month = (day.year, day.month)
        col = (day - first).days // 7
        if month not in months and col > 1:
            months.add(month)
            d.text(
                (X + col * STEP, 143),
                day.strftime("%b"),
                font=font(12),
                fill=colors["muted"],
            )

    art = ship_art()
    opponent = enemy_art()
    rock = rock_art()
    sprites = {}

    def paint(pose, index):
        image = canvas.copy()
        floating = []
        x = X + pose.position * STEP + 6 if pose else 0
        y = 94 + math.sin(index * 0.23) * 3
        turn = 0
        if pose and pose.encounter:
            phase = pose.phase
            fade = math.sin(math.pi * phase)
            if pose.encounter.kind == "asteroids":
                y += 14 * fade
                turn = round(12 * math.sin(2 * math.pi * phase))
            else:
                y += 10 * math.sin(4 * math.pi * phase) * fade
                turn = round(8 * math.sin(4 * math.pi * phase) * fade)
        if pose and (pose.beam or pose.pulse):
            light = Image.new("RGBA", image.size)
            ray = ImageDraw.Draw(light)
            if pose.beam:
                top = round(y + pose.size * 0.22)
                for row in range(top, 284):
                    offset = (row - top) / (284 - top)
                    spread = pose.size * 0.075 + offset * 18
                    alpha = round(
                        (65 + 15 * math.sin(index * 0.4 + offset * 10))
                        * (1 - offset * 0.80)
                    )
                    ray.line(
                        (x - spread, row, x + spread, row),
                        fill=(*colors["beam"], alpha),
                    )
            if pose.pulse:
                radius = pose.size * 0.49
                ray.ellipse(
                    (x - radius, y - radius * 0.58, x + radius, y + radius * 0.58),
                    outline=(*colors["beam"], 105),
                    width=2,
                )
            image = Image.alpha_composite(image.convert("RGBA"), light).convert("RGB")
        pen = ImageDraw.Draw(image)
        for col, row, level in cells:
            gx, gy = X + col * STEP, Y + row * STEP
            lift = pose.beam if pose and col == pose.week and level else 0
            color = colors["levels"][
                0 if lift or column_collected(pose, col) else level
            ]
            pen.rounded_rectangle((gx, gy, gx + 12, gy + 12), radius=2, fill=color)
            if lift:
                offset = lift**1.3
                ox = gx + (x - gx - 5) * offset
                oy = gy - (gy - y - 23) * offset
                floating.append((ox, oy, level, offset))
        for ox, oy, level, shift in floating:
            side = 12 - 5 * shift
            pen.rounded_rectangle(
                (ox, oy, ox + side, oy + side),
                radius=2,
                fill=colors["levels"][level],
                outline=colors["accent"],
            )
        if pose:
            if pose.encounter:
                action_layer(image, x, y, pose, opponent, rock)
            if pose.size not in sprites:
                sprites[pose.size] = art.resize(
                    (pose.size, round(pose.size * art.height / art.width)),
                    Image.Resampling.LANCZOS,
                )
            sprite = sprites[pose.size]
            if turn:
                sprite = sprite.rotate(turn, Image.Resampling.BICUBIC, expand=True)
            left = max(3, min(W - sprite.width - 3, round(x - sprite.width / 2)))
            top = max(49, round(y - sprite.height / 2))
            image.paste(sprite, (left, top), sprite)
            if pose.dialogue:
                speaker, words = pose.dialogue
                sx, sy = rival_position(x, pose.phase) if speaker == "rival" else (x, y)
                speech_bubble(image, sx, sy, speaker, words, theme)
        return image

    still = paint(None, 0)
    neutral = WINDOW_THEMES[theme]
    mask, chrome = artwork(still.size, neutral)

    def style(image):
        return transform(image, neutral, mask, chrome)

    style(still).save(output / f"contributions-{theme}.png", optimize=True)
    frames = [paint(pose, index) for index, pose in enumerate(poses)]
    write_rounds(output / f"contributions-{theme}.gif", frames, poses, paint, style)
