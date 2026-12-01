// KPI and banner icons: a violet line icon inside a soft violet circle, saved as PNG.
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const sharp = require("sharp");
const fi = require("react-icons/fi");
const path = require("path");

const OUT = path.join(__dirname, "..", "images", "icons");
const ICONS = {
  revenue: ["FiDollarSign", "#4B3A9C"], profit: ["FiTrendingUp", "#4B3A9C"], orders: ["FiShoppingCart", "#4B3A9C"],
  customers: ["FiUsers", "#4B3A9C"], online: ["FiGlobe", "#4B3A9C"], fall: ["FiTrendingDown", "#D9542F"],
  dataset: ["FiCpu", "#4B3A9C"],
};
(async () => {
  for (const [name, [icon, colour]] of Object.entries(ICONS)) {
    const glyph = renderToStaticMarkup(React.createElement(fi[icon], { color: colour, size: 120, strokeWidth: 2.2 }));
    const inner = glyph.replace("<svg", '<svg x="68" y="68"');
    const bg = colour === "#D9542F" ? "#FBE3DA" : "#E7E2FB";
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><circle cx="128" cy="128" r="124" fill="${bg}"/>${inner}</svg>`;
    await sharp(Buffer.from(svg)).png().toFile(path.join(OUT, `icon_${name}.png`));
  }
  console.log("icons written");
})();
