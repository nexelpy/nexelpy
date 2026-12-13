/* QuickDesign Learning — small progressive enhancements. */
(function () {
  "use strict";

  // Mobile sidebar toggle.
  var menuBtn = document.querySelector("[data-menu-toggle]");
  var sidebar = document.querySelector("[data-sidebar]");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", function () {
      var open = sidebar.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    sidebar.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        sidebar.classList.remove("is-open");
      }
    });
  }

  // Copy buttons on code examples.
  document.querySelectorAll("[data-copy]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var wrap = btn.closest(".doc-code");
      var codeEl = wrap ? wrap.querySelector("code") : null;
      if (!codeEl) return;
      var text = codeEl.textContent;
      var done = function () {
        var old = btn.textContent;
        btn.textContent = "کپی شد ✓";
        setTimeout(function () { btn.textContent = old; }, 1400);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, done);
      } else {
        var ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); } catch (e) {}
        document.body.removeChild(ta);
        done();
      }
    });
  });

  // Build the "on this page" table of contents from h2/h3 headings.
  var toc = document.querySelector("[data-toc]");
  var content = document.querySelector("[data-content]");
  if (toc && content) {
    var headings = content.querySelectorAll("h2[id], h3[id]");
    if (headings.length) {
      headings.forEach(function (heading) {
        var link = document.createElement("a");
        link.href = "#" + heading.id;
        link.textContent = heading.textContent.replace("¶", "").trim();
        if (heading.tagName === "H3") link.className = "toc-h3";
        toc.appendChild(link);
      });
    } else {
      var empty = toc.closest(".doc-toc");
      if (empty) empty.style.display = "none";
    }
  }

  // Highlight the TOC entry for the section currently in view.
  var tocLinks = toc ? Array.prototype.slice.call(toc.querySelectorAll("a")) : [];
  if (tocLinks.length && "IntersectionObserver" in window) {
    var byId = {};
    tocLinks.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        tocLinks.forEach(function (a) { a.style.color = ""; a.style.fontWeight = ""; });
        var active = byId[entry.target.id];
        if (active) { active.style.color = "#0d6efd"; active.style.fontWeight = "600"; }
      });
    }, { rootMargin: "-70px 0px -70% 0px" });
    content.querySelectorAll("h2[id], h3[id]").forEach(function (h) { observer.observe(h); });
  }
})();
