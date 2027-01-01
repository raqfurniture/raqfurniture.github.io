/* RAQ FURNITURE — app.js
   مهامه: قائمة الموبايل، معرض صور صفحة القطعة، وتجهيز اللينكات الخارجية للـWebView. */
(function () {
  "use strict";

  /* ---- قائمة الموبايل ---- */
  var toggle = document.querySelector("[data-nav-toggle]");
  var panel = document.querySelector("[data-nav-panel]");
  if (toggle && panel) {
    toggle.addEventListener("click", function () {
      var open = panel.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    panel.addEventListener("click", function (e) {
      if (e.target.closest("a")) {
        panel.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  /* ---- اللينكات الخارجية: تفتح برة الـWebView ---- */
  var external = document.querySelectorAll('a[href^="https://wa.me"], a[href^="tel:"], a[href^="mailto:"], a[href^="geo:"]');
  Array.prototype.forEach.call(external, function (a) {
    if (a.getAttribute("href").indexOf("http") === 0) {
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener");
    }
  });

  /* ---- فورم البحث اللي بيودّي على صفحة كل القطع ---- */
  var navForms = document.querySelectorAll("[data-search-nav]");
  Array.prototype.forEach.call(navForms, function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var input = form.querySelector('input[name="q"]');
      var v = input && input.value ? input.value.trim() : "";
      var action = form.getAttribute("action") || "catalog/index.html";
      window.location.href = action + (v ? "?q=" + encodeURIComponent(v) : "");
    });
  });

  /* ---- معرض صور صفحة القطعة ---- */
  var main = document.querySelector("[data-gallery-main]");
  var thumbs = document.querySelectorAll("[data-gallery-thumb]");
  if (main && thumbs.length) {
    Array.prototype.forEach.call(thumbs, function (btn) {
      btn.addEventListener("click", function () {
        var src = btn.getAttribute("data-src");
        var alt = btn.getAttribute("data-alt") || main.getAttribute("alt") || "";
        if (!src) return;
        main.setAttribute("src", src);
        main.setAttribute("alt", alt);
        Array.prototype.forEach.call(thumbs, function (b) {
          b.setAttribute("aria-current", b === btn ? "true" : "false");
        });
      });
    });
  }
  /* ---- المفضلة: محفوظة على جهاز الزائر ---- */
  var FAV_KEY = "raq-favorites-v1";
  var readFavs = function () {
    try {
      var raw = window.localStorage.getItem(FAV_KEY);
      var list = raw ? JSON.parse(raw) : [];
      return Object.prototype.toString.call(list) === "[object Array]" ? list : [];
    } catch (e) { return []; }
  };
  var writeFavs = function (list) {
    try { window.localStorage.setItem(FAV_KEY, JSON.stringify(list)); } catch (e) { /* وضع خاص */ }
  };
  var favs = readFavs();

  var paintFavs = function () {
    Array.prototype.forEach.call(document.querySelectorAll("[data-fav]"), function (b) {
      var on = favs.indexOf(b.getAttribute("data-fav")) !== -1;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      var label = b.querySelector("[data-fav-label]");
      if (label) label.textContent = on ? "في المفضلة" : "أضف للمفضلة";
      var code = b.getAttribute("data-fav");
      b.setAttribute("aria-label", (on ? "شيل " : "ضيف ") + code + (on ? " من المفضلة" : " للمفضلة"));
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-fav-badge]"), function (el) {
      el.textContent = favs.length;
      el.hidden = favs.length === 0;
    });
  };

  var paintFavPage = function () {
    var grid = document.querySelector("[data-fav-grid]");
    if (!grid) return;
    var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-card]"));
    var shown = 0;
    cards.forEach(function (c) {
      var on = favs.indexOf(c.getAttribute("data-code")) !== -1;
      c.hidden = !on;
      if (on) shown++;
    });
    grid.hidden = shown === 0;
    var empty = document.querySelector("[data-fav-empty]");
    if (empty) empty.hidden = shown !== 0;
    var count = document.querySelector("[data-fav-total]");
    if (count) {
      count.textContent = shown === 0 ? "مفيش قطع محفوظة" : piecesCount(shown) + " في المفضلة";
      count.hidden = false;
    }
    var clear = document.querySelector("[data-fav-clear]");
    if (clear) clear.hidden = shown === 0;
  };

  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-fav]");
    if (!btn) return;
    e.preventDefault();
    var code = btn.getAttribute("data-fav");
    var i = favs.indexOf(code);
    if (i === -1) favs.push(code); else favs.splice(i, 1);
    writeFavs(favs);
    paintFavs();
    paintFavPage();
  });

  var clearBtn = document.querySelector("[data-fav-clear]");
  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      favs = [];
      writeFavs(favs);
      paintFavs();
      paintFavPage();
    });
  }
  paintFavs();
  paintFavPage();

  /* ---- تشغيل الكاش أوفلاين (بيشتغل على https أو localhost) ---- */
  if ("serviceWorker" in navigator &&
      (location.protocol === "https:" || location.protocol === "http:")) {
    var swRoot = document.body.getAttribute("data-root") || "";
    window.addEventListener("load", function () {
      navigator.serviceWorker.register(swRoot + "sw.js").catch(function () {});
    });
  }

  /* ---- زيارة المعرض: أيام + مواعيد + رسالة واتساب ---- */
  var visit = document.querySelector("[data-visit]");
  if (visit) {
    var cfg = {};
    try {
      cfg = JSON.parse(visit.querySelector("[data-visit-config]").textContent);
    } catch (e) { cfg = {}; }
    var daysWrap = visit.querySelector("[data-visit-days]");
    var slotsWrap = visit.querySelector("[data-visit-slots]");
    var summary = visit.querySelector("[data-visit-summary]");
    var picked = visit.querySelector("[data-visit-picked]");
    var sendBtn = visit.querySelector("[data-visit-send]");
    var resetBtn = visit.querySelector("[data-visit-reset]");
    var number = visit.getAttribute("data-wa-number") || "";
    var state = { day: "", dayLabel: "", slot: "" };

    var fmtDay = function (d) {
      try {
        return new Intl.DateTimeFormat("ar-EG", { weekday: "long", day: "numeric", month: "long" }).format(d);
      } catch (e) {
        return d.getDate() + "/" + (d.getMonth() + 1);
      }
    };
    var pad = function (n) { return ("0" + n).slice(-2); };
    var iso = function (d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); };

    var today = new Date();
    today.setHours(0, 0, 0, 0);
    var closed = cfg.closed_weekdays || [];
    var count = cfg.days_ahead || 14;
    if (daysWrap) {
      for (var i = 0; i < count; i++) {
        var d = new Date(today.getTime() + i * 86400000);
        if (closed.indexOf(d.getDay()) !== -1) continue;
        var b = document.createElement("button");
        b.type = "button";
        b.className = "chip";
        b.setAttribute("data-day", iso(d));
        b.setAttribute("aria-pressed", "false");
        b.textContent = fmtDay(d);
        daysWrap.appendChild(b);
      }
    }

    var markActive = function (wrap, el) {
      if (!wrap) return;
      Array.prototype.forEach.call(wrap.querySelectorAll(".chip"), function (c) {
        var on = c === el;
        c.classList.toggle("is-active", on);
        c.setAttribute("aria-pressed", on ? "true" : "false");
      });
    };

    var render = function () {
      if (!summary) return;
      var ready = !!(state.day && state.slot);
      summary.hidden = !ready;
      if (!ready) return;
      var text = "هتزور المعرض يوم " + state.dayLabel + " الساعة " + state.slot;
      if (picked) picked.textContent = text;
      if (sendBtn) {
        var msg = "السلام عليكم، عايز أزور معرض RAQ يوم " + state.dayLabel + " الساعة " + state.slot + ".";
        sendBtn.setAttribute("href", "https://wa.me/" + number + "?text=" + encodeURIComponent(msg));
      }
    };

    if (daysWrap) {
      daysWrap.addEventListener("click", function (e) {
        var b = e.target.closest(".chip");
        if (!b) return;
        state.day = b.getAttribute("data-day");
        state.dayLabel = b.textContent;
        markActive(daysWrap, b);
        render();
      });
    }
    if (slotsWrap) {
      slotsWrap.addEventListener("click", function (e) {
        var b = e.target.closest(".chip");
        if (!b) return;
        state.slot = b.getAttribute("data-slot");
        markActive(slotsWrap, b);
        render();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        state = { day: "", dayLabel: "", slot: "" };
        markActive(daysWrap, null);
        markActive(slotsWrap, null);
        render();
      });
    }
  }

  /* ---- تكبير الصور ---- */
  var zoom = document.querySelector("[data-zoom]");
  if (zoom) {
    var zoomImg = zoom.querySelector("[data-zoom-img]");
    var zoomClose = zoom.querySelector("[data-zoom-close]");
    var closeZoom = function () {
      zoom.hidden = true;
      zoomImg.setAttribute("src", "");
      document.body.classList.remove("is-zoomed");
    };
    Array.prototype.forEach.call(document.querySelectorAll("[data-zoom-open]"), function (btn) {
      btn.addEventListener("click", function () {
        var img = btn.querySelector("img");
        if (!img) return;
        zoomImg.setAttribute("src", img.getAttribute("src"));
        zoomImg.setAttribute("alt", img.getAttribute("alt") || "");
        zoom.hidden = false;
        document.body.classList.add("is-zoomed");
        zoomClose.focus();
      });
    });
    if (zoomClose) zoomClose.addEventListener("click", closeZoom);
    zoom.addEventListener("click", function (e) {
      if (e.target === zoom || e.target === zoomImg) closeZoom();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !zoom.hidden) closeZoom();
    });
  }

  /* ---- طلب مقاس مخصوص: بيبني رسالة واتساب بالكود والاسم والمقاس ---- */
  Array.prototype.forEach.call(document.querySelectorAll("[data-size-form]"), function (form) {
    var input = form.querySelector('input[name="size"]');
    if (input) input.addEventListener("input", function () { input.setCustomValidity(""); });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var size = input && input.value ? input.value.trim() : "";
      if (input && !size) {
        input.setCustomValidity("اكتب المقاس اللي محتاجه الأول");
        input.reportValidity();
        input.focus();
        return;
      }
      var msg = form.getAttribute("data-msg") || "";
      var sizeLine = "المقاس المطلوب: " + size + " سم";
      var lines = msg.split("\n");
      if (lines.length > 1 && /^https?:\/\//.test(lines[lines.length - 1])) {
        // لينك القطعة لازم يفضل آخر سطر لوحده، وإلا الواتساب بيقراه غلط
        var itemUrl = lines.pop();
        msg = lines.join("\n") + "\n" + sizeLine + "\n" + itemUrl;
      } else {
        msg += ". " + sizeLine;
      }
      var num = form.getAttribute("data-wa-number") || "";
      window.location.href = "https://wa.me/" + num + "?text=" + encodeURIComponent(msg);
    });
  });

  /* ---- الفلتر والبحث: بيشتغل على الكروت المرسومة وقت البناء، بدون أي سيرفر ---- */
  var filterRoot = document.querySelector("[data-filters]");
  var cards = Array.prototype.slice.call(document.querySelectorAll("[data-card]"));
  var searchInput = document.querySelector("[data-search]");
  function piecesCount(n) {
  if (!n) return "مفيش قطع";
  if (n === 1) return "قطعة واحدة";
  if (n === 2) return "قطعتين";
  if (n <= 10) return n + " قطع";
  return n + " قطعة";
}

