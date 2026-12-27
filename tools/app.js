/* Shakey Mutt recipe scaler. No dependencies. */
(function (root) {
  var UNIT_PLURAL = { cup: "cups", lb: "lbs", clove: "cloves" };
  var FR = ["", "1/8", "1/4", "3/8", "1/2", "5/8", "3/4", "7/8"];

  function frac(v, perUnit) {
    // measured amounts: use thirds when they are closer than eighths (e.g. 2/3 cup stays 2/3, not 5/8)
    if (perUnit === 8) {
      var e8 = Math.round(v * 8) / 8, t3 = Math.round(v * 3) / 3;
      if (Math.abs(v - t3) < Math.abs(v - e8) - 1e-9) perUnit = 3;
    }
    var parts = Math.round(v * perUnit);
    var whole = Math.floor(parts / perUnit);
    var rem = parts - whole * perUnit;
    var f = rem === 0 ? "" : perUnit === 8 ? FR[rem] : perUnit === 3 ? rem + "/3" : "1/2";
    if (whole === 0 && f === "") return "a pinch";
    if (whole === 0) return f;
    return f ? whole + " " + f : String(whole);
  }
  function plural(unit, q) { return q > 1 && UNIT_PLURAL[unit] ? UNIT_PLURAL[unit] : unit; }
  function usAmount(ing, f) {
    // amountText: an exact written portion (e.g. "1 frank (2.29 oz)") shown as-is, never re-rounded
    if (ing.amountText) return ing.amountText;
    if (ing.qty === null || ing.qty === undefined) return "";
    var q = ing.qty * f, u = ing.unit || "";
    if (u === "tsp" && q >= 3) { q = q / 3; u = "tbsp"; }
    if (u === "tbsp" && q >= 4) { q = q / 16; u = "cup"; }
    var counted = u === "" || u === "clove";
    var per = counted ? 2 : 8;
    var text = frac(q, per);
    if (text === "a pinch") return text;
    return u === "" ? text : text + " " + plural(u, Math.round(q * per) / per);
  }
  function metricAmount(m, f) {
    var q = m.qty * f;
    if (m.unit === "g") {
      if (q >= 1000) return Math.round(q / 10) / 100 + " kg";
      return (q >= 20 ? Math.round(q / 5) * 5 : Math.round(q)) + " g";
    }
    if (m.unit === "ml") {
      if (q >= 1000) return Math.round(q / 10) / 100 + " L";
      return (q >= 100 ? Math.round(q / 10) * 10 : Math.round(q / 5) * 5) + " ml";
    }
    return Math.round(q) + " " + m.unit;
  }
  function nameFor(ing, f) {
    var many = ing.qty !== null && ing.qty !== undefined && ing.qty * f > 1 && !ing.unit;
    return (many && ing.plural ? ing.plural : ing.name) + (ing.note ? " (" + ing.note + ")" : "");
  }
  var api = { frac: frac, usAmount: usAmount, metricAmount: metricAmount, nameFor: nameFor };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }

  var R = root.RECIPE; if (!R) return;
  var base = R.baseServings, sys = "US";
  var YONE = (R.yieldLabel || "serving").trim();
  var YMANY = (R.yieldLabelPlural || (YONE + "s")).trim();
  var input = document.getElementById("servings");
  var list = document.getElementById("ingredients");
  var head = document.getElementById("ing-head");
  var note = document.getElementById("factor");
  var warn = document.getElementById("warn");
  var hasMetric = R.ingredients.some(function (i) { return i.metric; });

  function servings() {
    var n = Number(input.value);
    var ok = input.value.trim() !== "" && isFinite(n) && n > 0 && n <= 1000;
    warn.hidden = ok;
    return ok ? n : base;
  }
  function render() {
    var s = servings(), f = s / base, rs = Math.round(s * 100) / 100;
    head.textContent = "Ingredients for " + rs;
    note.textContent = f === 1 ? "Original recipe (" + base + " " + (base === 1 ? YONE : YMANY) + ")" : "x" + Math.round(f * 100) / 100 + " of the original " + base + " " + (base === 1 ? YONE : YMANY);
    list.innerHTML = "";
    R.ingredients.forEach(function (ing) {
      var amt = sys === "Metric" && ing.metric ? metricAmount(ing.metric, f) : usAmount(ing, f);
      var li = document.createElement("li");
      var a = document.createElement("span"); a.className = "amt"; a.textContent = amt;
      var n = document.createElement("span"); n.textContent = nameFor(ing, f);
      li.appendChild(a); li.appendChild(n); list.appendChild(li);
    });
    var ps = document.getElementById("print-servings");
    if (ps) ps.textContent = "Scaled for " + rs + " " + (rs === 1 ? YONE : YMANY);
  }
  function bump(d) {
    var s = servings();
    input.value = String(Math.max(1, Math.round((s + d) * 100) / 100));
    render();
  }
  document.getElementById("minus").onclick = function () { bump(-1); };
  document.getElementById("plus").onclick = function () { bump(1); };
  document.getElementById("reset").onclick = function () { input.value = String(base); render(); };
  input.oninput = render;
  var seg = document.getElementById("units");
  if (seg) {
    if (!hasMetric) seg.hidden = true;
    Array.prototype.forEach.call(seg.querySelectorAll("button"), function (b) {
      b.onclick = function () {
        sys = b.getAttribute("data-sys");
        Array.prototype.forEach.call(seg.querySelectorAll("button"), function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        render();
      };
    });
  }
  var pb = document.getElementById("print");
  if (pb) pb.onclick = function () { window.print(); };
  // ?servings=12 in the link opens the recipe already scaled
  var q = /[?&]servings=([0-9.]+)/.exec(location.search);
  if (q) input.value = q[1];
  render();
})(typeof window !== "undefined" ? window : this);
