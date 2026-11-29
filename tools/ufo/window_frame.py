import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

TITLE_HEIGHT = 45
RADIUS = 16
FONT = "/usr/share/fonts/truetype/ubuntu/UbuntuSans[wdth,wght].ttf"
THEMES = {
    "light": dict(
        body="#f5f5f6",
        top="#f1f1f3",
        bottom="#e3e3e7",
        border="#b8b8c1",
        separator="#c8c8cf",
        text="#2d2f36",
        detail="#45484f",
    ),
    "dark": dict(
        body="#202125",
        top="#3b3c42",
        bottom="#303137",
        border="#575860",
        separator="#18191d",
        text="#f0f0f3",
        detail="#d1d2d9",
    ),
}
LIGHTS = (("#ff6059", "#df4a47"), ("#ffbd2f", "#dca326"), ("#2acb47", "#22ac3b"))


def font(size, bold=False):
    face = ImageFont.truetype(FONT, size)
    face.set_variation_by_name("Bold" if bold else "Regular")
    return face


def artwork(size, colors):
    width, height = size
    scale = 3
    mask = Image.new("L", (width * scale, height * scale))
    window = ImageDraw.Draw(mask)
    window.rounded_rectangle(
        (0, 0, width * scale - 1, height * scale - 1), radius=RADIUS * scale, fill=255
    )
    mask = mask.resize(size, Image.Resampling.LANCZOS)

    chrome = Image.new("RGBA", (width * scale, height * scale))
    draw = ImageDraw.Draw(chrome)
    start = np.asarray(ImageColor.getrgb(colors["top"]), dtype=float)
    end = np.asarray(ImageColor.getrgb(colors["bottom"]), dtype=float)
    for row in range(TITLE_HEIGHT * scale):
        blend = row / (TITLE_HEIGHT * scale - 1)
        color = tuple(np.rint(start + (end - start) * blend).astype(int)) + (255,)
        draw.line((0, row, width * scale - 1, row), fill=color)
    draw.line(
        (0, TITLE_HEIGHT * scale, width * scale - 1, TITLE_HEIGHT * scale),
        fill=colors["separator"],
        width=scale,
    )
    for x, (fill, stroke) in zip((22, 43, 64), LIGHTS):
        draw.ellipse(
            ((x - 6) * scale, 17 * scale, (x + 6) * scale, 29 * scale),
            fill=fill,
            outline=stroke,
            width=scale // 2,
        )
    title, detail = "activity / orbit", "GITHUB CONTRIBUTIONS"
    draw.text(
        (width * scale // 2, 23 * scale),
        title,
        font=font(15 * scale, True),
        fill=colors["text"],
        anchor="mm",
    )
    draw.text(
        ((width - 26) * scale, 23 * scale),
        detail,
        font=font(13 * scale),
        fill=colors["detail"],
        anchor="rm",
    )
    draw.rounded_rectangle(
        (1, 1, width * scale - 2, height * scale - 2),
        radius=RADIUS * scale,
        outline=colors["border"],
        width=scale + 1,
    )
    return mask, chrome.resize(size, Image.Resampling.LANCZOS)


def transform(image, colors, mask, chrome):
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32).copy()
    old = rgb[60, 10].copy()
    neutral = np.asarray(ImageColor.getrgb(colors["body"]), dtype=np.float32)
    # Move background and neighboring antialias colors toward neutral but retain acrylic beam accents.
    delta = neutral - old
    rgb[: TITLE_HEIGHT + 3] = old
    rgb[TITLE_HEIGHT + 1 :, :2] = old
    rgb[TITLE_HEIGHT + 1 :, -2:] = old
    rgb[-2:, :] = old
    nearby = np.linalg.norm(rgb - old, axis=2)
    weights = (1 - np.clip(nearby / 100, 0, 1))[..., None]
    body = np.rint(np.clip(rgb + weights * delta, 0, 255)).astype(np.uint8)
    frame = Image.alpha_composite(Image.fromarray(body).convert("RGBA"), chrome)
    frame.putalpha(mask)
    return frame
