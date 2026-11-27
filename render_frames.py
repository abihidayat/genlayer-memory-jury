#!/usr/bin/env python3
"""Render the 7 MemoryJury demo-video scenes as 1280x720 PNG frames (PIL).
Logos: official SVGs/PNG from internetcourt.org + genlayer.com, rendered onto
white badge cards so dark/light marks stay readable on the dark background.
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
TEAL = (57, 201, 177)   # GenLayer builder-wg teal accent
GOLD = (241, 196, 15)

OUT = "/home/hatch/workspace/genlayer/internet-court/video-frames-w2"
LOGOS = "/tmp/logos"
os.makedirs(OUT, exist_ok=True)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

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

def badge(img, logo_path, box, bg=(255, 255, 255)):
    """Paste a logo centered in a rounded card (bg chosen per logo so light
    and dark marks both stay readable)."""
    x, y, w, h = box
    card = Image.new("RGB", (w, h), bg)
    logo = Image.open(logo_path).convert("RGBA")
    lw, lh = logo.size
    scale = min((w - 36) / lw, (h - 24) / lh)
    logo = logo.resize((int(lw * scale), int(lh * scale)), Image.LANCZOS)
    card.paste(logo, ((w - logo.width) // 2, (h - logo.height) // 2), logo)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=18, fill=255)
    img.paste(card, (x, y), mask)

def logo_row(img, y=560, h=96):
    # Badge cards pre-rendered in the W1 frames; cropped from video-frames/s1.png
    # (cards at x=105/475/845, y=470, 330x96) — /tmp/logos originals were lost.
    bw, gap = 330, 40
    total = bw * 3 + gap * 2
    x0 = (W - total) // 2
    cards = [Image.open(f"{LOGOS}/ic-logo.png").convert("RGB"),
             Image.open(f"{LOGOS}/gl-logo-black.png").convert("RGB"),
             Image.open(f"{LOGOS}/cm-logo.png").convert("RGB")]
    for i, card in enumerate(cards):
        img.paste(card, (x0 + i * (bw + gap), y))
    d = ImageDraw.Draw(img)
    labels = ["INTERNET COURT", "GENLAYER", "COLLECTIVE MEMORY"]
    for i, lab in enumerate(labels):
        f = font(FB, 20)
        tw = d.textlength(lab, font=f)
        d.text((x0 + i * (bw + gap) + (bw - tw) / 2, y + h + 12), lab, font=f, fill=MUTED)

def title_block(d, kicker, title, sub, y=90):
    f = font(FB, 30)
    d.text((90, y), kicker, font=f, fill=TEAL)
    f = font(FB, 64)
    d.text((90, y + 44), title, font=f, fill=WHITE)
    f = font(FR, 30)
    for i, line in enumerate(wrap(d, sub, f, W - 180)):
        d.text((90, y + 140 + i * 42), line, font=f, fill=MUTED)

def scene1():
    img, d = base()
    f = font(FB, 88)
    t = "MemoryJury"
    d.text(((W - d.textlength(t, font=f)) / 2, 120), t, font=f, fill=WHITE)
    f = font(FR, 30)
    sub = "An Internet Court jury for Collective Memory records — judged on GenLayer"
    for i, line in enumerate(wrap(d, sub, f, 1000)):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, 250 + i * 42), line, font=f, fill=MUTED)
    f = font(FB, 26)
    chip = "GENLAYER INTELLIGENT CONTRACT  •  STUDIONET  •  LIVE ON-CHAIN"
    tw = d.textlength(chip, font=f)
    d.text(((W - tw) / 2, 380), chip, font=f, fill=GOLD)
    logo_row(img, y=470, h=96)
    img.save(f"{OUT}/s1.png")

def scene2():
    img, d = base()
    title_block(d, "THE PROBLEM", "Contested memories.", "Collective Memory holds 1M+ staked, first-person records of real events. The most important records are also the most contested — competing claims, competing stakes. A memory layer that cannot sort that is just a comment section with a wallet.")
    f = font(FB, 34)
    d.text((90, 520), "Who judges what is true?", font=f, fill=WHITE)
    img.save(f"{OUT}/s2.png")

def scene3():
    img, d = base()
    title_block(d, "HOW IT WORKS", "Submit. Jury. Verdict.", "Anyone submits a record — a claim plus a public evidence URL. GenLayer validators fetch the evidence and an LLM jury rules on it. The verdict lands on-chain.")
    steps = [
        ("1  SUBMIT", "adjudicate(claim, evidence_url)", WHITE),
        ("2  JURY", "validators fetch evidence + LLM judges", WHITE),
        ("3  VERDICT", "SUPPORTED  /  REFUTED  /  INCONCLUSIVE", TEAL),
    ]
    y = 400
    for k, v, c in steps:
        d.rounded_rectangle([90, y, W - 90, y + 62], radius=12, fill=CARD)
        d.text((115, y + 16), k, font=font(FB, 26), fill=TEAL)
        d.text((330, y + 16), v, font=font(FM, 24), fill=c)
        y += 78
    img.save(f"{OUT}/s3.png")

def verdict_scene(path, kicker, title, claim, evidence, verdict, color, tx, counts):
    img, d = base()
    title_block(d, kicker, title, "")
    f = font(FR, 28)
    d.text((90, 250), "Claim:  " + claim, font=f, fill=WHITE)
    d.text((90, 296), "Evidence:  " + evidence, font=f, fill=MUTED)
    f = font(FB, 56)
    d.text((90, 370), "Verdict:  " + verdict, font=f, fill=color)
    f = font(FM, 24)
    d.text((90, 460), "tx " + tx, font=f, fill=MUTED)
    d.text((90, 500), counts, font=f, fill=MUTED)
    img.save(path)

def scene4():
    verdict_scene(f"{OUT}/s4.png", "LIVE — RECORD 1", "True record: SUPPORTED.",
        "\u201cThe Eiffel Tower is located in Paris, France.\u201d",
        "en.wikipedia.org/wiki/Eiffel_Tower",
        "SUPPORTED  (code 1)", GREEN,
        "0x9e88c9879fd9c44c6c576bf57be74af9e406dcb05b8f9a4590f5d731d1ec8ce6",
        "contract 0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF  •  records: 1")

def scene5():
    verdict_scene(f"{OUT}/s5.png", "LIVE — RECORD 2", "False record: REFUTED.",
        "\u201cThe Great Wall of China is located in Egypt.\u201d",
        "en.wikipedia.org/wiki/Great_Wall_of_China",
        "REFUTED  (code 2)", RED,
        "0x135da7c641c303aad5c548abf58c55044cac59b1a9bf76ef139ab00f6520f4e1",
        "records judged: 2  •  supported: 1  •  refuted: 1")

def scene6():
    img, d = base()
    title_block(d, "REPRODUCE IT", "Run the same demo.", "The CLI talks to the live contract on Studionet (chain 61999). Deploy your own copy or judge a new record in one command.")
    cmds = ["$ npm install", "$ node cli.mjs verdict",
            '$ node cli.mjs adjudicate "Your claim here" "https://evidence-url"']
    y = 400
    for c in cmds:
        d.rounded_rectangle([90, y, W - 90, y + 56], radius=10, fill=(0, 0, 0))
        d.text((115, y + 13), c, font=font(FM, 25), fill=(120, 220, 170))
        y += 70
    f = font(FR, 26)
    d.text((90, 620), "github.com/abihidayat/genlayer-memory-jury", font=f, fill=MUTED)
    img.save(f"{OUT}/s6.png")

def scene7():
    img, d = base()
    f = font(FB, 56)
    t = "Memory becomes evidence."
    d.text(((W - d.textlength(t, font=f)) / 2, 90), t, font=f, fill=WHITE)
    f = font(FR, 28)
    t2 = "Evidence gets a court that runs at internet speed."
    d.text(((W - d.textlength(t2, font=f)) / 2, 170), t2, font=f, fill=MUTED)
    logo_row(img, y=280, h=96)
    f = font(FM, 23)
    lines = ["contract  0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF  (Studionet 61999)",
             "explorer-studio.genlayer.com/address/0xfe768d82fDd5F20C0F4126c94dd4cf86D45b36aF"]
    y = 480
    for line in lines:
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, y), line, font=f, fill=MUTED)
        y += 36
    img.save(f"{OUT}/s7.png")

scene1(); scene2(); scene3(); scene4(); scene5(); scene6(); scene7()
print("frames written to", OUT)
