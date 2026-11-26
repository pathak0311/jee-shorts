import { AbsoluteFill, Audio, Series, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Captions } from "./components/Captions";
import { useEnter } from "./components/ui";
import { AnswerScene } from "./scenes/AnswerScene";
import { CtaScene } from "./scenes/CtaScene";
import { EquationScene } from "./scenes/EquationScene";
import { ManimScene } from "./scenes/ManimScene";
import { MoleculeScene } from "./scenes/MoleculeScene";
import { QuestionScene } from "./scenes/QuestionScene";
import { ReactionScene } from "./scenes/ReactionScene";
import { COLORS, FONT, LAYOUT } from "./theme";
import type { JeeShortProps, SceneProps } from "./types";

const renderScene = (scene: SceneProps, props: JeeShortProps) => {
  switch (scene.type) {
    case "question":
      return <QuestionScene scene={scene} question={props.question} />;
    case "molecule":
      return <MoleculeScene scene={scene} />;
    case "reaction":
      return <ReactionScene scene={scene} />;
    case "equation":
      return <EquationScene scene={scene} />;
    case "manim":
      return <ManimScene scene={scene} />;
    case "answer":
      return <AnswerScene scene={scene} question={props.question} />;
    case "cta":
      return <CtaScene scene={scene} />;
  }
};

const Header: React.FC<{ source: string; tag: string; hook: string; showHook: boolean }> = ({ source, tag, hook, showHook }) => {
  const t = useEnter(0, 16);
  return (
    <div style={{ position: "absolute", top: LAYOUT.headerTop, left: LAYOUT.sidePad, right: LAYOUT.sidePad, display: "flex", flexDirection: "column", alignItems: "center", gap: 14 }}>
      {source && (
        <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 38, color: COLORS.bgTop, background: COLORS.gold, borderRadius: 40, padding: "8px 30px" }}>{source}</div>
      )}
      {tag && (
        <div style={{ fontFamily: FONT, fontWeight: 700, fontSize: 34, color: COLORS.cyan, letterSpacing: 2, textTransform: "uppercase" }}>{tag}</div>
      )}
      {showHook && (
        <div style={{ fontFamily: FONT, fontWeight: 800, fontSize: 66, lineHeight: 1.1, color: COLORS.gold, textAlign: "center", opacity: t, transform: `translateY(${(1 - t) * 30}px)` }}>
          {hook}
        </div>
      )}
    </div>
  );
};

const ProgressBar: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <div style={{ position: "absolute", top: 0, left: 0, height: 10, width: `${(frame / durationInFrames) * 100}%`, background: COLORS.gold }} />
  );
};

export const JeeShort: React.FC<JeeShortProps> = (props) => {
  return (
    <AbsoluteFill style={{ background: `linear-gradient(180deg, ${COLORS.bgTop} 0%, ${COLORS.bgBottom} 100%)` }}>
      <Series>
        {props.scenes.map((scene, i) => (
          <Series.Sequence key={i} durationInFrames={scene.durationInFrames} name={`${i} ${scene.type}`}>
            <Audio src={staticFile(scene.audio)} />
            <Header source={props.source} tag={props.tag} hook={props.hook} showHook={scene.type === "question"} />
            {renderScene(scene, props)}
            <Captions captions={scene.captions} />
          </Series.Sequence>
        ))}
      </Series>
      <ProgressBar />
    </AbsoluteFill>
  );
};
