(function () {
  // Storage can be blocked, so every use is guarded.
  function saved() {
    try { return localStorage.getItem("language"); } catch (error) { return null; }
  }
  function save(language) {
    try { localStorage.setItem("language", language); return true; } catch (error) { return false; }
  }

  // Only the English page at the root redirects; /pt/ always stays Portuguese.
  if (document.documentElement.dataset.language === "en") {
    if (location.hash === "#en") {
      // The visitor chose English. Keep #en if it couldn't be saved, so a reload stays here.
      if (save("en")) history.replaceState(null, "", location.pathname + location.search);
    } else {
      var preferred = (navigator.languages && navigator.languages[0]) || navigator.language || "";
      if ((saved() || preferred).slice(0, 2).toLowerCase() === "pt") location.replace("pt/");
    }
  }

  document.addEventListener("click", function (event) {
    var link = event.target.closest("a[data-language]");
    if (link) save(link.dataset.language);
  });
})();
