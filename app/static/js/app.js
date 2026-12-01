/* Shared interactive UI handlers for modules, quizzes, roadmap, certifications, resources, and YouTube API v3. */

function showToast(message, variant = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const el = document.createElement("div");
    el.className = `toast align-items-center text-bg-${variant} border-0 show mb-2`;
    el.setAttribute("role", "alert");
    el.innerHTML = `
        <div class="d-flex">
            <div class="toast-body small">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>`;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3500);
}

async function apiJson(url, method = "GET", body = null) {
    const opts = { method, headers: { "Content-Type": "application/json" } };
    if (body !== null) opts.body = JSON.stringify(body);
    const resp = await fetch(url, opts);
    if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: resp.statusText }));
        throw new Error(err.detail || "Request failed");
    }
    return resp.json();
}

document.addEventListener("DOMContentLoaded", () => {
    // Default cleanly to white background theme
    const savedTheme = localStorage.getItem("academy_theme") || "light";
    document.documentElement.setAttribute("data-bs-theme", savedTheme);

    const themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
        themeBtn.addEventListener("click", () => {
            const current = document.documentElement.getAttribute("data-bs-theme") || "light";
            const next = current === "light" ? "dark" : "light";
            document.documentElement.setAttribute("data-bs-theme", next);
            localStorage.setItem("academy_theme", next);
        });
    }

    // Module Completion Toggle
    const modBtn = document.getElementById("toggleModuleCompleteBtn");
    if (modBtn) {
        modBtn.addEventListener("click", async () => {
            const slug = modBtn.dataset.moduleSlug;
            const nextState = modBtn.dataset.completed !== "true";
            try {
                await apiJson(`/api/modules/${slug}`, "PATCH", { is_completed: nextState });
                modBtn.dataset.completed = String(nextState);
                modBtn.className = `btn ${nextState ? "btn-success" : "btn-outline-success"}`;
                modBtn.innerHTML = nextState
                    ? '<i class="bi bi-check-circle-fill me-1"></i>Completed'
                    : '<i class="bi bi-circle me-1"></i>Mark Module Complete';
                showToast(nextState ? "Module marked complete!" : "Module marked incomplete.", "success");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    }

    // Module Notes Save
    const saveNotesBtn = document.getElementById("saveNotesBtn");
    if (saveNotesBtn) {
        saveNotesBtn.addEventListener("click", async () => {
            const slug = saveNotesBtn.dataset.moduleSlug;
            const notes = document.getElementById("moduleNotesInput")?.value || "";
            try {
                await apiJson(`/api/modules/${slug}`, "PATCH", { notes });
                showToast("Architect study notes saved.", "success");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    }

    // Interactive Module Quiz
    const submitQuizBtn = document.getElementById("submitQuizBtn");
    if (submitQuizBtn) {
        submitQuizBtn.addEventListener("click", async () => {
            const quizCard = document.getElementById("quizCard");
            const slug = quizCard.dataset.moduleSlug;
            const questions = quizCard.querySelectorAll(".quiz-question");
            let correct = 0;

            questions.forEach((qEl, idx) => {
                const expected = parseInt(qEl.dataset.answer, 10);
                const explanation = qEl.dataset.explanation;
                const selected = qEl.querySelector(`input[name="q_${idx}"]:checked`);
                const fb = qEl.querySelector(".quiz-feedback");
                fb.classList.remove("d-none", "text-success", "text-danger");

                if (selected && parseInt(selected.value, 10) === expected) {
                    correct += 1;
                    fb.classList.add("text-success");
                    fb.textContent = `Correct! ${explanation}`;
                } else {
                    fb.classList.add("text-danger");
                    fb.textContent = `Review: ${explanation}`;
                }
            });

            const score = questions.length ? Math.round((correct / questions.length) * 100) : 0;
            try {
                await apiJson(`/api/modules/${slug}`, "PATCH", { quiz_score: score });
                const badge = document.getElementById("quizScoreBadge");
                if (badge) badge.textContent = `Best: ${score}%`;
                showToast(`Quiz graded: ${score}% (${correct}/${questions.length})`, score >= 70 ? "success" : "warning");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    }

    // Video Complete & Bookmark Buttons
    document.querySelectorAll(".video-complete-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const videoId = btn.dataset.videoId;
            const nextState = btn.dataset.completed !== "true";
            try {
                const res = await apiJson(`/api/videos/${videoId}`, "PATCH", {
                    is_completed: nextState,
                    watch_progress: nextState ? 100 : 0,
                });
                btn.dataset.completed = String(res.is_completed);
                btn.classList.toggle("btn-success", res.is_completed);
                btn.classList.toggle("btn-outline-success", !res.is_completed);
                const bar = document.getElementById(`videoProgressBar-${videoId}`);
                const lbl = document.getElementById(`videoPctLabel-${videoId}`);
                if (bar) bar.style.width = `${res.watch_progress}%`;
                if (lbl) lbl.textContent = `${res.watch_progress}%`;
                showToast(res.is_completed ? "Video marked completed." : "Video unmarked.", "success");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    document.querySelectorAll(".video-bookmark-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const videoId = btn.dataset.videoId;
            const nextState = btn.dataset.bookmarked !== "true";
            try {
                const res = await apiJson(`/api/videos/${videoId}`, "PATCH", { is_bookmarked: nextState });
                btn.dataset.bookmarked = String(res.is_bookmarked);
                btn.classList.toggle("btn-warning", res.is_bookmarked);
                btn.classList.toggle("btn-outline-warning", !res.is_bookmarked);
                showToast(res.is_bookmarked ? "Video bookmarked!" : "Bookmark removed.", "info");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    // Roadmap Completion, Hours & Notes
    document.querySelectorAll(".roadmap-complete-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const day = btn.dataset.day;
            const nextState = btn.dataset.completed !== "true";
            const hoursInput = document.querySelector(`.roadmap-hours-input[data-day="${day}"]`);
            const hoursVal = hoursInput ? parseFloat(hoursInput.value) || 0 : undefined;
            try {
                const res = await apiJson(`/api/roadmap/${day}`, "PATCH", {
                    is_completed: nextState,
                    hours_logged: nextState && (!hoursVal || hoursVal === 0) ? null : hoursVal,
                });
                btn.dataset.completed = String(res.is_completed);
                btn.classList.toggle("btn-success", res.is_completed);
                btn.classList.toggle("btn-outline-success", !res.is_completed);
                btn.innerHTML = res.is_completed
                    ? '<i class="bi bi-check-circle-fill me-1"></i>Done'
                    : '<i class="bi bi-circle me-1"></i>Complete';
                if (hoursInput) hoursInput.value = res.hours_logged;
                showToast(`Day ${day} updated.`, "success");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    document.querySelectorAll(".save-roadmap-note-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const day = btn.dataset.day;
            const input = document.querySelector(`.roadmap-notes-input[data-day="${day}"]`);
            const hoursInput = document.querySelector(`.roadmap-hours-input[data-day="${day}"]`);
            try {
                await apiJson(`/api/roadmap/${day}`, "PATCH", {
                    notes: input ? input.value : "",
                    hours_logged: hoursInput ? parseFloat(hoursInput.value) || 0 : undefined,
                });
                showToast(`Day ${day} note & hours saved.`, "success");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    // Certification Skills Checklist
    document.querySelectorAll(".cert-skill-checkbox").forEach((chk) => {
        chk.addEventListener("change", async () => {
            const code = chk.dataset.certCode;
            const skillIndex = parseInt(chk.dataset.skillIndex, 10);
            try {
                const res = await apiJson(`/api/certifications/${code}/skill`, "POST", {
                    skill_index: skillIndex,
                    completed: chk.checked,
                });
                const pctEl = document.getElementById(`certPct-${code}`);
                const barEl = document.getElementById(`certBar-${code}`);
                if (pctEl) pctEl.textContent = `${res.progress_pct}%`;
                if (barEl) barEl.style.width = `${res.progress_pct}%`;
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    // Resource Bookmark & Live HTTPX Verification
    document.querySelectorAll(".resource-bookmark-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const id = btn.dataset.resourceId;
            try {
                const res = await apiJson(`/api/resources/${id}/bookmark`, "POST");
                btn.classList.toggle("btn-warning", res.is_bookmarked);
                btn.classList.toggle("btn-outline-warning", !res.is_bookmarked);
                showToast(res.is_bookmarked ? "Resource bookmarked." : "Bookmark removed.", "info");
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    document.querySelectorAll(".verify-resource-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const id = btn.dataset.resourceId;
            btn.disabled = true;
            btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Checking...';
            try {
                const res = await apiJson(`/api/resources/${id}/verify`, "POST");
                const msgEl = document.getElementById(`resVerifyMsg-${id}`);
                if (msgEl) {
                    msgEl.classList.remove("d-none");
                    msgEl.textContent = res.message;
                }
                showToast(res.message, res.verified ? "success" : "warning");
            } catch (e) {
                showToast(e.message, "danger");
            } finally {
                btn.disabled = false;
                btn.innerHTML = '<i class="bi bi-shield-check me-1"></i>Verify Live (HTTPX)';
            }
        });
    });

    // Approved Sources Add & Toggle
    const addSourceForm = document.getElementById("addSourceForm");
    if (addSourceForm) {
        addSourceForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const name = document.getElementById("sourceNameInput").value;
            const base_url = document.getElementById("sourceUrlInput").value;
            const category = document.getElementById("sourceCategoryInput").value;
            try {
                await apiJson("/api/sources", "POST", { name, base_url, category });
                showToast("Approved source added to registry.", "success");
                setTimeout(() => window.location.reload(), 600);
            } catch (e2) {
                showToast(e2.message, "danger");
            }
        });
    }

    document.querySelectorAll(".toggle-source-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const id = btn.dataset.sourceId;
            try {
                const res = await apiJson(`/api/sources/${id}/toggle`, "POST");
                btn.textContent = res.is_enabled ? "Enabled" : "Disabled";
                btn.className = `btn btn-xs ${res.is_enabled ? "btn-success" : "btn-outline-secondary"} toggle-source-btn`;
            } catch (e) {
                showToast(e.message, "danger");
            }
        });
    });

    // Live YouTube Data API v3 Search
    const ytSearchBtn = document.getElementById("ytApiSearchBtn");
    const ytNextBtn = document.getElementById("ytApiNextPageBtn");
    let ytNextToken = null;

    async function runYoutubeDiscovery(pageToken = null) {
        const q = document.getElementById("ytApiQueryInput")?.value || "Microsoft Fabric";
        const type = document.getElementById("ytApiTypeSelect")?.value || "video";
        const trackSlug = document.getElementById("ytSaveTrackSelect")?.value || "data-engineering";
        const grid = document.getElementById("ytApiResultsGrid");
        const statusMsg = document.getElementById("ytApiStatusMsg");

        try {
            const params = new URLSearchParams({ q, result_type: type, max_results: "6" });
            if (pageToken) params.set("page_token", pageToken);
            const data = await apiJson(`/api/youtube/search?${params.toString()}`);

            if (statusMsg) statusMsg.textContent = data.message;
            ytNextToken = data.next_page_token;
            if (ytNextBtn) ytNextBtn.classList.toggle("d-none", !ytNextToken);

            const linksDiv = document.getElementById("ytApiSearchLinks");
            if (linksDiv && data.search_links) {
                linksDiv.innerHTML = data.search_links
                    .map((sl) => `<a href="${sl.url}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-secondary"><i class="bi bi-youtube text-danger me-1"></i>${sl.label}</a>`)
                    .join("");
            }

            if (grid) {
                if (!pageToken) grid.innerHTML = "";
                data.items.forEach((item) => {
                    const col = document.createElement("div");
                    col.className = "col-md-6 col-xl-4";
                    const badge = item.channel_classification === "official"
                        ? '<span class="badge bg-success">Official Channel</span>'
                        : '<span class="badge bg-secondary">Independent Educator</span>';
                    col.innerHTML = `
                        <div class="card academy-card h-100 overflow-hidden d-flex flex-column">
                            <img src="${item.thumbnail_url}" class="w-100" style="height:170px;object-fit:cover;" alt="${item.title}">
                            <div class="p-3 d-flex flex-column flex-grow-1">
                                <div class="d-flex justify-content-between mb-1">${badge}<span class="xsmall text-secondary">${item.duration}</span></div>
                                <h4 class="h6 fw-bold mb-1">${item.title}</h4>
                                <div class="xsmall text-secondary mb-3">${item.channel_name} &bull; ${item.published_date}</div>
                                <div class="mt-auto d-flex gap-2">
                                    <a href="${item.youtube_url}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-outline-danger flex-grow-1">Open on YouTube</a>
                                    <button class="btn btn-sm btn-primary save-discovered-video-btn">Save to Academy</button>
                                </div>
                            </div>
                        </div>`;
                    col.querySelector(".save-discovered-video-btn").addEventListener("click", async (ev) => {
                        try {
                            const saveRes = await apiJson("/api/videos/save", "POST", {
                                track_slug: trackSlug,
                                topic: q,
                                title: item.title,
                                channel_name: item.channel_name,
                                channel_classification: item.channel_classification,
                                youtube_id: item.youtube_id,
                                playlist_id: item.playlist_id,
                                is_playlist: item.is_playlist,
                                duration: item.duration,
                                published_date: item.published_date,
                                youtube_url: item.youtube_url,
                                thumbnail_url: item.thumbnail_url,
                                embeddable: item.embeddable,
                            });
                            ev.target.disabled = true;
                            ev.target.textContent = "Saved";
                            showToast(saveRes.message, "success");
                        } catch (err) {
                            showToast(err.message, "danger");
                        }
                    });
                    grid.appendChild(col);
                });
            }
        } catch (e) {
            showToast(`YouTube discovery error: ${e.message}`, "danger");
        }
    }

    if (ytSearchBtn) ytSearchBtn.addEventListener("click", () => runYoutubeDiscovery(null));
    if (ytNextBtn) ytNextBtn.addEventListener("click", () => runYoutubeDiscovery(ytNextToken));

    // Settings Form
    const settingsForm = document.getElementById("settingsForm");
    if (settingsForm) {
        settingsForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            try {
                await apiJson("/api/settings", "POST", {
                    learner_name: document.getElementById("learnerNameInput").value,
                    daily_hours_target: parseFloat(document.getElementById("dailyHoursInput").value) || 3.0,
                    youtube_api_key: document.getElementById("youtubeApiKeyInput").value,
                });
                showToast("Settings saved successfully.", "success");
            } catch (err) {
                showToast(err.message, "danger");
            }
        });
    }

    const reseedBtn = document.getElementById("reseedBtn");
    if (reseedBtn) {
        reseedBtn.addEventListener("click", async () => {
            if (!confirm("Reset progress and repopulate all curated academy modules, videos, and 35-day roadmap?")) return;
            try {
                await apiJson("/api/settings/reseed", "POST");
                showToast("Database reseeded.", "success");
                setTimeout(() => window.location.reload(), 600);
            } catch (err) {
                showToast(err.message, "danger");
            }
        });
    }
});
