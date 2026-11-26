import { Tex } from "./Tex";

/** Text with inline $...$ LaTeX (JEEBench style). Blank lines start a new paragraph. */
export const RichText: React.FC<{ text: string; style?: React.CSSProperties }> = ({ text, style }) => {
  const paragraphs = text.split(/\n\s*\n+/).map((p) => p.replace(/\s*\n\s*/g, " ").trim()).filter(Boolean);
  return (
    <div style={style}>
      {paragraphs.map((p, i) => (
        <p key={i} style={{ margin: i === 0 ? 0 : "0.45em 0 0" }}>
          {p.split(/(\$[^$]+\$)/g).map((part, j) =>
            part.startsWith("$") && part.endsWith("$") && part.length > 1 ? (
              <Tex key={j} latex={part.slice(1, -1)} />
            ) : (
              <span key={j}>{part}</span>
            ),
          )}
        </p>
      ))}
    </div>
  );
};
