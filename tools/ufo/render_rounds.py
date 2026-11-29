from dataclasses import replace
import random

import numpy as np
from PIL import GifImagePlugin, Image

CHOICES = (
    ("fuckkkk", "ừ hứm", "ezz gameeee"),
    ("bruh hụt nữa", "suýt nha", "gg ez"),
    ("đứng yên coi", "né nhẹ", "lần sau nha"),
    ("trời ơi hụt!", "chưa tới đâu", "xong game!"),
)
CUES = {
    ("rival", "fuckkkk"): 0,
    ("pilot", "ừ hứm"): 1,
    ("pilot", "ezz gameeee"): 2,
}


def dialogue_rounds(seed):
    order = list(CHOICES)
    random.Random(seed).shuffle(order)
    return order


def words_for(dialogue, lines):
    if dialogue is None:
        return None
    return dialogue[0], lines[CUES[dialogue]]


def write_rounds(destination, frames, poses, paint, convert):
    """Write one looping GIF with each unchanged frame reused across all four flights."""
    # Sample all scene palettes once, including bubble fills and fine accent colors.
    samples = [
        frames[index]
        for index in (0, len(frames) // 3, len(frames) * 2 // 3, len(frames) - 1)
    ]
    cue_indices = {}
    for index, pose in enumerate(poses):
        if pose.dialogue:
            cue_indices.setdefault(pose.dialogue, index)
    rounds = dialogue_rounds(428) if cue_indices else [CHOICES[0]]
    samples += [frames[index] for index in cue_indices.values()]
    width, height = frames[0].size
    sheet = Image.new("RGB", (width, height * len(samples)))
    for i, frame in enumerate(samples):
        sheet.paste(convert(frame).convert("RGB"), (0, i * height))
    palette = sheet.quantize(colors=248, dither=Image.Dither.NONE)
    colors = palette.getpalette()

    def encode(frame):
        frame = convert(frame)
        p = frame.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
        pixels = np.asarray(p).copy()
        pixels[pixels == 255] = 254
        pixels[np.asarray(frame.getchannel("A")) < 128] = 255
        return pixels

    stored = [encode(frame) for frame in frames]
    previous = None
    with destination.open("wb") as out:
        for lines in rounds:
            for index, pose in enumerate(poses):
                line = words_for(pose.dialogue, lines)
                if line == pose.dialogue:
                    pixels = stored[index]
                else:
                    modified = paint(replace(pose, dialogue=line), index)
                    pixels = encode(modified)
                if previous is None:
                    image = Image.fromarray(pixels, mode="P")
                    image.putpalette(colors)
                    header, _ = GifImagePlugin.getheader(
                        image,
                        info={
                            "version": b"89a",
                            "loop": 0,
                            "background": 255,
                            "transparency": 255,
                        },
                    )
                    out.writelines(header)
                    left, top, right, bottom = 0, 0, width, height
                else:
                    change = pixels != previous
                    if change.any():
                        ys = np.flatnonzero(change.any(axis=1))
                        xs = np.flatnonzero(change.any(axis=0))
                        left, top, right, bottom = xs[0], ys[0], xs[-1] + 1, ys[-1] + 1
                    else:
                        left, top, right, bottom = 0, 0, 1, 1
                region = Image.fromarray(pixels[top:bottom, left:right], mode="P")
                region.putpalette(colors)
                out.writelines(
                    GifImagePlugin.getdata(
                        region,
                        offset=(int(left), int(top)),
                        duration=pose.duration,
                        disposal=1,
                        transparency=255,
                        optimize=False,
                    )
                )
                previous = pixels
        out.write(b";")
