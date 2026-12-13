"""The 2D artwork drawn with PIL: the credit card's faces, the TV's news graphic, the phone screens (rate
change, holiday sale notifications, the payday loan) and the letter that comes with the new card.

All generic: no real bank, card network, shop, lender or channel."""
import math, os

from PIL import Image, ImageDraw, ImageFont, ImageFilter

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
EXPIRY = "11/26"
LAST4 = "2291"


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient(W, H, top, bottom, horizontal=False):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    n = W if horizontal else H
    for i in range(n):
        u = i / max(1, n - 1)
        c = tuple(int(a + (b - a) * u) for a, b in zip(top, bottom))
        if horizontal:
            d.line((i, 0, i, H), fill=c)
        else:
            d.line((0, i, W, i), fill=c)
    return im


# ============================================================================= the card
def card_front(path, W=1712, H=1080):
    im = gradient(W, H, (36, 96, 210), (20, 190, 200), horizontal=True)
    d = ImageDraw.Draw(im, "RGBA")
    for k in range(14):                                  # soft wave lines
        pts = [(x, H * 0.55 + 140 * math.sin(x / 260 + k * 0.35) + k * 22) for x in range(0, W + 20, 20)]
        d.line(pts, fill=(255, 255, 255, 18), width=3)
    d.text((90, 95), "PLATINUM", font=font(BOLD, 62), fill=(232, 236, 240))
    d.text((92, 168), "REWARDS", font=font(REG, 38), fill=(200, 214, 224))
    # chip
    cx, cy = 150, 360
    d.rounded_rectangle((cx, cy, cx + 220, cy + 165), 26, fill=(212, 178, 98), outline=(160, 128, 60), width=4)
    for yy in (cy + 55, cy + 110):
        d.line((cx, yy, cx + 220, yy), fill=(150, 118, 55), width=4)
    d.line((cx + 110, cy, cx + 110, cy + 165), fill=(150, 118, 55), width=4)
    d.rounded_rectangle((cx + 70, cy + 40, cx + 150, cy + 125), 14, outline=(150, 118, 55), width=4)
    # contactless arcs
    for r in (40, 70, 100):
        d.arc((cx + 300 - r, cy + 82 - r, cx + 300 + r, cy + 82 + r), -50, 50, fill=(225, 230, 235), width=9)
    # number, expiry, name (embossed look: a dark offset then silver)
    num = "4921  0372  8815  " + LAST4
    f = font(MONO, 104)
    for off, col in (((4, 4), (10, 20, 30)), ((0, 0), (226, 230, 236))):
        d.text((120 + off[0], 620 + off[1]), num, font=f, fill=col)
    fs = font(BOLD, 30)
    d.text((760, 790), "VALID", font=fs, fill=(200, 210, 220)); d.text((760, 824), "THRU", font=fs, fill=(200, 210, 220))
    for off, col in (((3, 3), (10, 20, 30)), ((0, 0), (236, 238, 242))):
        d.text((870 + off[0], 784 + off[1]), EXPIRY, font=font(MONO, 76), fill=col)
        d.text((120 + off[0], 900 + off[1]), "R. PENNY", font=font(MONO, 72), fill=col)
    im.save(path)
    return path


def card_back(path, W=1712, H=1080):
    im = gradient(W, H, (20, 40, 78), (14, 70, 96), horizontal=True)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 120, W, 320), fill=(12, 12, 14))
    d.rectangle((90, 430, 1150, 560), fill=(236, 232, 222))
    for k in range(0, 1060, 24):
        d.line((90 + k, 430, 90 + k + 40, 560), fill=(214, 206, 196), width=6)
    d.rectangle((1180, 440, 1400, 550), fill=(250, 250, 250))
    d.text((1210, 462), "618", font=font(MONO, 64), fill=(20, 20, 20))
    d.text((90, 700), "Authorized signature. Not valid unless signed.", font=font(REG, 40), fill=(200, 210, 220))
    im.save(path)
    return path


