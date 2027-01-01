"""Generate 1920x1080 branded slides and the Architecture.png diagram for DocuFlow AI."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
BG = (10, 15, 28)
PANEL = (18, 26, 44)
BORDER = (45, 58, 86)
TEAL = (45, 212, 191)
VIOLET = (139, 92, 246)
BLUE = (56, 189, 248)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)


def font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def base_canvas():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # Subtle grid
    for x in range(0, W, 80):
        d.line([(x, 0), (x, H)], fill=(15, 23, 42), width=1)
    for y in range(0, H, 80):
        d.line([(0, y), (W, y)], fill=(15, 23, 42), width=1)
    # Top accent line
    d.rectangle([0, 0, W, 6], fill=TEAL)
    return img, d


def rounded_card(d, box, fill=PANEL, outline=BORDER, width=2, radius=20):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_brand(d, x, y, scale=1.0):
    s = int(48 * scale)
    d.rounded_rectangle([x, y, x + s, y + s], radius=12, fill=(16, 40, 48), outline=TEAL, width=2)
    d.line([(x + s * 0.25, y + s * 0.5), (x + s * 0.75, y + s * 0.5)], fill=TEAL, width=3)
    d.line([(x + s * 0.25, y + s * 0.32), (x + s * 0.62, y + s * 0.32)], fill=TEXT, width=2)
    d.line([(x + s * 0.25, y + s * 0.68), (x + s * 0.55, y + s * 0.68)], fill=TEXT, width=2)
    d.text((x + s + 18, y + int(4 * scale)), "DocuFlow AI", fill=TEXT, font=font(int(34 * scale), True))


def arrow(d, x1, y1, x2, y2, color=TEAL, width=4):
    d.line([(x1, y1), (x2, y2)], fill=color, width=width)
    # Simple arrowhead
    if abs(x2 - x1) >= abs(y2 - y1):
        dir_ = 1 if x2 > x1 else -1
        d.polygon([(x2, y2), (x2 - 14 * dir_, y2 - 9), (x2 - 14 * dir_, y2 + 9)], fill=color)
    else:
        dir_ = 1 if y2 > y1 else -1
        d.polygon([(x2, y2), (x2 - 9, y2 - 14 * dir_), (x2 + 9, y2 - 14 * dir_)], fill=color)


def make_intro():
    img, d = base_canvas()
    # Accent glow panels
    rounded_card(d, [160, 180, 1760, 900], fill=(13, 20, 36), outline=(36, 54, 78), width=2, radius=32)
    draw_brand(d, 790, 290, scale=1.2)
    d.text((960, 440), "DocuFlow AI", fill=TEXT, font=font(92, True), anchor="mm")
    d.text((960, 545), "Intelligent Document Processing", fill=TEAL, font=font(46, True), anchor="mm")
    d.text((960, 620), "NLP & Generative AI Project", fill=MUTED, font=font(34), anchor="mm")
    d.line([(680, 690), (1240, 690)], fill=VIOLET, width=3)
    d.text((960, 755), "Groupe 1  ·  EMSI Marrakech  ·  Final-Year Engineering Project", fill=MUTED, font=font(26), anchor="mm")
    img.save(ASSETS / "scene_01_intro.png")


def make_problem():
    img, d = base_canvas()
    draw_brand(d, 90, 56, 0.85)
    d.text((90, 145), "From Manual Paperwork to Automated Intelligence", fill=TEXT, font=font(50, True))
    d.text((90, 210), "Why organizations need local, verifiable document processing", fill=MUTED, font=font(28))

    # Left card: Manual
    rounded_card(d, [90, 290, 920, 910], outline=(244, 63, 94), width=2)
    d.text((140, 340), "Manual Processing Challenges", fill=(251, 113, 133), font=font(34, True))
    problems = [
        ("Slow & repetitive data entry", "Invoices, receipts, contracts and forms typed by hand."),
        ("High risk of human errors", "Misread amounts, wrong dates and missing fields."),
        ("Hard to verify source values", "No link back to the exact line on the original page."),
        ("Mixed & multilingual inputs", "Native PDFs, scans, photos, French, English and Arabic."),
        ("Privacy concerns with cloud APIs", "Sensitive business documents leave local infrastructure."),
    ]
    y = 425
    for title, sub in problems:
        d.ellipse([140, y + 10, 156, y + 26], fill=(244, 63, 94))
        d.text((178, y), title, fill=TEXT, font=font(26, True))
        d.text((178, y + 36), sub, fill=MUTED, font=font(21))
        y += 95

    # Right card: DocuFlow AI
    rounded_card(d, [1000, 290, 1830, 910], outline=TEAL, width=2)
    d.text((1050, 340), "DocuFlow AI Solution", fill=TEAL, font=font(34, True))
    solutions = [
        ("Automated OCR & PDF reading", "PyMuPDF + Tesseract 5 + optional PaddleOCR."),
        ("Hybrid classification & extraction", "Multilingual rules + LayoutLMv3 + local Ollama LLM."),
        ("Visual evidence tracing", "Every extracted field links to its page & bounding box."),
        ("Human-in-the-loop review", "Side-by-side verification, edits, approvals and exports."),
        ("100% local & private execution", "PostgreSQL, Redis, ChromaDB and Ollama run locally."),
    ]
    y = 425
    for title, sub in solutions:
        d.ellipse([1050, y + 10, 1066, y + 26], fill=TEAL)
        d.text((1088, y), title, fill=TEXT, font=font(26, True))
        d.text((1088, y + 36), sub, fill=MUTED, font=font(21))
        y += 95

    img.save(ASSETS / "scene_02_problem.png")


def make_architecture():
    img, d = base_canvas()
    draw_brand(d, 90, 52, 0.85)
    d.text((90, 138), "System Architecture — DocuFlow AI", fill=TEXT, font=font(48, True))
    d.text((90, 198), "Actual containerized architecture with local OCR, Document AI, Vector DB and Generative AI", fill=MUTED, font=font(24))

    def node(x, y, w, h, title, items, accent=TEAL):
        rounded_card(d, [x, y, x + w, y + h], fill=PANEL, outline=accent, width=2, radius=18)
        d.rectangle([x, y, x + w, y + 8], fill=accent)
        d.text((x + 22, y + 24), title, fill=TEXT, font=font(25, True))
        yy = y + 66
        for item in items:
            d.text((x + 22, yy), "• " + item, fill=MUTED, font=font(19))
            yy += 29

    # Top flow: Browser -> Frontend -> API -> Worker
    node(90, 290, 300, 175, "Frontend Web", ["React 19 + TypeScript", "Vite 7 + Tailwind CSS 4", "Nginx proxy (:5173)"], BLUE)
    node(480, 290, 340, 175, "Backend REST API", ["FastAPI + Pydantic v2", "JWT Auth + RBAC", "SQLAlchemy (:8000)"], TEAL)
    node(910, 290, 290, 175, "Task Queue", ["Redis 7 Broker", "Celery Beat (45s)", "Job recovery"], VIOLET)
    node(1290, 290, 540, 175, "Async AI Worker", ["Celery Worker (atomic lease)", "OpenCV Preprocessing", "Pipeline orchestration"], TEAL)

    arrow(d, 390, 377, 480, 377, BLUE)
    arrow(d, 820, 377, 910, 377, TEAL)
    arrow(d, 1200, 377, 1290, 377, VIOLET)

    # Bottom row: Data & AI Engines
    node(90, 575, 360, 200, "Relational Database", ["PostgreSQL 16 (Docker)", "SQLite WAL (native dev)", "Alembic migrations", "11 ORM tables & Audit log"], BLUE)
    node(500, 575, 360, 200, "Vector Store & RAG", ["ChromaDB 1.3.7", "LangChain adapter", "Cosine HNSW index", "SQL-scoped filtering"], VIOLET)
    node(910, 575, 420, 200, "OCR & Document AI", ["PyMuPDF (native PDF)", "Tesseract 5 (FR/EN/AR)", "PaddleOCR 3.8 (optional)", "LayoutLMv3 RVL-CDIP"], TEAL)
    node(1380, 575, 450, 200, "Local Generative AI", ["Ollama local server", "qwen2.5:1.5b (JSON Schema)", "bge-m3 (embeddings)", "Strict citation verification"], TEAL)

    # Vertical connections
    arrow(d, 600, 465, 270, 575, BLUE)
    arrow(d, 670, 465, 670, 575, VIOLET)
    arrow(d, 1460, 465, 1120, 575, TEAL)
    arrow(d, 1605, 465, 1605, 575, TEAL)
    arrow(d, 1490, 465, 760, 575, VIOLET)

    # Pipeline footer bar
    rounded_card(d, [90, 845, 1830, 965], fill=(13, 22, 38), outline=BORDER, width=2, radius=18)
    steps = ["1. Upload", "2. Preprocess", "3. PDF / OCR", "4. Classify", "5. Extract (Rules + LLM)", "6. Verify Evidence", "7. Store & Index", "8. Review & Export"]
    sx = 120
    for i, s in enumerate(steps):
        d.text((sx, 892), s, fill=TEAL if i % 2 == 0 else TEXT, font=font(20, True))
        sx += 215
    d.text((960, 1020), "DocuFlow AI — Private Local Deployment via Docker Compose (No Cloud Data Leakage)", fill=MUTED, font=font(20), anchor="mm")

    img.save(ROOT / "Architecture.png")
    img.save(ASSETS / "scene_03_architecture.png")


def make_nlp_stack():
    img, d = base_canvas()
    draw_brand(d, 90, 56, 0.85)
    d.text((90, 145), "NLP & Generative AI Stack", fill=TEXT, font=font(50, True))
    d.text((90, 210), "Combining traditional OCR, multilingual NLP, Document AI and local LLM inference", fill=MUTED, font=font(26))

    cards = [
        ("1. OCR & Vision", TEAL, ["PyMuPDF native text extraction", "OpenCV deskew, denoise & CLAHE", "Tesseract 5 (FR / EN / AR + OSD)", "PaddleOCR 3.8 mobile (local weights)"]),
        ("2. Classical NLP", BLUE, ["Unicode NFKD normalization", "Eastern Arabic digits mapping", "Multilingual regex classification", "Weighted stop-words tokenization"]),
        ("3. Document AI", VIOLET, ["LayoutLMv3 Sequence Classifier", "Text + image + 2D bounding boxes", "RVL-CDIP local safetensors (480 MB)", "Runs offline on CPU"]),
        ("4. Generative AI", TEAL, ["Ollama local server (qwen2.5:1.5b)", "Constrained JSON Schema output", "Prompt injection protection", "Automatic fallback to rules"]),
        ("5. Semantic RAG", VIOLET, ["bge-m3 L2-normalized embeddings", "ChromaDB cosine vector search", "Reciprocal Rank Fusion (hybrid)", "Exact quote citation verification"]),
        ("6. Evidence & Validation", BLUE, ["Geometry-linked bounding boxes", "Arithmetic checks (subtotal+tax=total)", "Date order & required field flags", "SHA-256 & cosine duplicate checks"]),
    ]
    positions = [(90, 295), (675, 295), (1260, 295), (90, 625), (675, 625), (1260, 625)]
    for (title, col, bullets), (x, y) in zip(cards, positions):
        rounded_card(d, [x, y, x + 550, y + 290], fill=PANEL, outline=col, width=2, radius=22)
        d.text((x + 30, y + 32), title, fill=col, font=font(30, True))
        yy = y + 95
        for b in bullets:
            d.ellipse([x + 32, yy + 9, x + 44, yy + 21], fill=col)
            d.text((x + 60, yy), b, fill=TEXT, font=font(22))
            yy += 45

    img.save(ASSETS / "scene_07_nlp_genai.png")


def make_conclusion():
    img, d = base_canvas()
    rounded_card(d, [160, 170, 1760, 910], fill=(13, 20, 36), outline=(36, 54, 78), width=2, radius=32)
    draw_brand(d, 790, 270, scale=1.2)
    d.text((960, 420), "Thank You for Watching", fill=TEXT, font=font(78, True), anchor="mm")
    d.text((960, 520), "DocuFlow AI — Intelligent Document Processing", fill=TEAL, font=font(38, True), anchor="mm")
    d.text((960, 600), "OCR  ·  Multilingual NLP  ·  LayoutLMv3  ·  Local Ollama LLM  ·  Hybrid RAG", fill=MUTED, font=font(28), anchor="mm")
    d.line([(650, 675), (1270, 675)], fill=VIOLET, width=3)
    d.text((960, 745), "Groupe 1 · EMSI Marrakech  —  Houssam Belgouzdem & Zineb Zioual", fill=TEXT, font=font(28), anchor="mm")
    d.text((960, 800), "Private, verifiable and extensible local document automation", fill=MUTED, font=font(24), anchor="mm")
    img.save(ASSETS / "scene_11_conclusion.png")


def main():
    make_intro()
    make_problem()
    make_architecture()
    make_nlp_stack()
    make_conclusion()
    print("Generated all 1920x1080 branded assets and Architecture.png")


if __name__ == "__main__":
    main()
