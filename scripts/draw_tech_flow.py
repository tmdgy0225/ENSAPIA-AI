"""기술 스택 흐름도 이미지(docs/images/tech_flow.png)를 그린다.

- 박스·글자·화살표는 흑백, 아이콘만 색을 쓴다.
- 브랜드 로고: docs/images/icons/*.svg (simple-icons, CC0)
- 일반 아이콘: Windows 기본 아이콘 폰트(Segoe Fluent Icons)

실행: python scripts/draw_tech_flow.py   (필요 패키지: pillow, svgpathtools)
"""
from pathlib import Path
import re

from PIL import Image, ImageChops, ImageDraw, ImageFont
from svgpathtools import parse_path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images" / "tech_flow.png"
ICON_DIR = ROOT / "docs" / "images" / "icons"
FONT = "C:/Windows/Fonts/malgun.ttf"
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"
FONT_ICON = "C:/Windows/Fonts/SegoeIcons.ttf"

S = 2  # 고해상도 배율
W, H = 1920 * S, 1080 * S
BG, INK, SUB, LINE, PANEL = "#FFFFFF", "#111111", "#555555", "#111111", "#FFFFFF"

# 브랜드 로고 색 (simple-icons 공식 색)
BRAND = {
    "streamlit": "#FF4B4B",
    "claude": "#D97757",
    "python": "#3776AB",
    "pydantic": "#E92063",
    "github": "#181717",
}
# 일반 아이콘 (Segoe Fluent Icons 코드, 색)
GLYPH = {
    "tool": (0xE90F, "#F59E0B"),   # 렌치
    "search": (0xE721, "#2563EB"),  # 돋보기
    "rules": (0xE9D5, "#059669"),   # 체크리스트
    "shield": (0xEA18, "#7C3AED"),  # 방패
}

# (단계, 기술, 보조 설명, 아이콘)
STEPS = [
    ("운영자 화면", "Streamlit", "문의 선택·실행", "streamlit"),
    ("AI 호출", "Claude Sonnet 5.5", "Anthropic SDK", "claude"),
    ("기록 조회", "Tool use", "결제·지급·접속 등 8종", "tool"),
    ("정책·사례 검색", "RAG", "BM25 직접 구현", "search"),
    ("결과 제출", "Pydantic", "정해진 형식으로 출력", "pydantic"),
    ("최종 판정", "규칙 엔진", "Python · 정책 R1~R7", "rules"),
    ("안전 점검", "하네스", "H1~H3 자동 보류", "shield"),
    ("운영자 승인", "Streamlit", "승인해야만 지급", "streamlit"),
]
DEPLOY = [
    ("Python 3.13", "로컬 개발", "python"),
    ("GitHub", "코드 저장소", "github"),
    ("Streamlit Cloud", "자동 배포 · Secrets", "streamlit"),
]


def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size * S)


def center_text(d, cx, y, text, font, fill):
    w = d.textlength(text, font=font)
    d.text((cx - w / 2, y), text, font=font, fill=fill)


def arrow(d, x1, y, x2, color=LINE, width=3):
    d.line([(x1, y), (x2 - 14 * S, y)], fill=color, width=width * S)
    d.polygon([(x2, y), (x2 - 18 * S, y - 10 * S), (x2 - 18 * S, y + 10 * S)], fill=color)


def svg_icon(name, size):
    """simple-icons SVG(24x24 단일 path)를 even-odd 규칙으로 래스터화한다."""
    svg = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
    d_attr = re.search(r'<path[^>]*\sd="([^"]+)"', svg).group(1)
    k = size / 24
    mask = Image.new("1", (size, size), 0)
    for sub in parse_path(d_attr).continuous_subpaths():
        pts = []
        for seg in sub:
            n = max(4, int(seg.length() * k / 2))
            pts += [seg.point(t / n) for t in range(n)]
        if len(pts) < 3:
            continue
        layer = Image.new("1", (size, size), 0)
        ImageDraw.Draw(layer).polygon([(p.real * k, p.imag * k) for p in pts], fill=1)
        mask = ImageChops.logical_xor(mask, layer)
    icon = Image.new("RGBA", (size, size), BRAND[name])
    icon.putalpha(mask.convert("L"))
    return icon


