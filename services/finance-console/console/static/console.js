// Buttons for features that aren't built yet carry data-mock="<feature name>".
(function () {
  var toast;
  function show(message) {
    if (!toast) {
      toast = document.createElement("div");
      toast.className = "toast";
      toast.setAttribute("role", "status");
      toast.innerHTML = '<span class="dot"></span><span class="msg"></span>';
      document.body.appendChild(toast);
    }
    toast.querySelector(".msg").textContent = message;
    toast.classList.add("show");
    clearTimeout(show.t);
    show.t = setTimeout(function () { toast.classList.remove("show"); }, 2600);
  }
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-mock]");
    if (el) {
      e.preventDefault();
      show(el.getAttribute("data-mock") + " is coming soon.");
      return;
    }
    var row = e.target.closest("tr[data-href]");
    if (row && !e.target.closest("a, button")) window.location = row.getAttribute("data-href");
  });
  document.addEventListener("submit", function (e) {
    var form = e.target.closest("form[data-mock]");
    if (form) { e.preventDefault(); show(form.getAttribute("data-mock") + " is coming soon."); }
  });
})();

// Table filtering: a search box (data-filter-input) and status chips (data-chip) narrow rows (data-row).
(function () {
  var table = document.querySelector("[data-filter-table]");
  if (!table) return;
  var input = document.querySelector("[data-filter-input]");
  var chips = document.querySelectorAll("[data-chip]");
  var empty = document.querySelector("[data-filter-empty]");
  var chip = "all";
  function apply() {
    var q = (input && input.value || "").trim().toLowerCase();
    var shown = 0;
    table.querySelectorAll("[data-row]").forEach(function (row) {
      var ok = (chip === "all" || row.getAttribute("data-status") === chip) &&
               (!q || row.getAttribute("data-search").indexOf(q) !== -1);
      row.style.display = ok ? "" : "none";
      if (ok) shown++;
    });
    if (empty) empty.style.display = shown ? "none" : "";
  }
  chips.forEach(function (c) {
    c.addEventListener("click", function () {
      chips.forEach(function (o) { o.classList.remove("on"); });
      c.classList.add("on");
      chip = c.getAttribute("data-chip");
      apply();
    });
  });
  if (input) input.addEventListener("input", apply);
})();
