// Genera la presentación del Plan de Trabajo Final (defensa GdP — CEIA FIUBA).
// Estilo: limpio (navy + naranja), 16:9, 12 diapositivas. Datos de charter.tex.
// Uso: node build-pptx.js  ->  charter-presentacion.pptx
const pptxgen = require("pptxgenjs");

const pptx = new pptxgen();
pptx.defineLayout({ name: "W", width: 13.33, height: 7.5 });
pptx.layout = "W";
pptx.author = "Ing. Franco Marcelo Morero";
pptx.title = "Plan de Trabajo Final — PRONOSEQ";

// Paleta
const NAVY = "003D7A";
const ORANGE = "FF8C42";
const PASTEL = "D4E1F5";
const GREEN = "27AE60";
const RED = "E74C3C";
const YELLOW = "F1C40F";
const GREY = "8A8A8A";
const LINEGREY = "AAB0B8";
const DARK = "2C3E50";
const WHITE = "FFFFFF";
// Tema de etapas (diagramas)
const C_DATOS = "CFE2F3", B_DATOS = "3D85C6";
const C_MODELO = "D9EAD3", B_MODELO = "6AA84F";
const C_MLOPS = "FCE5CD", B_MLOPS = "E69138";
const C_IO = "FDE0A0";
const C_REV = "F9CB9C", C_DOC = "D9D2E9";

const FONT = "Arial";
const LOGO = "logoFIUBA.png"; // 3:1

let N = 0; // contador de slides
function pageNum(slide) {
  N += 1;
  slide.addText(String(N), {
    x: 12.55, y: 7.05, w: 0.55, h: 0.32,
    fontSize: 11, color: GREY, align: "right", fontFace: FONT,
  });
}

// Encabezado estándar de slide interior
function base(title) {
  const s = pptx.addSlide();
  s.background = { color: WHITE };
  s.addImage({ path: LOGO, x: 11.28, y: 0.32, w: 1.65, h: 0.55 });
  s.addText(title, {
    x: 0.5, y: 0.38, w: 9.5, h: 0.72,
    fontSize: 30, bold: true, color: NAVY, fontFace: FONT, valign: "middle",
  });
  s.addShape(pptx.ShapeType.rect, {
    x: 0.5, y: 1.16, w: 12.33, h: 0.06, fill: { color: ORANGE }, line: { type: "none" },
  });
  pageNum(s);
  return s;
}

function box(s, opts) {
  s.addShape(pptx.ShapeType.roundRect, {
    x: opts.x, y: opts.y, w: opts.w, h: opts.h, rectRadius: 0.06,
    fill: { color: opts.fill }, line: { color: opts.line || opts.fill, width: opts.lw || 1 },
  });
  if (opts.text !== undefined) {
    s.addText(opts.text, {
      x: opts.x, y: opts.y, w: opts.w, h: opts.h, align: "center", valign: "middle",
      fontSize: opts.fs || 11, bold: !!opts.bold, color: opts.tc || DARK, fontFace: FONT,
    });
  }
}

function arrow(s, x1, y1, x2, y2, color, width) {
  s.addShape(pptx.ShapeType.line, {
    x: x1, y: y1, w: x2 - x1, h: y2 - y1,
    line: { color: color || DARK, width: width || 2, endArrowType: "triangle" },
  });
}

