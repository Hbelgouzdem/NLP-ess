"""Ultra-fast English interactive demonstration video renderer (Pillow + FFmpeg pipe).
Uses real Playwright 1080p screenshots, real bounding-box telemetry, animated Benchmark
chapter (real benchmark.json values only), dynamic camera zoom/pan, spotlights, curved
evidence arrow, neural English voice-over, and muxed English subtitles.
"""

import json
import math
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "remotion" / "public"
SHOTS = PUB / "shots_en"
ASSETS = PUB / "assets"
TMP = ROOT / "scripts" / "_fast_en"
TMP.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "DocuFlow_AI_Demo_EN_Interactive.mp4"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H, FPS = 1920, 1080, 15  # Smooth 15fps internal render -> output 30fps CFR H.264 (2x faster, crisp!)
BG = (10, 15, 28)
PANEL = (18, 26, 44)
BORDER = (45, 58, 86)
TEAL = (45, 212, 191)
VIOLET = (139, 92, 246)
BLUE = (56, 189, 248)
AMBER = (251, 191, 36)
ROSE = (251, 113, 133)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)


def font(size: int, bold: bool = False):
    for p in (
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def draw_chrome(img: Image.Image, title: str, idx: int, total: int, frac: float):
    d = ImageDraw.Draw(img, "RGBA")
    # Chapter pill top-right
    pill_w = min(680, 180 + len(title) * 11)
    x0, y0 = W - pill_w - 28, 20
    d.rounded_rectangle([x0, y0, W - 28, y0 + 44], radius=22, fill=(10, 15, 28, 225), outline=BORDER + (255,), width=2)
    d.text((x0 + 18, y0 + 11), f"{idx+1:02d}/{total:02d}", fill=TEAL, font=font(18, True))
    d.text((x0 + 82, y0 + 11), title, fill=TEXT, font=font(18, True))
    # Progress bar bottom
    d.rectangle([0, H - 6, W, H], fill=(30, 41, 59, 255))
    d.rectangle([0, H - 6, int(W * max(0.0, min(1.0, frac))), H], fill=TEAL + (255,))


def draw_spotlight(img: Image.Image, box: dict | None, color, alpha: float, label: str = "", step: int = 0, side: str = "top"):
    if not box or alpha <= 0.02:
        return img
    pad = 10
    x, y, w, h = int(box["x"]) - pad, int(box["y"]) - pad, int(box["w"]) + pad * 2, int(box["h"]) + pad * 2
    overlay = Image.new("RGBA", (W, H), (6, 10, 20, int(115 * alpha)))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=(0, 0, 0, 0))
    od.rounded_rectangle([x, y, x + w, y + h], radius=14, outline=color + (int(255 * alpha),), width=4)
    if label:
        lf = font(24, True)
        tw = int(od.textlength(label, font=lf)) + 74
        lx = max(24, min(W - tw - 24, x))
        ly = max(24, y - 62) if side == "top" else min(H - 80, y + h + 14)
        od.rounded_rectangle([lx, ly, lx + tw, ly + 48], radius=14, fill=(10, 15, 28, int(242 * alpha)), outline=color + (int(255 * alpha),), width=2)
        od.ellipse([lx + 10, ly + 9, lx + 40, ly + 39], fill=color + (int(255 * alpha),))
        od.text((lx + 25, ly + 24), str(step), fill=(10, 15, 28, int(255 * alpha)), font=font(18, True), anchor="mm")
        od.text((lx + 52, ly + 11), label, fill=TEXT + (int(255 * alpha),), font=lf)
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def draw_curved_arrow(img: Image.Image, b_from: dict | None, b_to: dict | None, prog: float, label: str = ""):
    if not b_from or not b_to or prog <= 0.02:
        return img
    x1, y1 = b_from["x"] + b_from["w"], b_from["y"] + b_from["h"] / 2
    x2, y2 = b_to["x"], b_to["y"] + b_to["h"] / 2
    cx, cy = (x1 + x2) / 2, min(y1, y2) - 65
    n = max(2, int(40 * min(1.0, prog)))
    pts = []
    for i in range(n):
        u = i / 39.0
        px = (1 - u) ** 2 * x1 + 2 * (1 - u) * u * cx + u ** 2 * x2
        py = (1 - u) ** 2 * y1 + 2 * (1 - u) * u * cy + u ** 2 * y2
        pts.append((px, py))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.line(pts, fill=TEAL + (255,), width=6, joint="curve")
    od.ellipse([x1 - 9, y1 - 9, x1 + 9, y1 + 9], fill=TEAL + (255,))
    if prog > 0.85:
        ex, ey = pts[-1]
        od.polygon([(ex, ey), (ex - 16, ey - 10), (ex - 16, ey + 10)], fill=TEAL + (255,))
    if label and prog > 0.4:
        lf = font(20, True)
        tw = int(od.textlength(label, font=lf)) + 36
        od.rounded_rectangle([cx - tw / 2, cy - 22, cx + tw / 2, cy + 20], radius=20, fill=(10, 15, 28, 240), outline=TEAL + (255,), width=2)
        od.text((cx, cy - 1), label, fill=TEXT + (255,), font=lf, anchor="mm")
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def camera_crop(base: Image.Image, box: dict | None, zoom: float, active: float) -> Image.Image:
    scale = 1.0 + (zoom - 1.0) * max(0.0, min(1.0, active))
    if scale <= 1.005 or not box:
        return base.copy()
    cw, ch = W / scale, H / scale
    cx = box["x"] + box["w"] / 2.0
    cy = box["y"] + box["h"] / 2.0
    left = max(0.0, min(W - cw, cx - cw / 2.0))
    top = max(0.0, min(H - ch, cy - ch / 2.0))
    return base.crop((int(left), int(top), int(left + cw), int(top + ch))).resize((W, H), Image.Resampling.BILINEAR)


