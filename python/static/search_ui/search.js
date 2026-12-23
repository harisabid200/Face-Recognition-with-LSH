"use strict";

(() => {
  const form = document.getElementById("search-form");
  const imageInput = document.getElementById("image");
  const preview = document.getElementById("query-preview");
  const previewHint = document.getElementById("preview-hint");
  const button = document.getElementById("search-button");
  const status = document.getElementById("result-status");
  const message = document.getElementById("result-message");
  const note = document.getElementById("result-note");
  const results = document.getElementById("results-grid");
  const resultCount = document.getElementById("result-count");
  const groupPanel = document.getElementById("predicted-group");
  const groupHeading = document.getElementById("group-heading");
  const groupNote = document.getElementById("group-note");
  const groupGrid = document.getElementById("group-grid");
  const groupCount = document.getElementById("group-count");
  let previewUrl = null;

  function photoPath(value) {
    return typeof value === "string" && /^\/photos\/[0-9a-f]{64}$/.test(value) ? value : null;
  }

  function clearResults() {
    results.replaceChildren();
    groupGrid.replaceChildren();
    groupPanel.hidden = true;
    resultCount.hidden = true;
    message.hidden = true;
    note.hidden = true;
  }

  function makeCard(item, label, showScore) {
    const card = document.createElement("article");
    card.className = "photo-card";
    const path = photoPath(item.photo_url);
    if (path) {
      const link = document.createElement("a");
      link.href = path;
      link.target = "_blank";
      link.rel = "noopener";
      link.setAttribute("aria-label", `Open ${label} full size`);
      const image = document.createElement("img");
      image.src = path;
      image.alt = label;
      image.loading = "lazy";
      image.addEventListener("error", () => {
        image.remove();
        const error = document.createElement("p");
        error.className = "photo-error";
        error.textContent = "Photo unavailable";
        link.append(error);
      });
      link.append(image);
      card.append(link);
    } else {
      const error = document.createElement("p");
      error.className = "photo-error";
      error.textContent = "Photo reference unavailable";
      card.append(error);
    }
    const details = document.createElement("div");
    details.className = "details";
    const title = document.createElement("h3");
    title.textContent = label;
    details.append(title);
    if (showScore && Number.isFinite(item.cosine_score)) {
      const score = document.createElement("p");
      score.textContent = `Cosine similarity ${item.cosine_score.toFixed(4)}`;
      details.append(score);
    }
    card.append(details);
    return card;
  }

  function showResponse(data) {
    clearResults();
    status.dataset.kind = data.status;
    status.textContent = data.status === "CONFIDENT" ? "Confident identification" :
      data.status === "REJECTED" ? "No confident identification" : "Identity unverified";
    message.textContent = data.message || "";
    message.hidden = !message.textContent;

    const ranked = Array.isArray(data.ranked_candidates) ? data.ranked_candidates : [];
    resultCount.textContent = `${ranked.length} photo${ranked.length === 1 ? "" : "s"}`;
    resultCount.hidden = false;
    ranked.forEach((item, index) => results.append(makeCard(item, `Candidate ${index + 1}`, true)));
    if (ranked.length === 0) {
      note.textContent = "No gallery photos were returned for this query.";
      note.hidden = false;
    } else if (data.fallback_used) {
      note.textContent = "An exact search supplied these candidates after LSH returned none.";
      note.hidden = false;
    }

    const identified = data.status === "CONFIDENT" && Array.isArray(data.identified_group)
      ? data.identified_group : null;
    const predicted = Array.isArray(data.candidate_group_unverified)
      ? data.candidate_group_unverified : null;
    const group = identified || predicted;
    if (group && group.length > 0) {
      groupPanel.hidden = false;
      groupHeading.textContent = identified ? "Identified person's photo group" :
        "Predicted photo group (unverified)";
      groupNote.textContent = identified ? "Gallery photos in the identified group." :
        "These photos were grouped by the search system. Their identities have not been verified.";
      groupCount.textContent = `${group.length} photo${group.length === 1 ? "" : "s"}`;
      group.forEach((item, index) => groupGrid.append(makeCard(item, `Group photo ${index + 1}`, false)));
    }
  }

  imageInput.addEventListener("change", () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    const file = imageInput.files[0];
    previewUrl = file ? URL.createObjectURL(file) : null;
    preview.hidden = !previewUrl;
    previewHint.hidden = Boolean(previewUrl);
    if (previewUrl) preview.src = previewUrl;
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearResults();
    status.dataset.kind = "LOADING";
    status.textContent = "Searching the gallery…";
    button.disabled = true;
    button.textContent = "Searching…";
    try {
      const response = await fetch("/search", { method: "POST", body: new FormData(form) });
      const data = await response.json();
      if (!response.ok) {
        status.dataset.kind = "ERROR";
        status.textContent = "Search could not complete";
        message.textContent = data.message || "Please try another photo.";
        message.hidden = false;
        return;
      }
      showResponse(data);
    } catch (_error) {
      status.dataset.kind = "ERROR";
      status.textContent = "Search could not connect";
      message.textContent = "Check that the local server is still running, then try again.";
      message.hidden = false;
    } finally {
      button.disabled = false;
      button.textContent = "Search photos";
    }
  });
})();