// ───────────────────────── Slide 1 — Carátula ─────────────────────────
{
  const s = pptx.addSlide();
  s.background = { color: WHITE };
  // acento superior
  s.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 13.33, h: 0.18, fill: { color: NAVY }, line: { type: "none" } });
  s.addShape(pptx.ShapeType.rect, { x: 0, y: 0.18, w: 13.33, h: 0.06, fill: { color: ORANGE }, line: { type: "none" } });
  s.addImage({ path: LOGO, x: 5.27, y: 0.7, w: 2.8, h: 0.93 });
  s.addText("Presentación del plan de trabajo final", {
    x: 1, y: 1.95, w: 11.33, h: 0.45, align: "center", fontSize: 21, bold: true, color: NAVY, fontFace: FONT,
  });
  s.addText("Carrera de Especialización en Inteligencia Artificial (FIUBA)", {
    x: 1, y: 2.42, w: 11.33, h: 0.4, align: "center", fontSize: 15, color: GREY, fontFace: FONT,
  });
  s.addText(
    "Sistema inteligente de pronóstico probabilístico subestacional de eventos de precipitación para el centro de Argentina",
    { x: 1.1, y: 3.0, w: 11.13, h: 1.3, align: "center", fontSize: 25, bold: true, color: DARK, fontFace: FONT },
  );
  s.addShape(pptx.ShapeType.rect, { x: 4.67, y: 4.5, w: 4, h: 0.045, fill: { color: ORANGE }, line: { type: "none" } });
  s.addText(
    [
      { text: "Autor:  Ing. Franco Marcelo Morero", options: { breakLine: true } },
      { text: "Directora:  Dra. Carolina Salto (LISI, FI-UNLPam)", options: { breakLine: true } },
      { text: "Cliente:  Ing. Pablo M. Vázquez (INTA EEA Anguil)", options: { breakLine: true } },
    ],
    { x: 1, y: 5.2, w: 11.33, h: 1.3, align: "center", fontSize: 15, color: DARK, fontFace: FONT, lineSpacingMultiple: 1.3 },
  );
  s.addText("Junio de 2026", { x: 1, y: 6.7, w: 11.33, h: 0.35, align: "center", fontSize: 13, color: GREY, fontFace: FONT });
  pageNum(s);
}

// ----- Slide 2 - Introduccion -----
{
  const s = base("Introducción");
  s.addText("El agro del centro de Argentina pierde por eventos extremos mal pronosticados.", {
    x: 0.5, y: 1.35, w: 12.33, h: 0.45, fontSize: 18, bold: true, color: NAVY, fontFace: FONT,
  });
  const cardY = 1.95, cardH = 2.2, cardW = 3.94, bandH = 0.62;
  const cards = [
    ["2008-2009", ["\u201232 % producci\u00f3n agr\u00edcola", "\u20122,5 % del PBI nacional"], false],
    ["2018", ["USD 6.000 M en p\u00e9rdidas", "por lluvias mal pronosticadas"], false],
    ["2022-2023", ["\u201237 % producci\u00f3n agr\u00edcola", "USD 24.700 M en p\u00e9rdidas", "la m\u00e1s severa en 4 d\u00e9cadas"], true],
  ];
  let cx = 0.5;
  for (const [year, lines, hot] of cards) {
    s.addShape(pptx.ShapeType.roundRect, { x: cx, y: cardY, w: cardW, h: cardH, rectRadius: 0.06, fill: { color: "F4F7FB" }, line: { color: hot ? ORANGE : "D5DCE4", width: hot ? 2.5 : 1 } });
    s.addShape(pptx.ShapeType.roundRect, { x: cx, y: cardY, w: cardW, h: bandH, rectRadius: 0.06, fill: { color: hot ? ORANGE : NAVY }, line: { type: "none" } });
    s.addShape(pptx.ShapeType.rect, { x: cx, y: cardY + bandH - 0.1, w: cardW, h: 0.1, fill: { color: hot ? ORANGE : NAVY }, line: { type: "none" } });
    s.addText(year, { x: cx, y: cardY, w: cardW, h: bandH, align: "center", valign: "middle", fontSize: 19, bold: true, color: WHITE, fontFace: FONT });
    s.addText(
      lines.map((t, i) => ({ text: t, options: { breakLine: true, bold: i === 0, italic: i === 2, fontSize: i === 2 ? 13 : 16, color: i === 2 ? GREY : DARK } })),
      { x: cx + 0.15, y: cardY + bandH + 0.05, w: cardW - 0.3, h: cardH - bandH - 0.12, align: "center", valign: "middle", fontFace: FONT, lineSpacingMultiple: 1.15 },
    );
    cx += cardW + 0.25;
  }
  s.addShape(pptx.ShapeType.roundRect, { x: 0.5, y: 4.5, w: 12.33, h: 1.5, rectRadius: 0.08, fill: { color: NAVY }, line: { type: "none" } });
  s.addText(
    [
      { text: "Los modelos globales (GFS, GEFS, ECMWF) sobreestiman la lluvia.", options: { bold: true, breakLine: true, color: WHITE, fontSize: 19 } },
      { text: "Conduce a decisiones err\u00f3neas en siembra, cosecha y seguros.", options: { color: PASTEL, fontSize: 16 } },
    ],
    { x: 0.9, y: 4.5, w: 11.53, h: 1.5, align: "center", valign: "middle", fontFace: FONT, lineSpacingMultiple: 1.25 },
  );
  s.addText("Fuentes: CREA (2010); Reuters (2018); Bolsa de Comercio de Rosario (2023); Castro y Godoy (2024).", {
    x: 0.5, y: 6.65, w: 12.3, h: 0.35, fontSize: 11, italic: true, color: GREY, fontFace: FONT,
  });
}

