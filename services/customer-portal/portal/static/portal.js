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
