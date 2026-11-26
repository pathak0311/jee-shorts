import { useCurrentFrame } from "remotion";
import { usePop } from "../components/ui";
import { COLORS, FONT, LAYOUT } from "../theme";
import type { CtaSceneProps } from "../types";

export const CtaScene: React.FC<{ scene: CtaSceneProps }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const pop = usePop(2);
  const pulse = 1 + 0.04 * Math.sin(frame / 5);

  return (
    <div style={{ position: "absolute", top: LAYOUT.contentTop, left: LAYOUT.sidePad, right: LAYOUT.sidePad, height: LAYOUT.contentHeight, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 60 }}>
      <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 84, lineHeight: 1.15, color: COLORS.text, textAlign: "center", transform: `scale(${pop})` }}>
        {scene.text}
      </div>
      <div
        style={{
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 60,
          color: "#ffffff",
          background: "#ff0033",
          borderRadius: 60,
          padding: "26px 80px",
          transform: `scale(${pop * pulse})`,
        }}
      >
        Subscribe
      </div>
    </div>
  );
};