// ───────────────────────── Slide 3 — Solución PRONOSEQ + diagrama ─────────────────────────
{
  const s = base("Solución: el sistema PRONOSEQ");
  s.addText(
    [
      { text: "Índice IS15d: ", options: { bold: true, color: NAVY } },
      { text: "probabilidad de lluvia ≥ 30 mm en los próximos 15 días, condicionada a un período previo de 20 días de sequía.", options: { color: DARK } },
    ],
    { x: 0.5, y: 1.35, w: 12.3, h: 0.5, fontSize: 17, fontFace: FONT },
  );
  const cy = 3.33; // centro vertical etapas superiores
  // Entrada
  box(s, { x: 0.965, y: cy - 0.7, w: 1.85, h: 1.4, fill: C_IO, line: "C8A03A", text: "Fuentes\ncuradas\ndel INTA", fs: 12, bold: true });
  // Etapa 1
  box(s, { x: 3.365, y: cy - 1.0, w: 3.0, h: 2.0, fill: C_DATOS, line: B_DATOS, lw: 1.5 });
  s.addText("Preparación de datos", { x: 3.365, y: cy - 0.95, w: 3.0, h: 0.4, align: "center", fontSize: 12, bold: true, color: B_DATOS, fontFace: FONT });
  box(s, { x: 3.615, y: cy - 0.45, w: 2.5, h: 0.55, fill: WHITE, line: LINEGREY, text: "Descarga", fs: 11 });
  box(s, { x: 3.615, y: cy + 0.3, w: 2.5, h: 0.55, fill: WHITE, line: LINEGREY, text: "Preprocesamiento", fs: 11 });
  arrow(s, 4.865, cy + 0.1, 4.865, cy + 0.3, DARK, 1.5);
  // Etapa 2
  box(s, { x: 6.915, y: cy - 1.0, w: 3.0, h: 2.0, fill: C_MODELO, line: B_MODELO, lw: 1.5 });
  s.addText("Modelado y predicción", { x: 6.915, y: cy - 0.95, w: 3.0, h: 0.4, align: "center", fontSize: 12, bold: true, color: "3C7A2E", fontFace: FONT });
  box(s, { x: 7.165, y: cy - 0.45, w: 2.5, h: 0.55, fill: WHITE, line: LINEGREY, text: "Entrenamiento del modelo", fs: 11 });
  box(s, { x: 7.165, y: cy + 0.3, w: 2.5, h: 0.55, fill: WHITE, line: LINEGREY, text: "Predicción IS15d", fs: 11 });
  arrow(s, 8.415, cy + 0.1, 8.415, cy + 0.3, DARK, 1.5);
  // Salida
  box(s, { x: 10.465, y: cy - 0.7, w: 1.9, h: 1.4, fill: C_IO, line: "C8A03A", text: "Probabilidad\nde sequía\n(15 días)", fs: 12, bold: true });
  // Flechas principales
  arrow(s, 2.815, cy, 3.365, cy, NAVY, 2.5);
  arrow(s, 6.365, cy, 6.915, cy, NAVY, 2.5);
  arrow(s, 9.915, cy, 10.465, cy, NAVY, 2.5);
  // MLOps
  const my = 5.102;
  box(s, { x: 4.765, y: my, w: 3.71, h: 1.252, fill: C_MLOPS, line: B_MLOPS, lw: 1.5 });
  s.addText("Orquestación MLOps", { x: 4.765, y: my + 0.07, w: 3.6, h: 0.35, align: "center", fontSize: 12, bold: true, color: "B5651D", fontFace: FONT });
  box(s, { x: 4.965, y: my + 0.52, w: 1.55, h: 0.6, fill: WHITE, line: LINEGREY, text: "Reentrenamiento", fs: 10 });
  box(s, { x: 6.715, y: my + 0.52, w: 1.55, h: 0.6, fill: WHITE, line: LINEGREY, text: "Validación", fs: 10 });
  arrow(s, 6.515, my + 0.82, 6.715, my + 0.82, DARK, 1.5);
  // Lazo rojo "ciclo automatizado": de MLOps -> abajo izquierda -> sube a entrada
  s.addShape(pptx.ShapeType.line, { x: 1.866, y: 5.772, w: 2.9, h: 0, line: { color: RED, width: 2 } });
  s.addShape(pptx.ShapeType.line, { x: 1.865, y: cy + 0.7, w: 0, h: 1.728, line: { color: RED, width: 2, beginArrowType: "triangle" } });
  s.addText("ciclo automatizado", { x: 1.916, y: 5.822, w: 2.8, h: 0.3, align: "center", fontSize: 11, italic: true, color: RED, fontFace: FONT });
}

