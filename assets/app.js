(function () {
  var BASE = document.documentElement.dataset.base || "";
  var norm = function (s) { return /^\d+$/.test(s) ? String(parseInt(s, 10)) : s.toUpperCase(); };

  var f = document.getElementById("search");
  if (f) {
    var idx = null;
    f.addEventListener("submit", async function (e) {
      e.preventDefault();
      var out = document.getElementById("search-out");
      var lot = (f.querySelector("input[name=lot]:checked") || {}).value;
      var no = f.drawno.value.trim(), dt = f.date.value;
      if (!lot || (!no && !dt)) { out.textContent = "Pick a lottery, then enter a draw number or a date."; return; }
      if (!idx) {
        try { idx = await (await fetch(BASE + "/search-index.json")).json(); }
        catch (_) { out.textContent = "Could not load the draw list. Refresh and try again."; return; }
      }
      var hit = idx.find(function (x) { return x.l === lot && (no ? x.n.replace(/^0+/, "") === no.replace(/^0+/, "") : x.d === dt); });
      if (hit) location.href = BASE + hit.u;
      else out.textContent = "No draw found for that lottery and " + (no ? "number" : "date") + ". Check it and try again.";
    });
  }

  var c = document.getElementById("check");
  if (c) {
    var win = JSON.parse(document.getElementById("win").textContent).map(function (w) { return norm(String(w)); });
    c.addEventListener("submit", function (e) {
      e.preventDefault();
      var t = c.ticket.value.split(/[\s,\-]+/).filter(Boolean).map(norm);
      var m = win.filter(function (w) { return t.indexOf(w) > -1; });
      var out = document.getElementById("check-out");
      out.className = m.length === win.length ? "ok" : "";
      out.textContent = m.length === win.length
        ? "All " + win.length + " winning numbers match. Confirm the prize on the official sheet."
        : m.length + " of " + win.length + " winning numbers match. Confirm on the official sheet.";
    });
  }
})();
