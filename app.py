import io
import os
import httpx
import base64
from flask import Flask, Response, jsonify, request
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, request, send_file, jsonify
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import os, time, requests
from concurrent.futures import ThreadPoolExecutor

# ================= ADJUSTMENT SETTINGS =================

AVATAR_ZOOM = 1.26
AVATAR_SHIFT_Y = 0
AVATAR_SHIFT_X = 0

BANNER_START_X = 0.25

BANNER_START_Y = 0.29

BANNER_END_X = 0.81

BANNER_END_Y = 0.65

# ================= OUTFIT SETTINGS =================
OUTFIT_BACKGROUND_FILENAME = "outfit.png"
OUTFIT_WATERMARK_FILENAME = "wm.png"
OUTFIT_CANVAS_SIZE = (800, 800)
OUTFIT_BACKGROUND_MODE = "cover"

# ========================================================================

app = Flask(__name__)

@app.after_request
def add_cors_headers(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "*"
    return resp

INFO_API_URL = "https://ff-info.altalimul.online/player-info"
BASE64 = "aHR0cHM6Ly9jZG4uanNkZWxpdnIubmV0L2doL1NoYWhHQ3JlYXRvci9pY29uQG1haW4vUE5H"
info_URL = base64.b64decode(BASE64).decode("utf-8")

FONT_FILE = "arial_unicode_bold.otf"
FONT_CHEROKEE = "NotoSansCherokee.ttf"

client = httpx.Client(
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=10.0,
    follow_redirects=True,
)

process_pool = ThreadPoolExecutor(max_workers=4)


def load_unicode_font(size, font_file=FONT_FILE):
    try:
        font_path = os.path.join(os.path.dirname(__file__), font_file)
        if os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)
    except Exception:
        pass
    return ImageFont.load_default()


def fetch_image_bytes(item_id):
    if not item_id or str(item_id) == "0":
        return None
    url = f"{info_URL}/{item_id}.png"
    try:
        resp = client.get(url)
        if resp.status_code == 200 and resp.content:
            return resp.content
    except Exception:
        pass
    return None


def fetch_iconapi_bytes(item_id):
    if not item_id or str(item_id) == "0":
        return None
    url = f"https://iconapi.wasmer.app/{item_id}"
    try:
        resp = client.get(url)
        if resp.status_code == 200 and resp.content:
            return resp.content
    except Exception:
        pass
    return None


def bytes_to_image(img_bytes):
    if img_bytes:
        return Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    return Image.new("RGBA", (100, 100), (0, 0, 0, 0))


def fetch_image_bytes_url(url):
    if not url:
        return None
    try:
        resp = client.get(url)
        if resp.status_code == 200 and resp.content:
            return resp.content
    except Exception:
        pass
    return None


def extract_outfit_ids(player_data: dict):
    if not isinstance(player_data, dict):
        return []
    profile_info = player_data.get("profileInfo")
    if isinstance(profile_info, dict):
        clothes = profile_info.get("clothes")
        if isinstance(clothes, list) and clothes:
            return clothes
    account_profile = player_data.get("AccountProfileInfo")
    if isinstance(account_profile, dict):
        equipped = account_profile.get("EquippedOutfit")
        if isinstance(equipped, list) and equipped:
            return equipped
    return []


def extract_avatar_id(player_data: dict):
    if not isinstance(player_data, dict):
        return None
    profile_info = player_data.get("profileInfo")
    if isinstance(profile_info, dict):
        avatar_id = profile_info.get("avatarId")
        if avatar_id:
            return avatar_id
    return None


def select_outfit_ids(outfit_ids):
    required_starts = ["211", "214", "211", "203", "204", "205", "203"]
    fallback_ids = [
        "211000000",
        "214000000",
        "208000000",
        "203000000",
        "204000000",
        "205000000",
        "212000000",
    ]
    used_ids = set()
    selected = []
    for idx, code in enumerate(required_starts):
        matched = None
        for oid in outfit_ids:
            try:
                str_oid = str(oid)
            except Exception:
                continue
            if str_oid.startswith(code) and str_oid not in used_ids:
                matched = str_oid
                used_ids.add(str_oid)
                break
        if matched is None:
            matched = fallback_ids[idx]
        selected.append(matched)
    return selected


