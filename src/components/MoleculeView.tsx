import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT } from "../theme";
import type { MolLayout } from "../types";

// Colour index from pipeline/chem_assets.py -> highlight colour.
const HIGHLIGHT = [COLORS.gold, COLORS.pink, COLORS.cyan];

const ELEMENT_COLORS: Record<string, string> = {
  N: "#7aa7ff",
  O: "#ff6b6b",
  S: "#ffd84d",
  F: "#7dff9a",
  Cl: "#7dff9a",
  Br: "#e08a5a",
  I: "#c58aff",
  P: "#ffa64d",
};

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export type MoleculeTiming = {
  /** Frame the first bond starts drawing. */
  drawStart?: number;
  /** Frames between successive bonds (BFS order). */
  stagger?: number;
  /** Frames to draw one bond. */
  drawFrames?: number;
  /** Frame the highlights (and lone pairs) fade in. */
  highlightAt?: number;
};

export const MoleculeView: React.FC<
  {
    layout: MolLayout;
    width: number;
    height: number;
    /** Max px per bond; keeps related molecules at one scale. */
    maxBond: number;
  } & MoleculeTiming
> = ({ layout, width, height, maxBond, drawStart = 4, stagger = 2, drawFrames = 8, highlightAt = 40 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { atoms, bonds } = layout;

  const xs = atoms.map((a) => a.x);
  const ys = atoms.map((a) => a.y);
  const margin = 0.9;
  const spanX = Math.max(...xs) - Math.min(...xs) + 2 * margin;
  const spanY = Math.max(...ys) - Math.min(...ys) + 2 * margin;
  const s = Math.min(width / spanX, height / spanY, maxBond);
  const midX = (Math.max(...xs) + Math.min(...xs)) / 2;
  const midY = (Math.max(...ys) + Math.min(...ys)) / 2;
  const px = (x: number, y: number): [number, number] => [width / 2 + (x - midX) * s, height / 2 + (y - midY) * s];

  const stroke = Math.max(4, 0.07 * s);
  const fontSize = Math.max(26, 0.48 * s);
  const bondProgress = (rank: number) => interpolate(frame, [drawStart + rank * stagger, drawStart + rank * stagger + drawFrames], [0, 1], clamp);

  // An atom appears once the first bond touching it is half drawn.
  const atomRank = atoms.map((_, i) =>
    Math.min(Infinity, ...bonds.filter((b) => b.a === i || b.b === i).map((b) => b.drawRank)),
  );
  const atomAppear = (i: number) =>
    atomRank[i] === Infinity ? interpolate(frame, [drawStart, drawStart + 8], [0, 1], clamp) : bondProgress(atomRank[i]) >= 0.5 ? 1 : 0;

  const hl = interpolate(frame, [highlightAt, highlightAt + 14], [0, 1], clamp);
  const pulse = 0.8 + 0.2 * Math.sin((frame - highlightAt) / 6);
  const lpPop = spring({ frame: frame - highlightAt, fps, config: { damping: 12, stiffness: 180 } });

  // Endpoints trimmed so bonds stop short of atom labels.
  const endpoints = (ai: number, bi: number): [number, number, number, number] => {
    const [x1, y1] = px(atoms[ai].x, atoms[ai].y);
    const [x2, y2] = px(atoms[bi].x, atoms[bi].y);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len;
    const uy = (y2 - y1) / len;
    const t1 = atoms[ai].label ? fontSize * 0.62 : 0;
    const t2 = atoms[bi].label ? fontSize * 0.62 : 0;
    return [x1 + ux * t1, y1 + uy * t1, x2 - ux * t2, y2 - uy * t2];
  };

  const partial = (seg: [number, number, number, number], p: number, key: string, color: string, w = stroke) => {
    const [x1, y1, x2, y2] = seg;
    return <line key={key} x1={x1} y1={y1} x2={x1 + (x2 - x1) * p} y2={y1 + (y2 - y1) * p} stroke={color} strokeWidth={w} strokeLinecap="round" />;
  };

  const offsetSeg = (seg: [number, number, number, number], nx: number, ny: number, d: number, shrink = 0): [number, number, number, number] => {
    const [x1, y1, x2, y2] = seg;
    const dx = (x2 - x1) * shrink;
    const dy = (y2 - y1) * shrink;
    return [x1 + nx * d + dx, y1 + ny * d + dy, x2 + nx * d - dx, y2 + ny * d - dy];
  };

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
      {/* Highlights sit behind the skeleton. */}
      <g opacity={hl * pulse}>
        {bonds.map((b, i) =>
          b.highlight === null ? null : partial(endpoints(b.a, b.b), 1, `hb${i}`, HIGHLIGHT[b.highlight % 3], 0.32 * s),
        )}
        {atoms.map((a, i) => {
          if (a.highlight === null) return null;
          const [x, y] = px(a.x, a.y);
          return <circle key={`ha${i}`} cx={x} cy={y} r={0.3 * s} fill={HIGHLIGHT[a.highlight % 3]} />;
        })}
      </g>

      {bonds.map((b, i) => {
        const p = bondProgress(b.drawRank);
        if (p <= 0) return null;
        const seg = endpoints(b.a, b.b);
        const [x1, y1, x2, y2] = seg;
        const len = Math.hypot(x2 - x1, y2 - y1) || 1;
        let nx = -(y2 - y1) / len;
        let ny = (x2 - x1) / len;
        const lines: React.ReactNode[] = [];

        if (b.order === 2 && b.ringCentre) {
          // Main line plus a shorter inner line on the ring-centre side.
          const [cx, cy] = px(b.ringCentre[0], b.ringCentre[1]);
          if ((cx - (x1 + x2) / 2) * nx + (cy - (y1 + y2) / 2) * ny < 0) {
            nx = -nx;
            ny = -ny;
          }
          lines.push(partial(seg, p, `b${i}`, COLORS.text));
          lines.push(partial(offsetSeg(seg, nx, ny, 0.2 * s, 0.14), p, `b${i}i`, COLORS.text));
        } else if (b.order === 2) {
          lines.push(partial(offsetSeg(seg, nx, ny, 0.09 * s), p, `b${i}a`, COLORS.text));
          lines.push(partial(offsetSeg(seg, nx, ny, -0.09 * s), p, `b${i}b`, COLORS.text));
        } else if (b.order === 3) {
          for (const d of [-0.14, 0, 0.14]) lines.push(partial(offsetSeg(seg, nx, ny, d * s), p, `b${i}${d}`, COLORS.text));
        } else {
          lines.push(partial(seg, p, `b${i}`, COLORS.text));
        }
        return <g key={i}>{lines}</g>;
      })}

      {atoms.map((a, i) => {
        if (!a.label) return null;
        const [x, y] = px(a.x, a.y);
        const color = ELEMENT_COLORS[a.symbol] ?? COLORS.text;
        const charge = a.charge === 0 ? "" : `${Math.abs(a.charge) > 1 ? Math.abs(a.charge) : ""}${a.charge > 0 ? "+" : "−"}`;
        return (
          <text
            key={`l${i}`}
            x={x}
            y={y}
            opacity={atomAppear(i)}
            fill={color}
            fontFamily={FONT}
            fontWeight={700}
            fontSize={fontSize}
            textAnchor="middle"
            dominantBaseline="central"
          >
            {a.symbol}
            {a.hs > 0 && <tspan>H</tspan>}
            {a.hs > 1 && <tspan fontSize={fontSize * 0.6} dy={fontSize * 0.25}>{a.hs}</tspan>}
            {charge && <tspan fontSize={fontSize * 0.6} dy={-fontSize * (a.hs > 1 ? 0.75 : 0.45)}>{charge}</tspan>}
          </text>
        );
      })}

      {atoms.flatMap((a, i) => {
        const [x, y] = px(a.x, a.y);
        return a.lonePairs.map((angle, k) => {
          const d = 0.52 * s;
          const cx = x + Math.cos(angle) * d;
          const cy = y + Math.sin(angle) * d;
          const ox = -Math.sin(angle) * 0.1 * s;
          const oy = Math.cos(angle) * 0.1 * s;
          const r = Math.max(4, 0.055 * s) * lpPop;
          // White with a dark rim so the dots read on top of any highlight colour.
          return (
            <g key={`lp${i}-${k}`} opacity={hl} fill="#ffffff" stroke={COLORS.bgTop} strokeWidth={Math.max(2, 0.02 * s)}>
              <circle cx={cx + ox} cy={cy + oy} r={r} />
              <circle cx={cx - ox} cy={cy - oy} r={r} />
            </g>
          );
        });
      })}
    </svg>
  );
};
