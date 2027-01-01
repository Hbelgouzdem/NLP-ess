import React from 'react';
import { Composition } from 'remotion';
import { DocuFlowVideo, ManifestItem } from './DocuFlowVideo';
import manifestEn from '../public/manifest_en.json';
import manifestFr from '../public/manifest_fr.json';
import telemetryEn from '../public/telemetry_en.json';
import telemetryFr from '../public/telemetry_fr.json';

const FPS = 30;
const totalFrames = (items: ManifestItem[]) =>
  items.reduce((sum, item) => sum + Math.max(30, Math.round(item.sceneDuration * FPS)), 0);

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="DocuFlowEN"
        component={DocuFlowVideo}
        durationInFrames={totalFrames(manifestEn as ManifestItem[])}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={{
          lang: 'en' as const,
          manifest: manifestEn as ManifestItem[],
          telemetry: telemetryEn as Record<string, Record<string, { x: number; y: number; w: number; h: number } | null>>,
        }}
      />
      <Composition
        id="DocuFlowFR"
        component={DocuFlowVideo}
        durationInFrames={totalFrames(manifestFr as ManifestItem[])}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={{
          lang: 'fr' as const,
          manifest: manifestFr as ManifestItem[],
          telemetry: telemetryFr as Record<string, Record<string, { x: number; y: number; w: number; h: number } | null>>,
        }}
      />
    </>
  );
};