def process_outfit_image(outfit_bytes_list, avatar_bytes, bg_path, wm_path):
    try:
        background_image = Image.open(bg_path).convert("RGBA")
    except Exception:
        return None

    bg_w, bg_h = background_image.size
    if OUTFIT_CANVAS_SIZE is None:
        canvas_w, canvas_h = bg_w, bg_h
        scale_x = scale_y = 1.0
        new_w, new_h = bg_w, bg_h
        background_resized = background_image
        offset_x, offset_y = 0, 0
    else:
        canvas_w, canvas_h = OUTFIT_CANVAS_SIZE
        if OUTFIT_BACKGROUND_MODE == "contain":
            scale = min(canvas_w / bg_w, canvas_h / bg_h)
        else:
            scale = max(canvas_w / bg_w, canvas_h / bg_h)
        new_w = max(1, int(bg_w * scale))
        new_h = max(1, int(bg_h * scale))
        background_resized = background_image.resize((new_w, new_h), Image.LANCZOS)
        offset_x = (canvas_w - new_w) // 2
        offset_y = (canvas_h - new_h) // 2
        scale_x = new_w / bg_w
        scale_y = new_h / bg_h

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 255))
    canvas.paste(background_resized, (offset_x, offset_y), background_resized)

    positions = [
        {"x": 350, "y": 30, "height": 150, "width": 150},
        {"x": 575, "y": 130, "height": 150, "width": 150},
        {"x": 665, "y": 350, "height": 150, "width": 150},
        {"x": 575, "y": 550, "height": 150, "width": 150},
        {"x": 350, "y": 655, "height": 150, "width": 150},
        {"x": 135, "y": 570, "height": 150, "width": 150},
        {"x": 135, "y": 130, "height": 150, "width": 150},
    ]
    center_slot = {"x": 330, "y": 312, "height": 180, "width": 180}
    watermark_slot = {"x": 325, "y": 170, "height": 220, "width": 220}

    for idx, img_bytes in enumerate(outfit_bytes_list):
        if not img_bytes:
            continue
        try:
            outfit_img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        except Exception:
            continue
        pos = positions[idx]
        paste_x = offset_x + int(pos["x"] * scale_x)
        paste_y = offset_y + int(pos["y"] * scale_y)
        paste_w = max(1, int(pos["width"] * scale_x))
        paste_h = max(1, int(pos["height"] * scale_y))
        resized = outfit_img.resize((paste_w, paste_h), Image.LANCZOS)
        canvas.paste(resized, (paste_x, paste_y), resized)

    if avatar_bytes:
        try:
            avatar_img = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
            paste_x = offset_x + int(center_slot["x"] * scale_x)
            paste_y = offset_y + int(center_slot["y"] * scale_y)
            paste_w = max(1, int(center_slot["width"] * scale_x))
            paste_h = max(1, int(center_slot["height"] * scale_y))
            resized = avatar_img.resize((paste_w, paste_h), Image.LANCZOS)
            canvas.paste(resized, (paste_x, paste_y), resized)
        except Exception:
            pass

    if wm_path and os.path.exists(wm_path):
        try:
            wm_image = Image.open(wm_path).convert("RGBA")
            paste_x = offset_x + int(watermark_slot["x"] * scale_x)
            paste_y = offset_y + int(watermark_slot["y"] * scale_y)
            paste_w = max(1, int(watermark_slot["width"] * scale_x))
            paste_h = max(1, int(watermark_slot["height"] * scale_y))
            wm_resized = wm_image.resize((paste_w, paste_h), Image.LANCZOS)
            canvas.paste(wm_resized, (paste_x, paste_y), wm_resized)
        except Exception:
            pass

    img_io = io.BytesIO()
    canvas.save(img_io, "PNG")
    img_io.seek(0)
    return img_io

LANGUAGE_MAP = {
    "Language_EN": "English",
    "Language_BN": "Bangla",
    "Language_HI": "Hindi",
    "Language_ID": "Indonesian",
    "Language_PT": "Portuguese",
    "Language_ES": "Spanish",
    "Language_TH": "Thai",
    "Language_VI": "Vietnamese",
    "Language_RU": "Russian",
    "Language_TR": "Turkish",
    "Language_AR": "Arabic",
    "Language_FR": "French",
    "Language_DE": "German",
    "Language_IT": "Italian",
    "Language_JA": "Japanese",
    "Language_KO": "Korean",
    "Language_ZH": "Chinese",
    "Language_UR": "Urdu",
    "Language_FA": "Persian",
    "Language_MY": "Burmese",
    "Language_TL": "Filipino",
}
# ==================================================
# CONFIG
# ==================================================
API_URL = "https://ff-info.altalimul.online/player-info?uid={uid}"
CDN_URL = "https://cdn.jsdelivr.net/gh/ShahGCreator/icon@main/PNG/{}.png"
TEMPLATE_PATH = "blank2.png"

