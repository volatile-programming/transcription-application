// Small helpers: upload with progress bar, drag & drop, copy and toggle buttons.
(() => {
  const form = document.getElementById("upload-form");
  if (form) {
    const fileInput = document.getElementById("file");
    const drop = document.getElementById("drop");
    const dropText = document.getElementById("drop-text");
    const bar = document.getElementById("upload-progress");
    const msg = document.getElementById("upload-msg");
    const btn = document.getElementById("upload-btn");

    const showName = () => {
      if (fileInput.files.length) dropText.textContent = fileInput.files[0].name;
    };
    fileInput.addEventListener("change", showName);
    ["dragenter", "dragover"].forEach((e) =>
      drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.add("over"); }));
    ["dragleave", "drop"].forEach((e) =>
      drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.remove("over"); }));
    drop.addEventListener("drop", (ev) => {
      if (ev.dataTransfer.files.length) { fileInput.files = ev.dataTransfer.files; showName(); }
    });

    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const xhr = new XMLHttpRequest();
      xhr.open("POST", form.action);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) {
          bar.value = Math.round((e.loaded / e.total) * 100);
          msg.textContent = `Uploading… ${bar.value}%`;
        }
      };
      xhr.onload = () => {
        if (xhr.status < 400) {
          window.location.href = xhr.responseURL; // follows the redirect to the transcript page
        } else {
          let detail = xhr.statusText;
          try { detail = JSON.parse(xhr.responseText).detail || detail; } catch (_) {}
          msg.textContent = `Upload failed: ${detail}`;
          btn.disabled = false; bar.hidden = true;
        }
      };
      xhr.onerror = () => { msg.textContent = "Upload failed (network error)."; btn.disabled = false; bar.hidden = true; };
      btn.disabled = true; bar.hidden = false; bar.value = 0;
      xhr.send(new FormData(form));
    });
  }

  document.addEventListener("click", (ev) => {
    const copy = ev.target.closest("[data-copy]");
    if (copy) {
      const el = document.querySelector(copy.dataset.copy);
      const done = () => {
        const old = copy.textContent;
        copy.textContent = "Copied";
        setTimeout(() => (copy.textContent = old), 1200);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(el.textContent).then(done);
      } else { // plain http (e.g. VM without HTTPS): fall back to a hidden textarea
        const ta = document.createElement("textarea");
        ta.value = el.textContent; document.body.appendChild(ta); ta.select();
        document.execCommand("copy"); ta.remove(); done();
      }
    }
    const toggle = ev.target.closest("[data-toggle]");
    if (toggle) {
      const el = document.querySelector(toggle.dataset.toggle);
      el.hidden = !el.hidden;
      document.getElementById("text")?.toggleAttribute("hidden", !el.hidden);
    }
  });
})();
