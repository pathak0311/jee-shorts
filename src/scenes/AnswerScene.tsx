import { interpolate, useCurrentFrame } from "remotion";
import { RichText } from "../components/RichText";
import { SceneTitle, useEnter, usePop } from "../components/ui";
import { COLORS, FONT, LAYOUT } from "../theme";
import type { AnswerSceneProps, QuestionData } from "../types";

const REVEAL_AT = 14;

const Option: React.FC<{ text: string; correct: boolean; index: number; fontSize: number }> = ({ text, correct, index, fontSize }) => {
  const frame = useCurrentFrame();
  const enter = useEnter(index * 3, 12);
  const pop = usePop(REVEAL_AT + index * 4);
  const revealed = correct && frame >= REVEAL_AT;
  const dim = correct ? 1 : interpolate(frame, [REVEAL_AT, REVEAL_AT + 10], [1, 0.35], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        width: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 24,
        fontFamily: FONT,
        fontWeight: 700,
        fontSize,
        color: COLORS.text,
        padding: "28px 44px",
        borderRadius: 32,
        background: revealed ? "rgba(34,197,94,0.18)" : COLORS.card,
        border: `4px solid ${revealed ? COLORS.green : COLORS.cardBorder}`,
        opacity: enter * dim,
        transform: `scale(${correct ? 1 + 0.05 * pop : 1})`,
      }}
    >
      <RichText text={text} />
      {revealed && <span style={{ color: COLORS.green, fontSize: 80, transform: `scale(${pop})` }}>✓</span>}
    </div>
  );
};

const ValueAnswer: React.FC<{ value: string }> = ({ value }) => {
  const pop = usePop(REVEAL_AT);
  return (
    <div
      style={{
        marginTop: 120,
        fontFamily: FONT,
        fontWeight: 800,
        fontSize: 160,
        color: COLORS.green,
        padding: "40px 100px",
        borderRadius: 48,
        border: `6px solid ${COLORS.green}`,
        background: "rgba(34,197,94,0.15)",
        transform: `scale(${pop})`,
      }}
    >
      {value}
    </div>
  );
};

export const AnswerScene: React.FC<{ scene: AnswerSceneProps; question: QuestionData }> = ({ scene, question }) => {
  const letter = (o: string) => o.replace(/[()\s]/g, "").charAt(0).toUpperCase();
  const correct = new Set(scene.answer.toUpperCase().replace(/[^A-D]/g, ""));
  const longest = Math.max(0, ...question.options.map((o) => o.length));
  const fontSize = longest < 30 ? 60 : longest < 70 ? 46 : 36;

  return (
    <div style={{ position: "absolute", top: LAYOUT.contentTop, left: LAYOUT.sidePad + 30, right: LAYOUT.sidePad + 30, height: LAYOUT.contentHeight, display: "flex", flexDirection: "column", alignItems: "center", gap: 28 }}>
      <SceneTitle text="Answer" />
      {question.options.length > 0 ? (
        question.options.map((o, i) => <Option key={o} text={o} index={i} fontSize={fontSize} correct={correct.has(letter(o))} />)
      ) : (
        <ValueAnswer value={scene.answer} />
      )}
    </div>
  );
};