// ───────────────────────── Slide 4 — Interesados ─────────────────────────
{
  const s = base("Interesados");
  const hdr = (t) => ({ text: t, options: { fill: { color: NAVY }, color: WHITE, bold: true, align: "center", valign: "middle", fontSize: 15 } });
  const cell = (t, b) => ({ text: t, options: { color: DARK, bold: !!b, valign: "middle", fontSize: 15, align: "left" } });
  const rows = [
    [hdr("Rol"), hdr("Nombre y apellido"), hdr("Organización"), hdr("Puesto")],
    [cell("Cliente", true), cell("Ing. Pablo M. Vázquez"), cell("INTA EEA Anguil"), cell("Investigador")],
    [cell("Responsable", true), cell("Ing. Franco M. Morero"), cell("FIUBA"), cell("Alumno")],
    [cell("Orientador", true), cell("Dra. Carolina Salto"), cell("LISI, FI-UNLPam"), cell("Directora del TF")],
    [cell("Usuario final", true), cell(""), cell(""), cell("Sector agropecuario del centro de Argentina")],
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.7, w: 12.33, colW: [2.5, 3.7, 3.43, 2.7], rowH: 0.85,
    border: { type: "solid", color: "D5DCE4", pt: 1 }, fontFace: FONT, valign: "middle", margin: 6,
    fill: { color: "F4F7FB" },
  });
}

// ----- Slide 5 - Proposito -----
{
  const s = base("Propósito");
  s.addShape(pptx.ShapeType.roundRect, { x: 0.8, y: 1.85, w: 11.73, h: 1.95, rectRadius: 0.1, fill: { color: PASTEL }, line: { type: "none" } });
  s.addText(
    [
      { text: "Desarrollar y validar PRONOSEQ: ", options: { bold: true, color: NAVY } },
      { text: "un esquema probabil\u00edstico subestacional y reproducible que estima, para el centro de Argentina, la probabilidad de precipitaci\u00f3n acumulada relevante en ventanas de 15 d\u00edas posteriores a un per\u00edodo de sequ\u00eda.", options: { color: NAVY } },
    ],
    { x: 1.2, y: 1.85, w: 10.93, h: 1.95, align: "center", valign: "middle", fontSize: 18, fontFace: FONT, lineSpacingMultiple: 1.2 },
  );
  const bullets = [
    "Se construye con aprendizaje autom\u00e1tico sobre datos curados del INTA.",
    "Apunta a complementar a los modelos globales sobre la regi\u00f3n.",
    "Provee una herramienta confiable para siembra, cosecha y seguros.",
  ];
  s.addText(
    bullets.map((t) => ({ text: "\u2022   " + t, options: { breakLine: true } })),
    { x: 1.4, y: 4.25, w: 10.5, h: 2.4, fontSize: 18, color: DARK, fontFace: FONT, lineSpacingMultiple: 1.5, valign: "top" },
  );
}

