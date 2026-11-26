import { useEffect, useRef, useState } from "react";
import { useDelayRender, useVideoConfig } from "remotion";
import { Tex } from "../components/Tex";
import { SceneTitle, useEnter } from "../components/ui";
import { COLORS, LAYOUT } from "../theme";
import type { EquationSceneProps } from "../types";

const MAX_WIDTH = LAYOUT.width - 2 * LAYOUT.sidePad - 40;

const Line: React.FC<{ latex: string; delay: number; last: boolean }> = ({ latex, delay, last }) => {
  const t = useEnter(delay, 16);
  // Shrink long lines to fit instead of wrapping. Measure after KaTeX fonts load.
  const ref = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState(1);
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("fit equation"));
  useEffect(() => {
    document.fonts.ready
      .then(() => {
        const w = ref.current?.scrollWidth ?? 0;
        if (w > MAX_WIDTH) setFit(MAX_WIDTH / w);
        continueRender(handle);
      })
      .catch(cancelRender);
  }, [handle, continueRender, cancelRender]);

  return (
    <div
      ref={ref}
      style={{
        whiteSpace: "nowrap",
        opacity: t,
        transform: `translateX(${(1 - t) * -50}px) scale(${fit})`,
        fontSize: last ? 96 : 72,
        color: last ? COLORS.gold : COLORS.text,
        padding: last ? "24px 48px" : "12px 0",
        borderRadius: 28,
        border: last ? `4px solid ${COLORS.gold}` : "none",
        background: last ? "rgba(255,200,61,0.1)" : "transparent",
      }}
    >
      <Tex latex={latex} />
    </div>
  );
};

export const EquationScene: React.FC<{ scene: EquationSceneProps }> = ({ scene }) => {
  const { fps } = useVideoConfig();
  // Spread the reveals across the narration.
  const step = (scene.audioSec * fps * 0.8) / scene.lines.length;

  return (
    <div style={{ position: "absolute", top: LAYOUT.contentTop, left: LAYOUT.sidePad, right: LAYOUT.sidePad, height: LAYOUT.contentHeight, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <SceneTitle text={scene.title} />
      <div style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 48 }}>
        {scene.lines.map((l, i) => (
          <Line key={i} latex={l} delay={Math.round(8 + i * step)} last={i === scene.lines.length - 1} />
        ))}
      </div>
    </div>
  );
};
