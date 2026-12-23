// 日本語 / English 切り替え（選択は localStorage に保持）
(function () {
  var KEY = "nebourocket-blog-lang";
  var cfg = window.__BLOG_I18N__ || {};
  function setMeta(selector, value) {
    var el = document.querySelector(selector);
    if (el && value) el.setAttribute("content", value);
  }
  function apply(lang) {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-ja][data-en]").forEach(function (el) {
      el.textContent = lang === "en" ? el.getAttribute("data-en") : el.getAttribute("data-ja");
    });
    document.querySelectorAll("[data-lang-block]").forEach(function (el) {
      el.hidden = el.getAttribute("data-lang-block") !== lang;
    });
    var btn = document.getElementById("lang-toggle");
    if (btn) {
      btn.textContent = lang === "en" ? "日本語" : "English";
      btn.setAttribute("aria-label", lang === "en" ? "日本語に切り替える" : "Switch to English");
    }
    var title = lang === "en" ? cfg.titleEn : cfg.titleJa;
    var desc = lang === "en" ? cfg.descEn : cfg.descJa;
    var site = lang === "en" ? cfg.siteEn : cfg.siteJa;
    if (title) document.title = title;
    setMeta('meta[name="description"]', desc);
    setMeta('meta[property="og:title"]', title);
    setMeta('meta[property="og:description"]', desc);
    setMeta('meta[property="og:site_name"]', site);
    setMeta('meta[property="og:locale"]', lang === "en" ? "en_US" : "ja_JP");
    setMeta('meta[name="twitter:title"]', title);
    setMeta('meta[name="twitter:description"]', desc);
    try { localStorage.setItem(KEY, lang); } catch (e) {}
  }
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  apply(saved === "en" ? "en" : "ja");
  var btn = document.getElementById("lang-toggle");
  if (btn) btn.addEventListener("click", function () {
    apply(document.documentElement.lang === "en" ? "ja" : "en");
  });
})();
