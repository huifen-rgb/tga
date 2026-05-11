import io
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import streamlit as st

# =========================================================
# 0. 基本設定
# =========================================================
st.set_page_config(page_title="TGA 快製中心｜全圖去綠 Alpha 版", layout="wide")

W, H = 1920, 1080
GREEN = (0, 255, 0, 0)

if "bg_img" not in st.session_state:
    st.session_state["bg_img"] = None

# =========================================================
# 1. 字體引擎
# =========================================================
def get_font(size):
    candidates = [
        "NotoSansTC-Black.ttf",
        "NotoSansTC-Black.otf",
        "NotoSansTC-Bold.otf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
        "C:/Windows/Fonts/msjhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ]

    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except:
            continue

    return ImageFont.load_default()

# =========================================================
# 2. 視覺引擎
# =========================================================
def draw_heavy_text_custom(draw, text, xy, font, fill, stroke_fill, stroke_width, anchor="lt"):
    x, y = xy

    for dx in range(-stroke_width, stroke_width + 1):
        for dy in range(-stroke_width, stroke_width + 1):
            if dx == 0 and dy == 0:
                continue

            draw.text(
                (x + dx, y + dy),
                text,
                font=font,
                fill=stroke_fill,
                anchor=anchor
            )

    draw.text(
        (x, y),
        text,
        font=font,
        fill=fill,
        anchor=anchor
    )


def fit_font(draw, text, max_width, start_size):
    size = start_size

    while size >= 30:
        font = get_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]

        if tw <= max_width:
            return font, size

        size -= 2

    return get_font(30), 30