// ───────────────────────── Slide 6 — Alcance ─────────────────────────
{
  const s = base("Alcance");
  // Incluye
  s.addShape(pptx.ShapeType.roundRect, { x: 0.5, y: 1.6, w: 6.0, h: 2.95, rectRadius: 0.08, fill: { color: "EAF6EE" }, line: { color: GREEN, width: 1.5 } });
  s.addText("✓  Incluye", { x: 0.7, y: 1.75, w: 5.6, h: 0.5, fontSize: 20, bold: true, color: GREEN, fontFace: FONT });
  s.addText(
    [
      "Pipeline automatizado de datos del INTA.",
      "Modelo IS15d con varias familias de ML.",
      "Flujo MLOps de reentrenamiento periódico.",
    ].map((t) => ({ text: "\u2022   " + t, options: { breakLine: true } })),
    { x: 0.85, y: 2.45, w: 5.4, h: 1.9, fontSize: 17, color: DARK, fontFace: FONT, lineSpacingMultiple: 1.5, valign: "top" },
  );
  // No incluye
  s.addShape(pptx.ShapeType.roundRect, { x: 6.85, y: 1.6, w: 5.98, h: 2.95, rectRadius: 0.08, fill: { color: "FDEEEC" }, line: { color: RED, width: 1.5 } });
  s.addText("✗  No incluye", { x: 7.05, y: 1.75, w: 5.6, h: 0.5, fontSize: 20, bold: true, color: RED, fontFace: FONT });
  s.addText(
    [
      "Puesta en producción operativa.",
      "Dashboards o interfaces de usuario.",
      "Otras regiones, variables u horizontes.",
    ].map((t) => ({ text: "\u2022   " + t, options: { breakLine: true } })),
    { x: 7.2, y: 2.45, w: 5.4, h: 1.9, fontSize: 17, color: DARK, fontFace: FONT, lineSpacingMultiple: 1.5, valign: "top" },
  );
}

// ───────────────────────── Slide 7 — Requerimientos ─────────────────────────
{
  const s = base("Requerimientos");
  const reqs = [
    ["RF1", "Descargar de forma automatizada las series del INTA."],
    ["RF2", "Calcular el IS15d: probabilidad de lluvia ≥ 30 mm en 15 días, tras 20 días de sequía."],
    ["RF3", "Evaluar familias de ML por precisión y robustez."],
    ["RF4", "Reentrenar el modelo de forma desatendida."],
    ["RNF", "Diseñar el código de forma modular y reutilizable."],
  ];
  let y = 1.65;
  for (const [code, txt] of reqs) {
    const isNF = code === "RNF";
    s.addShape(pptx.ShapeType.roundRect, { x: 0.6, y, w: 1.15, h: 0.75, rectRadius: 0.05, fill: { color: isNF ? ORANGE : NAVY }, line: { type: "none" } });
    s.addText(code, { x: 0.6, y, w: 1.15, h: 0.75, align: "center", valign: "middle", fontSize: 15, bold: true, color: WHITE, fontFace: FONT });
    s.addText(txt, { x: 1.95, y, w: 10.7, h: 0.75, valign: "middle", fontSize: 18, color: DARK, fontFace: FONT });
    y += 1.0;
  }
}