# DEFAULTS
DEFAULT_BANNER_ID = "901000009"
DEFAULT_AVATAR_ID = "902000016"   # only if BOTH headPic & avatarId missing

# ==================================================
# PERFORMANCE
# ==================================================
CACHE_TTL = 120
RATE_LIMIT = 10
RATE_WINDOW = 60

API_RETRIES = 3
API_TIMEOUT = 8
RETRY_DELAY = 1.2

CB_FAILURE_LIMIT = 3
CB_RESET_TIME = 60

executor = ThreadPoolExecutor(max_workers=8)

# ==================================================
# MEMORY
# ==================================================
banner_cache = {}
rate_store = {}

cb_state = {
    "failures": 0,
    "opened_at": 0,
    "open": False
}

# ==================================================
# OS + FONT DIR
# ==================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def is_android():
    return (
        "ANDROID_ROOT" in os.environ or
        "ANDROID_DATA" in os.environ or
        "com.termux" in os.environ.get("HOME", "")
    )

FONT_DIR = "/data/data/com.termux/files/home/fonts" if is_android() else os.path.join(BASE_DIR, "fonts")

# ==================================================
# FONT FILES
# ==================================================
F_UI_BOLD = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
F_BOLD = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
F_DEJAVU  = os.path.join(FONT_DIR, "DejaVuSans.ttf")
F_CHEROKEE = os.path.join(FONT_DIR, "NotoSansCherokee.ttf")
F_ARIAL = os.path.join(FONT_DIR, "arial_unicode_bold.otf")

# ==================================================
# HELPERS
# ==================================================
def safe_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except:
        return ImageFont.load_default()

def draw_text_fallback(draw, x, y, text, fonts, fill, stroke_fill=None, stroke_width=0):
    cx = x
    for ch in text:
        font_used = fonts[0]
        for f in fonts:
            try:
                f.getmask(ch)
                font_used = f
                break
            except:
                pass

        draw.text((cx, y), ch, font=font_used, fill=fill,
                  stroke_fill=stroke_fill, stroke_width=stroke_width)

        bbox = font_used.getbbox(ch)
        if bbox:
            cx += bbox[2] - bbox[0]

def download_rgba(url):
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return Image.open(BytesIO(r.content)).convert("RGBA")
    except:
        return Image.new("RGBA", (10, 10), (0, 0, 0, 0))

def resize_keep_ratio(im, w):
    iw, ih = im.size
    return im.resize((w, int(ih * w / iw)), Image.LANCZOS)

def cover_crop(im, tw, th, zoom=1.0):
    w, h = im.size
    s = max(tw / w, th / h) * zoom
    im = im.resize((int(w*s), int(h*s)), Image.LANCZOS)
    x = (im.size[0] - tw) // 2
    y = (im.size[1] - th) // 2
    return im.crop((x, y, x + tw, y + th))

# ==================================================
# RATE LIMIT
# ==================================================
def check_rate_limit(ip):
    now = time.time()
    times = rate_store.get(ip, [])
    times = [t for t in times if now - t < RATE_WINDOW]

    if len(times) >= RATE_LIMIT:
        return False

    times.append(now)
    rate_store[ip] = times
    return True

# ==================================================
# CIRCUIT BREAKER
# ==================================================
def circuit_open():
    if not cb_state["open"]:
        return False
    if time.time() - cb_state["opened_at"] > CB_RESET_TIME:
        cb_state["open"] = False
        cb_state["failures"] = 0
        return False
    return True

def circuit_fail():
    cb_state["failures"] += 1
    if cb_state["failures"] >= CB_FAILURE_LIMIT:
        cb_state["open"] = True
        cb_state["opened_at"] = time.time()

def circuit_success():
    cb_state["failures"] = 0
    cb_state["open"] = False

