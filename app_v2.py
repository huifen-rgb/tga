import io
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import streamlit as st

st.set_page_config(
    page_title="TGA 快製中心｜透視與透明度精修版",
    layout="wide"
)

W, H = 1920, 1080
TRANSPARENT = (0, 0, 0, 0)

if "board_img" not in st.session_state:
    st.session_state["board_img"] = None

# --- 工具函式 ---
def get_font(size):
    candidates = [
        "NotoSansTC-Black.ttf", "NotoSansTC-Black.otf", "NotoSansTC-Bold.otf",
        "NotoSansTC-Bold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
        "C:/Windows/Fonts/msjhbd.ttc", "/System/Library/Fonts/PingFang.ttc",
    ]
    for path in candidates:
        try: return ImageFont.truetype(path, size)
        except: continue
    return ImageFont.load_default()

def fit_font(draw, text, max_width, start_size):
    size = start_size
    while size >= 36:
        font = get_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width: return font
        size -= 2
    return get_font(36)

# --- 核心處理：底圖去背 (保留藍框與白板) ---
def process_board_alpha(img):
    """
    自動偵測黑色背景並轉為透明。
    """
    rgba = img.convert("RGBA")
    arr = np.array(rgba).astype(np.int16)
    r, g, b, a = arr[:,:,0], arr[:,:,1], arr[:,:,2], arr[:,:,3]
    
    # 偵測深黑色背景區域 (RGB 均小於 45)
    bg_mask = (r < 45) & (g < 45) & (b < 45)
    arr[:, :, 3][bg_mask] = 0
    
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

def find_coeffs(dst_points, src_points):
    matrix = []
    for dst, src in zip(dst_points, src_points):
        x, y = dst
        u, v = src
        matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    A = np.matrix(matrix, dtype=float)
    B = np.array(src_points).reshape(8)
    return np.array(np.linalg.solve(A, B)).reshape(8)

# --- 文字層製作 ---
def make_text_layer(title, item1, item2, item3):
    text_w, text_h = 1000, 600
    layer = Image.new("RGBA", (text_w, text_h), TRANSPARENT)
    draw = ImageDraw.Draw(layer)
    blue, dark = (18, 72, 118, 255), (4, 18, 35, 255)

    t_font = fit_font(draw, title, 880, 112)
    i_font = fit_font(draw, max([item1, item2, item3], key=len), 900, 106)

    # 繪製主標與各行文字
    draw.text((90, 10), title, font=t_font, fill=blue, stroke_width=1, stroke_fill=(255, 255, 255, 120))
    draw.text((80, 155), item1, font=i_font, fill=dark)
    draw.text((75, 305), item2, font=i_font, fill=dark)
    draw.text((70, 455), item3, font=i_font, fill=dark)
    return layer

# --- 透視變換：對齊參考圖斜率 ---
def warp_text_to_board(text_layer):
    """
    修正版：縮小文字區塊寬度，創造左右留白。
    右側 X 座標縮小至 780 (原 910)，且保持垂直。
    """
    src_w, src_h = text_layer.size
    src_quad = [(0, 0), (src_w, 0), (src_w, src_h), (0, src_h)]
    
    # 這裡將寬度縮窄到 780，並讓右側 Y 軸下壓的角度更細微
    dst_quad = [
        (0, 0),          # 左上
        (780, 60),       # 右上：寬度變窄，傾斜度微調
        (780, 480),      # 右下：垂直對齊右上，保持邊界垂直
        (0, 540),        # 左下
    ]
    
    # 輸出畫布也隨之調整，避免邊緣切到
    output_w, output_h = 850, 600
    coeffs = find_coeffs(dst_quad, src_quad)
    return text_layer.transform((output_w, output_h), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

def generate_image(board_img, title, item1, item2, item3):
    canvas = Image.new("RGBA", (W, H), TRANSPARENT)
    if board_img is None: return canvas

    # 底圖去背
    board = process_board_alpha(board_img)
    
    # 縮放底圖
    target_w = 1450
    w, h = board.size
    scale = target_w / w
    board = board.resize((target_w, int(h * scale)), Image.Resampling.LANCZOS)

    # 板體位置
    board_x, board_y = 235, 65
    canvas.alpha_composite(board, (board_x, board_y))

    # 文字層
    text_layer = make_text_layer(title, item1, item2, item3)
    warped_text = warp_text_to_board(text_layer)
    
    # --- 關鍵：將 text_x 往右移 (board_x + 380)，創造左側留白 ---
    # 同時因為文字變窄了，右側也會空出相應的距離
    text_x = board_x + 385 
    text_y = board_y + 115 
    
    canvas.alpha_composite(warped_text, (text_x, text_y))
    return canvas

# --- Streamlit UI ---
st.title("🟦 新聞 TGA 快製中心｜透視與透明度精修版")

with st.sidebar:
    st.header("🖼️ 上傳底圖")
    up_file = st.file_uploader("請上傳黑色背景的 3D 渲染圖", type=["png", "jpg", "jpeg"])
    if up_file:
        st.session_state["board_img"] = Image.open(up_file).convert("RGBA")
    st.info("已修正：右側垂直、自然斜率、全透明 Alpha 背景。")

col1, col2 = st.columns([1, 1])
with col1:
    st.header("📝 編輯內容")
    title = st.text_input("主標", "F1 賽事技術新規")
    item1 = st.text_input("項目 1", "賽車底盤高度限制")
    item2 = st.text_input("項目 2", "動能回收系統功率")
    item3 = st.text_input("項目 3", "永續燃料導入比例")

with col2:
    st.header("👀 預覽與輸出")
    if st.session_state["board_img"]:
        result_img = generate_image(st.session_state["board_img"], title, item1, item2, item3)
        
        preview_img = result_img.copy()
        preview_img.thumbnail((900, 506), Image.Resampling.LANCZOS)
        st.image(preview_img, caption="預覽 (已套用 Alpha 透明通道)")

        # 下載按鈕
        png_bio = io.BytesIO()
        result_img.save(png_bio, format="PNG")
        st.download_button("⬇️ 下載透明 Alpha PNG", png_bio.getvalue(), "News_Alpha_Output.png", "image/png")
    else:
        st.warning("請先在側邊欄上傳底圖。")