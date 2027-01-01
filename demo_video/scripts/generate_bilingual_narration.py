"""Generate independent French & English neural voice-over MP3s, Narration scripts, and SRT subtitles."""

import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
REMOTION_PUB = ROOT / "remotion" / "public"
REMOTION_PUB.mkdir(parents=True, exist_ok=True)
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

VOICES = {
    "en": ("en-US-AndrewNeural", "-3%"),
    "fr": ("fr-FR-HenriNeural", "-3%"),
}

SCRIPTS = {
    "en": [
        (
            "01_intro",
            "Introduction",
            "Hello everyone. Today, I am going to present DocuFlow AI, an intelligent document processing platform powered by natural language processing and generative artificial intelligence. This interactive walkthrough highlights every operational feature, from document upload and OCR to local LLM extraction and our real benchmark comparison.",
        ),
        (
            "02_problem",
            "Problem and Architecture",
            "Manual processing of invoices, receipts, contracts, and administrative forms is slow, repetitive, and difficult to audit. DocuFlow AI solves this locally with a clean containerized architecture: React 19 and TypeScript on the frontend, FastAPI with PostgreSQL and ChromaDB on the backend, Celery and Redis for asynchronous processing, plus Tesseract 5, optional PaddleOCR, LayoutLMv3, and Ollama running Qwen 2.5 and BGE-M3 privately on your machine.",
        ),
        (
            "03_dashboard",
            "Dashboard Overview",
            "Here is the live DocuFlow AI dashboard. Look at the processing pipeline status bar at the top showing queued, processing, and completed jobs. Just below, these four real-time KPI cards display total documents, items waiting for review, average processing duration, and verified evidence coverage. Further down, interactive charts summarize daily activity, document types, and the live status of each local AI engine.",
        ),
        (
            "04_upload",
            "Document Upload & Error Handling",
            "Let's upload a batch of realistic documents. Clicking Upload opens the import dialog. Here, we can drag and drop PDFs, scans, PNGs, and JPGs, select between quick rules mode or full AI mode with Ollama and embeddings, and tag synthetic data. Watch what happens when we mix valid documents with an empty PDF, a corrupted PNG, and an unsupported text file: DocuFlow AI rejects every invalid file with a clear explanation while accepting and processing all valid files independently.",
        ),
        (
            "05_ocr_extract",
            "OCR, Classification & Evidence",
            "Now let's open a processed invoice in the AI Review studio. On the left, you see the original document with interactive OCR bounding boxes. On the right, DocuFlow AI displays the automatically classified type and every structured field extracted by rules and the local language model. Look closely at this arrow: clicking Source on the Total field highlights the exact matching region on the original invoice. Every value stays verifiable, and reviewers can edit, switch to the raw OCR text tab, approve, or export as JSON, CSV, or PDF.",
        ),
        (
            "06_multi_docs",
            "Multilingual & Multiple Document Types",
            "DocuFlow AI adapts automatically to diverse document categories. From contracts with parties, dates, and renewal terms, to café receipts, administrative forms, scanned invoices, and multilingual Arabic and English documents, the schema changes dynamically. Eastern Arabic digits and right-to-left text are normalized automatically so every field stays searchable and verifiable.",
        ),
        (
            "07_benchmark",
            "Model Benchmark (Real Measured Results)",
            "Now let's examine the Benchmark chapter using exclusively real measured results from DocuFlow AI's 14-document synthetic test suite covering 52 annotated fields. On classification and extraction, deterministic multilingual rules achieve 100 percent accuracy and exact match in just 8.78 milliseconds on average. In comparison, the compact local model Qwen 2.5 1.5B achieves a 100 percent valid JSON schema rate and 46.2 percent exact match, at an average latency of 14.6 seconds per document on CPU. For retrieval, lexical search achieves 100 percent Recall at 3 on exact templates, while semantic BGE-M3 embeddings reach 42.9 percent Recall at 3. These numbers illustrate the real engineering trade-off between speed, determinism, and flexible language understanding—which is why DocuFlow AI combines rules, evidence checking, and local generative AI rather than relying blindly on one model alone. Note also that Tesseract OCR benchmark runs encountered an import error in that saved report, so we report that honestly instead of inventing error rates.",
        ),
        (
            "08_assistant",
            "Document Management & AI Assistant",
            "In Documents, users can filter by name, type, status, or collection, paginate through records, and keep all data persisted across browser reloads. In the AI Assistant, hybrid search combines lexical matching with ChromaDB vector similarity using Reciprocal Rank Fusion. When answering a question, the local LLM must return exact verbatim quotes verified against the retrieved text, preventing hallucinations and linking directly back to the source page.",
        ),
        (
            "09_models_settings",
            "Model Center, Audit & Settings",
            "Finally, the Model Center shows live readiness for Tesseract, PaddleOCR, LayoutLMv3, Ollama LLM, and embeddings, allowing administrators to switch OCR engines or models dynamically and run live inference probes. The Audit Log records every timestamped event with CSV export, Notifications surface recent updates, and Settings lets users toggle French and English, switch themes, manage role-based accounts, and verify privacy mode.",
        ),
        (
            "10_conclusion",
            "Conclusion",
            "To conclude, DocuFlow AI combines optical character recognition, multilingual natural language processing, LayoutLMv3, local generative AI, and verifiable evidence in a complete, private document processing platform. Thank you for watching.",
        ),
    ],
    "fr": [
        (
            "01_intro",
            "Introduction",
            "Bonjour à tous. Aujourd'hui, je vous présente DocuFlow AI, une plateforme de traitement intelligent de documents qui combine le traitement automatique du langage naturel et l'intelligence artificielle générative. Cette démonstration interactive vous guide pas à pas, de l'importation et l'OCR jusqu'à l'extraction par LLM local et au benchmark réel de nos modèles.",
        ),
        (
            "02_problem",
            "Problématique et Architecture",
            "Le traitement manuel des factures, reçus, contrats et formulaires est lent, répétitif et difficile à vérifier. DocuFlow AI répond à ce besoin en local grâce à une architecture conteneurisée claire : React 19 et TypeScript côté interface, FastAPI avec PostgreSQL et ChromaDB côté backend, Celery et Redis pour les tâches asynchrones, ainsi que Tesseract 5, PaddleOCR en option, LayoutLMv3 et Ollama exécutant Qwen 2.5 et BGE-M3 de manière privée.",
        ),
        (
            "03_dashboard",
            "Vue d'ensemble du tableau de bord",
            "Voici le tableau de bord en direct de DocuFlow AI. En haut, le bandeau du pipeline affiche les documents en attente, en cours et traités. Juste en dessous, ces quatre indicateurs temps réel présentent le nombre total de documents, ceux en attente de révision, la durée moyenne de traitement et la couverture des preuves vérifiées. Plus bas, les graphiques montrent l'activité quotidienne, les types de documents et l'état réel des moteurs IA locaux.",
        ),
        (
            "04_upload",
            "Import de documents et gestion d'erreurs",
            "Importons maintenant un lot réaliste de documents. En cliquant sur Importer, nous pouvons déposer des PDF, des scans, des PNG et des JPG, choisir entre le mode rapide par règles ou le mode complet avec Ollama et les embeddings, et marquer les données synthétiques. Regardez ce qui se passe lorsque nous ajoutons un PDF vide, un PNG corrompu et un fichier texte non pris en charge : DocuFlow AI rejette clairement chaque fichier invalide tout en acceptant et en traitant les fichiers valides indépendamment.",
        ),
        (
            "05_ocr_extract",
            "OCR, Classification et Preuves",
            "Ouvrons maintenant une facture traitée dans le studio de revue IA. À gauche, le document original affiche les zones OCR interactives. À droite, DocuFlow AI présente le type classifié automatiquement et chaque champ structuré extrait par les règles et le modèle de langage local. Suivez cette flèche : en cliquant sur Source pour le champ Total, la zone correspondante s'illumine directement sur la facture originale. Chaque valeur reste vérifiable, modifiable, consultable en texte OCR brut et exportable en JSON, CSV ou PDF.",
        ),
        (
            "06_multi_docs",
            "Multilingue et multi-types",
            "DocuFlow AI s'adapte automatiquement à de nombreuses catégories de documents : contrats avec parties, dates et renouvellement, tickets de caisse, formulaires administratifs, factures scannées et documents multilingues arabe et anglais. Les chiffres arabes orientaux et l'écriture de droite à gauche sont normalisés automatiquement afin de garder chaque champ exploitable et vérifiable.",
        ),
        (
            "07_benchmark",
            "Benchmark des modèles (Résultats réels mesurés)",
            "Passons au chapitre Benchmark avec uniquement les résultats réels mesurés sur le jeu de test synthétique de DocuFlow AI, composé de 14 documents et 52 champs annotés. En classification et en extraction, les règles déterministes multilingues atteignent 100 pour cent d'exactitude en seulement 8,78 millisecondes en moyenne. En comparaison, le modèle local compact Qwen 2.5 1.5B atteint 100 pour cent de conformité JSON et 46,2 pour cent d'exact match, avec une latence moyenne de 14,6 secondes par document sur CPU. Pour la recherche, l'approche lexicale obtient 100 pour cent de Recall at 3 sur les gabarits exacts, contre 42,9 pour cent pour les embeddings sémantiques BGE-M3. Ces mesures illustrent le compromis réel entre vitesse, déterminisme et flexibilité linguistique, ce qui explique pourquoi DocuFlow AI associe règles, vérification des preuves et IA générative locale. À noter également que les essais OCR Tesseract du rapport enregistré ont rencontré une erreur d'import, que nous signalons en toute transparence.",
        ),
        (
            "08_assistant",
            "Gestion documentaire et Assistant IA",
            "Dans Documents, l'utilisateur peut filtrer par nom, type, statut ou collection, naviguer entre les pages et conserver toutes ses données après rechargement. Dans l'Assistant IA, la recherche hybride combine correspondance lexicale et similarité vectorielle ChromaDB par fusion de rangs réciproque. Pour répondre à une question, le LLM local doit citer des extraits exacts vérifiés mot pour mot, évitant les hallucinations et ouvrant directement la page source.",
        ),
        (
            "09_models_settings",
            "Centre IA, Audit et Paramètres",
            "Enfin, le Centre IA affiche la disponibilité réelle de Tesseract, PaddleOCR, LayoutLMv3, Ollama LLM et des embeddings, permettant de changer de moteur OCR ou de modèle dynamiquement et de lancer des sondes d'inférence locales. Le journal d'audit trace chaque événement horodaté avec export CSV, les notifications résument l'activité récente, et les paramètres permettent de basculer entre le français et l'anglais, de changer de thème, de gérer les comptes et de vérifier le mode privé.",
        ),
        (
            "10_conclusion",
            "Conclusion",
            "Pour conclure, DocuFlow AI associe reconnaissance optique de caractères, traitement automatique du langage naturel, LayoutLMv3, intelligence artificielle générative locale et preuves vérifiables au sein d'une plateforme privée et complète. Merci pour votre attention.",
        ),
    ],
}


