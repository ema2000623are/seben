/* Sèbèn — interactions progressives. Aucune dépendance externe. */
(function () {
  "use strict";

  var doc = document;

  function qs(selector, root) {
    return (root || doc).querySelector(selector);
  }

  function qsa(selector, root) {
    return Array.prototype.slice.call((root || doc).querySelectorAll(selector));
  }

  function toast(message, isError) {
    var root = qs("#toastRoot");
    if (!root) return;
    var el = doc.createElement("div");
    el.className = "toast" + (isError ? " toast-error" : "");
    el.textContent = message;
    root.appendChild(el);
    window.setTimeout(function () {
      el.style.opacity = "0";
      el.style.transform = "translateY(6px)";
      el.style.transition = "opacity .2s ease, transform .2s ease";
      window.setTimeout(function () {
        if (el.parentNode) el.parentNode.removeChild(el);
      }, 220);
    }, 2600);
  }

  function csrfToken() {
    var meta = qs('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    var input = qs('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : "";
  }

  /* ---------------------------------------------------------------------
     Menu mobile
     --------------------------------------------------------------------- */

  function setMenu(open) {
    var sidebar = qs("#sidebar");
    var overlay = qs("#overlay");
    var button = qs('[data-action="toggle-menu"]');
    if (!sidebar) return;
    sidebar.classList.toggle("is-open", open);
    doc.body.classList.toggle("menu-open", open);
    if (overlay) overlay.hidden = !open;
    if (button) button.setAttribute("aria-expanded", open ? "true" : "false");
  }

  doc.addEventListener("click", function (event) {
    var target = event.target.closest("[data-action]");
    if (!target) {
      // Fermer le menu si on clique dans le vide de l'overlay
      if (event.target.id === "overlay") setMenu(false);
      return;
    }
    var action = target.getAttribute("data-action");
    if (action === "toggle-menu") {
      var sidebar = qs("#sidebar");
      setMenu(!(sidebar && sidebar.classList.contains("is-open")));
    } else if (action === "close-menu") {
      setMenu(false);
    } else if (action === "dismiss") {
      var flash = target.closest(".flash");
      if (flash) {
        flash.style.opacity = "0";
        flash.style.transition = "opacity .15s ease";
        window.setTimeout(function () {
          if (flash.parentNode) flash.parentNode.removeChild(flash);
        }, 160);
      }
    }
  });

  doc.addEventListener("keydown", function (event) {
    if (event.key === "Escape") setMenu(false);
  });

  /* ---------------------------------------------------------------------
     Confirmations avant action destructive
     --------------------------------------------------------------------- */

  doc.addEventListener("submit", function (event) {
    var form = event.target;
    var message = form.getAttribute("data-confirm");
    if (message && !window.confirm(message)) {
      event.preventDefault();
    }
  });

  /* ---------------------------------------------------------------------
     Copie dans le presse-papiers
     --------------------------------------------------------------------- */

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var area = doc.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      doc.body.appendChild(area);
      area.select();
      try {
        var ok = doc.execCommand("copy");
        doc.body.removeChild(area);
        ok ? resolve() : reject(new Error("copy"));
      } catch (error) {
        doc.body.removeChild(area);
        reject(error);
      }
    });
  }

  doc.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-copy-target], [data-copy-text]");
    if (!trigger) return;
    event.preventDefault();
    var text = trigger.getAttribute("data-copy-text");
    if (!text) {
      var selector = trigger.getAttribute("data-copy-target");
      var source = selector ? qs(selector) : null;
      if (!source) {
        var field = trigger.closest(".copy-field");
        source = field ? qs("input", field) : null;
      }
      if (!source) return;
      text = source.value || source.textContent;
    }
    copyText(text).then(
      function () { toast("Copié dans le presse-papiers."); },
      function () { toast("Copie impossible. Sélectionnez le texte à la main.", true); }
    );
  });

  /* ---------------------------------------------------------------------
     Sélecteur de période : soumission automatique
     --------------------------------------------------------------------- */

  qsa("[data-autosubmit]").forEach(function (select) {
    select.addEventListener("change", function () {
      if (select.form) select.form.submit();
    });
  });

  /* ---------------------------------------------------------------------
     Champs fichier : afficher le nom choisi
     --------------------------------------------------------------------- */

  qsa("[data-file-input]").forEach(function (input) {
    input.addEventListener("change", function () {
      var wrapper = input.closest("form") || doc;
      var label = qs("[data-file-name]", wrapper);
      if (!label) return;
      if (input.files && input.files.length) {
        label.textContent = input.files[0].name;
        label.classList.add("has-file");
      } else {
        label.textContent = "PDF, image, Excel… 10 Mo max";
        label.classList.remove("has-file");
      }
    });
  });

  /* ---------------------------------------------------------------------
     Relance WhatsApp : journaliser l'ouverture sans bloquer le lien
     --------------------------------------------------------------------- */

  var reminderLink = qs("[data-reminder-log]");
  if (reminderLink) {
    reminderLink.addEventListener("click", function () {
      var url = reminderLink.getAttribute("data-reminder-log");
      var period = reminderLink.getAttribute("data-period") || "";
      var status = qs("[data-reminder-status]");
      var body = new URLSearchParams();
      body.append("period", period);
      body.append("csrfmiddlewaretoken", csrfToken());
      fetch(url, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": csrfToken(),
          "Content-Type": "application/x-www-form-urlencoded"
        },
        body: body.toString(),
        credentials: "same-origin"
      })
        .then(function (response) {
          if (!response.ok) throw new Error("http");
          return response.json();
        })
        .then(function (data) {
          if (status && data && data.label) status.textContent = data.label;
        })
        .catch(function () {
          // Le lien WhatsApp reste utilisable même si le journal échoue.
        });
    });
  }

  /* ---------------------------------------------------------------------
     Aperçu de relance : le message entier doit rester visible
     --------------------------------------------------------------------- */

  qsa("textarea.message-preview").forEach(function (area) {
    function grow() {
      area.style.height = "auto";
      area.style.height = Math.max(area.scrollHeight + 2, 170) + "px";
    }
    area.addEventListener("input", grow);
    grow();
  });

  /* ---------------------------------------------------------------------
     Raccourci : recherche rapide avec "/"
     --------------------------------------------------------------------- */

  doc.addEventListener("keydown", function (event) {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    var tag = (event.target.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select" || event.target.isContentEditable) return;
    var search = qs('input[type="search"]');
    if (search) {
      event.preventDefault();
      search.focus();
    }
  });
})();
