import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT } from "../theme";

const ease = Easing.bezier(0.16, 1, 0.3, 1);

/** 0 -> 1 over `duration` frames starting at `delay`, eased out. */
export const useEnter = (delay = 0, duration = 18) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [delay, delay + duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: ease,
  });
};

export const usePop = (delay = 0) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping: 14, stiffness: 160 } });
};

export const SceneTitle: React.FC<{ text: string }> = ({ text }) => {
  const t = useEnter(0, 16);
  if (!text) return null;
  return (
    <div
      style={{
        fontFamily: FONT,
        fontWeight: 800,
        fontSize: 58,
        color: COLORS.text,
        textAlign: "center",
        opacity: t,
        transform: `translateY(${(1 - t) * 30}px)`,
        marginBottom: 20,
      }}
    >
      {text}
    </div>
  );
};

export const Badge: React.FC<{ text: string; color: string; size?: number }> = ({
  text,
  color,
  size = 96,
}) => (
  <div
    style={{
      minWidth: size,
      height: size,
      padding: "0 24px",
      borderRadius: size / 2,
      background: color,
      color: "#0b1020",
      fontFamily: FONT,
      fontWeight: 800,
      fontSize: size * 0.5,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
    }}
  >
    {text}
  </div>
);

export const Note: React.FC<{ text: string; delay: number }> = ({ text, delay }) => {
  const t = useEnter(delay, 14);
  if (!text) return null;
  return (
    <div
      style={{
        fontFamily: FONT,
        fontWeight: 700,
        fontSize: 44,
        color: COLORS.gold,
        background: "rgba(255,200,61,0.12)",
        border: `3px solid ${COLORS.gold}`,
        borderRadius: 28,
        padding: "22px 36px",
        textAlign: "center",
        opacity: t,
        transform: `scale(${0.9 + 0.1 * t})`,
      }}
    >
      {text}
    </div>
  );
};