def paste_icon(img, name, cx, cy, size):
    """아이콘 중심을 (cx, cy)에 맞춰 붙인다."""
    if name in BRAND:
        icon = svg_icon(name, size)
        img.paste(icon, (int(cx - size / 2), int(cy - size / 2)), icon)
    else:
        code, color = GLYPH[name]
        font = ImageFont.truetype(FONT_ICON, size)
        d = ImageDraw.Draw(img)
        d.text((cx, cy), chr(code), font=font, fill=color, anchor="mm")


def main():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # 제목
    center_text(d, W / 2, 50 * S, "기술 스택 흐름", f(52, True), INK)
    center_text(d, W / 2, 128 * S, "문의 1건이 접수되어 운영자 승인까지 처리되는 과정", f(26), SUB)

    # 8단계를 4개씩 2줄로 배치
    bw, bh, gap = 340 * S, 250 * S, 90 * S
    head = 54 * S
    row_w = 4 * bw + 3 * gap
    x0 = (W - row_w) / 2
    rows_y = [225 * S, 575 * S]
    boxes = []
    for i, (step, tech, desc, icon) in enumerate(STEPS):
        r, c = divmod(i, 4)
        x, y = x0 + c * (bw + gap), rows_y[r]
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=22 * S, fill=PANEL, outline=INK, width=3 * S)
        d.rounded_rectangle([x, y, x + bw, y + head], radius=22 * S, fill=INK)
        d.rectangle([x, y + head - 22 * S, x + bw, y + head], fill=INK)
        center_text(d, x + bw / 2, y + 9 * S, f"{i + 1}. {step}", f(25, True), "#FFFFFF")
        paste_icon(img, icon, x + bw / 2, y + head + 46 * S, 60 * S)
        center_text(d, x + bw / 2, y + head + 86 * S, tech, f(32, True), INK)
        center_text(d, x + bw / 2, y + head + 145 * S, desc, f(21), SUB)
        boxes.append((x, y))

    # 같은 줄 화살표
    for i in range(7):
        if i == 3:
            continue
        x, y = boxes[i]
        arrow(d, x + bw + 12 * S, y + bh / 2, x + bw + gap - 12 * S)

    # 4번 → 5번 줄바꿈 화살표
    x4, y4 = boxes[3]
    x5, y5 = boxes[4]
    midy = (y4 + bh + y5) / 2
    pts = [(x4 + bw / 2, y4 + bh + 8 * S), (x4 + bw / 2, midy), (x5 + bw / 2, midy), (x5 + bw / 2, y5 - 24 * S)]
    d.line(pts, fill=LINE, width=3 * S, joint="curve")
    tx, ty = x5 + bw / 2, y5 - 6 * S
    d.polygon([(tx, ty), (tx - 10 * S, ty - 20 * S), (tx + 10 * S, ty - 20 * S)], fill=LINE)

    # 배포 흐름
    dy = 905 * S
    d.line([(x0, dy - 28 * S), (x0 + row_w, dy - 28 * S)], fill="#D4D4D4", width=2 * S)
    d.text((x0, dy + 30 * S), "개발·배포", font=f(26, True), fill=INK)
    dw, dh, dgap = 360 * S, 110 * S, 90 * S
    dx0 = x0 + 220 * S
    for i, (name, desc, icon) in enumerate(DEPLOY):
        x = dx0 + i * (dw + dgap)
        d.rounded_rectangle([x, dy, x + dw, dy + dh], radius=18 * S, fill=PANEL, outline=INK, width=2 * S)
        paste_icon(img, icon, x + 52 * S, dy + dh / 2, 52 * S)
        d.text((x + 100 * S, dy + 18 * S), name, font=f(26, True), fill=INK)
        d.text((x + 100 * S, dy + 60 * S), desc, font=f(20), fill=SUB)
        if i < len(DEPLOY) - 1:
            arrow(d, x + dw + 12 * S, dy + dh / 2, x + dw + dgap - 12 * S)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.resize((W // S, H // S), Image.LANCZOS).save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
