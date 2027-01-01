"""Generate Narration.txt, per-scene neural voice-over MP3s, and synchronized Subtitles.srt."""

import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# Natural, friendly, clear young-adult male American English voice
VOICE = "en-US-AndrewNeural"
RATE = "-4%"

SCENES = [
    (
        "scene_01_intro",
        "Introduction",
        "Hello everyone. Today, I am going to present DocuFlow AI, an intelligent document processing platform that uses natural language processing and generative artificial intelligence to automate document analysis and information extraction.",
    ),
    (
        "scene_02_problem",
        "Problem and Solution",
        "Every day, companies handle hundreds of invoices, receipts, contracts, and administrative forms. Processing these documents manually is slow, repetitive, and error-prone. It is also very difficult to trace where a number came from, especially when documents are scanned images or written in multiple languages. DocuFlow AI solves this problem by running a complete, private, and verifiable automation pipeline entirely on local infrastructure. Sensitive files never leave the machine, and every extracted value stays linked to its exact visual source on the original page.",
    ),
    (
        "scene_03_architecture",
        "Project Architecture",
        "Let's look at the actual architecture powering DocuFlow AI. On the frontend, we built a responsive web interface using React 19, TypeScript, Vite, and Tailwind CSS, served through Nginx. The frontend communicates with a FastAPI backend exposing documented REST APIs secured with JWT authentication and role-based access control. PostgreSQL stores metadata, extracted fields, and audit logs, while ChromaDB manages dense vector embeddings for semantic search. Background processing is handled by Celery and Redis, allowing heavy OCR and AI inference tasks to run asynchronously with automatic recovery. For document understanding, DocuFlow AI combines PyMuPDF, OpenCV, Tesseract 5, optional PaddleOCR, LayoutLMv3 for multimodal classification, and Ollama running Qwen 2.5 and BGE-M3 locally.",
    ),
    (
        "scene_04_overview",
        "Application Overview",
        "Now let's open the live DocuFlow AI application. Here is the main overview dashboard. On the left, the sidebar gives quick access to Documents, Batches, AI Review, the AI Assistant, the Model Center, Analytics, Audit Logs, and Settings. At the top, the processing pipeline status shows documents queued, in progress, and completed. The dashboard displays real-time statistics directly from the database, including total documents, items waiting for human review, average processing time, and verified evidence coverage. Below that, interactive charts visualize daily processing activity and document type distribution, while the right panel checks the live availability of local AI engines.",
    ),
    (
        "scene_05_invoice_pipeline",
        "Complete Document Processing — Invoice",
        "Let's walk through the complete lifecycle of a realistic invoice. I open the upload dialog, drag in our synthetic Atlas Cloud invoice PDF, choose the full AI mode with Ollama and embeddings, and label it as synthetic data. Notice that the upload endpoint validates the real binary signature of every file before saving it. Once submitted, the background worker reads the document, runs preprocessing, performs OCR when needed, classifies the document as an invoice, and extracts structured fields using both multilingual rules and the local Qwen 2.5 model. Opening the invoice in AI Review shows the original document side by side with the extracted fields. Every key field—supplier, invoice number, date, due date, subtotal, tax, total, and currency—is linked to a clickable source reference. Clicking Source highlights the exact bounding box on the original page. We can also toggle the OCR overlay, inspect the extracted raw text, check any validation flags, and approve the document before exporting it as JSON, CSV, or PDF.",
    ),
    (
        "scene_06_multi_docs",
        "Multiple Document Types & Error Handling",
        "DocuFlow AI handles much more than clean PDF invoices. Let's upload a batch containing multiple real-world formats at once: a scanned Nordic invoice, a PNG café receipt, a SaaS contract PDF, an administrative certificate, a JPG access request form, a multilingual Arabic and English invoice, and a CV. At the same time, let's include invalid files: an empty PDF, a corrupted PNG, and an unsupported plain text file. As you can see, DocuFlow AI handles errors gracefully. The invalid files are clearly rejected with explicit error messages, while every valid document is accepted and processed independently. Inside the Batches view, we can track the live progress bar for each file. Opening the contract, receipt, scanned invoice, and multilingual document shows how the system adapts its extraction schema automatically to each document type, supporting French, English, and Arabic with right-to-left rendering and Eastern Arabic digits normalization.",
    ),
    (
        "scene_07_nlp_genai",
        "NLP and Generative AI",
        "Behind the scenes, DocuFlow AI combines several distinct layers of natural language processing and artificial intelligence. First, computer vision and OCR convert scanned pages and images into structured text blocks with normalized coordinates. OpenCV handles grayscale conversion, deskewing, denoising, and contrast enhancement. Second, classical NLP normalizes Unicode text, strips diacritics, maps Arabic digits, and applies multilingual rules and tokenization. Third, LayoutLMv3 provides multimodal document classification by combining page images, OCR words, and two-dimensional bounding boxes using a local transformer checkpoint. Fourth, Ollama runs Qwen 2.5 locally with strict JSON Schema decoding and explicit prompt-injection safeguards to extract structured information. If the language model is offline or returns invalid JSON, the pipeline safely degrades to deterministic rules. Finally, BGE-M3 generates dense vector embeddings stored in ChromaDB, powering hybrid lexical and semantic search with reciprocal rank fusion.",
    ),
    (
        "scene_08_management",
        "Document Management & AI Assistant",
        "Let's explore document management and the AI Assistant. In the Documents page, users can search by name, filter by document type, status, or collection, paginate through records, and run bulk actions such as CSV export or retrying failed jobs. When I refresh the browser, all processed records remain persisted in PostgreSQL. Now let's open the AI Assistant. Here, I can ask natural language questions across my authorized documents using hybrid semantic and lexical search. For example, asking about the invoice number or payment terms returns grounded passages with direct links to the exact page source. Crucially, every citation returned by the local language model is checked word-for-word against the retrieved text to prevent hallucinations. Clicking a citation takes us straight to that page inside the review viewer.",
    ),
    (
        "scene_09_api",
        "Backend and REST API",
        "DocuFlow AI also exposes a clean, well-documented REST API powered by FastAPI. Here in Swagger UI, we can inspect every route grouped by domain: authentication, documents, review, search, operations, and health probes. Let's inspect the interactive OpenAPI schema and call the readiness endpoint to confirm the API and Celery queue are healthy. Every private endpoint enforces JWT Bearer authentication, strict Pydantic input validation, and SQL-level ownership checks, returning standard HTTP status codes such as 200, 202, 404, 409, and 422.",
    ),
    (
        "scene_10_features",
        "Additional Functionalities",
        "Finally, let's look at the operational tools inside DocuFlow AI. In the Model Center, administrators can inspect the live status of Tesseract, PaddleOCR, LayoutLMv3, Ollama LLM, and embeddings. You can view the installed Ollama model catalog, run real local inference probes directly from the interface, and switch OCR providers, profiles, languages, or model names dynamically. The Audit Log tracks every timestamped action—uploads, processing events, field corrections, exports, and configuration changes—with filtering and safe CSV export. The Notifications drawer surfaces recent events in your scope, and Settings lets users switch between French and English, toggle dark and light themes, manage role-based accounts, control explicit document sharing, and check privacy and SMTP email notification status.",
    ),
    (
        "scene_11_conclusion",
        "Conclusion",
        "To conclude, DocuFlow AI combines optical character recognition, natural language processing and generative artificial intelligence in a complete document processing application. It helps automate repetitive tasks, extract useful information and simplify document management. Thank you for watching.",
    ),
]


