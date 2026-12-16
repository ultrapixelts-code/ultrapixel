const I18N = window.PPWR_I18N || {};
const form = document.querySelector("#upload-form");
const input = document.querySelector("#scheda");
const dropZone = document.querySelector("#drop-zone");
const fileName = document.querySelector("#file-name");
const submitButton = document.querySelector("#submit-button");
const buttonLabel = submitButton.querySelector(".button-label");
const buttonLoading = submitButton.querySelector(".button-loading");
const statusBox = document.querySelector("#client-status");

function setSelectedFile(file) {
  if (!file) {
    fileName.textContent = I18N.drop_hint || "PDF fino a 10 MB";
    fileName.classList.remove("has-file");
    return;
  }
  const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
  fileName.textContent = `${file.name} · ${sizeMb} MB`;
  fileName.classList.add("has-file");
}

function setBusy(busy) {
  submitButton.disabled = busy;
  input.disabled = busy;
  buttonLabel.hidden = busy;
  buttonLoading.hidden = !busy;
}

function showStatus(type, title, message) {
  statusBox.className = `alert alert-${type}`;
  statusBox.innerHTML = `<span class="alert-icon" aria-hidden="true">${type === "success" ? "✓" : "!"}</span><div><strong>${title}</strong><p></p></div>`;
  statusBox.querySelector("p").textContent = message;
  statusBox.hidden = false;
  statusBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function responseFilename(response) {
  const disposition = response.headers.get("Content-Disposition") || "";
  const match = disposition.match(/filename\*?=(?:UTF-8''|\")?([^\";]+)/i);
  return match
    ? decodeURIComponent(match[1].replace(/\"/g, ""))
    : I18N.js_default_download_name || "Scheda_Tecnica_PPWR.pdf";
}

input.addEventListener("change", () => setSelectedFile(input.files[0]));

["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("is-dragging");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("is-dragging");
  });
});

dropZone.addEventListener("drop", (event) => {
  const files = event.dataTransfer.files;
  if (files.length) {
    input.files = files;
    setSelectedFile(files[0]);
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusBox.hidden = true;
  // FormData va creato prima di disabilitare l'input: i campi disabilitati
  // vengono esclusi dalla richiesta multipart.
  const formData = new FormData(form);
  setBusy(true);

  try {
    const response = await fetch(form.action, {
      method: "POST",
      body: formData,
      headers: { Accept: "application/json" },
    });

    if (!response.ok) {
      const payload = await response.json();
      showStatus("error", I18N.error_title || "Documento non generato", payload.error.message);
      return;
    }

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = responseFilename(response);
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    showStatus(
      "success",
      I18N.js_status_success_title || "Scheda pronta",
      I18N.js_status_success_message || "Il PDF PPWR è stato generato e scaricato."
    );
  } catch (_error) {
    showStatus(
      "error",
      I18N.js_status_connection_title || "Connessione interrotta",
      I18N.js_status_connection_message || "Non è stato possibile completare la richiesta. Riprova."
    );
  } finally {
    setBusy(false);
  }
});
