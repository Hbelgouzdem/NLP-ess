import React from 'react';
import { AbsoluteFill, Audio, Img, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { AnimatedArrow, Box, COLORS, CameraRig, ChapterChrome, SpotlightBox } from './components/Guidance';
import { BenchmarkScene } from './components/BenchmarkScene';

export type ManifestItem = {
  id: string;
  title: string;
  audio: string;
  duration: number;
  sceneDuration: number;
  start: number;
  text: string;
};

type Telemetry = Record<string, Record<string, Box>>;

const SlideImage: React.FC<{ src: string }> = ({ src }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const scale = interpolate(frame, [0, durationInFrames], [1, 1.04]);
  return (
    <AbsoluteFill style={{ background: COLORS.bg, overflow: 'hidden' }}>
      <Img src={staticFile(src)} style={{ width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${scale})` }} />
    </AbsoluteFill>
  );
};

const InteractiveShot: React.FC<{
  shot: string;
  steps: { atSec: number; untilSec: number; box?: Box; label: string; color?: string; zoom?: number; side?: 'top' | 'bottom' | 'left' | 'right' }[];
  arrow?: { atSec: number; from?: Box; to?: Box; label: string };
}> = ({ shot, steps, arrow }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  // Determine currently active step for camera zoom + spotlight
  const activeStep = steps.find(s => t >= s.atSec && t < s.untilSec);
  const stepIndex = activeStep ? steps.indexOf(activeStep) + 1 : undefined;
  const localProg = activeStep ? spring({ frame: Math.max(0, frame - Math.round(activeStep.atSec * fps)), fps, config: { damping: 18 } }) : 0;
  const exitFade = activeStep ? interpolate(t, [activeStep.untilSec - 0.5, activeStep.untilSec], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 0;
  const activeAmount = Math.min(localProg, exitFade);

  const arrowProg = arrow && t >= arrow.atSec ? spring({ frame: Math.max(0, frame - Math.round(arrow.atSec * fps)), fps, config: { damping: 20 } }) : 0;

  return (
    <CameraRig focusBox={activeStep?.box} zoom={activeStep?.zoom ?? 1.38} active={activeStep ? activeAmount : 0}>
      <Img src={staticFile(shot)} style={{ width: 1920, height: 1080, objectFit: 'contain' }} />
      {activeStep && (
        <SpotlightBox
          box={activeStep.box}
          color={activeStep.color ?? COLORS.teal}
          opacity={activeAmount}
          label={activeStep.label}
          step={stepIndex}
          labelSide={activeStep.side ?? 'top'}
        />
      )}
      {arrow && <AnimatedArrow from={arrow.from} to={arrow.to} progress={arrowProg} label={arrow.label} />}
    </CameraRig>
  );
};

export const DocuFlowVideo: React.FC<{
  lang: 'en' | 'fr';
  manifest: ManifestItem[];
  telemetry: Telemetry;
}> = ({ lang, manifest, telemetry }) => {
  const { fps } = useVideoConfig();
  const fr = lang === 'fr';
  let frameCursor = 0;

  const renderBody = (item: ManifestItem) => {
    const S = (name: string) => `shots_${lang}/${name}.png`;
    switch (item.id) {
      case '01_intro':
        return <SlideImage src="assets/scene_01_intro.png" />;
      case '02_problem':
        return <SlideImage src="assets/scene_03_architecture.png" />;
      case '03_dashboard':
        return (
          <InteractiveShot
            shot={S('dashboard')}
            steps={[
              { atSec: 2, untilSec: 9, box: telemetry.dashboard?.pipeline, label: fr ? 'Pipeline temps réel' : 'Live processing pipeline', side: 'bottom', zoom: 1.35 },
              { atSec: 9.5, untilSec: 18, box: telemetry.dashboard?.metrics, label: fr ? 'KPI calculés depuis PostgreSQL' : 'Real-time database KPIs', side: 'bottom', zoom: 1.32, color: COLORS.violet },
              { atSec: 18.5, untilSec: item.sceneDuration - 1, box: telemetry.dashboard?.charts, label: fr ? 'Activité & répartition des types' : 'Activity & document types', side: 'top', zoom: 1.25, color: COLORS.blue },
            ]}
          />
        );
      case '04_upload': {
        const half = item.sceneDuration * 0.5;
        return (
          <AbsoluteFill>
            <Sequence from={0} durationInFrames={Math.round(half * fps)}>
              <InteractiveShot
                shot={S('upload')}
                steps={[
                  { atSec: 1.5, untilSec: 8, box: telemetry.upload?.dropzone, label: fr ? 'Glisser-déposer PDF, PNG, JPG, TIFF' : 'Drag & drop PDF, PNG, JPG, TIFF', side: 'top', zoom: 1.32 },
                  { atSec: 8.5, untilSec: half - 0.5, box: telemetry.upload?.modeSelect, label: fr ? 'Mode rapide ou Complet (Ollama)' : 'Quick rules or Full AI (Ollama)', side: 'bottom', zoom: 1.42, color: COLORS.violet },
                ]}
              />
            </Sequence>
            <Sequence from={Math.round(half * fps)}>
              <InteractiveShot
                shot={S('batches')}
                steps={[
                  { atSec: 1, untilSec: 9, box: telemetry.batches?.progress, label: fr ? 'Progression en temps réel' : 'Real-time batch progress', side: 'bottom', zoom: 1.35 },
                  { atSec: 9.5, untilSec: half - 0.5, box: telemetry.batches?.errorBox, label: fr ? 'Fichiers invalides rejetés clairement' : 'Invalid files rejected clearly', side: 'top', zoom: 1.38, color: COLORS.rose },
                ]}
              />
            </Sequence>
          </AbsoluteFill>
        );
      }
      case '05_ocr_extract':
        return (
          <InteractiveShot
            shot={S('review_invoice')}
            steps={[
              { atSec: 2, untilSec: 10, box: telemetry.review_invoice?.viewer, label: fr ? 'Facture originale + boîtes OCR' : 'Original invoice + OCR boxes', side: 'top', zoom: 1.28 },
              { atSec: 10.5, untilSec: 19, box: telemetry.review_invoice?.fieldsPanel, label: fr ? 'Champs structurés extraits' : 'Structured extracted fields', side: 'top', zoom: 1.28, color: COLORS.violet },
              { atSec: 19.5, untilSec: item.sceneDuration - 1, box: telemetry.review_invoice?.focusBox, label: fr ? 'Preuve visuelle liée à la source' : 'Visual source evidence linked', side: 'bottom', zoom: 1.45, color: COLORS.teal },
            ]}
            arrow={{
              atSec: 16,
              from: telemetry.review_invoice?.focusBox,
              to: telemetry.review_invoice?.totalField,
              label: fr ? 'Preuve → Total' : 'Evidence → Total',
            }}
          />
        );
      case '06_multi_docs': {
        const half = item.sceneDuration * 0.5;
        return (
          <AbsoluteFill>
            <Sequence from={0} durationInFrames={Math.round(half * fps)}>
              <InteractiveShot
                shot={S('review_contract')}
                steps={[
                  { atSec: 1.5, untilSec: half - 1, box: telemetry.review_contract?.fieldsPanel, label: fr ? 'Schéma Contrat : parties, dates, clauses' : 'Contract schema: parties, dates, terms', side: 'top', zoom: 1.25, color: COLORS.blue },
                ]}
              />
            </Sequence>
            <Sequence from={Math.round(half * fps)}>
              <InteractiveShot
                shot={S('review_arabic')}
                steps={[
                  { atSec: 1, untilSec: half - 1, box: telemetry.review_arabic?.viewer, label: fr ? 'Arabe RTL + chiffres orientaux normalisés' : 'Arabic RTL + Eastern digits normalized', side: 'top', zoom: 1.28, color: COLORS.teal },
                ]}
              />
            </Sequence>
          </AbsoluteFill>
        );
      }
      case '07_benchmark':
        return <BenchmarkScene lang={lang} />;
      case '08_assistant': {
        const half = item.sceneDuration * 0.45;
        return (
          <AbsoluteFill>
            <Sequence from={0} durationInFrames={Math.round(half * fps)}>
              <InteractiveShot
                shot={S('documents')}
                steps={[
                  { atSec: 1.2, untilSec: half - 1, box: telemetry.documents?.filters, label: fr ? 'Filtres par nom, type, statut et collection' : 'Filter by name, type, status & collection', side: 'bottom', zoom: 1.32 },
                ]}
              />
            </Sequence>
            <Sequence from={Math.round(half * fps)}>
              <InteractiveShot
                shot={S('assistant')}
                steps={[
                  { atSec: 1, untilSec: 8, box: telemetry.assistant?.queryPanel, label: fr ? 'Recherche hybride (lexicale + ChromaDB)' : 'Hybrid search (lexical + ChromaDB)', side: 'bottom', zoom: 1.28, color: COLORS.violet },
                  { atSec: 8.5, untilSec: item.sceneDuration - half - 1, box: telemetry.assistant?.firstHit, label: fr ? 'Citations exactes avec lien source' : 'Exact citations linking to source page', side: 'top', zoom: 1.32, color: COLORS.teal },
                ]}
              />
            </Sequence>
          </AbsoluteFill>
        );
      }
      case '09_models_settings': {
        const third = item.sceneDuration / 3;
        return (
          <AbsoluteFill>
            <Sequence from={0} durationInFrames={Math.round(third * fps)}>
              <InteractiveShot
                shot={S('models')}
                steps={[
                  { atSec: 1, untilSec: third - 0.5, box: telemetry.models?.modelGrid, label: fr ? 'Tous les moteurs IA locaux disponibles' : 'All local AI engines ready & available', side: 'bottom', zoom: 1.22, color: COLORS.teal },
                ]}
              />
            </Sequence>
            <Sequence from={Math.round(third * fps)} durationInFrames={Math.round(third * fps)}>
              <InteractiveShot shot={S('logs')} steps={[]} />
            </Sequence>
            <Sequence from={Math.round(third * 2 * fps)}>
              <InteractiveShot
                shot={S('settings')}
                steps={[
                  { atSec: 1, untilSec: third - 0.5, box: telemetry.settings?.privacy, label: fr ? 'Mode privé & contrôle des comptes' : 'Private mode & account controls', side: 'bottom', zoom: 1.3, color: COLORS.violet },
                ]}
              />
            </Sequence>
          </AbsoluteFill>
        );
      }
      default:
        return <SlideImage src="assets/scene_11_conclusion.png" />;
    }
  };

  return (
    <AbsoluteFill style={{ background: COLORS.bg }}>
      {manifest.map((item, idx) => {
        const durationInFrames = Math.max(30, Math.round(item.sceneDuration * fps));
        const from = frameCursor;
        frameCursor += durationInFrames;
        return (
          <Sequence key={item.id} from={from} durationInFrames={durationInFrames}>
            {renderBody(item)}
            <Audio src={staticFile(item.audio)} />
            <ChapterChrome title={item.title} index={idx} total={manifest.length} lang={lang} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