// ───────────────────────── Slide 8 — AON ─────────────────────────
{
  const s = base("Diagrama de AON (simplificado)");
  s.addText("Las cinco fases son secuenciales: todas forman el camino crítico (en rojo).", {
    x: 0.5, y: 1.35, w: 12.3, h: 0.4, fontSize: 15, color: DARK, fontFace: FONT,
  });
  const by = 3.3, bh = 1.35, bw = 1.58, g = 0.35, ew = 1.15;
  const phases = [
    ["1. Revisión\nbibliográfica", "60 h", C_REV],
    ["2. Pipeline\nde datos", "140 h", C_DATOS],
    ["3. Modelo\nIS15d", "180 h", C_MODELO],
    ["4. Flujo\nMLOps", "100 h", C_MLOPS],
    ["5. Documentación\ny entrega", "120 h", C_DOC],
  ];
  // Inicio
  const ix = 0.52;
  s.addShape(pptx.ShapeType.ellipse, { x: ix, y: by + 0.2, w: ew, h: 0.95, fill: { color: GREEN }, line: { type: "none" } });
  s.addText([{ text: "Inicio", options: { fontSize: 11, bold: true, breakLine: true } }, { text: "28/4/2026", options: { fontSize: 9 } }], { x: ix, y: by + 0.2, w: ew, h: 0.95, align: "center", valign: "middle", bold: true, color: WHITE, fontFace: FONT });
  let x = ix + ew + g;
  const centers = [];
  phases.forEach(([t, h, c]) => {
    s.addShape(pptx.ShapeType.roundRect, { x, y: by, w: bw, h: bh, rectRadius: 0.05, fill: { color: c }, line: { color: "888888", width: 1 } });
    s.addText([{ text: t, options: { fontSize: 11, bold: true, breakLine: true } }, { text: h, options: { fontSize: 13, bold: true, color: NAVY } }],
      { x, y: by, w: bw, h: bh, align: "center", valign: "middle", color: DARK, fontFace: FONT });
    centers.push([x, x + bw]);
    x += bw + g;
  });
  // Fin
  s.addShape(pptx.ShapeType.ellipse, { x, y: by + 0.2, w: ew, h: 0.95, fill: { color: RED }, line: { type: "none" } });
  s.addText([{ text: "Fin", options: { fontSize: 11, bold: true, breakLine: true } }, { text: "dic. 2026", options: { fontSize: 9 } }], { x, y: by + 0.2, w: ew, h: 0.95, align: "center", valign: "middle", bold: true, color: WHITE, fontFace: FONT });
  // Flechas rojas (camino crítico)
  const yc = by + bh / 2;
  arrow(s, ix + ew, yc, centers[0][0], yc, RED, 2.5);
  for (let i = 0; i < centers.length - 1; i++) arrow(s, centers[i][1], yc, centers[i + 1][0], yc, RED, 2.5);
  arrow(s, centers[centers.length - 1][1], yc, x, yc, RED, 2.5);
  // Total
  s.addText([{ text: "Esfuerzo total: ", options: { color: DARK } }, { text: "600 h", options: { bold: true, color: ORANGE } }],
    { x: 0.5, y: 5.4, w: 12.3, h: 0.5, align: "center", fontSize: 17, fontFace: FONT });
}

// ───────────────────────── Slide 9 — Gantt ─────────────────────────
{
  const s = base("Diagrama de Gantt (simplificado)");
  const x0 = 4.0, x1 = 12.8, top = 1.9; // área timeline
  const months = ["May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"];
  const mw = (x1 - x0) / months.length;
  // gridlines + encabezado de meses
  months.forEach((m, i) => {
    const mx = x0 + i * mw;
    s.addShape(pptx.ShapeType.line, { x: mx, y: top, w: 0, h: 4.4, line: { color: "E2E6EB", width: 1 } });
    s.addText(m, { x: mx, y: top - 0.4, w: mw, h: 0.35, align: "center", fontSize: 12, bold: true, color: NAVY, fontFace: FONT });
  });
  s.addShape(pptx.ShapeType.line, { x: x1, y: top, w: 0, h: 4.4, line: { color: "E2E6EB", width: 1 } });
  const X = (mf) => x0 + mf * mw; // mf = índice fraccional de mes (0=May)
  const tasks = [
    ["1. Revisión bibliográfica", 0.5, 1.0, C_REV],
    ["2. Pipeline de datos", 1.05, 1.9, C_DATOS],
    ["3. Modelo IS15d", 1.93, 2.97, C_MODELO],
    ["4. Flujo MLOps", 3.0, 3.55, C_MLOPS],
    ["5. Documentación y entrega", 3.6, 7.6, C_DOC],
  ];
  let ry = top + 0.25;
  const rh = 0.5, gap = 0.32;
  tasks.forEach(([name, a, b, c]) => {
    s.addText(name, { x: 0.4, y: ry, w: 3.45, h: rh, valign: "middle", fontSize: 12, color: DARK, fontFace: FONT });
    s.addShape(pptx.ShapeType.roundRect, { x: X(a), y: ry + 0.05, w: X(b) - X(a), h: rh - 0.1, rectRadius: 0.03, fill: { color: c }, line: { color: "888888", width: 0.75 } });
    ry += rh + gap;
  });
  // hito defensa (diamante) en diciembre
  const dx = X(7.6);
  s.addShape(pptx.ShapeType.diamond, { x: dx - 0.16, y: ry - 0.05, w: 0.32, h: 0.32, fill: { color: RED }, line: { type: "none" } });
  s.addText("Defensa pública: diciembre 2026", { x: dx - 3.4, y: ry - 0.08, w: 3.15, h: 0.35, align: "right", valign: "middle", fontSize: 12, bold: true, color: RED, fontFace: FONT });
}

