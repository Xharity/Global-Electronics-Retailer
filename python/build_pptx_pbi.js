// Build report/Global Electronics Retailer Dashboard.pptx: the three Power BI pages rebuilt as editable PowerPoint slides.
// Positions, text and glass panels come from the Power BI report files (via report/pptx_spec.json); charts are native
// PowerPoint charts filled with the validated figures, so every title, insight, number and chart can be edited.
// Run: python3 python/build_pptx_spec.py && node python/build_pptx_pbi.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const SPEC = JSON.parse(fs.readFileSync(path.join(ROOT, "report", "pptx_spec.json"), "utf8"));
const RES = path.join(ROOT, "powerbi", "project", "GlobalElectronics.Report", "StaticResources", "RegisteredResources");
const C = { violet: "4B3A9C", top: "2A1C6E", light: "B3A8EE", mid: "8576D6", coral: "D9542F", ink: "1B1530",
            sub: "3A3452", white: "FFFFFF", page: "F3F1FA", grid: "D9D4F2" };
const FONT = "Aptos";
const THEME = { name: "Global Electronics glass", headFontFace: FONT, bodyFontFace: FONT,
  colors: { dk1: C.ink, lt1: C.white, dk2: C.violet, lt2: C.page, accent1: C.violet, accent2: C.mid, accent3: C.coral,
            accent4: C.light, accent5: "98D6C8", accent6: C.sub, hlink: C.violet, folHlink: C.sub } };

// Power BI canvas is 1600 x 1000 px; the slide is 20 x 12.5 in, so 80 px = 1 inch and fonts scale by 80/96*1.333.
const PX = 80, FS = 1.1;
const X = (v) => v / PX;
const pt = (s) => Math.round(s * FS * 10) / 10;
const hex = (c) => c.replace("#", "").toUpperCase();

function glass(slide, it, transparency, name, radius = 0.16) {
  slide.addShape("roundRect", { x: X(it.x), y: X(it.y), w: X(it.w), h: X(it.h), rectRadius: radius, objectName: name,
    fill: { color: hex(it.fill || "#FFFFFF"), transparency },
    line: { color: C.white, width: 1.25, transparency: 15 },
    shadow: { type: "outer", color: C.violet, opacity: 0.14, blur: 12, offset: 3, angle: 90 } });
}

function textbox(slide, it, n) {
  const glassy = it.fill !== undefined;
  if (glassy) glass(slide, it, Math.round(it.transparency), `Panel ${n}`);
  const runs = [];
  it.paragraphs.forEach((p, i) => p.forEach((r, j) => runs.push({ text: r.text, options: {
    fontSize: pt(r.size), bold: r.bold, color: hex(r.color), fontFace: FONT,
    breakLine: j === p.length - 1 && i < it.paragraphs.length - 1 } })));
  const m = glassy ? [X(10) * 72, X(16) * 72, X(8) * 72, X(16) * 72] : [X(2) * 72, X(4) * 72, X(2) * 72, X(4) * 72];
  slide.addText(runs, { x: X(it.x), y: X(it.y), w: X(it.w), h: X(it.h), margin: m, valign: "top", isTextBox: true,
    fit: "none", paraSpaceAfter: 2, objectName: `Text ${n}` });
}

const FMT = { money_m: '$#,##0.0,,"M"', pct1: "0.0%", pct0: "0.0%", num1: "0.0" };
const AXIS = { money_m: '$#,##0,,"M"', pct1: "0%", pct0: "0%", num1: "0" };

