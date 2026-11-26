import { OffthreadVideo, staticFile } from "remotion";
import { SceneTitle, useEnter } from "../components/ui";
import { COLORS, LAYOUT } from "../theme";
import type { ManimSceneProps } from "../types";

// Manim renders a 1080x1080 clip on the card colour (manim_scenes/common.py).
const SIZE = LAYOUT.width - 2 * LAYOUT.sidePad;

export const ManimScene: React.FC<{ scene: ManimSceneProps }> = ({ scene }) => {
  const t = useEnter(0, 12);
  return (
    <div style={{ position: "absolute", top: LAYOUT.contentTop, left: LAYOUT.sidePad, right: LAYOUT.sidePad, height: LAYOUT.contentHeight, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <SceneTitle text={scene.title} />
      <div style={{ width: SIZE, height: SIZE, borderRadius: 40, overflow: "hidden", border: `2px solid ${COLORS.cardBorder}`, opacity: t }}>
        <OffthreadVideo src={staticFile(scene.video)} muted style={{ width: "100%", height: "100%" }} />
      </div>
    </div>
  );
};
