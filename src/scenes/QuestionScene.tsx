import { Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { RichText } from "../components/RichText";
import { useEnter } from "../components/ui";
import { COLORS, FONT, LAYOUT } from "../theme";
import type { QuestionData, QuestionSceneProps } from "../types";

// The question scene's header also carries the hook, so its card starts lower.
const QUESTION_TOP = LAYOUT.contentTop + 60;

const ANSWER_FORMAT: Record<QuestionData["type"], string> = {
  MCQ: "One correct option",
  "MCQ(multiple)": "One or more correct options",
  Integer: "Integer answer",
  Numeric: "Numeric answer (2 decimals)",
};

// Visible length ignoring LaTeX markup, to pick a font size that fits the card.
const visibleLength = (s: string) => s.replace(/\\[a-zA-Z]+|[{}$^_]/g, "").length;

const TextQuestion: React.FC<{ question: QuestionData }> = ({ question }) => {
  const len = visibleLength(question.text) + question.options.reduce((n, o) => n + visibleLength(o), 0);
  const fontSize = len < 220 ? 46 : len < 380 ? 40 : len < 520 ? 35 : 31;
  const shortOptions = question.options.every((o) => visibleLength(o) < 26);
  return (
    <div style={{ width: "100%", fontFamily: FONT, fontWeight: 500, fontSize, lineHeight: 1.4, color: "#111827" }}>
      <RichText text={question.text} />
      {question.options.length > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: shortOptions ? "1fr 1fr" : "1fr", gap: "14px 28px", marginTop: 26 }}>
          {question.options.map((o) => (
            <RichText key={o} text={o} style={{ background: "#f1f5f9", borderRadius: 18, padding: "12px 20px" }} />
          ))}
        </div>
      )}
      <div style={{ marginTop: 22, fontSize: 30, fontWeight: 700, color: "#64748b" }}>{ANSWER_FORMAT[question.type]}</div>
    </div>
  );
};

export const QuestionScene: React.FC<{ scene: QuestionSceneProps; question: QuestionData }> = ({ scene, question }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const card = useEnter(4, 20);

  const countdownFrom = Math.round(scene.audioSec * fps);
  const left = scene.countdown - Math.floor((frame - countdownFrom) / fps);
  const inCountdown = frame >= countdownFrom && left > 0;
  // Ring drains once per second.
  const secProgress = ((frame - countdownFrom) % fps) / fps;

  return (
    <div style={{ position: "absolute", top: QUESTION_TOP, left: LAYOUT.sidePad, right: LAYOUT.sidePad, height: LAYOUT.contentHeight }}>
      <div
        style={{
          background: "#ffffff",
          borderRadius: 36,
          padding: question.image ? 28 : "40px 44px",
          boxShadow: "0 30px 80px rgba(0,0,0,0.5)",
          opacity: card,
          transform: `translateY(${(1 - card) * 60}px) scale(${0.96 + 0.04 * card})`,
          display: "flex",
          justifyContent: "center",
        }}
      >
        {question.image ? (
          <Img src={staticFile(question.image)} style={{ width: "100%", maxHeight: LAYOUT.captionsTop - QUESTION_TOP - 80, objectFit: "contain" }} />
        ) : (
          <TextQuestion question={question} />
        )}
      </div>

      {inCountdown && (
        <div
          style={{
            position: "absolute",
            right: -20,
            bottom: -10,
            width: 190,
            height: 190,
            borderRadius: 95,
            background: COLORS.bgTop,
            border: `8px solid ${COLORS.cardBorder}`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${interpolate(secProgress, [0, 0.15], [1.15, 1], { extrapolateRight: "clamp" })})`,
          }}
        >
          <svg width={190} height={190} style={{ position: "absolute", transform: "rotate(-90deg)" }}>
            <circle cx={95} cy={95} r={84} fill="none" stroke={COLORS.gold} strokeWidth={10} strokeDasharray={528} strokeDashoffset={528 * secProgress} strokeLinecap="round" />
          </svg>
          <span style={{ fontFamily: FONT, fontWeight: 800, fontSize: 96, color: COLORS.gold }}>{left}</span>
        </div>
      )}
    </div>
  );
};
