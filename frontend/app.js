"use strict";
const el = id => document.getElementById(id);
const percent = new Intl.NumberFormat("id-ID", {style: "percent", maximumFractionDigits: 1});
const labels = {REAL: "Foto asli", AI_GENERATED: "Buatan AI"};
let selected;
let previewURL;

function busy(active) {
  el("file").disabled = active;
  el("analyze").disabled = active || !selected;
}

async function upload(path, file) {
  const form = new FormData();
  form.append("file", file, "gambar");
  const response = await fetch(path, {method: "POST", body: form});
  const data = await response.json();
  if (!response.ok) {
    const messages = {
      inference_unavailable: "Model gagal memproses gambar. Periksa checkpoint dan log server.",
      storage_unavailable: "Riwayat gagal disimpan. Periksa penyimpanan lokal.",
      image_too_large: "Gambar melebihi 20 juta piksel atau 8192 piksel per sisi.",
      animated_image: "Pilih gambar statis tanpa animasi."
    };
    throw new Error(messages[data.error?.code] || "Berkas ditolak. Periksa format, ukuran dan isi gambar.");
  }
  return data;
}

function report(error) {
  el("message").textContent = error instanceof TypeError || error instanceof SyntaxError
    ? "Tidak dapat membaca respons server. Periksa koneksi lokal." : error.message;
}

async function choose(files) {
  if (el("file").disabled || !files.length) return;
  const file = files[0];
  selected = null;
  busy(true);
  el("scores").hidden = true;
  el("label").textContent = "Menunggu gambar";
  el("preview").hidden = true;
  el("icon").removeAttribute("hidden");
  el("name").textContent = "Pilih atau seret gambar ke sini";
  if (previewURL) URL.revokeObjectURL(previewURL);
  try {
    if (files.length !== 1 || !file.size || file.size > 10 * 1024 * 1024)
      throw new Error("Pilih satu gambar berukuran hingga 10 MiB.");
    el("message").textContent = "Memeriksa berkas di server lokal…";
    await upload("/api/upload", file);
    previewURL = URL.createObjectURL(file);
    el("preview").src = previewURL;
    el("preview").hidden = false;
    el("icon").setAttribute("hidden", "");
    el("name").textContent = file.name + " · Pilih ulang";
    selected = file;
    el("message").textContent = "";
  } catch (error) {
    report(error);
  } finally {
    el("file").value = "";
    busy(false);
  }
}

el("file").onchange = event => choose(event.target.files);
for (const type of ["dragover", "dragleave", "drop"]) {
  el("drop").addEventListener(type, event => {
    event.preventDefault();
    el("drop").classList.toggle("active", type === "dragover");
    if (type === "drop") choose(event.dataTransfer.files);
  });
}

async function historyList() {
  const items = el("items");
  el("refresh").disabled = true;
  try {
    const response = await fetch("/api/history", {cache:"no-store"});
    if (!response.ok) throw new Error();
    const data = await response.json();
    items.textContent = data.items.length ? "" : "Belum ada analisis.";
    for (const entry of data.items) {
      const row = document.createElement("div");
      row.className = "row";
      const result = document.createElement("b");
      result.textContent = labels[entry.detection.label] + " · " + percent.format(entry.detection.confidence);
      row.append(new Date(entry.created_at).toLocaleString("id-ID"),
        entry.image.format + " · " + entry.image.width + " × " + entry.image.height, result);
      items.append(row);
    }
  } catch {
    items.textContent = "Riwayat tidak dapat dimuat.";
  } finally {
    el("refresh").disabled = false;
  }
}

el("analyze").onclick = async () => {
  busy(true);
  el("scores").hidden = true;
  el("label").textContent = "Menganalisis…";
  el("message").textContent = "Model sedang memproses gambar.";
  try {
    const {detection} = await upload("/api/predict", selected);
    for (const [id, key] of [["ai","AI_GENERATED"],["real","REAL"]]) {
      el(id).value = detection.scores[key];
      el(id + "Value").textContent = percent.format(detection.scores[key]);
    }
    el("details").textContent = "CNN · Epoch " + detection.best_epoch + " · " + detection.device.toUpperCase();
    el("label").textContent = labels[detection.label];
    el("scores").hidden = false;
    el("message").textContent = "Analisis selesai dan tercatat di riwayat.";
    await historyList();
  } catch (error) {
    el("label").textContent = "Analisis gagal";
    report(error);
  } finally {
    busy(false);
  }
};
el("refresh").onclick = historyList;
historyList();