def get_duration(mp3_path: Path) -> float:
    res = subprocess.run([FFMPEG, "-i", str(mp3_path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore")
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


def split_chunks(text: str, max_words: int = 15) -> list[str]:
    words = text.split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 8 and w.endswith((".", "?", "!", ";", ":"))):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


async def generate_lang(lang: str):
    voice, rate = VOICES[lang]
    out_dir = REMOTION_PUB / f"audio_{lang}"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    srt_entries = []
    narration = [f"# DocuFlow AI — Interactive Demonstration Narration ({lang.upper()})\n"]
    cue_idx = 1
    cursor = 0.0

    for sid, title, text in SCRIPTS[lang]:
        narration.append(f"## {sid} — {title}\n{text}\n")
        mp3_path = out_dir / f"{sid}.mp3"
        if not (mp3_path.exists() and mp3_path.stat().st_size > 10000):
            for attempt in range(1, 5):
                try:
                    await edge_tts.Communicate(text=text, voice=voice, rate=rate).save(str(mp3_path))
                    if mp3_path.exists() and mp3_path.stat().st_size > 5000:
                        break
                except Exception as exc:
                    print(f"[{lang}] retry {attempt}/4 {sid}: {type(exc).__name__}")
                    await asyncio.sleep(2.5 * attempt)
            else:
                raise RuntimeError(f"Failed TTS for {lang}/{sid}")
            await asyncio.sleep(1.0)
        dur = get_duration(mp3_path)
        print(f"[{lang}] {sid}: {dur:.2f}s")
        scene_dur = round(dur + 0.7, 2)
        manifest.append({
            "id": sid,
            "title": title,
            "audio": f"audio_{lang}/{sid}.mp3",
            "duration": round(dur, 3),
            "sceneDuration": scene_dur,
            "start": round(cursor, 3),
            "text": text,
        })
        chunks = split_chunks(text, 14)
        total_chars = max(1, sum(len(c) for c in chunks))
        local_t = cursor
        for c in chunks:
            c_dur = dur * (len(c) / total_chars)
            srt_entries.append(f"{cue_idx}\n{fmt_srt(local_t)} --> {fmt_srt(local_t + c_dur)}\n{c}\n")
            cue_idx += 1
            local_t += c_dur
        cursor += scene_dur

    (ROOT / f"Narration_{lang.upper()}.txt").write_text("\n".join(narration), encoding="utf-8")
    (ROOT / f"Subtitles_{lang.upper()}.srt").write_text("\n".join(srt_entries), encoding="utf-8")
    (REMOTION_PUB / f"manifest_{lang}.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{lang}] DONE — total {cursor:.2f}s ({cursor/60:.2f} min), {cue_idx-1} cues")


async def main():
    await generate_lang("en")
    await generate_lang("fr")


if __name__ == "__main__":
    asyncio.run(main())