var countEl = document.querySelector("[data-count]");
  var emptyEl = document.querySelector("[data-empty]");
  var resetEl = document.querySelector("[data-reset]");
  var total = cards.length;

  if (filterRoot || searchInput) {
    var groups = Array.prototype.slice.call(document.querySelectorAll("[data-filter-group]"));
    var active = {};                       /* group -> value */
    groups.forEach(function (g) { active[g.getAttribute("data-filter-group")] = ""; });

    var norm = function (v) {
      return (v || "").toLowerCase()
        .replace(/[\u064B-\u0652\u0670]/g, "")   /* التشكيل */
        .replace(/[\u0623\u0625\u0622]/g, "\u0627")  /* أ إ آ → ا */
        .replace(/\u0649/g, "\u064A")               /* ى → ي */
        .replace(/\u0629/g, "\u0647")               /* ة → ه */
        .replace(/[\u0640]/g, "")
        .replace(/[\s\-_.]+/g, " ")
        .trim();
    };

    var apply = function () {
      var q = norm(searchInput && searchInput.value);
      var shown = 0;
      cards.forEach(function (card) {
        var ok = true;
        for (var key in active) {
          var want = active[key];
          if (want && (card.getAttribute("data-" + key) || "") !== want) { ok = false; break; }
        }
        if (ok && q) {
          var hay = norm(card.getAttribute("data-search-text") || card.getAttribute("data-name") || "");
          ok = hay.indexOf(q) !== -1;
        }
        card.hidden = !ok;
        if (ok) shown++;
      });

      if (countEl) {
        countEl.textContent = shown === total ? piecesCount(total) : "بيظهر " + shown + " من " + total;
      }
      if (emptyEl) emptyEl.hidden = shown !== 0;
      if (resetEl) {
        var dirty = !!q || Object.keys(active).some(function (k) { return !!active[k]; });
        resetEl.hidden = !dirty;
      }
      var grid = document.querySelector("[data-grid]");
      if (grid) grid.hidden = shown === 0;
    };

    groups.forEach(function (g) {
      var key = g.getAttribute("data-filter-group");
      var chips = Array.prototype.slice.call(g.querySelectorAll(".chip"));
      chips.forEach(function (chip) {
        chip.addEventListener("click", function () {
          active[key] = chip.getAttribute("data-value") || "";
          chips.forEach(function (c) {
            var on = c === chip;
            c.classList.toggle("is-active", on);
            c.setAttribute("aria-pressed", on ? "true" : "false");
          });
          apply();
        });
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", apply);
      searchInput.addEventListener("search", apply);
      var form = searchInput.form;
      if (form) {
        form.addEventListener("submit", function (e) {
          /* في صفحة القطعة/القسم بنفلتر في المكان؛ في الرئيسية بنروح لصفحة كل القطع */
          if (form.hasAttribute("data-search-form")) { e.preventDefault(); apply(); return; }
          e.preventDefault();
          var action = form.getAttribute("action") || "catalog/index.html";
          var v = searchInput.value.trim();
          window.location.href = action + (v ? "?q=" + encodeURIComponent(v) : "");
        });
      }
    }

    if (resetEl) {
      resetEl.addEventListener("click", function () {
        Object.keys(active).forEach(function (k) { active[k] = ""; });
        groups.forEach(function (g) {
          Array.prototype.slice.call(g.querySelectorAll(".chip")).forEach(function (c, i) {
            var on = i === 0;
            c.classList.toggle("is-active", on);
            c.setAttribute("aria-pressed", on ? "true" : "false");
          });
        });
        if (searchInput) searchInput.value = "";
        apply();
      });
    }

    /* ?q= جاي من صفحة تانية أو من لينك */
    try {
      var params = new URLSearchParams(window.location.search);
      var q0 = params.get("q");
      if (q0 && searchInput) searchInput.value = q0;
      ["section", "featured", "tier", "availability"].forEach(function (key) {
        var v = params.get(key);
        if (!v) return;
        var target = document.querySelector('[data-filter-group="' + key + '"] .chip[data-value="' + v + '"]');
        if (target) target.click();
      });
    } catch (err) { /* WebView قديم */ }

    apply();
  }
})();
