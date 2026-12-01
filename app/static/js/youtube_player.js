/* YouTube streaming controller: Netflix-inspired flowable rows, Hero stream queue & progress tracking. */

let ytApiReady = false;
let modalPlayer = null;
let modalPollTimer = null;
let activeModalVideoId = null;
const inlinePlayers = {};
const inlinePollers = {};
let heroQueueIdx = 0;

window.onYouTubeIframeAPIReady = function () {
    ytApiReady = true;
    attachYtPlayersToIframes();
};

function persistWatchProgress(videoDbId, pct, seconds, isCompleted = null) {
    if (!videoDbId) return;
    const body = { watch_progress: pct, watched_seconds: Math.floor(seconds || 0) };
    if (isCompleted !== null) body.is_completed = isCompleted;

    fetch(`/api/videos/${videoDbId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    }).catch(() => {});

    const bar = document.getElementById(`videoProgressBar-${videoDbId}`);
    const lbl = document.getElementById(`videoPctLabel-${videoDbId}`);
    if (bar) bar.style.width = `${pct}%`;
    if (lbl) lbl.textContent = `${pct}%`;
}

function attachYtPlayersToIframes() {
    if (!ytApiReady || typeof YT === "undefined" || !YT.Player) return;
    document.querySelectorAll(".inline-yt-iframe").forEach((iframeEl) => {
        const videoDbId = iframeEl.dataset.videoDbId;
        if (!videoDbId || !iframeEl.id || inlinePlayers[videoDbId]) return;

        try {
            inlinePlayers[videoDbId] = new YT.Player(iframeEl.id, {
                events: {
                    onStateChange: (event) => {
                        if (event.data === YT.PlayerState.PLAYING) {
                            clearInterval(inlinePollers[videoDbId]);
                            inlinePollers[videoDbId] = setInterval(() => {
                                const p = inlinePlayers[videoDbId];
                                if (!p || typeof p.getDuration !== "function") return;
                                const dur = p.getDuration();
                                const cur = p.getCurrentTime();
                                if (dur > 0) {
                                    const pct = Math.min(100, Math.round((cur / dur) * 100));
                                    persistWatchProgress(videoDbId, pct, cur);
                                }
                            }, 5000);
                        } else if (event.data === YT.PlayerState.ENDED) {
                            clearInterval(inlinePollers[videoDbId]);
                            persistWatchProgress(videoDbId, 100, 0, true);
                        } else if (event.data === YT.PlayerState.PAUSED) {
                            clearInterval(inlinePollers[videoDbId]);
                        }
                    },
                    onError: () => {
                        const fallback = document.getElementById(`inlineFallback-${videoDbId}`);
                        if (fallback) fallback.classList.remove("d-none");
                    },
                },
            });
        } catch (_) {
            // Standard iframe still streams directly even if postMessage attachment is skipped
        }
    });
}

function buildEmbedUrl(youtubeId, playlistId, autoplay = 0) {
    if (youtubeId) {
        const listPart = playlistId ? `&list=${encodeURIComponent(playlistId)}` : "";
        return `https://www.youtube.com/embed/${encodeURIComponent(youtubeId)}?rel=0&modestbranding=1&enablejsapi=1&autoplay=${autoplay}${listPart}`;
    }
    if (playlistId) {
        return `https://www.youtube.com/embed/videoseries?list=${encodeURIComponent(playlistId)}&rel=0&enablejsapi=1&autoplay=${autoplay}`;
    }
    return "";
}

function loadVideoIntoHero(title, meta, url, embedSrc) {
    const heroIframe = document.getElementById("heroStreamIframe");
    const heroTitle = document.getElementById("heroVideoTitle");
    const heroMeta = document.getElementById("heroVideoMeta");
    const heroExt = document.getElementById("heroYtExternalLink");
    if (!heroIframe || !embedSrc) return;

    heroIframe.src = embedSrc.includes("autoplay=") ? embedSrc.replace(/autoplay=\d/, "autoplay=1") : `${embedSrc}&autoplay=1`;
    heroIframe.title = title || "Official YouTube Stream";
    if (heroTitle) heroTitle.textContent = title;
    if (heroMeta) heroMeta.innerHTML = meta;
    if (heroExt && url) heroExt.href = url;
    heroIframe.scrollIntoView({ behavior: "smooth", block: "center" });
}

function showModalFallback() {
    document.getElementById("modalPlayerWrapper")?.classList.add("d-none");
    document.getElementById("modalEmbedFallback")?.classList.remove("d-none");
}

function resetModalPlayerView() {
    document.getElementById("modalPlayerWrapper")?.classList.remove("d-none");
    document.getElementById("modalEmbedFallback")?.classList.add("d-none");
}

