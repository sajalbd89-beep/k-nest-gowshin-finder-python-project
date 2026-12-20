// Currency switch, converter and theme. Every page still works without this file.
(function () {
  var per = JSON.parse(document.body.dataset.krwPer);
  function save(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function load(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function money(krw, code) {
    var v = krw / per[code];
    if (code === "USD") return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    return (code === "BDT" ? "৳" : "₩") + Math.round(v).toLocaleString("en-US");
  }
  function show(code) {
    document.querySelectorAll("[data-krw]").forEach(function (el) { el.textContent = money(+el.dataset.krw, code); });
    document.querySelectorAll(".cur button").forEach(function (b) { b.setAttribute("aria-pressed", b.value === code); });
    save("knest-cur", code);
  }
  document.querySelectorAll(".cur button").forEach(function (b) { b.onclick = function () { show(b.value); }; });
  var c = load("knest-cur"); show(per[c] ? c : "KRW");

  function theme(t) { document.documentElement.dataset.theme = t; save("knest-theme", t); }
  if (load("knest-theme")) theme(load("knest-theme"));
  document.querySelector(".theme").onclick = function () {
    theme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  };

  var amt = document.getElementById("amt");
  if (amt) {
    var from = document.getElementById("from"), to = document.getElementById("to"), out = document.getElementById("out");
    var calc = function () {
      var n = parseFloat(amt.value);
      out.textContent = n >= 0 ? money(n * per[from.value], to.value) : "Enter 0 or more";
    };
    [amt, from, to].forEach(function (el) { el.addEventListener("input", calc); });
    document.getElementById("swap").onclick = function () { var t = from.value; from.value = to.value; to.value = t; calc(); };
    calc();
  }
})();
