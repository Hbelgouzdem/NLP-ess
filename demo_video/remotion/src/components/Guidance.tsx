import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';

export type Box = { x: number; y: number; w: number; h: number } | null | undefined;

export const COLORS = {
  bg: '#0a0f1c',
  panel: '#121a2c',
  border: '#2d3a56',
  teal: '#2dd4bf',
  violet: '#8b5cf6',
  blue: '#38bdf8',
  amber: '#fbbf24',
  rose: '#fb7185',
  text: '#f1f5f9',
  muted: '#94a3b8',
};

/** Computes smooth camera zoom/pan transform to focus on a Playwright bounding box. */
export const CameraRig: React.FC<{
  focusBox?: Box;
  zoom?: number;
  active?: number; // 0 = full view, 1 = zoomed
  children: React.ReactNode;
}> = ({ focusBox, zoom = 1.45, active = 0, children }) => {
  const cx = focusBox ? focusBox.x + focusBox.w / 2 : 960;
  const cy = focusBox ? focusBox.y + focusBox.h / 2 : 540;
  const scale = interpolate(active, [0, 1], [1, zoom], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const rawTx = (960 - cx) * (scale - 1);
  const rawTy = (540 - cy) * (scale - 1);
  const maxTx = ((scale - 1) * 1920) / 2;
  const maxTy = ((scale - 1) * 1080) / 2;
  const tx = Math.max(-maxTx, Math.min(maxTx, rawTx));
  const ty = Math.max(-maxTy, Math.min(maxTy, rawTy));
  return (
    <div style={{ width: 1920, height: 1080, overflow: 'hidden', position: 'relative', background: COLORS.bg }}>
      <div
        style={{
          width: 1920,
          height: 1080,
          transformOrigin: 'center center',
          transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
          position: 'relative',
        }}
      >
        {children}
      </div>
    </div>
  );
};

/** Dimmed spotlight cutout + glowing animated outline around a real element box. */
export const SpotlightBox: React.FC<{
  box?: Box;
  color?: string;
  opacity?: number;
  label?: string;
  step?: number;
  labelSide?: 'top' | 'bottom' | 'left' | 'right';
}> = ({ box, color = COLORS.teal, opacity = 1, label, step, labelSide = 'top' }) => {
  const frame = useCurrentFrame();
  if (!box || opacity <= 0.01) return null;
  const pad = 10;
  const pulse = 0.75 + 0.25 * Math.sin(frame / 6);
  const x = box.x - pad;
  const y = box.y - pad;
  const w = box.w + pad * 2;
  const h = box.h + pad * 2;

  const labelStyle: React.CSSProperties = {
    position: 'absolute',
    background: 'rgba(10, 15, 28, 0.94)',
    border: `2px solid ${color}`,
    borderRadius: 14,
    padding: '10px 18px',
    color: COLORS.text,
    fontFamily: 'Segoe UI, Inter, sans-serif',
    fontSize: 22,
    fontWeight: 600,
    display: 'flex',
    alignItems: 'center',
    gap: 12,
    boxShadow: `0 12px 32px rgba(0,0,0,0.55), 0 0 20px ${color}44`,
    whiteSpace: 'nowrap',
    zIndex: 50,
  };
  if (labelSide === 'top') { labelStyle.left = Math.max(24, x); labelStyle.top = Math.max(24, y - 64); }
  if (labelSide === 'bottom') { labelStyle.left = Math.max(24, x); labelStyle.top = Math.min(990, y + h + 14); }
  if (labelSide === 'left') { labelStyle.left = Math.max(24, x - 360); labelStyle.top = y + 8; }
  if (labelSide === 'right') { labelStyle.left = Math.min(1500, x + w + 18); labelStyle.top = y + 8; }

  return (
    <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', opacity, zIndex: 40 }}>
      {/* Soft spotlight border */}
      <div
        style={{
          position: 'absolute',
          left: x,
          top: y,
          width: w,
          height: h,
          borderRadius: 14,
          border: `3px solid ${color}`,
          boxShadow: `0 0 0 9999px rgba(6, 10, 20, 0.48), 0 0 ${26 * pulse}px ${color}aa`,
        }}
      />
      {label && (
        <div style={labelStyle}>
          {step !== undefined && (
            <span
              style={{
                width: 30,
                height: 30,
                borderRadius: '50%',
                background: color,
                color: '#0a0f1c',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 800,
                fontSize: 17,
              }}
            >
              {step}
            </span>
          )}
          <span>{label}</span>
        </div>
      )}
    </div>
  );
};

/** Animated curved SVG arrow connecting two Playwright bounding boxes (e.g. OCR source -> extracted field). */
export const AnimatedArrow: React.FC<{
  from?: Box;
  to?: Box;
  color?: string;
  progress: number;
  label?: string;
}> = ({ from, to, color = COLORS.teal, progress, label }) => {
  if (!from || !to || progress <= 0.01) return null;
  const x1 = from.x + from.w;
  const y1 = from.y + from.h / 2;
  const x2 = to.x;
  const y2 = to.y + to.h / 2;
  const cx = (x1 + x2) / 2;
  const cy = Math.min(y1, y2) - 55;
  const d = `M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`;
  const totalLen = Math.hypot(x2 - x1, y2 - y1) * 1.25;
  const dashOffset = totalLen * (1 - Math.min(1, progress));

  return (
    <svg width={1920} height={1080} style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 45 }}>
      <defs>
        <marker id="df-arrow" markerWidth="12" markerHeight="12" refX="9" refY="6" orient="auto">
          <path d="M 0 0 L 12 6 L 0 12 z" fill={color} />
        </marker>
      </defs>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={5}
        strokeLinecap="round"
        strokeDasharray={totalLen}
        strokeDashoffset={dashOffset}
        markerEnd={progress > 0.85 ? 'url(#df-arrow)' : undefined}
        style={{ filter: `drop-shadow(0 0 10px ${color})` }}
      />
      <circle cx={x1} cy={y1} r={9} fill={color} opacity={Math.min(1, progress * 3)} />
      {label && progress > 0.45 && (
        <g opacity={Math.min(1, (progress - 0.45) * 2)}>
          <rect x={cx - 110} y={cy - 22} width={220} height={38} rx={19} fill="rgba(10,15,28,0.95)" stroke={color} strokeWidth={2} />
          <text x={cx} y={cy + 3} textAnchor="middle" fill={COLORS.text} fontSize={18} fontWeight={700} fontFamily="Segoe UI, sans-serif">
            {label}
          </text>
        </g>
      )}
    </svg>
  );
};

