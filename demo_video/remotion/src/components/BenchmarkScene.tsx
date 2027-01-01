import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS } from './Guidance';

/** Dedicated animated Benchmark chapter presenting ONLY real measured results from data/evaluation/benchmark.json. */
export const BenchmarkScene: React.FC<{ lang: 'en' | 'fr' }> = ({ lang }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const fr = lang === 'fr';

  const reveal = (delaySec: number) =>
    spring({ frame: Math.max(0, frame - Math.round(delaySec * fps)), fps, config: { damping: 16, stiffness: 80 } });

  const p1 = reveal(0.5);
  const p2 = reveal(4.0);
  const p3 = reveal(9.0);
  const p4 = reveal(15.0);
  const p5 = reveal(21.0);

  const counter = (target: number, p: number, decimals = 1) => (target * Math.min(1, p)).toFixed(decimals);

  const BarRow: React.FC<{ label: string; value: number; unit?: string; color: string; progress: number; sub: string }> = ({
    label,
    value,
    unit = '%',
    color,
    progress,
    sub,
  }) => (
    <div style={{ marginBottom: 22 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8, fontFamily: 'Segoe UI, sans-serif' }}>
        <span style={{ color: COLORS.text, fontSize: 22, fontWeight: 700 }}>{label}</span>
        <span style={{ color, fontSize: 24, fontWeight: 800 }}>
          {counter(value, progress, value < 10 ? 2 : 1)}
          {unit}
        </span>
      </div>
      <div style={{ width: '100%', height: 26, background: '#1e293b', borderRadius: 13, overflow: 'hidden' }}>
        <div
          style={{
            height: '100%',
            width: `${Math.min(100, (value / (unit === ' ms' ? 15000 : 100)) * 100 * Math.min(1, progress))}%`,
            background: `linear-gradient(90deg, ${color}bb, ${color})`,
            borderRadius: 13,
            boxShadow: `0 0 18px ${color}66`,
          }}
        />
      </div>
      <div style={{ color: COLORS.muted, fontSize: 16, marginTop: 5, fontFamily: 'Segoe UI, sans-serif' }}>{sub}</div>
    </div>
  );

  return (
    <div
      style={{
        width: 1920,
        height: 1080,
        background: COLORS.bg,
        padding: '58px 80px',
        boxSizing: 'border-box',
        fontFamily: 'Segoe UI, Inter, sans-serif',
        position: 'relative',
      }}
    >
      <div style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: 6, background: `linear-gradient(90deg, ${COLORS.teal}, ${COLORS.violet})` }} />

      {/* Header */}
      <div style={{ opacity: p1, transform: `translateY(${(1 - p1) * 18}px)` }}>
        <div style={{ color: COLORS.teal, fontSize: 18, fontWeight: 800, letterSpacing: 2, textTransform: 'uppercase' }}>
          {fr ? 'Résultats réels mesurés · benchmark.json' : 'Real Measured Results · benchmark.json'}
        </div>
        <h1 style={{ color: COLORS.text, fontSize: 52, fontWeight: 800, margin: '8px 0 8px' }}>
          {fr ? 'Benchmark des modèles DocuFlow AI' : 'DocuFlow AI Model Benchmark'}
        </h1>
        <p style={{ color: COLORS.muted, fontSize: 24, margin: 0 }}>
          {fr
            ? '14 documents de test synthétiques (FR/EN/AR) · 52 champs annotés · aucune donnée inventée'
            : '14 synthetic test documents (FR/EN/AR) · 52 annotated fields · zero fabricated metrics'}
        </p>
      </div>

      {/* Main Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 36, marginTop: 42 }}>
        {/* Left Card: Classification & Extraction */}
        <div
          style={{
            background: COLORS.panel,
            border: `2px solid ${COLORS.teal}55`,
            borderRadius: 24,
            padding: '32px 36px',
            opacity: p2,
            transform: `translateY(${(1 - p2) * 24}px)`,
          }}
        >
          <h2 style={{ color: COLORS.teal, fontSize: 28, fontWeight: 800, margin: '0 0 26px' }}>
            {fr ? 'Extraction structurée (52 champs)' : 'Structured Extraction (52 fields)'}
          </h2>
          <BarRow
            label={fr ? 'Règles multilingues · Exact Match' : 'Multilingual Rules · Exact Match'}
            value={100}
            color={COLORS.teal}
            progress={p2}
            sub={fr ? '52 / 52 champs · latence moy. 8,78 ms' : '52 / 52 fields · avg. latency 8.78 ms'}
          />
          <BarRow
            label="Ollama qwen2.5:1.5b · JSON valid"
            value={100}
            color={COLORS.blue}
            progress={p3}
            sub={fr ? 'Conformité schéma Pydantic sur 14/14 docs' : 'Strict Pydantic schema valid on 14/14 docs'}
          />
          <BarRow
            label="Ollama qwen2.5:1.5b · Exact Match"
            value={46.2}
            color={COLORS.amber}
            progress={p3}
            sub={fr ? '24 / 52 champs · latence moy. 14,6 s (CPU)' : '24 / 52 fields · avg. latency 14.6 s (CPU)'}
          />
        </div>

        {/* Right Card: Retrieval & Latency */}
        <div
          style={{
            background: COLORS.panel,
            border: `2px solid ${COLORS.violet}55`,
            borderRadius: 24,
            padding: '32px 36px',
            opacity: p3,
            transform: `translateY(${(1 - p3) * 24}px)`,
          }}
        >
          <h2 style={{ color: COLORS.violet, fontSize: 28, fontWeight: 800, margin: '0 0 26px' }}>
            {fr ? 'Recherche documentaire (Recall@3)' : 'Document Retrieval (Recall@3)'}
          </h2>
          <BarRow
            label={fr ? 'Recherche lexicale · Recall@3' : 'Lexical Retrieval · Recall@3'}
            value={100}
            color={COLORS.teal}
            progress={p3}
            sub={fr ? 'MRR : 1,00 (correspondance exacte)' : 'MRR: 1.00 (exact template match)'}
          />
          <BarRow
            label={fr ? 'Embeddings bge-m3 · Recall@3' : 'bge-m3 Embeddings · Recall@3'}
            value={42.9}
            color={COLORS.violet}
            progress={p4}
            sub={fr ? 'MRR : 0,42 (corpus synthétique proche)' : 'MRR: 0.42 (close synthetic templates)'}
          />
          <div style={{ marginTop: 26, padding: '18px 22px', borderRadius: 16, background: '#0f172a', border: `1px solid ${COLORS.border}` }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ color: COLORS.muted, fontSize: 19, fontWeight: 600 }}>
                {fr ? 'Vitesse : Règles vs LLM CPU' : 'Speed: Rules vs CPU LLM'}
              </span>
              <span style={{ color: COLORS.amber, fontSize: 26, fontWeight: 800 }}>
                {counter(8.78, p4, 2)} ms  vs  {counter(14.6, p4, 1)} s
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Takeaway + Honest Transparency Banner */}
      <div
        style={{
          marginTop: 34,
          display: 'grid',
          gridTemplateColumns: '1.6fr 1fr',
          gap: 28,
          opacity: p5,
          transform: `translateY(${(1 - p5) * 20}px)`,
        }}
      >
        <div style={{ background: '#0d2228', border: `2px solid ${COLORS.teal}88`, borderRadius: 20, padding: '24px 30px' }}>
          <div style={{ color: COLORS.teal, fontSize: 22, fontWeight: 800, marginBottom: 8 }}>
            {fr ? 'Pourquoi une approche hybride ?' : 'Why a Hybrid Approach?'}
          </div>
          <div style={{ color: COLORS.text, fontSize: 20, lineHeight: 1.45 }}>
            {fr
              ? 'Les règles offrent vitesse (8,78 ms) et déterminisme. Qwen 2.5 apporte la flexibilité sémantique sur les mises en page variées. La revue humaine et les preuves visuelles sécurisent le résultat final.'
              : 'Rules deliver speed (8.78 ms) and determinism. Qwen 2.5 adds flexible language understanding on varied layouts. Visual evidence and human review keep every extracted value trustworthy.'}
          </div>
        </div>
        <div style={{ background: '#261522', border: `2px solid ${COLORS.rose}88`, borderRadius: 20, padding: '24px 28px' }}>
          <div style={{ color: COLORS.rose, fontSize: 21, fontWeight: 800, marginBottom: 8 }}>
            {fr ? 'Transparence OCR (benchmark.json)' : 'OCR Benchmark Transparency'}
          </div>
          <div style={{ color: COLORS.text, fontSize: 18, lineHeight: 1.45 }}>
            {fr
              ? 'Les essais Tesseract du rapport enregistré ont retourné ImportError (28/28). Aucun taux CER/WER n’est donc inventé.'
              : 'Saved Tesseract benchmark runs reported ImportError (28/28). No CER/WER error rate is fabricated here.'}
          </div>
        </div>
      </div>
    </div>
  );
};
