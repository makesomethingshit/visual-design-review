// Write layout.json for measure_render.py from an HTML draft.
//
// Mark the artboard with data-canvas (and data-width-mm="594" for the real
// trim width when known), and every element a person would point at with
// data-role="title" etc. data-kind is text | image | shape; without it, an
// element with its own text is text and anything else is an image. Optional
// data-ink="0.4" weights light elements in the balance measure.
// data-font-file="/path/Font.ttf" on a text element lets u7 measure its
// typeface; data-paper="#f4f1ea" on the artboard sets the substrate colour
// for u8 (default white). Images and shapes get their CSS corner radius.
//
// Run it in the page (browser console, or a headless browser that evaluates
// it) and save the returned JSON string. The function only reads the page.
// Text boxes are the extent of the set lines (a DOM Range), so a short line in
// a wide block is not counted as filling the block.
(function extractLayout() {
  const canvas = document.querySelector("[data-canvas]");
  if (!canvas) throw new Error("no element with data-canvas");
  const box = canvas.getBoundingClientRect();
  const round = (v) => Math.round(v * 100) / 100;
  const elements = [];
  canvas.querySelectorAll("[data-role]").forEach((node, i) => {
    const ownText = Array.from(node.childNodes).some(
      (c) => c.nodeType === Node.TEXT_NODE && c.textContent.trim());
    const kind = node.dataset.kind || (ownText ? "text" : "image");
    // Text is measured by its set lines, not by the block that holds it.
    let r = node.getBoundingClientRect();
    if (kind === "text") {
      const range = document.createRange();
      range.selectNodeContents(node);
      const lines = range.getBoundingClientRect();
      if (lines.width > 0 && lines.height > 0) r = lines;
    }
    if (r.width <= 0 || r.height <= 0) return;
    const item = {
      id: node.id || `${node.dataset.role}-${i + 1}`,
      kind,
      role: node.dataset.role,
      x: round(r.left - box.left),
      y: round(r.top - box.top),
      w: round(r.width),
      h: round(r.height),
    };
    if (node.dataset.ink) item.ink = Number(node.dataset.ink);
    const style = getComputedStyle(node);
    if (kind === "text") {
      item.font_size = round(parseFloat(style.fontSize));
      item.chars = Math.max(1, node.textContent.replace(/\s+/g, "").length);
      if (node.dataset.fontFile) item.font_file = node.dataset.fontFile;
    } else {
      // largest corner radius, as px; a percentage is taken of the shorter side
      const radii = ["borderTopLeftRadius", "borderTopRightRadius",
        "borderBottomRightRadius", "borderBottomLeftRadius"].map((k) => {
        const v = style[k].split(" ")[0];
        return v.endsWith("%") ? parseFloat(v) / 100 * Math.min(r.width, r.height) : parseFloat(v) || 0;
      });
      item.radius = round(Math.max(...radii));
    }
    elements.push(item);
  });
  const canvasOut = { width: round(box.width), height: round(box.height), unit: "px" };
  if (canvas.dataset.widthMm) canvasOut.physical_width_mm = Number(canvas.dataset.widthMm);
  if (canvas.dataset.paper) canvasOut.paper = canvas.dataset.paper;
  return JSON.stringify({ canvas: canvasOut, elements }, null, 2);
})();