# ============================================================================= the TV
def tv_news(path, W=1600, H=930):
    im = gradient(W, H, (10, 22, 52), (24, 50, 98))
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, W, 80):
        d.line((x, 0, x, H), fill=(255, 255, 255, 10), width=2)
    for y in range(0, H, 80):
        d.line((0, y, W, y), fill=(255, 255, 255, 10), width=2)
    # the chart on the right: a line that climbs in steps, a big red arrow
    x0, y0, x1, y1 = 1130, 150, 1540, 540
    d.rectangle((x0, y0, x1, y1), fill=(255, 255, 255, 12))
    steps = [0.82, 0.8, 0.7, 0.7, 0.58, 0.58, 0.46, 0.46, 0.3, 0.3, 0.12]
    pts = []
    for i, v in enumerate(steps):
        pts.append((x0 + 20 + (x1 - x0 - 40) * i / (len(steps) - 1), y0 + (y1 - y0) * v))
    d.line(pts, fill=(255, 70, 60), width=12, joint="curve")
    d.polygon([(x1 - 60, y0 + 18), (x1 + 12, y0 + 40), (x1 - 42, y0 + 96)], fill=(255, 70, 60))
    d.text(((x0 + x1) // 2, y1 + 40), "INTEREST RATES", font=font(BOLD, 36), fill=(220, 228, 240), anchor="mm")
    # BREAKING tag and the headline
    d.rectangle((60, 150, 470, 230), fill=(205, 22, 28))
    d.text((265, 190), "BREAKING NEWS", font=font(BOLD, 46), fill=(255, 255, 255), anchor="mm")
    d.text((60, 268), "FED RAISES", font=font(BOLD, 118), fill=(255, 255, 255))
    d.text((60, 404), "RATES AGAIN", font=font(BOLD, 118), fill=(255, 255, 255))
    d.text((64, 580), "Borrowing costs climb again", font=font(REG, 40), fill=(196, 210, 230))
    # lower third: LIVE and the ticker
    d.rectangle((0, H - 170, W, H - 80), fill=(240, 242, 246))
    d.rectangle((0, H - 170, 160, H - 80), fill=(205, 22, 28))
    d.text((80, H - 125), "LIVE", font=font(BOLD, 52), fill=(255, 255, 255), anchor="mm")
    d.text((190, H - 125), "Rate decision: + 0.25 point", font=font(BOLD, 50), fill=(20, 26, 40), anchor="lm")
    d.rectangle((0, H - 80, W, H), fill=(14, 20, 34))
    d.text((40, H - 40), "PRIME RATE ▲      MORTGAGE RATES ▲      CREDIT CARD APRs ▲",
           font=font(BOLD, 36), fill=(255, 200, 70), anchor="lm")
    im.save(path)
    return path


# ============================================================================= the phone
PW, PH = 540, 1170


def _status(d, t="2:14"):
    d.text((44, 30), t, font=font(BOLD, 30), fill=(20, 20, 24))
    d.rectangle((PW - 92, 34, PW - 46, 56), outline=(20, 20, 24), width=3)
    d.rectangle((PW - 88, 38, PW - 60, 52), fill=(20, 20, 24))


def phone_apr(path, stage):
    """The card's app: the purchase APR, before (stage 0) and after (stage 1) the rate change."""
    im = Image.new("RGB", (PW, PH), (244, 245, 248))
    d = ImageDraw.Draw(im)
    _status(d)
    d.text((PW // 2, 120), "Credit card •••• " + LAST4, font=font(BOLD, 34), fill=(20, 24, 34), anchor="mm")
    # the card
    d.rounded_rectangle((70, 170, PW - 70, 170 + 250), 22, fill=(20, 52, 92))
    d.text((100, 200), "PLATINUM", font=font(BOLD, 30), fill=(230, 236, 240))
    d.text((100, 360), "•••• " + LAST4, font=font(MONO, 36), fill=(230, 236, 240))
    d.rounded_rectangle((100, 260, 170, 312), 8, fill=(212, 178, 98))
    d.text((PW // 2, 500), "Purchase APR", font=font(REG, 36), fill=(90, 96, 110), anchor="mm")
    if stage == 0:
        d.text((PW // 2, 600), "24.99%", font=font(BOLD, 110), fill=(20, 24, 34), anchor="mm")
    else:
        d.text((PW // 2, 590), "30.24%", font=font(BOLD, 116), fill=(214, 30, 30), anchor="mm")
        d.text((PW // 2, 680), "▲  was 24.99%", font=font(BOLD, 34), fill=(214, 30, 30), anchor="mm")
        d.rounded_rectangle((44, 760, PW - 44, 960), 22, fill=(255, 236, 232), outline=(230, 120, 110), width=3)
        d.text((70, 790), "Rate change notice", font=font(BOLD, 32), fill=(150, 30, 26))
        for i, line in enumerate(("Your APR follows the Prime", "Rate, and the Prime Rate", "just went up.")):
            d.text((70, 838 + i * 38), line, font=font(REG, 28), fill=(70, 40, 40))
    d.rounded_rectangle((60, PH - 150, PW - 60, PH - 70), 40, fill=(20, 52, 92))
    d.text((PW // 2, PH - 110), "Make a payment", font=font(BOLD, 34), fill=(255, 255, 255), anchor="mm")
    im.save(path)
    return path


def phone_sales(path, n):
    """Lock screen with n of the holiday sale notifications stacked up."""
    im = gradient(PW, PH, (30, 40, 70), (90, 50, 80))
    d = ImageDraw.Draw(im, "RGBA")
    d.text((PW // 2, 150), "7:12", font=font(REG, 120), fill=(240, 242, 248), anchor="mm")
    d.text((PW // 2, 240), "Saturday, December 19", font=font(REG, 30), fill=(220, 222, 232), anchor="mm")
    notes = [("SHOP", "HOLIDAY SALE: 70% OFF", "Everything. Today only."),
             ("SHOP", "DOORBUSTERS END TONIGHT", "Your size is almost gone"),
             ("SHOP", "Your cart misses you", "4 items waiting, prices dropped")]
    y = 320
    for k in range(n):
        app, title, body = notes[k]
        d.rounded_rectangle((24, y, PW - 24, y + 170), 30, fill=(250, 250, 252, 235))
        d.rounded_rectangle((48, y + 24, 92, y + 68), 10, fill=(220, 40, 40))
        d.text((70, y + 46), "%", font=font(BOLD, 28), fill=(255, 255, 255), anchor="mm")
        d.text((108, y + 46), app, font=font(BOLD, 24), fill=(110, 110, 120), anchor="lm")
        d.text((PW - 48, y + 46), "now", font=font(REG, 24), fill=(110, 110, 120), anchor="rm")
        d.text((48, y + 100), title, font=font(BOLD, 31 if len(title) < 20 else 25), fill=(20, 20, 26), anchor="lm")
        d.text((48, y + 140), body, font=font(REG, 26), fill=(60, 60, 70), anchor="lm")
        y += 190
    im.save(path)
    return path


def phone_loan(path, stage):
    """A payday loan app: the offer (stage 0, ACCEPT pressed in stage 1) and the money sent (stage 2)."""
    im = Image.new("RGB", (PW, PH), (250, 248, 240))
    d = ImageDraw.Draw(im)
    _status(d, "7:14")
    d.rectangle((0, 80, PW, 200), fill=(30, 140, 70))
    d.text((PW // 2, 140), "PAYDAY LOAN", font=font(BOLD, 44), fill=(255, 255, 255), anchor="mm")
    if stage < 2:
        d.text((PW // 2, 270), "Cash today. No credit check.", font=font(REG, 30), fill=(60, 60, 60), anchor="mm")
        d.text((PW // 2, 390), "$500", font=font(BOLD, 150), fill=(20, 20, 20), anchor="mm")
        d.rounded_rectangle((50, 500, PW - 50, 700), 26, fill=(255, 238, 230), outline=(220, 90, 60), width=4)
        d.text((PW // 2, 545), "APR", font=font(BOLD, 40), fill=(170, 40, 20), anchor="mm")
        d.text((PW // 2, 630), "400%", font=font(BOLD, 120), fill=(210, 30, 20), anchor="mm")
        d.text((PW // 2, 760), "Repay $575 in 14 days", font=font(REG, 32), fill=(70, 70, 70), anchor="mm")
        col = (20, 110, 50) if stage == 1 else (30, 160, 80)
        d.rounded_rectangle((60, PH - 270, PW - 60, PH - 160), 55, fill=col)
        d.text((PW // 2, PH - 215), "ACCEPT", font=font(BOLD, 52), fill=(255, 255, 255), anchor="mm")
    else:
        d.ellipse((PW // 2 - 110, 300, PW // 2 + 110, 520), fill=(30, 160, 80))
        d.text((PW // 2, 410), "✓", font=font(BOLD, 150), fill=(255, 255, 255), anchor="mm")
        d.text((PW // 2, 600), "APPROVED", font=font(BOLD, 70), fill=(20, 20, 20), anchor="mm")
        d.text((PW // 2, 690), "$500 sent to you", font=font(REG, 36), fill=(60, 60, 60), anchor="mm")
        d.text((PW // 2, 800), "APR 400%", font=font(BOLD, 64), fill=(210, 30, 20), anchor="mm")
    im.save(path)
    return path


# ============================================================================= the letter
def letter(path, W=1100, H=1420):
    im = Image.new("RGB", (W, H), (246, 244, 238))
    d = ImageDraw.Draw(im)
    d.text((80, 80), "Your new card is here!", font=font(BOLD, 64), fill=(20, 40, 80))
    d.text((80, 175), "Peel it off, sign the back and start spending.", font=font(REG, 34), fill=(70, 70, 80))
    d.rounded_rectangle((250, 260, 850, 640), 30, outline=(200, 196, 188), width=4)       # where the card sits
    d.rounded_rectangle((80, 740, W - 80, 1010), 24, fill=(255, 236, 230), outline=(210, 70, 50), width=5)
    d.text((W // 2, 800), "Purchase APR", font=font(BOLD, 46), fill=(150, 30, 20), anchor="mm")
    d.text((W // 2, 915), "34.99%", font=font(BOLD, 150), fill=(205, 25, 20), anchor="mm")
    for i, line in enumerate(("Your rate follows the Prime Rate. When the Fed",
                              "raises rates, your APR goes up too.")):
        d.text((80, 1090 + i * 50), line, font=font(REG, 34), fill=(70, 70, 80))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(path)
    return path


# ============================================================================= the plan, the sign
def plan_paper(path, W=850, H=1100):
    """A sheet headed THE PLAN with a scribbled checklist."""
    im = Image.new("RGB", (W, H), (248, 247, 240))
    d = ImageDraw.Draw(im)
    for y in range(160, H, 64):
        d.line((40, y, W - 40, y), fill=(180, 200, 230), width=3)
    d.line((110, 0, 110, H), fill=(230, 150, 150), width=3)
    d.text((W // 2, 92), "THE PLAN", font=font(BOLD, 120), fill=(25, 30, 60), anchor="mm")
    items = ["1. freeze card", "2. bury card", "3. concrete", "4. shed", "5. NO spending"]
    for i, t in enumerate(items):
        d.text((140, 230 + i * 128), t, font=font(BOLD, 70), fill=(30, 40, 110))
        d.line((140, 300 + i * 128, 140 + 40 * len(t), 296 + i * 128), fill=(30, 40, 110), width=4)
    im.save(path)
    return path


def wealth_sign(path, W=1200, H=300):
    """A painted board for over the shed door."""
    im = Image.new("RGB", (W, H), (120, 82, 46))
    d = ImageDraw.Draw(im)
    for y in range(0, H, 20):
        d.line((0, y + 8, W, y + 4), fill=(104, 70, 38), width=3)
    d.rectangle((14, 14, W - 14, H - 14), outline=(236, 222, 190), width=10)
    d.text((W // 2, H // 2 + 4), "WEALTH", font=font(BOLD, 190), fill=(244, 232, 200), anchor="mm")
    im.save(path)
    return path


def all_images(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    P = lambda n: os.path.join(out_dir, n)       # noqa: E731
    return {"card_front": card_front(P("card_front.png")), "card_back": card_back(P("card_back.png")),
            "tv": tv_news(P("tv_news.png")),
            "apr0": phone_apr(P("apr0.png"), 0), "apr1": phone_apr(P("apr1.png"), 1),
            "sale1": phone_sales(P("sale1.png"), 1), "sale2": phone_sales(P("sale2.png"), 2), "sale3": phone_sales(P("sale3.png"), 3),
            "loan0": phone_loan(P("loan0.png"), 0), "loan1": phone_loan(P("loan1.png"), 1), "loan2": phone_loan(P("loan2.png"), 2),
            "letter": letter(P("letter.png")), "plan": plan_paper(P("plan.png")), "sign": wealth_sign(P("sign.png"))}


if __name__ == "__main__":
    import sys
    print(all_images(sys.argv[1]))
