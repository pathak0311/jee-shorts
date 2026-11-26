import { createTikTokStyleCaptions, type Caption } from "@remotion/captions";
import { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT, LAYOUT } from "../theme";

const SWITCH_EVERY_MS = 1100;

export const Captions: React.FC<{ captions: Caption[] }> = ({ captions }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { pages } = useMemo(
    () => createTikTokStyleCaptions({ captions, combineTokensWithinMilliseconds: SWITCH_EVERY_MS }),
    [captions],
  );

  const nowMs = (frame / fps) * 1000;
  const page = pages.find(
    (p, i) => nowMs >= p.startMs && nowMs < Math.min(pages[i + 1]?.startMs ?? Infinity, p.startMs + p.durationMs + 300),
  );
  if (!page) return null;

  return (
    <div
      style={{
        position: "absolute",
        top: LAYOUT.captionsTop,
        left: LAYOUT.sidePad,
        right: LAYOUT.sidePad,
        textAlign: "center",
        fontFamily: FONT,
        fontWeight: 800,
        fontSize: 64,
        lineHeight: 1.25,
        color: COLORS.text,
        textShadow: "0 4px 18px rgba(0,0,0,0.8)",
        whiteSpace: "pre-wrap",
      }}
    >
      {page.tokens.map((t) => {
        const active = nowMs >= t.fromMs && nowMs < t.toMs;
        return (
          <span key={t.fromMs} style={{ color: active ? COLORS.gold : COLORS.text }}>
            {t.text}
          </span>
        );
      })}
    </div>
  );
};
