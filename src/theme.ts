import { loadFont } from "@remotion/google-fonts/Poppins";

const { fontFamily } = loadFont("normal", {
  weights: ["500", "700", "800"],
  subsets: ["latin"],
});

// DejaVu (installed on the render box) covers →, ₂, ⁺, ° that Poppins lacks.
export const FONT = `${fontFamily}, "DejaVu Sans", sans-serif`;

export const COLORS = {
  bgTop: "#0b1020",
  bgBottom: "#121c3a",
  card: "rgba(255,255,255,0.06)",
  cardBorder: "rgba(255,255,255,0.12)",
  text: "#f1f5f9",
  muted: "#94a3b8",
  gold: "#ffc83d",
  pink: "#ff5a99",
  cyan: "#4dd9ff",
  green: "#22c55e",
};

// Vertical 1080x1920 layout. Bottom ~250px stays clear for the Shorts UI.
export const LAYOUT = {
  width: 1080,
  height: 1920,
  headerTop: 44,
  contentTop: 300,
  contentHeight: 1060,
  captionsTop: 1400,
  sidePad: 70,
};
