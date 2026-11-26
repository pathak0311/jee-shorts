import { useVideoConfig } from "remotion";
import { MoleculeView } from "../components/MoleculeView";
import { Tex } from "../components/Tex";
import { SceneTitle, useEnter, usePop } from "../components/ui";
import { COLORS, FONT, LAYOUT } from "../theme";
import type { MolProps, ReactionSceneProps } from "../types";

const MolCard: React.FC<{ mol: MolProps; delay: number; highlight: number; width: number; height: number }> = ({ mol, delay, highlight, width, height }) => {
  const pop = usePop(delay);
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", opacity: pop, transform: `scale(${0.8 + 0.2 * pop})` }}>
      <div style={{ width, height, background: COLORS.card, border: `2px solid ${COLORS.cardBorder}`, borderRadius: 32, display: "flex", alignItems: "center", justifyContent: "center" }}>
        {/* One px-per-bond across the whole reaction so sizes stay comparable. */}
        <MoleculeView layout={mol.layout} width={width - 20} height={height - 20} maxBond={62} drawStart={delay} stagger={1} drawFrames={6} highlightAt={highlight} />
      </div>
      {mol.label && (
        <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 40, color: COLORS.muted, marginTop: 12 }}>{mol.label}</div>
      )}
    </div>
  );
};

export const ReactionScene: React.FC<{ scene: ReactionSceneProps }> = ({ scene }) => {
  const { fps } = useVideoConfig();
  const total = Math.round(scene.audioSec * fps);
  // Reactants appear first, then the arrow draws, then products land.
  const arrowAt = Math.round(total * 0.35);
  const productAt = Math.round(total * 0.55);
  const arrow = useEnter(arrowAt, 18);
  const plus = useEnter(10, 10);

  return (
    <div style={{ position: "absolute", top: LAYOUT.contentTop, left: LAYOUT.sidePad, right: LAYOUT.sidePad, height: LAYOUT.contentHeight, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <SceneTitle text={scene.title} />
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        {scene.reactants.map((m, i) => (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 16 }}>
            {i > 0 && <span style={{ fontFamily: FONT, fontWeight: 800, fontSize: 72, color: COLORS.text, opacity: plus }}>+</span>}
            <MolCard mol={m} delay={i * 10} highlight={productAt + 20} width={scene.reactants.length > 1 ? 410 : 600} height={330} />
          </div>
        ))}
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 28, margin: "18px 0", height: 150 }}>
        <svg width={40} height={150} viewBox="0 0 40 150">
          <line x1={20} y1={0} x2={20} y2={130 * arrow} stroke={COLORS.gold} strokeWidth={8} strokeLinecap="round" />
          {arrow > 0.9 && <polygon points="4,120 36,120 20,148" fill={COLORS.gold} />}
        </svg>
        {scene.reagents && (
          <div style={{ opacity: arrow, color: COLORS.gold, fontSize: 52 }}>
            <Tex latex={scene.reagents} />
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: 24 }}>
        {scene.products.map((m, i) => (
          <MolCard key={i} mol={m} delay={productAt + i * 8} highlight={productAt + 20} width={scene.products.length > 1 ? 440 : 900} height={330} />
        ))}
      </div>
    </div>
  );
};