/** Subtle chapter pill + progress bar anchored cleanly at the top-right and bottom edge. */
export const ChapterChrome: React.FC<{ title: string; index: number; total: number; lang: 'en' | 'fr' }> = ({
  title,
  index,
  total,
  lang,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 18 } });
  const pct = (frame / Math.max(1, durationInFrames)) * 100;
  return (
    <>
      <div
        style={{
          position: 'absolute',
          top: 22,
          right: 28,
          zIndex: 80,
          background: 'rgba(10, 15, 28, 0.88)',
          border: `1px solid ${COLORS.border}`,
          borderRadius: 999,
          padding: '8px 18px',
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          transform: `translateY(${(1 - enter) * -20}px)`,
          opacity: enter,
          fontFamily: 'Segoe UI, Inter, sans-serif',
        }}
      >
        <span style={{ color: COLORS.teal, fontWeight: 800, fontSize: 15 }}>
          {String(index + 1).padStart(2, '0')}/{String(total).padStart(2, '0')}
        </span>
        <span style={{ color: COLORS.text, fontWeight: 600, fontSize: 15 }}>{title}</span>
        <span
          style={{
            background: COLORS.violet + '33',
            color: COLORS.violet,
            fontSize: 12,
            fontWeight: 800,
            padding: '2px 8px',
            borderRadius: 6,
          }}
        >
          {lang.toUpperCase()}
        </span>
      </div>
      <div style={{ position: 'absolute', bottom: 0, left: 0, width: '100%', height: 5, background: '#1e293b', zIndex: 90 }}>
        <div style={{ height: '100%', width: `${pct}%`, background: `linear-gradient(90deg, ${COLORS.teal}, ${COLORS.violet})` }} />
      </div>
    </>
  );
};