def draw_pin_logo(draw, x, y, size):
    pin_color = (255, 33, 105, 255)

    draw.polygon(
        [
            (x + size // 2, y + size),
            (x + size // 4, y + size // 1.5),
            (x + size - size // 4, y + size // 1.5),
        ],
        fill=pin_color
    )

    draw.ellipse(
        [x, y, x + size, y + size // 1.2],
        fill=pin_color,
        outline=(255, 255, 255, 255),
        width=3
    )

    draw.ellipse(
        [
            x + size // 3,
            y + size // 4,
            x + size - size // 3,
            y + size // 2
        ],
        fill=(255, 255, 255, 255)
    )


def draw_center_text(
    draw,
    text,
    y,
    max_width,
    start_size,
    fill=(255, 255, 255, 255),
    stroke_width=8
):
    font, size = fit_font(draw, text, max_width, start_size)

    center_x = W // 2
    center_y = y + size // 2

    draw_heavy_text_custom(
        draw,
        text,
        (center_x, center_y),
        font,
        fill,
        (0, 0, 0, 255),
        stroke_width,
        anchor="mm"
    )


def cover_resize(img, target_w, target_h):
    img = img.convert("RGBA")
    src_w, src_h = img.size

    scale = max(target_w / src_w, target_h / src_h)

    new_w = int(src_w * scale)
    new_h = int(src_h * scale)

    resized = img.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2

    return resized.crop((left, top, left + target_w, top + target_h))

# =========================================================
# 3. 內文繪製
# =========================================================
def draw_line_with_highlight(draw, text, line_y, max_width, start_size):
    clean_text = text.replace("📍", "   ").replace("[", "").replace("]", "")

    font, size = fit_font(draw, clean_text, max_width, start_size)

    padx = size // 3
    pady = size // 6

    segments = []
    buffer = ""
    in_hl = False

    for ch in text:
        if ch == "[":
            if buffer:
                segments.append((buffer, False, False))
            buffer = ""
            in_hl = True

        elif ch == "]":
            if buffer:
                segments.append((buffer, True, False))
            buffer = ""
            in_hl = False

        elif ch == "📍":
            if buffer:
                segments.append((buffer, in_hl, False))
            segments.append(("", False, True))
            buffer = ""

        else:
            buffer += ch

    if buffer:
        segments.append((buffer, in_hl, False))

    total_w = 0
    seg_render_list = []

    for seg, is_hl, is_pin in segments:
        if is_pin:
            w = int(size * 0.9)
            seg_render_list.append({
                "seg": seg,
                "is_hl": is_hl,
                "is_pin": is_pin,
                "w": w
            })
        else:
            bbox = draw.textbbox((0, 0), seg, font=font)
            raw_w = bbox[2] - bbox[0]
            w = raw_w + (padx * 2 if is_hl else 0)

            seg_render_list.append({
                "seg": seg,
                "is_hl": is_hl,
                "is_pin": is_pin,
                "w": w,
                "raw_w": raw_w
            })

        total_w += w

    cur_x = (W - total_w) // 2
    line_center_y = line_y + size // 2

    for item in seg_render_list:
        if item["is_pin"]:
            draw_pin_logo(
                draw,
                cur_x,
                line_y + size // 10,
                int(size * 0.8)
            )

        elif item["is_hl"]:
            rect = [
                cur_x,
                line_y - pady,
                cur_x + item["w"],
                line_y + size + pady
            ]

            draw.rounded_rectangle(
                rect,
                radius=8,
                fill=(28, 59, 110, 255),
                outline=(255, 255, 255, 255),
                width=3
            )

            draw_heavy_text_custom(
                draw,
                item["seg"],
                (cur_x + item["w"] // 2, line_center_y),
                font,
                (255, 215, 0, 255),
                (0, 0, 0, 255),
                5,
                anchor="mm"
            )

        else:
            draw_heavy_text_custom(
                draw,
                item["seg"],
                (cur_x, line_center_y),
                font,
                (255, 255, 255, 255),
                (0, 0, 0, 255),
                6,
                anchor="lm"
            )

        cur_x += item["w"]

# =========================================================
# 4. 全圖去綠 + 去綠邊 Alpha
# =========================================================
def force_green_to_alpha(img):
    """
    v2.3 全圖去綠 + 去綠邊光暈版

    處理：
    1. 純綠背景
    2. 偏綠背景
    3. 上傳底圖裡的綠
    4. 邊緣綠色殘留
    5. 綠色 anti-alias 光暈
    """

    rgba = img.convert("RGBA")
    arr = np.array(rgba).astype(np.int16)

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]
    a = arr[:, :, 3]

    # 綠幕主體：G 明顯高於 R/B
    green_mask = (
        (g > 120) &
        (g > r * 1.35) &
        (g > b * 1.35)
    )

    # 高亮純綠：直接透明
    strong_green = (
        (g > 170) &
        (r < 110) &
        (b < 110)
    )

    # 亮綠背景：處理你現在看到的大片綠
    bright_green = (
        (g > 150) &
        ((g - r) > 60) &
        ((g - b) > 60)
    )

    mask = green_mask | strong_green | bright_green

    # 設為透明
    arr[:, :, 3][mask] = 0

    # 去綠邊：保留物件，但把殘留綠色壓掉
    edge_mask = (
        (arr[:, :, 3] > 0) &
        (g > r) &
        (g > b) &
        ((g - r) > 20) &
        ((g - b) > 20)
    )

    # 把綠色壓到紅藍之間，避免外緣發綠
    arr[:, :, 1][edge_mask] = np.maximum(
        arr[:, :, 0][edge_mask],
        arr[:, :, 2][edge_mask]
    )

    arr = np.clip(arr, 0, 255).astype(np.uint8)

    return Image.fromarray(arr, "RGBA")

# =========================================================
# 5. 產生圖片核心
# =========================================================
def generate_image(bg_img, title, l1, l2, conc, box_w, ty, by, cy):
    canvas = Image.new("RGBA", (W, H), GREEN)

    box_h = 800
    box_x = (W - box_w) // 2
    box_y = (H - box_h) // 2

    if bg_img:
        bg = cover_resize(bg_img, box_w, box_h)
        canvas.alpha_composite(bg, (box_x, box_y))
    else:
        canvas.paste(
            (45, 45, 45, 255),
            [box_x, box_y, box_x + box_w, box_y + box_h]
        )

    draw = ImageDraw.Draw(canvas)

    max_w = int(box_w * 0.92)

    t_y = box_y + int(box_h * ty / 100)
    b_y = box_y + int(box_h * by / 100)
    c_y = box_y + int(box_h * cy / 100)

    draw_center_text(
        draw,
        title,
        t_y,
        max_w,
        105,
        stroke_width=9
    )

    draw_line_with_highlight(
        draw,
        l1,
        b_y,
        max_w,
        75
    )

    draw_line_with_highlight(
        draw,
        l2,
        b_y + 125,
        max_w,
        75
    )

    draw_center_text(
        draw,
        conc,
        c_y,
        max_w,
        85,
        fill=(255, 215, 0, 255),
        stroke_width=8
    )

    return canvas

# =========================================================
# 6. 輸出
# =========================================================
def image_to_bytes(img, fmt):
    bio = io.BytesIO()

    final_img = force_green_to_alpha(img)

    if fmt == "TGA":
        final_img.save(bio, format="TGA")
    elif fmt == "PNG":
        final_img.save(bio, format="PNG")
    else:
        final_img.save(bio, format=fmt)

    return bio.getvalue()

# =========================================================
# 7. UI
# =========================================================
st.title("🟩 新聞 TGA 快製中心｜v2.3 全圖去綠 Alpha 版")

with st.sidebar:
    st.header("🖼️ 1. 底圖處理")

    up_file = st.file_uploader(
        "上傳 Gemini 底圖",
        type=["png", "jpg", "jpeg"]
    )

    if up_file:
        st.session_state["bg_img"] = Image.open(up_file).convert("RGBA")

    st.divider()

    st.header("📏 2. 尺寸與位置微調")

    box_w = st.slider(
        "容器寬度",
        800,
        1800,
        1400,
        step=10
    )

    ty = st.slider(
        "標題高度",
        5,
        45,
        10
    )

    by = st.slider(
        "內文高度",
        30,
        75,
        45
    )

    cy = st.slider(
        "結論高度",
        60,
        95,
        82
    )

col1, col2 = st.columns([1, 1.2])

with col1:
    st.header("📝 3. 編輯內容")

    title = st.text_input(
        "主標題",
        "5/10 舒跑杯路跑登場"
    )

    l1 = st.text_input(
        "內文第一行",
        "📍預計逾 [3萬人] 參賽 📍將實施交管"
    )

    l2 = st.text_input(
        "內文第二行",
        "📍起跑時間 [清晨6點] 📍台北市政府"
    )

    conc = st.text_input(
        "底部結論",
        "跑者請留意當日氣溫與補水"
    )

with col2:
    st.header("👀 4. 預覽與輸出")

    result_img = generate_image(
        st.session_state["bg_img"],
        title,
        l1,
        l2,
        conc,
        box_w,
        ty,
        by,
        cy
    )

    preview_img = force_green_to_alpha(result_img)

    st.image(
        preview_img,
        caption="1920×1080 預覽｜綠色已轉 Alpha 並去綠邊",
        use_container_width=True
    )

    tga_bytes = image_to_bytes(result_img, "TGA")
    png_bytes = image_to_bytes(result_img, "PNG")

    st.download_button(
        label="⬇️ 下載真正 Alpha TGA 檔",
        data=tga_bytes,
        file_name="News_TGA_alpha_output.tga",
        mime="application/octet-stream"
    )

    st.download_button(
        label="⬇️ 下載 Alpha PNG 備用檔",
        data=png_bytes,
        file_name="News_TGA_alpha_preview.png",
        mime="image/png"
    )