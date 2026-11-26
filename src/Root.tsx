import { Composition, type CalculateMetadataFunction } from "remotion";
import { JeeShort } from "./JeeShort";
import type { JeeShortProps } from "./types";

const FPS = 30;

// Scene lengths come from the per-scene voiceover, measured by pipeline/build.py.
const calculateMetadata: CalculateMetadataFunction<JeeShortProps> = ({ props }) => {
  const total = props.scenes.reduce((sum, s) => sum + s.durationInFrames, 0);
  return {
    durationInFrames: Math.max(total, 1),
    defaultOutName: props.id,
  };
};

const emptyProps: JeeShortProps = {
  id: "preview",
  hook: "Run pipeline/build.py to generate props",
  tag: "",
  source: "",
  question: { type: "MCQ", image: null, text: "", options: [] },
  answer: "",
  scenes: [],
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="JeeShort"
    component={JeeShort}
    durationInFrames={FPS}
    fps={FPS}
    width={1080}
    height={1920}
    defaultProps={emptyProps}
    calculateMetadata={calculateMetadata}
  />
);