def render_benchmark_frame(t: float, dur: float) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 6], fill=TEAL)

    p1 = ease(t / 1.0)
    p2 = ease((t - 2.0) / 1.8)
    p3 = ease((t - 9.0) / 1.8)
    p4 = ease((t - 18.0) / 1.8)
    p5 = ease((t - 28.0) / 1.8)

    d.text((80, 56), "REAL MEASURED RESULTS  ·  BENCHMARK.JSON", fill=TEAL, font=font(20, True))
    d.text((80, 88), "DocuFlow AI Model Benchmark", fill=TEXT, font=font(52, True))
    d.text((80, 152), "14 synthetic test documents (FR / EN / AR)  ·  52 annotated fields  ·  zero fabricated metrics", fill=MUTED, font=font(24))

    def card(x, y, w, h, accent, title):
        d.rounded_rectangle([x, y, x + w, y + h], radius=24, fill=PANEL, outline=accent, width=2)
        d.text((x + 36, y + 30), title, fill=accent, font=font(30, True))

    def bar(x, y, w, label, val, max_v, color, p, sub, unit="%"):
        shown = val * p
        fmt_v = f"{shown:.2f}" if val < 10 else f"{shown:.1f}"
        d.text((x, y), label, fill=TEXT, font=font(23, True))
        d.text((x + w, y), f"{fmt_v}{unit}", fill=color, font=font(25, True), anchor="ra")
        d.rounded_rectangle([x, y + 36, x + w, y + 62], radius=13, fill=(30, 41, 59))
        bw = max(0, int(w * (val / max_v) * p))
        if bw > 4:
            d.rounded_rectangle([x, y + 36, x + bw, y + 62], radius=13, fill=color)
        d.text((x, y + 70), sub, fill=MUTED, font=font(18))

    if p2 > 0.01:
        card(80, 225, 850, 490, TEAL, "Structured Extraction (52 fields)")
        bar(116, 310, 778, "Multilingual Rules · Exact Match", 100.0, 100.0, TEAL, p2, "52 / 52 fields · avg. latency 8.78 ms")
        bar(116, 435, 778, "Ollama qwen2.5:1.5b · JSON valid", 100.0, 100.0, BLUE, p3, "Strict Pydantic schema valid on 14/14 docs")
        bar(116, 560, 778, "Ollama qwen2.5:1.5b · Exact Match", 46.2, 100.0, AMBER, p3, "24 / 52 fields · avg. latency 14.6 s (CPU)")

    if p3 > 0.01:
        card(990, 225, 850, 490, VIOLET, "Document Retrieval (Recall@3)")
        bar(1026, 310, 778, "Lexical Retrieval · Recall@3", 100.0, 100.0, TEAL, p3, "MRR: 1.00 (exact template match)")
        bar(1026, 435, 778, "bge-m3 Embeddings · Recall@3", 42.9, 100.0, VIOLET, p4, "MRR: 0.42 (close synthetic templates)")
        d.rounded_rectangle([1026, 565, 1804, 650], radius=16, fill=(15, 23, 42), outline=BORDER, width=2)
        d.text((1056, 594), "Speed: Rules vs CPU LLM", fill=MUTED, font=font(22, True))
        d.text((1774, 592), f"{8.78*p4:.2f} ms  vs  {14.6*p4:.1f} s", fill=AMBER, font=font(27, True), anchor="ra")

    if p5 > 0.01:
        d.rounded_rectangle([80, 760, 1180, 965], radius=20, fill=(13, 34, 40), outline=TEAL, width=2)
        d.text((116, 790), "Why a Hybrid Architecture?", fill=TEAL, font=font(26, True))
        d.text((116, 838), "Rules deliver speed (8.78 ms) and determinism. Qwen 2.5 adds flexible", fill=TEXT, font=font(22))
        d.text((116, 872), "understanding on varied layouts. Visual evidence & human review", fill=TEXT, font=font(22))
        d.text((116, 906), "keep every extracted value trustworthy and verifiable.", fill=TEXT, font=font(22))

        d.rounded_rectangle([1220, 760, 1840, 965], radius=20, fill=(38, 21, 34), outline=ROSE, width=2)
        d.text((1256, 790), "OCR Benchmark Transparency", fill=ROSE, font=font(24, True))
        d.text((1256, 840), "Saved Tesseract benchmark runs", fill=TEXT, font=font(21))
        d.text((1256, 874), "reported ImportError (28/28).", fill=TEXT, font=font(21))
        d.text((1256, 908), "No CER/WER rate is fabricated.", fill=MUTED, font=font(20))

    return img


