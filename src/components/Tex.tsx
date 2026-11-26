import katex from "katex";
import "katex/dist/katex.min.css";
import "katex/contrib/mhchem";
import { useEffect, useMemo, useState } from "react";
import { useDelayRender } from "remotion";

// Hold the render until KaTeX's web fonts are loaded, otherwise early frames
// show fallback glyphs.
const KATEX_FONTS = ["40px KaTeX_Main", "italic 40px KaTeX_Math", "bold 40px KaTeX_Main"];

export const Tex: React.FC<{ latex: string; style?: React.CSSProperties }> = ({ latex, style }) => {
  const html = useMemo(
    () => katex.renderToString(latex, { throwOnError: true, displayMode: false }),
    [latex],
  );
  const { delayRender, continueRender, cancelRender } = useDelayRender();
  const [handle] = useState(() => delayRender("KaTeX fonts"));

  useEffect(() => {
    Promise.all(KATEX_FONTS.map((f) => document.fonts.load(f)))
      .then(() => continueRender(handle))
      .catch(cancelRender);
  }, [handle, continueRender, cancelRender]);

  return <span style={style} dangerouslySetInnerHTML={{ __html: html }} />;
};