function chart(pptx, slide, it, n) {
  glass(slide, Object.assign({ fill: "#FFFFFF" }, it), 68, `Chart panel ${n}`);
  slide.addText([{ text: it.title, options: { fontSize: pt(14), bold: true, color: C.ink, breakLine: true } },
                 { text: it.subtitle, options: { fontSize: pt(10), color: C.sub } }],
    { x: X(it.x + 10), y: X(it.y + 8), w: X(it.w - 20), h: X(58), margin: 0, valign: "top", isTextBox: true, fontFace: FONT,
      objectName: `Chart title ${n}` });
  const c = it.chart, top = it.y + 70;
  const box = { x: X(it.x + 8), y: X(top), w: X(it.w - 16), h: X(it.h - (top - it.y) - 8) };
  const data = c.series.map((s) => ({ name: s.name, labels: c.labels, values: s.values }));
  const base = Object.assign({}, box, {
    objectName: `Chart ${n}`, showLegend: !!c.legend, legendPos: "b", legendFontSize: pt(9), legendColor: C.sub, legendFontFace: FONT,
    catAxisLabelColor: C.sub, valAxisLabelColor: C.sub, catAxisLabelFontSize: pt(9), valAxisLabelFontSize: pt(9),
    catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT, catAxisLineShow: false, valAxisLineShow: false,
    valGridLine: { color: C.grid, size: 0.75 }, catGridLine: { style: "none" }, valAxisLabelFormatCode: AXIS[c.fmt],
    dataLabelFormatCode: FMT[c.fmt], dataLabelFontSize: pt(10), dataLabelFontFace: FONT, dataLabelColor: C.ink, dataLabelFontBold: true,
    plotArea: { fill: { color: C.white, transparency: 100 } }, chartArea: { fill: { color: C.white, transparency: 100 } } });

  if (c.kind === "line") {
    const opts = Object.assign(base, { lineSize: 2.5, lineDataSymbol: c.labelsOn ? "circle" : "none", lineDataSymbolSize: 6,
      chartColors: [C.violet], showValue: !!c.labelsOn, dataLabelPosition: "t", lineSmooth: true });
    if (c.max) { opts.valAxisMaxVal = c.max; opts.valAxisMinVal = 0; }
    if (c.step) opts.valAxisMajorUnit = c.step;
    if (c.labels.length > 20) { opts.catAxisLabelRotate = 0; opts.catAxisMajorTickMark = "none"; }
    if (c.peak) {
      // the peak month as its own series: one coral dot with its value, every other month left empty
      const peakVals = c.series[0].values.map((v, i) => (i === c.peak.index ? v : null));
      slide.addChart([
        { type: pptx.ChartType.line, data, options: { chartColors: [C.violet], lineSize: 2.5, lineDataSymbol: "none", lineSmooth: true } },
        { type: pptx.ChartType.line, data: [{ name: "Peak month", labels: c.labels, values: peakVals }],
          options: { chartColors: [C.coral], lineSize: 0, lineDataSymbol: "circle", lineDataSymbolSize: 9, showValue: true,
                     dataLabelPosition: "t" } }], opts);
    } else {
      slide.addChart(pptx.ChartType.line, data, opts);
    }
    return;
  }
  const horizontal = c.kind === "bar";
  const opts = Object.assign(base, { barDir: horizontal ? "bar" : "col", barGapWidthPct: horizontal ? 45 : 55,
    showValue: true, dataLabelPosition: "outEnd", valAxisMinVal: 0 });
  if (c.step) opts.valAxisMajorUnit = c.step;
  if (horizontal) { opts.catAxisOrientation = "maxMin"; opts.valAxisHidden = true; opts.valGridLine = { style: "none" }; }
  if (c.series.length === 1) {
    // one bar per category: the top category a deeper shade so the highest point stands out
    opts.chartColors = c.labels.map((l) => (l === c.highlight ? C.top : C.violet));
  } else {
    opts.chartColors = c.series[0].name === "2019" ? [C.violet, C.light] : [C.violet, C.mid];
  }
  slide.addChart(pptx.ChartType.bar, data, opts);
}

function kpis(slide, it) {
  const gap = 10, n = it.kpis.length, w = (it.w - gap * (n - 1)) / n;
  it.kpis.forEach((k, i) => {
    const x = it.x + i * (w + gap), tile = { x, y: it.y, w, h: it.h, fill: "#FFFFFF" };
    glass(slide, tile, 50, `KPI tile ${k.label}`, 0.14);
    slide.addImage({ path: path.join(RES, `icon_${k.icon}.png`), x: X(x + 14), y: X(it.y + (it.h - 40) / 2), w: X(40), h: X(40),
      altText: `${k.label} icon`, objectName: `KPI icon ${k.label}` });
    const runs = [{ text: k.label, options: { fontSize: pt(10.5), bold: true, color: C.violet, breakLine: true } },
                  { text: k.value, options: { fontSize: pt(24), bold: true, color: C.ink, breakLine: !!k.note } }];
    if (k.note) runs.push({ text: k.note, options: { fontSize: pt(9), color: C.sub } });
    slide.addText(runs,
      { x: X(x + 64), y: X(it.y + 14), w: X(w - 72), h: X(it.h - 24), margin: 0, valign: "top", isTextBox: true, fontFace: FONT,
        objectName: `KPI ${k.label}` });
  });
}

function image(slide, it, n) {
  if (it.fill) glass(slide, it, Math.round(it.transparency), `Image panel ${n}`);
  let top = it.y, h = it.h;
  if (it.title) {
    slide.addText(it.title, { x: X(it.x + 12), y: X(it.y + 8), w: X(it.w - 24), h: X(30), fontSize: pt(14), bold: true,
      color: C.ink, margin: 0, isTextBox: true, fontFace: FONT, objectName: `Image title ${n}` });
    top += 44; h -= 52;
  }
  const file = path.join(RES, it.image);
  slide.addImage({ path: file, x: X(it.x + 10), y: X(top), w: X(it.w - 20), h: X(h),
    sizing: { type: "contain", w: X(it.w - 20), h: X(h) }, altText: it.title || "Data set icon", objectName: `Image ${n}` });
}

(async () => {
  const pptx = new pptxgen();
  pptx.defineLayout({ name: "PBI", width: 20, height: 12.5 });
  pptx.layout = "PBI";
  pptx.theme = { headFontFace: FONT, bodyFontFace: FONT };
  pptx.author = "Charity Umoh";
  pptx.title = "Global Electronics Retailer sales analysis";
  pptx.defineSlideMaster({ title: "Glass page", background: { color: C.page }, objects: [] });
  for (const pg of SPEC.pages) {
    pptx.addSection({ title: pg.name });
    const slide = pptx.addSlide({ masterName: "Glass page", sectionTitle: pg.name });
    slide.background = { path: path.join(RES, pg.background) };
    pg.items.forEach((it, i) => {
      if (it.type === "textbox") textbox(slide, it, i);
      else if (it.type === "cardVisual") kpis(slide, it);
      else if (it.type === "image") image(slide, it, i);
      else chart(pptx, slide, it, i);
    });
  }
  const out = path.join(ROOT, "report", "Global Electronics Retailer Dashboard.pptx");
  await pptx.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