def get_duration(mp3_path: Path) -> float:
    res = subprocess.run(
        [FFMPEG, "-i", str(mp3_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    for line in res.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def fmt_srt(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_chunks(text: str, max_words: int = 16) -> list[str]:
    words = text.split()
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 8 and w.endswith((".", "?", "!", ";"))):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


async def main():
    # Save Narration.txt
    narration_lines = ["# DocuFlow AI — Demonstration Video Narration\n"]
    for sid, title, text in SCENES:
        narration_lines.append(f"## {sid} — {title}\n{text}\n")
    (ROOT / "Narration.txt").write_text("\n".join(narration_lines), encoding="utf-8")

    manifest = []
    srt_entries = []
    cue_idx = 1
    cursor = 0.0

    for sid, title, text in SCENES:
        mp3_path = AUDIO_DIR / f"{sid}.mp3"
        if not (mp3_path.exists() and mp3_path.stat().st_size > 10000):
            for attempt in range(1, 5):
                try:
                    comm = edge_tts.Communicate(text=text, voice=VOICE, rate=RATE)
                    await comm.save(str(mp3_path))
                    if mp3_path.exists() and mp3_path.stat().st_size > 5000:
                        break
                except Exception as exc:
                    print(f"Retry {attempt}/4 for {sid}: {type(exc).__name__}")
                    await asyncio.sleep(2.5 * attempt)
            else:
                raise RuntimeError(f"Failed to generate audio for {sid}")
            await asyncio.sleep(1.2)
        dur = get_duration(mp3_path)
        print(f"Audio ready: {sid}.mp3 ({dur:.2f}s)")
        manifest.append({"id": sid, "title": title, "audio": str(mp3_path), "duration": dur, "start": cursor})

        # Proportional subtitle cues synced to scene duration
        chunks = split_chunks(text, max_words=15)
        total_chars = max(1, sum(len(c) for c in chunks))
        local_t = cursor
        for c in chunks:
            c_dur = dur * (len(c) / total_chars)
            srt_entries.append(f"{cue_idx}\n{fmt_srt(local_t)} --> {fmt_srt(local_t + c_dur)}\n{c}\n")
            cue_idx += 1
            local_t += c_dur

        cursor += dur + 0.6  # 0.6s breathing pause between scenes

    (ROOT / "Subtitles.srt").write_text("\n".join(srt_entries), encoding="utf-8")
    (AUDIO_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Total narration duration: {cursor:.2f}s ({cursor/60:.2f} min), {cue_idx-1} subtitle cues.")


if __name__ == "__main__":
    asyncio.run(main())