// ───────────────────────── Slide 10 — Riesgos ─────────────────────────
{
  const s = base("Gestión de riesgos");
  const rpnColor = (v) => (v > 30 ? RED : v > 20 ? YELLOW : GREEN);
  const h = (t) => ({ text: t, options: { fill: { color: NAVY }, color: WHITE, bold: true, align: "center", valign: "middle", fontSize: 13 } });
  const c = (t, align) => ({ text: t, options: { color: DARK, align: align || "center", valign: "middle", fontSize: 13 } });
  const rpn = (v) => ({ text: String(v), options: { fill: { color: rpnColor(v) }, color: v > 20 && v <= 30 ? DARK : WHITE, bold: true, align: "center", valign: "middle", fontSize: 13 } });
  const dash = () => ({ text: "", options: { align: "center", valign: "middle", fontSize: 13 } });
  const rows = [
    [h("#"), h("Riesgo"), h("S"), h("O"), h("RPN"), h("S*"), h("O*"), h("RPN*")],
    [c("1"), c("Demora en la entrega de datos del INTA", "left"), c("9"), c("2"), rpn(18), dash(), dash(), dash()],
    [c("2"), c("El modelo no supera a los modelos globales", "left"), c("9"), c("4"), rpn(36), c("9"), c("2"), rpn(18)],
    [c("3"), c("Series históricas con datos faltantes", "left"), c("7"), c("5"), rpn(35), c("5"), c("3"), rpn(15)],
    [c("4"), c("Retrasos en los plazos del proyecto", "left"), c("4"), c("2"), rpn(8), dash(), dash(), dash()],
    [c("5"), c("Cómputo de la FI-UNLPam no disponible", "left"), c("4"), c("3"), rpn(12), dash(), dash(), dash()],
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.6, w: 12.33, colW: [0.6, 5.33, 0.9, 0.9, 1.1, 0.9, 0.9, 1.1], rowH: 0.62,
    border: { type: "solid", color: "D5DCE4", pt: 1 }, fontFace: FONT, valign: "middle", margin: 4,
  });
  s.addText("RPN = S × O (escala 1 a 10).  Se mitigan los riesgos con RPN mayor a 20 (R2 y R3).  Las columnas con asterisco son los valores tras la mitigación.", {
    x: 0.5, y: 6.45, w: 12.3, h: 0.5, fontSize: 13, italic: true, color: GREY, fontFace: FONT,
  });
}

