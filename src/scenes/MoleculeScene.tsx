import { useVideoConfig } from "remotion";
import { MoleculeView } from "../components/MoleculeView";
import { Badge, Note, SceneTitle, useEnter, usePop } from "../components/ui";
import { COLORS, LAYOUT } from "../theme";
import type { MoleculeSceneProps } from "../types";

export const MoleculeScene: React.FC<{ scene: MoleculeSceneProps }> = ({ scene }) => {
  const { fps } = useVideoConfig();
  const pop = usePop(6);
  const glow = useEnter(10, 30);
  const highlightAt = Math.round(scene.audioSec * fps * 0.35);

  return (
    <div
      style={{
        position: "absolute",
        top: LAYOUT.contentTop,
        left: LAYOUT.sidePad,
        right: LAYOUT.sidePad,
        height: LAYOUT.contentHeight,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <SceneTitle text={scene.title} />
      <div
        style={{
          position: "relative",
          width: "100%",
          height: 760,
          background: COLORS.card,
          border: `2px solid ${COLORS.cardBorder}`,
          borderRadius: 40,
          boxShadow: `0 0 ${80 * glow}px rgba(255,200,61,${0.18 * glow})`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {scene.molecule.label && (
          <div style={{ position: "absolute", top: 28, left: 28, transform: `scale(${pop})` }}>
            <Badge text={scene.molecule.label} color={COLORS.gold} />
          </div>
        )}
        <MoleculeView layout={scene.molecule.layout} width={900} height={720} maxBond={130} highlightAt={highlightAt} />
      </div>
      <div style={{ marginTop: 36 }}>
        <Note text={scene.note} delay={highlightAt} />
      </div>
    </div>
  );
};