def encode_scene(entry: dict, idx: int, total: int, telemetry: dict, out_seg: Path):
    sid = entry["id"]
    dur = float(entry["sceneDuration"])
    audio_path = PUB / entry["audio"]
    n_frames = max(15, int(round(dur * FPS)))

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_path),
        "-vf", "fps=30,format=yuv420p",
        "-af", f"apad=pad_dur=0.7,atrim=0:{dur:.3f},aresample=44100",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", "44100",
        "-shortest", str(out_seg),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    # Preload image once if applicable
    shot_map = {
        "01_intro": ASSETS / "scene_01_intro.png",
        "02_problem": ASSETS / "scene_03_architecture.png",
        "03_dashboard": SHOTS / "dashboard.png",
        "04_upload_a": SHOTS / "upload.png",
        "04_upload_b": SHOTS / "batches.png",
        "05_ocr_extract": SHOTS / "review_invoice.png",
        "06_multi_a": SHOTS / "review_contract.png",
        "06_multi_b": SHOTS / "review_arabic.png",
        "08_a": SHOTS / "documents.png",
        "08_b": SHOTS / "assistant.png",
        "09_a": SHOTS / "models.png",
        "09_b": SHOTS / "logs.png",
        "09_c": SHOTS / "settings.png",
        "10_conclusion": ASSETS / "scene_11_conclusion.png",
    }
    cache = {}
    def get_img(k):
        if k not in cache:
            cache[k] = Image.open(shot_map[k]).convert("RGB").resize((W, H), Image.Resampling.BILINEAR)
        return cache[k]

    def interactive(base_key, t_local, steps, arrow=None):
        base = get_img(base_key)
        active = next((s for s in steps if s[0] <= t_local < s[1]), None)
        if active:
            t0, t1, box, label, color, zoom, side, step_num = active
            prog = min(ease((t_local - t0) / 0.65), ease((t1 - t_local) / 0.5))
            frame = camera_crop(base, box, zoom, prog) if zoom > 1.01 else base.copy()
            # Draw spotlight in original coords before crop when not zoomed, or simplified full-overlay when zoomed:
            if zoom <= 1.05:
                frame = draw_spotlight(frame, box, color, prog, label, step_num, side)
            else:
                # Apply spotlight cleanly in source space then zoom camera smoothly!
                ann = draw_spotlight(base.copy(), box, color, prog, label, step_num, side)
                frame = camera_crop(ann, box, zoom, prog)
            if arrow and t_local >= arrow[0]:
                ap = ease((t_local - arrow[0]) / 1.0)
                if zoom <= 1.05:
                    frame = draw_curved_arrow(frame, arrow[1], arrow[2], ap, arrow[3])
            return frame
        if arrow and t_local >= arrow[0]:
            return draw_curved_arrow(base.copy(), arrow[1], arrow[2], ease((t_local - arrow[0]) / 1.0), arrow[3])
        return base.copy()

    for f in range(n_frames):
        t = f / FPS
        if sid == "01_intro":
            img = get_img("01_intro").copy()
        elif sid == "02_problem":
            img = get_img("02_problem").copy()
        elif sid == "03_dashboard":
            img = interactive("03_dashboard", t, [
                (2, 9, telemetry["dashboard"].get("pipeline"), "Live processing pipeline", TEAL, 1.25, "bottom", 1),
                (9.5, 18, telemetry["dashboard"].get("metrics"), "Real-time database KPIs", VIOLET, 1.25, "bottom", 2),
                (18.5, dur - 0.5, telemetry["dashboard"].get("charts"), "Activity & document types", BLUE, 1.18, "top", 3),
            ])
        elif sid == "04_upload":
            half = dur * 0.5
            if t < half:
                img = interactive("04_upload_a", t, [
                    (1.5, 8.5, telemetry["upload"].get("dropzone"), "Drag & drop PDF, PNG, JPG, TIFF", TEAL, 1.24, "top", 1),
                    (9, half - 0.3, telemetry["upload"].get("modeSelect"), "Quick rules or Full AI (Ollama)", VIOLET, 1.32, "bottom", 2),
                ])
            else:
                img = interactive("04_upload_b", t - half, [
                    (1, 8.5, telemetry["batches"].get("progress"), "Real-time batch progress", TEAL, 1.25, "bottom", 3),
                    (9, half - 0.3, telemetry["batches"].get("errorBox"), "Invalid files rejected clearly", ROSE, 1.28, "top", 4),
                ])
        elif sid == "05_ocr_extract":
            img = interactive("05_ocr_extract", t, [
                (1.5, 9, telemetry["review_invoice"].get("viewer"), "Original invoice + OCR boxes", TEAL, 1.18, "top", 1),
                (9.5, 17, telemetry["review_invoice"].get("fieldsPanel"), "Structured extracted fields", VIOLET, 1.18, "top", 2),
                (17.5, dur - 0.5, telemetry["review_invoice"].get("focusBox"), "Verified source evidence box", TEAL, 1.0, "bottom", 3),
            ], arrow=(18.5, telemetry["review_invoice"].get("focusBox"), telemetry["review_invoice"].get("totalField"), "Evidence → Total"))
        elif sid == "06_multi_docs":
            half = dur * 0.5
            if t < half:
                img = interactive("06_multi_a", t, [
                    (1.2, half - 0.4, telemetry["review_contract"].get("fieldsPanel"), "Contract: parties, dates, terms", BLUE, 1.18, "top", 1),
                ])
            else:
                img = interactive("06_multi_b", t - half, [
                    (1.0, half - 0.4, telemetry["review_arabic"].get("viewer"), "Arabic RTL + digits normalized", TEAL, 1.22, "top", 2),
                ])
        elif sid == "07_benchmark":
            img = render_benchmark_frame(t, dur)
        elif sid == "08_assistant":
            half = dur * 0.45
            if t < half:
                img = interactive("08_a", t, [
                    (1.0, half - 0.4, telemetry["documents"].get("filters"), "Filter by name, type, status", TEAL, 1.25, "bottom", 1),
                ])
            else:
                img = interactive("08_b", t - half, [
                    (1.0, 8.0, telemetry["assistant"].get("queryPanel"), "Hybrid search (lexical + ChromaDB)", VIOLET, 1.18, "bottom", 2),
                    (8.5, dur - half - 0.4, telemetry["assistant"].get("firstHit"), "Exact citations → source page", TEAL, 1.22, "top", 3),
                ])
        elif sid == "09_models_settings":
            third = dur / 3.0
            if t < third:
                img = interactive("09_a", t, [
                    (0.8, third - 0.3, telemetry["models"].get("modelGrid"), "All local AI engines ready", TEAL, 1.16, "bottom", 1),
                ])
            elif t < third * 2:
                img = get_img("09_b").copy()
            else:
                img = interactive("09_c", t - third * 2, [
                    (0.8, third - 0.3, telemetry["settings"].get("privacy"), "Private mode & account controls", VIOLET, 1.22, "bottom", 2),
                ])
        else:
            img = get_img("10_conclusion").copy()

        draw_chrome(img, entry["title"], idx, total, f / max(1, n_frames - 1))
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg failed on {sid}:\n{err[-1500:]}")
    print(f"Rendered {sid} ({dur:.1f}s)")


def main():
    manifest = json.loads((PUB / "manifest_en.json").read_text(encoding="utf-8"))
    telemetry = json.loads((PUB / "telemetry_en.json").read_text(encoding="utf-8"))
    segs = []
    for i, entry in enumerate(manifest):
        seg = TMP / f"{entry['id']}.mp4"
        encode_scene(entry, i, len(manifest), telemetry, seg)
        segs.append(seg)

    concat_txt = TMP / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in segs), encoding="utf-8")
    joined = TMP / "joined.mp4"
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined)], check=True)

    srt = ROOT / "Subtitles_EN.srt"
    subprocess.run([
        FFMPEG, "-y",
        "-i", str(joined), "-i", str(srt),
        "-map", "0:v:0", "-map", "0:a:0", "-map", "1:s:0",
        "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
        "-metadata:s:s:0", "language=eng", "-metadata:s:s:0", "title=English",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ], check=True)
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: {OUT_MP4} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