# ==================================================
# PLAYER INFO (AVATAR LOGIC FIXED)
# ==================================================
def get_player_info(uid):
    if circuit_open():
        return None, "Player API temporarily unavailable"

    last_error = None

    for _ in range(API_RETRIES):
        try:
            res = requests.get(API_URL.format(uid=uid), timeout=API_TIMEOUT)
            if res.status_code != 200:
                last_error = f"API status {res.status_code}"
                time.sleep(RETRY_DELAY)
                continue

            data = res.json()
            basic = data.get("basicInfo", {})
            profilexx = data.get("profileInfo", {})
            # ðŸ”¥ FIXED AVATAR LOGIC
            head_pic = basic.get("headPic")
            avatar_id = profilexx.get("avatarId")

            if head_pic:
                final_avatar_id = head_pic
            elif avatar_id:
                final_avatar_id = avatar_id
            else:
                final_avatar_id = DEFAULT_AVATAR_ID

            banner_id = basic.get("bannerId") or DEFAULT_BANNER_ID
            print(banner_id)
            clan = data.get("clanBasicInfo", {})
            social = data.get("socialInfo", {})
            raw_lang = social.get("language")
            final_lang = LANGUAGE_MAP.get(raw_lang, "English")


            circuit_success()

            return {
                "name": basic.get("nickname", "UNKNOWN"),
                "level": str(basic.get("level", "0")),
                "likes": str(basic.get("liked", "0")),
                "uid": str(basic.get("accountId", uid)),
                "guild": clan.get("clanName", ""),
                "language": final_lang,
                "gender": "male" if social.get("gender") == "Gender_MALE" else "female",
                "banner": CDN_URL.format(banner_id),
                "avatar": CDN_URL.format(final_avatar_id),
            }, None

        except requests.RequestException as e:
            last_error = str(e)
            time.sleep(RETRY_DELAY)

    circuit_fail()
    return None, last_error or "API failed"
def unicode_block(ch: str):
    code = ord(ch)

    # Cherokee
    if 0x13A0 <= code <= 0x13FF or 0xAB70 <= code <= 0xABBF:
        return "cherokee"

    # Phonetic / small caps
    if (
        0x1D00 <= code <= 0x1D7F or
        0x1D80 <= code <= 0x1DBF or
        0x02B0 <= code <= 0x02FF
    ):
        return "phonetic"

    # Cyrillic
    if 0x0400 <= code <= 0x04FF or 0x0500 <= code <= 0x052F:
        return "cyrillic"

    return "latin"


def draw_text_auto(draw, x, y, text, fonts, fill, stroke_fill=None, stroke_width=0):
    cx = x
    for ch in text:
        block = unicode_block(ch)

        font = (
            fonts["cherokee"] if block == "cherokee" else
            fonts["phonetic"] if block == "phonetic" else
            fonts["cyrillic"] if block == "cyrillic" else
            fonts["latin"]
        )

        draw.text(
            (cx, y),
            ch,
            font=font,
            fill=fill,
            stroke_fill=stroke_fill,
            stroke_width=stroke_width
        )

        cx += font.getlength(ch)

def crop_inside_white_frame(im: Image.Image):
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()

    MIN_RGB = 205
    MAX_SPREAD = 60
    ALPHA_MIN = 30

    def is_whiteish(r, g, b, a):
        if a < ALPHA_MIN:
            return False
        if r < MIN_RGB or g < MIN_RGB or b < MIN_RGB:
            return False
        return (max(r, g, b) - min(r, g, b)) <= MAX_SPREAD

    cx, cy = w // 2, h // 2

    left = next((x for x in range(cx, 0, -1) if is_whiteish(*px[x, cy])), None)
    right = next((x for x in range(cx, w - 1) if is_whiteish(*px[x, cy])), None)
    top = next((y for y in range(cy, 0, -1) if is_whiteish(*px[cx, y])), None)
    bottom = next((y for y in range(cy, h - 1) if is_whiteish(*px[cx, y])), None)

    if None in (left, right, top, bottom):
        return im

    while left < w and is_whiteish(*px[left, cy]): left += 1
    while right > 0 and is_whiteish(*px[right, cy]): right -= 1
    while top < h and is_whiteish(*px[cx, top]): top += 1
    while bottom > 0 and is_whiteish(*px[cx, bottom]): bottom -= 1

    pad = max(2, int(min(w, h) * 0.004))
    left += pad; top += pad; right -= pad; bottom -= pad

    if right <= left or bottom <= top:
        return im

    return im.crop((left, top, right, bottom))


