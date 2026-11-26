// Reads a JSON array of LaTeX strings on stdin, prints a JSON array of
// {latex, error} for the ones KaTeX (with mhchem) can't render.
const katex = require("katex");
require("katex/contrib/mhchem");

let input = "";
process.stdin.on("data", (d) => (input += d));
process.stdin.on("end", () => {
  const errors = [];
  for (const latex of JSON.parse(input)) {
    try {
      katex.renderToString(latex, { throwOnError: true });
    } catch (e) {
      errors.push({ latex, error: String(e.message || e) });
    }
  }
  process.stdout.write(JSON.stringify(errors));
});