// ───────────────────────── Slide 11 — Calidad ─────────────────────────
{
  const s = base("Gestión de calidad");
  const h = (t) => ({ text: t, options: { fill: { color: NAVY }, color: WHITE, bold: true, align: "center", valign: "middle", fontSize: 15 } });
  const c = (t, b) => ({ text: t, options: { color: DARK, bold: !!b, align: "left", valign: "middle", fontSize: 14 } });
  const rows = [
    [h("Requisito crítico"), h("Verificación"), h("Validación")],
    [c("Ingesta automatizada de series del INTA", true), c("El pipeline descarga las fuentes sin intervención manual"), c("El cliente confirma que las series y el rango son los esperados")],
    [c("Cálculo del índice IS15d", true), c("Sobre series sintéticas de sequía, las salidas caen entre 0 y 1"), c("El cliente confirma que la definición del índice es la acordada")],
    [c("Evaluación de algoritmos de ML", true), c("Las métricas muestran mejora frente a los modelos base"), c("El cliente y la directora aprueban el modelo elegido")],
    [c("Reentrenamiento desatendido", true), c("Una prueba de extremo a extremo completa el ciclo sin intervención"), c("El cliente confirma en una demostración que funciona desatendido")],
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.7, w: 12.33, colW: [4.0, 4.16, 4.17], rowH: [0.7, 1.0, 1.0, 1.0, 1.0],
    border: { type: "solid", color: "D5DCE4", pt: 1 }, fontFace: FONT, valign: "middle", margin: 8,
    fill: { color: "F4F7FB" },
  });
}

// ───────────────────────── Slide 12 — Procesos de cierre ─────────────────────────
{
  const s = base("Procesos de cierre");
  const items = [
    ["1", "Cumplimiento del plan", "Comparar resultados y plazos contra lo planificado.", "A cargo del responsable y la directora."],
    ["2", "Lecciones aprendidas", "Registrar técnicas útiles, problemas y soluciones.", "A cargo del responsable y la directora."],
    ["3", "Defensa y agradecimientos", "Presentar el trabajo y reconocer a los interesados.", "A cargo del responsable y organizada por FIUBA."],
  ];
  let y = 1.75;
  for (const [n, title, desc, who] of items) {
    s.addShape(pptx.ShapeType.roundRect, { x: 0.6, y, w: 1.1, h: 1.25, rectRadius: 0.06, fill: { color: NAVY }, line: { type: "none" } });
    s.addText(n, { x: 0.6, y, w: 1.1, h: 1.25, align: "center", valign: "middle", fontSize: 32, bold: true, color: WHITE, fontFace: FONT });
    s.addText(title, { x: 1.95, y: y + 0.05, w: 10.7, h: 0.5, valign: "middle", fontSize: 21, bold: true, color: NAVY, fontFace: FONT });
    s.addText(desc, { x: 1.95, y: y + 0.55, w: 10.7, h: 0.4, valign: "middle", fontSize: 17, color: DARK, fontFace: FONT });
    s.addText(who, { x: 1.95, y: y + 0.92, w: 10.7, h: 0.35, valign: "middle", fontSize: 14, italic: true, color: GREY, fontFace: FONT });
    y += 1.6;
  }
}

// ───────────────────────── Slide 13 — Gracias ─────────────────────────
{
  const s = pptx.addSlide();
  s.background = { color: WHITE };
  s.addShape(pptx.ShapeType.rect, { x: 0, y: 0, w: 13.33, h: 0.18, fill: { color: NAVY }, line: { type: "none" } });
  s.addShape(pptx.ShapeType.rect, { x: 0, y: 0.18, w: 13.33, h: 0.06, fill: { color: ORANGE }, line: { type: "none" } });
  s.addImage({ path: LOGO, x: 5.42, y: 2.0, w: 2.5, h: 0.83 });
  s.addText("¡Gracias!", { x: 1, y: 3.3, w: 11.33, h: 1.0, align: "center", fontSize: 56, bold: true, color: NAVY, fontFace: FONT });
  s.addText("¿Preguntas?", { x: 1, y: 4.4, w: 11.33, h: 0.6, align: "center", fontSize: 26, color: ORANGE, fontFace: FONT });
  s.addText("Ing. Franco Marcelo Morero", { x: 1, y: 5.35, w: 11.33, h: 0.5, align: "center", fontSize: 18, color: GREY, fontFace: FONT });
  N += 1;
  s.addText(String(N), { x: 12.55, y: 7.05, w: 0.55, h: 0.32, fontSize: 11, color: GREY, align: "right", fontFace: FONT });
}

pptx.writeFile({ fileName: "charter-presentacion.pptx" }).then((f) => console.log("OK ->", f));