def cover_resize(im: Image.Image, target_w: int, target_h: int):
    w, h = im.size
    scale = max(target_w / w, target_h / h)
    nw, nh = int(w * scale), int(h * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return im.crop((left, top, left + target_w, top + target_h))

# ==================================================
# BANNER GENERATION
# ==================================================
def generate_banner(uid, brand=None):
    info, err = get_player_info(uid)
    if err:
        raise RuntimeError(err)

    base = Image.open(TEMPLATE_PATH).convert("RGBA")
    BW, BH = base.size

    # ================= BANNER PROCESS (INTEGRATED) =================
    bg = download_rgba(info["banner"])

    # remove white frame if exists
    bg = crop_inside_white_frame(bg)

    # resize & crop to fit template
    bg = cover_resize(bg, BW, BH)

    # composite below UI
    base = Image.alpha_composite(bg, base)

    avatar = cover_crop(download_rgba(info["avatar"]), 403, 403, zoom=1.4)
    base.alpha_composite(avatar, (321, 297))

    try:
        ff = Image.open("ff.png").convert("RGBA")
        base.alpha_composite(ff, (140, 20))
    except:
        pass

    try:
        icon = resize_keep_ratio(Image.open(f"{info['gender']}.png").convert("RGBA"), 120)
        base.alpha_composite(icon, (875, 300))
    except:
        pass

    draw = ImageDraw.Draw(base)
    WHITE = (255,255,255,255)
    DARK  = (20,20,20,255)

    GUILD_X, GUILD_Y = 1480, 60
    NAME_X,  NAME_Y  = 1010, 250
    LANG_X,  LANG_Y  = 1010, 460
    LIKE_X,  LIKE_Y  = 2180, 638
    LV_X,    LV_Y    = 410, 776
    UID_X,   UID_Y   = 1830, 805
    BRAND_X, BRAND_Y = 10, 450

    f_guild = safe_font(F_BOLD, 106)
    f_like  = safe_font(F_BOLD, 100)
    f_lv    = safe_font(F_BOLD, 96)
    f_uid   = safe_font(F_BOLD, 92)
    f_lang  = safe_font(F_DEJAVU, 96)
    f_brand = safe_font(F_BOLD, 96)

    f_name_main = safe_font(F_DEJAVU, 150)
    f_name_alt  = safe_font(F_ARIAL, 150)
    #f_name_sym  = safe_font(F_SYM,   150)

    # -------- AUTO FONT MAP (ONLY NAME + GUILD) --------
    fonts_name = {
        "latin": f_name_alt,      # Arial Unicode
        "cherokee": f_name_main,  # DejaVu
        "phonetic": f_name_main,  # DejaVu
        "cyrillic": f_name_main   # DejaVu
    }

    fonts_guild = {
        "latin": f_guild,         # UI bold
        "cherokee": f_name_main,
        "phonetic": f_name_main,
        "cyrillic": f_name_main
    }

    # -------- DRAW TEXT --------
    draw_text_auto(
        draw,
        GUILD_X,
        GUILD_Y,
        info["guild"],
        fonts_guild,
        WHITE
    )

    draw_text_auto(
    draw,
    NAME_X,
    NAME_Y,
    info["name"],
    fonts_name,
    DARK
    )

    # -------- REST UNCHANGED --------
    draw_text_fallback(draw, LANG_X, LANG_Y, info["language"], [f_lang], DARK)

    draw.text((LIKE_X, LIKE_Y), info["likes"], font=f_like, fill=DARK)
    draw.text((LV_X, LV_Y), info["level"], font=f_lv, fill=DARK)
    draw.text(
    (UID_X, UID_Y),
    info["uid"],
    font=f_uid,
    fill=WHITE,
    stroke_fill=(0,0,0,220),
    stroke_width=2
    )

    if brand:
        temp = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        temp_draw = ImageDraw.Draw(temp)
        bbox = temp_draw.textbbox((0, 0), brand, font=f_brand)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        pad = max(3, int(f_brand.size * 0.25))
        text_img = Image.new(
            "RGBA",
            (max(1, text_w + pad * 2), max(1, text_h + pad * 2)),
            (0, 0, 0, 0),
        )
        text_draw = ImageDraw.Draw(text_img)
        text_draw.text((pad - bbox[0], pad - bbox[1]), brand, font=f_brand, fill=DARK)
        rotated = text_img.rotate(90, expand=True)
        brand_x = BRAND_X
        brand_y = max(0, min(BH - rotated.height, BRAND_Y))
        base.alpha_composite(rotated, (brand_x, brand_y))

    output = BytesIO()
    base.convert("RGB").save(output, format="JPEG", quality=95)
    return output.getvalue()


# ==================================================
# API ROUTE
# ==================================================
# ================= IMAGE PROCESS =================

def process_banner_image(data, avatar_bytes, banner_bytes, pin_bytes):
    avatar_img = bytes_to_image(avatar_bytes)
    banner_img = bytes_to_image(banner_bytes)
    pin_img = bytes_to_image(pin_bytes)

    level = str(data.get("AccountLevel", "0"))
    name = data.get("AccountName", "Unknown")
    guild = data.get("GuildName", "")

    TARGET_HEIGHT = 400

    # ================= CUSTOM AVATAR CROP LOGIC =================

    zoom_size = int(TARGET_HEIGHT * AVATAR_ZOOM)
    avatar_img = avatar_img.resize((zoom_size, zoom_size), Image.LANCZOS)

    center_x = zoom_size // 2
    center_y = zoom_size // 2
    half_target = TARGET_HEIGHT // 2

    left = center_x - half_target - AVATAR_SHIFT_X
    top = center_y - half_target - AVATAR_SHIFT_Y
    right = left + TARGET_HEIGHT
    bottom = top + TARGET_HEIGHT

    avatar_img = avatar_img.crop((left, top, right, bottom))

    av_w, av_h = avatar_img.size
    # ============================================================

    # Process Banner
    b_w, b_h = banner_img.size
    if b_w > 50 and b_h > 50:
        banner_img = banner_img.rotate(3, expand=True)
        b_w, b_h = banner_img.size

        # ================= NEW NAMED CROP LOGIC =================
        crop_left = b_w * BANNER_START_X
        crop_top = b_h * BANNER_START_Y
        crop_right = b_w * BANNER_END_X
        crop_bottom = b_h * BANNER_END_Y

        banner_img = banner_img.crop((
            crop_left,
            crop_top,
            crop_right,
            crop_bottom,
        ))
        # ========================================================

    b_w, b_h = banner_img.size
    new_banner_w = int(TARGET_HEIGHT * (b_w / b_h) * 2) if b_h else 800
    banner_img = banner_img.resize((new_banner_w, TARGET_HEIGHT), Image.LANCZOS)

    final_w = av_w + new_banner_w
    combined = Image.new("RGBA", (final_w, TARGET_HEIGHT))

    combined.paste(avatar_img, (0, 0))
    combined.paste(banner_img, (av_w, 0))

    draw = ImageDraw.Draw(combined)

    font_large = load_unicode_font(125)
    font_large_cherokee = load_unicode_font(125, FONT_CHEROKEE)
    font_small = load_unicode_font(95)
    font_small_cherokee = load_unicode_font(95, FONT_CHEROKEE)
    font_level = load_unicode_font(50)

    def is_cherokee(c):
        return 0x13A0 <= ord(c) <= 0x13FF or 0xAB70 <= ord(c) <= 0xABBF

    def draw_text(x, y, text, f_main, f_alt, stroke):
        cx = x
        for ch in text:
            f = f_alt if is_cherokee(ch) else f_main
            for dx in range(-stroke, stroke + 1):
                for dy in range(-stroke, stroke + 1):
                    draw.text((cx + dx, y + dy), ch, font=f, fill="black")
            draw.text((cx, y), ch, font=f, fill="white")
            cx += f.getlength(ch)

    draw_text(av_w + 65, 40, name, font_large, font_large_cherokee, 4)
    draw_text(av_w + 65, 220, guild, font_small, font_small_cherokee, 3)

    if pin_img.size != (100, 100):
        pin_img = pin_img.resize((130, 130), Image.LANCZOS)
        combined.paste(pin_img, (0, TARGET_HEIGHT - 130), pin_img)

    lvl_text = f"Lvl.{level}"
    w, h = draw.textbbox((0, 0), lvl_text, font=font_level)[2:]
    draw.rectangle(
        [final_w - w - 60, TARGET_HEIGHT - h - 50, final_w, TARGET_HEIGHT],
        fill="black",
    )
    draw.text(
        (final_w - w - 30, TARGET_HEIGHT - h - 40),
        lvl_text,
        font=font_level,
        fill="white",
    )

    img_io = io.BytesIO()
    combined.save(img_io, "PNG")
    img_io.seek(0)
    return img_io


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "API Running", "endpoints": ["/banner?uid=UID", "/outfit?uid=UID"]})


