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
  const transformScaleY = (transform) => {
    if (!transform || transform === "none") return 1;
    const values = transform.match(/matrix(?:3d)?\(([^)]+)\)/);
    if (!values) return 1;
    const nums = values[1].split(",").map(Number);
    if (nums.some((v) => !Number.isFinite(v))) return 1;
    return transform.startsWith("matrix3d")
      ? Math.hypot(nums[1], nums[5], nums[9])
      : Math.hypot(nums[1], nums[3]);
  };
  const renderedScaleY = (node) => {
    let scale = 1;
    for (let current = node; current; current = current.parentElement) {
      scale *= transformScaleY(getComputedStyle(current).transform);
    }
    return scale;
  };
  const isVisible = (node) => {
    for (let current = node; current; current = current.parentElement) {
      const style = getComputedStyle(current);
      if (style.display === "none" || style.visibility === "hidden" ||
          style.visibility === "collapse" || Number(style.opacity) <= 0) return false;
    }
    return true;
  };
  const textRunSizes = (node) => {
    const sizes = [];
    const visit = (element) => {
      const hasDirectText = Array.from(element.childNodes).some(
        (child) => child.nodeType === Node.TEXT_NODE && child.textContent.trim());
      if (hasDirectText) {
        const size = parseFloat(getComputedStyle(element).fontSize);
        if (Number.isFinite(size) && size > 0) sizes.push(size * renderedScaleY(element));
      }
      element.querySelectorAll(":scope > *").forEach(visit);
    };
    visit(node);
    return sizes;
  };
  const elements = [];
  canvas.querySelectorAll("[data-role]").forEach((node, i) => {
    if (!isVisible(node)) return;
    const hasText = (node.textContent || "").trim().length > 0;
    const kind = node.dataset.kind || (hasText ? "text" : "image");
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
      const fontSize = parseFloat(style.fontSize) * renderedScaleY(node);
      item.font_size = round(fontSize);
      const runSizes = textRunSizes(node);
      item.min_font_size = round(runSizes.length ? Math.min(...runSizes) : fontSize);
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