document.addEventListener("DOMContentLoaded", () => {
    // Netflix-style horizontal row scroll arrows
    document.querySelectorAll(".row-scroll-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const track = document.getElementById(btn.dataset.target);
            if (!track) return;
            const dir = parseInt(btn.dataset.dir || "1", 10);
            track.scrollBy({ left: dir * 380, behavior: "smooth" });
        });
    });

    // Netflix-style "Stream in Hero" & "Flow to Next Official Video"
    const queueCards = Array.from(document.querySelectorAll(".netflix-stream-card[data-queue-src]"));
    document.querySelectorAll(".stream-in-hero-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const card = btn.closest(".netflix-stream-card");
            if (!card) return;
            heroQueueIdx = queueCards.indexOf(card);
            loadVideoIntoHero(
                card.dataset.queueTitle,
                card.dataset.queueMeta,
                card.dataset.queueUrl,
                card.dataset.queueSrc
            );
        });
    });

    const nextHeroBtn = document.getElementById("heroNextStreamBtn");
    if (nextHeroBtn && queueCards.length) {
        nextHeroBtn.addEventListener("click", () => {
            heroQueueIdx = (heroQueueIdx + 1) % queueCards.length;
            const card = queueCards[heroQueueIdx];
            loadVideoIntoHero(
                card.dataset.queueTitle,
                card.dataset.queueMeta,
                card.dataset.queueUrl,
                card.dataset.queueSrc
            );
        });
    }

    // Theater Modal Player
    const modalEl = document.getElementById("videoPlayerModal");
    if (!modalEl) return;
    const bsModal = new bootstrap.Modal(modalEl);

    document.querySelectorAll(".open-player-modal-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const videoDbId = btn.dataset.videoId;
            const title = btn.dataset.title;
            const channel = btn.dataset.channel;
            const youtubeId = btn.dataset.youtubeId;
            const playlistId = btn.dataset.playlistId;
            const url = btn.dataset.url;
            const progress = parseInt(btn.dataset.progress || "0", 10);
            const embeddable = btn.dataset.embeddable !== "false";

            activeModalVideoId = videoDbId;
            document.getElementById("modalVideoTitle").textContent = title;
            document.getElementById("modalVideoMeta").textContent = channel;
            document.getElementById("modalExternalYtBtn").href = url;
            document.getElementById("modalFallbackLink").href = url;
            document.getElementById("modalWatchBar").style.width = `${progress}%`;
            document.getElementById("modalWatchPct").textContent = `${progress}%`;

            resetModalPlayerView();
            bsModal.show();

            const embedSrc = buildEmbedUrl(youtubeId, playlistId, 1);
            if (!embeddable || !embedSrc) {
                showModalFallback();
                return;
            }

            const container = document.getElementById("modalPlayerWrapper");
            container.innerHTML = `
                <iframe
                    id="modalYtIframe"
                    class="yt-stream-frame"
                    src="${embedSrc}"
                    title="${title}"
                    referrerpolicy="strict-origin-when-cross-origin"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                    allowfullscreen
                ></iframe>`;

            if (ytApiReady && typeof YT !== "undefined" && YT.Player) {
                try {
                    modalPlayer = new YT.Player("modalYtIframe", {
                        events: {
                            onStateChange: (ev) => {
                                if (ev.data === YT.PlayerState.PLAYING) {
                                    clearInterval(modalPollTimer);
                                    modalPollTimer = setInterval(() => {
                                        if (!modalPlayer || typeof modalPlayer.getDuration !== "function") return;
                                        const dur = modalPlayer.getDuration();
                                        const cur = modalPlayer.getCurrentTime();
                                        if (dur > 0) {
                                            const pct = Math.min(100, Math.round((cur / dur) * 100));
                                            document.getElementById("modalWatchBar").style.width = `${pct}%`;
                                            document.getElementById("modalWatchPct").textContent = `${pct}%`;
                                            persistWatchProgress(activeModalVideoId, pct, cur);
                                        }
                                    }, 5000);
                                } else if (ev.data === YT.PlayerState.ENDED) {
                                    clearInterval(modalPollTimer);
                                    document.getElementById("modalWatchBar").style.width = "100%";
                                    document.getElementById("modalWatchPct").textContent = "100%";
                                    persistWatchProgress(activeModalVideoId, 100, 0, true);
                                }
                            },
                            onError: () => showModalFallback(),
                        },
                    });
                } catch (_) {}
            }
        });
    });

    document.getElementById("modalMarkCompleteBtn")?.addEventListener("click", () => {
        if (!activeModalVideoId) return;
        document.getElementById("modalWatchBar").style.width = "100%";
        document.getElementById("modalWatchPct").textContent = "100%";
        persistWatchProgress(activeModalVideoId, 100, 0, true);
    });

    modalEl.addEventListener("hidden.bs.modal", () => {
        clearInterval(modalPollTimer);
        const container = document.getElementById("modalPlayerWrapper");
        if (container) container.innerHTML = "";
        modalPlayer = null;
    });
});
