(function () {
  "use strict";

  var root = document.documentElement;
  var toggle = document.querySelector("[data-theme-toggle]");

  function syncThemeToggle() {
    if (!toggle) {
      return;
    }
    var isDark = root.dataset.theme === "dark";
    var icon = toggle.querySelector("[data-theme-icon]");
    var label = toggle.querySelector("[data-theme-label]");
    var nextTheme = isDark ? "light" : "dark";

    toggle.setAttribute("aria-pressed", String(isDark));
    toggle.setAttribute("aria-label", "Switch to " + nextTheme + " theme");
    toggle.setAttribute("title", "Switch to " + nextTheme + " theme");
    if (icon) {
      icon.textContent = isDark ? "☀" : "☾";
    }
    if (label) {
      label.textContent = isDark ? "Light" : "Dark";
    }
  }

  if (toggle) {
    syncThemeToggle();
    toggle.addEventListener("click", function () {
      var nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = nextTheme;
      try {
        localStorage.setItem("newshub-theme", nextTheme);
      } catch (error) {
        // Private browsing or blocked storage: the theme still updates for this page.
      }
      syncThemeToggle();
    });
  }

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    var message = form.dataset.confirm;
    if (message && !window.confirm(message)) {
      event.preventDefault();
    }
  });
})();