def render_banner(uid):
    if not uid:
        return jsonify({"detail": "UID required"}), 400

    resp = client.get(f"{INFO_API_URL}?uid={uid}")
    if resp.status_code != 200:
        return jsonify({"detail": "Info API Error"}), 502

    data = resp.json()
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        data = data["data"]
    basic = data.get("basicInfo", {})
    profile = data.get("profileInfo", {})
    clan = data.get("clanBasicInfo", {})

    if not basic:
        return jsonify({"detail": "Account not found"}), 404

    avatar_id = basic.get("headPic") or profile.get("avatarId")
    banner_id = basic.get("bannerId")
    pin_id = basic.get("pinId")

    avatar = fetch_image_bytes(avatar_id)
    banner = fetch_image_bytes(banner_id)
    pin = fetch_iconapi_bytes(pin_id)

    banner_data = {
        "AccountLevel": basic.get("level", "0"),
        "AccountName": basic.get("nickname", "Unknown"),
        "GuildName": clan.get("clanName", ""),
    }

    img_io = process_banner_image(banner_data, avatar, banner, pin)

    return Response(
        response=img_io.getvalue(),
        mimetype="image/png",
        headers={"Cache-Control": "public, max-age=300"},
    )

@app.route("/bannerv2", methods=["GET"])
def bannerv2():
    uid = request.args.get("uid")
    brand = (request.args.get("brand") or "").strip()
    if not uid:
        return jsonify({"error": "uid parameter required"}), 400
    if brand and len(brand) > 10:
        return jsonify({"error": "brand must be 10 characters or less"}), 400

    ip = request.remote_addr or "unknown"
    if not check_rate_limit(ip):
        return jsonify({"error": "rate limit exceeded"}), 429

    now = time.time()
    cached = banner_cache.get(uid)

    # ================= CACHE HIT =================
    if cached and now - cached[0] < CACHE_TTL:
        return Response(
            cached[1],
            mimetype="image/jpeg",
            headers={
                "Content-Type": "image/jpeg",
                "Cache-Control": "public, max-age=300"
            }
        )

    # ================= GENERATE =================
    try:
        future = executor.submit(generate_banner, uid, brand or None)
        image_bytes = future.result()

        # store cache
        banner_cache[uid] = (now, image_bytes)

        return Response(
            image_bytes,
            mimetype="image/jpeg",
            headers={
                "Content-Type": "image/jpeg",
                "Cache-Control": "public, max-age=300"
            }
        )

    except Exception as e:
        return jsonify({
            "error": "banner generation failed",
            "reason": str(e)
        }), 502


