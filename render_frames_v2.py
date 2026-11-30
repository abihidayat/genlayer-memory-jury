#!/usr/bin/env python3
"""Render the 7 MemoryJury v2 "PanelJury" demo-video scenes as 1280x720 PNG
frames (PIL). Same visual language as the v1 recipe (dark bg, teal bars),
but the logo badges are replaced by a text brand row — the /tmp/logos
originals were lost, so no image asset is required.

7 scenes x 159 frames @ 30fps = 1113 frames = 37.1s (<=45s).
Encode with encode_video_v2.py (slow-zoom 1.00 -> 1.08, libx264).
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
BG = (11, 15, 20)
CARD = (22, 30, 40)
WHITE = (245, 247, 250)
MUTED = (160, 175, 190)
GREEN = (46, 204, 113)
RED = (231, 76, 60)
AMBER = (241, 196, 15)
TEAL = (57, 201, 177)
GOLD = (241, 196, 15)

OUT = "/home/hatch/workspace/genlayer/milestone-memoryjury-w2/video-frames-v2"
os.makedirs(OUT, exist_ok=True)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

V2 = "0xD6c810cCffFf605CE134aE65CF7A71D82b1E296C"
V1 = "0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def base():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=TEAL)
    d.rectangle([0, H - 8, W, H], fill=TEAL)
    return img, d


def brand_row(d, y=560):
    """Three text chips instead of the lost logo badges."""
    labels = ["INTERNET COURT", "GENLAYER", "COLLECTIVE MEMORY"]
    bw, gap = 330, 40
    total = bw * 3 + gap * 2
    x0 = (W - total) // 2
    for i, lab in enumerate(labels):
        x = x0 + i * (bw + gap)
        d.rounded_rectangle([x, y, x + bw, y + 64], radius=14, fill=CARD)
        f = font(FB, 22)
        tw = d.textlength(lab, font=f)
        d.text((x + (bw - tw) / 2, y + 19), lab, font=f, fill=WHITE)


def title_block(d, kicker, title, sub, y=90):
    d.text((90, y), kicker, font=font(FB, 30), fill=TEAL)
    d.text((90, y + 44), title, font=font(FB, 64), fill=WHITE)
    f = font(FR, 30)
    for i, line in enumerate(wrap(d, sub, f, W - 180)):
        d.text((90, y + 140 + i * 42), line, font=f, fill=MUTED)


def scene1():
    img, d = base()
    f = font(FB, 88)
    t = "MemoryJury v2"
    d.text(((W - d.textlength(t, font=f)) / 2, 110), t, font=f, fill=WHITE)
    f = font(FB, 44)
    t = "PanelJury — three jurors, one verdict"
    d.text(((W - d.textlength(t, font=f)) / 2, 230), t, font=f, fill=TEAL)
    f = font(FR, 30)
    sub = "A milestone on the accepted MemoryJury (type 41, a859f136): the single-judge verdict becomes a 3-juror panel with a 2-of-3 majority, an on-chain audit trail, and a public dashboard."
    for i, line in enumerate(wrap(d, sub, f, 1000)):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, 320 + i * 42), line, font=f, fill=MUTED)
    f = font(FB, 26)
    chip = "MILESTONE  •  TYPE 47  •  STUDIONET  •  LIVE ON-CHAIN"
    tw = d.textlength(chip, font=f)
    d.text(((W - tw) / 2, 470), chip, font=f, fill=GOLD)
    brand_row(d, y=560)
    img.save(f"{OUT}/s1.png")


def scene2():
    img, d = base()
    title_block(d, "THE PROBLEM", "One judge can be wrong.",
                "v1 ruled with one LLM call and strict_eq on a single verdict word. If validators disagreed on that one word, the transaction could not reach consensus — leader rotates, then the verdict goes undetermined. One flipped word killed the whole judgement.")
    f = font(FB, 34)
    d.text((90, 520), "One disagreement = no verdict at all.", font=f, fill=WHITE)
    img.save(f"{OUT}/s2.png")


def scene3():
    img, d = base()
    title_block(d, "HOW IT WORKS", "Three jurors. Majority rules.",
                "One nondet block, three role prompts over the same evidence page. The majority is computed deterministically; the validator accepts iff the majority matches and at least 2 of 3 votes match. One flipped vote is tolerated.")
    jurors = [
        ("STRICT", "literalist — only what the page EXPLICITLY states", WHITE),
        ("CONTEXT", "contextualist — the page as a whole, incl. implication", WHITE),
        ("SKEPTIC", "contradiction-hunter — qualifiers, gaps, conflicts", WHITE),
    ]
    y = 400
    for k, v, c in jurors:
        d.rounded_rectangle([90, y, W - 90, y + 62], radius=12, fill=CARD)
        d.text((115, y + 16), k, font=font(FB, 26), fill=TEAL)
        d.text((330, y + 16), v, font=font(FR, 24), fill=c)
        y += 78
    img.save(f"{OUT}/s3.png")


def verdict_scene(path, kicker, title, claim, evidence, verdict, color,
                  split, tx, counts):
    img, d = base()
    title_block(d, kicker, title, "")
    f = font(FR, 28)
    d.text((90, 250), "Claim:  " + claim, font=f, fill=WHITE)
    d.text((90, 296), "Evidence:  " + evidence, font=f, fill=MUTED)
    f = font(FB, 56)
    d.text((90, 360), "Verdict:  " + verdict, font=f, fill=color)
    f = font(FR, 24)
    lines = wrap(d, split, f, W - 180)
    y = 445
    for line in lines:
        d.text((90, y), line, font=f, fill=WHITE)
        y += 38
    f = font(FM, 24)
    d.text((90, y + 12), "tx " + tx, font=f, fill=MUTED)
    d.text((90, y + 52), counts, font=f, fill=MUTED)
    img.save(path)


def scene4():
    verdict_scene(f"{OUT}/s4.png", "LIVE — RECORD 1", "True record: SUPPORTED.",
                  "\u201cThe Eiffel Tower is located in Paris, France.\u201d",
                  "en.wikipedia.org/wiki/Eiffel_Tower",
                  "SUPPORTED  (code 1)", GREEN,
                  "STRICT: SUPPORTED  •  CONTEXT: SUPPORTED  •  SKEPTIC: SUPPORTED  (3-0, unanimous)",
                  "0x277caeafc9cfb23036d2fa64ab83a7a872f833805aba7e7de7f1e048228c6778",
                  "contract 0xD6c8…296C  •  records: 1  •  deploy tx (constructor panel)")


def scene5():
    verdict_scene(f"{OUT}/s5.png", "LIVE — RECORD 2", "False record: REFUTED.",
                  "\u201cThe Great Wall of China is located in Egypt.\u201d",
                  "en.wikipedia.org/wiki/Great_Wall_of_China",
                  "REFUTED  (code 2)", RED,
                  "STRICT: REFUTED  •  CONTEXT: REFUTED  •  SKEPTIC: REFUTED  (3-0, unanimous)",
                  "0xf72f6b827ea91bb335da6b61982f3ccecd61743a6b755c914b599f7202206c1c",
                  "records judged: 2  •  supported: 1  •  refuted: 1")


def scene6():
    verdict_scene(f"{OUT}/s6.png", "LIVE — RECORD 3", "The panel disagrees.",
                  "\u201cCoffee was first discovered in Ethiopia.\u201d",
                  "en.wikipedia.org/wiki/Coffee",
                  "INCONCLUSIVE  (code 3)", AMBER,
                  "STRICT: REFUTED  •  CONTEXT: INCONCLUSIVE  •  SKEPTIC: INCONCLUSIVE  (2-1 dissent)",
                  "0xfd02c88efb4dff9945943da3fb4878e0cf7b5788d073922e327c73f36c171123",
                  "records judged: 3  •  dissent: 1  •  unanimous: 2  •  the chain records the split")


def scene7():
    img, d = base()
    title_block(d, "REPRODUCE IT", "Run the same panel.",
                "Read-only dashboard + CLI talk to the live contract on Studionet (chain 61999). Judge a new record in one command.")
    cmds = ["$ node cli.mjs panel",
            '$ node cli.mjs adjudicate "Your claim here" "https://evidence-url"']
    y = 400
    for c in cmds:
        d.rounded_rectangle([90, y, W - 90, y + 56], radius=10, fill=(0, 0, 0))
        d.text((115, y + 13), c, font=font(FM, 25), fill=(120, 220, 170))
        y += 70
    f = font(FR, 26)
    d.text((90, 560), "github.com/abihidayat/genlayer-memory-jury  (branch panel-v2)",
           font=f, fill=MUTED)
    f = font(FM, 22)
    d.text((90, 610), "contract  " + V2 + "  (Studionet 61999)",
           font=f, fill=MUTED)
    img.save(f"{OUT}/s7.png")


scene1(); scene2(); scene3(); scene4(); scene5(); scene6(); scene7()
print("frames written to", OUT)