@app.route("/profile", methods=["GET"])
def profile_route():
    uid = request.args.get("uid", "")
    return render_banner(uid)


@app.route("/banner", methods=["GET"])
def banner_route():
    uid = request.args.get("uid", "")
    return render_banner(uid)


def render_outfit(uid):
    if not uid:
        return jsonify({"detail": "UID required"}), 400

    resp = client.get(f"{INFO_API_URL}?uid={uid}")
    if resp.status_code != 200:
        return jsonify({"detail": "Outfit info API Error"}), 502

    data = resp.json()
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        data = data["data"]

    outfit_ids = extract_outfit_ids(data)
    avatar_id = extract_avatar_id(data)

    selected_ids = select_outfit_ids(outfit_ids)
    outfit_bytes = [
        fetch_image_bytes_url(f"https://iconapi.wasmer.app/{oid}") for oid in selected_ids
    ]
    avatar_bytes = (
        fetch_image_bytes_url(f"https://iconapi.wasmer.app/{avatar_id}")
        if avatar_id
        else None
    )

    bg_path = os.path.join(os.path.dirname(__file__), OUTFIT_BACKGROUND_FILENAME)
    wm_path = os.path.join(os.path.dirname(__file__), OUTFIT_WATERMARK_FILENAME)

    img_io = process_outfit_image(outfit_bytes, avatar_bytes, bg_path, wm_path)
    if not img_io:
        return jsonify({"detail": "Failed to render outfit image"}), 500

    return Response(
        response=img_io.getvalue(),
        mimetype="image/png",
        headers={"Cache-Control": "public, max-age=300"},
    )


@app.route("/outfit", methods=["GET"])
def outfit_route():
    uid = request.args.get("uid", "")
    return render_outfit(uid)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, threaded=True, debug=False)
