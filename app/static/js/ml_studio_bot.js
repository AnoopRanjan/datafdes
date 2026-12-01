/* Bottom-right Dynamic Proxy ML Studio Live Chat Bot powered by Google ML/RAG/LLM JSON & SQLite. */

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
}

function formatBotMarkdown(text) {
    return escapeHtml(text)
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\n\n/g, "<br><br>")
        .replace(/\n/g, "<br>");
}

document.addEventListener("DOMContentLoaded", () => {
    const toggleBtn = document.getElementById("mlBotToggleBtn");
    const headerOpenBtn = document.getElementById("openMlBotHeaderBtn");
    const closeBtn = document.getElementById("mlBotCloseBtn");
    const botWindow = document.getElementById("mlBotWindow");
    const messagesBox = document.getElementById("mlBotMessages");
    const form = document.getElementById("mlBotForm");
    const input = document.getElementById("mlBotInput");
    const sendBtn = document.getElementById("mlBotSendBtn");

    if (!botWindow || !messagesBox || !form || !input) return;

    const history = [];

    function openBot() {
        botWindow.classList.remove("d-none");
        toggleBtn?.classList.add("d-none");
        input.focus();
    }

    function closeBot() {
        botWindow.classList.add("d-none");
        toggleBtn?.classList.remove("d-none");
    }

    toggleBtn?.addEventListener("click", openBot);
    headerOpenBtn?.addEventListener("click", openBot);
    closeBtn?.addEventListener("click", closeBot);

    function appendUserMessage(text) {
        const el = document.createElement("div");
        el.className = "ml-msg ml-msg-user small mb-2";
        el.textContent = text;
        messagesBox.appendChild(el);
        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    function appendTypingIndicator() {
        const el = document.createElement("div");
        el.className = "ml-msg ml-msg-bot small mb-2";
        el.id = "mlBotTyping";
        el.innerHTML = `
            <div class="xsmall fw-bold text-primary mb-1">Proxy ML Studio RAG &bull; Retrieving...</div>
            <div class="ml-typing-dots"><span></span><span></span><span></span></div>`;
        messagesBox.appendChild(el);
        messagesBox.scrollTop = messagesBox.scrollHeight;
        return el;
    }

    function appendBotResponse(data) {
        const el = document.createElement("div");
        el.className = "ml-msg ml-msg-bot small mb-2";

        const header = document.createElement("div");
        header.className = "d-flex justify-content-between align-items-center xsmall mb-1";
        header.innerHTML = `<span class="fw-bold text-primary">Proxy ML Studio RAG</span><span class="badge bg-success-subtle text-success-emphasis">Confidence ${Math.round((data.confidence || 0.85) * 100)}%</span>`;

        const body = document.createElement("div");
        body.className = "small";
        el.appendChild(header);
        el.appendChild(body);
        messagesBox.appendChild(el);

        // Live streaming token effect for authentic live-chat experience
        const fullHtml = formatBotMarkdown(data.reply || "");
        const words = fullHtml.split(" ");
        let idx = 0;

        function streamStep() {
            const chunkEnd = Math.min(words.length, idx + 6);
            body.innerHTML = words.slice(0, chunkEnd).join(" ");
            idx = chunkEnd;
            messagesBox.scrollTop = messagesBox.scrollHeight;

            if (idx < words.length) {
                setTimeout(streamStep, 22);
            } else {
                appendExtras(el, data);
            }
        }
        streamStep();
    }

    function appendExtras(container, data) {
        if (data.citations && data.citations.length) {
            const citWrap = document.createElement("div");
            citWrap.className = "mt-2 pt-2 border-top d-flex flex-wrap gap-1";
            data.citations.forEach((c) => {
                const isExt = c.url && c.url.startsWith("http");
                const targetAttr = isExt ? 'target="_blank" rel="noopener noreferrer"' : "";
                citWrap.innerHTML += `<a href="${c.url}" ${targetAttr} class="badge bg-light text-primary border text-decoration-none xsmall" title="${escapeHtml(c.source)}"><i class="bi bi-link-45deg"></i>${escapeHtml(c.title.slice(0, 34))}</a>`;
            });
            container.appendChild(citWrap);
        }

        if (data.recommended_videos && data.recommended_videos.length) {
            const vidWrap = document.createElement("div");
            vidWrap.className = "mt-2 pt-2 border-top";
            vidWrap.innerHTML = `<div class="xsmall fw-bold text-danger mb-1"><i class="bi bi-youtube me-1"></i>Official Videos Found:</div>`;
            data.recommended_videos.forEach((v) => {
                vidWrap.innerHTML += `
                    <a href="${v.youtube_url}" target="_blank" rel="noopener noreferrer" class="d-block xsmall text-decoration-none text-dark mb-1">
                        <i class="bi bi-play-circle-fill text-danger me-1"></i>${escapeHtml(v.title)}
                    </a>`;
            });
            container.appendChild(vidWrap);
        }
        messagesBox.scrollTop = messagesBox.scrollHeight;
    }

    async function sendChatMessage(text) {
        const clean = (text || "").trim();
        if (!clean) return;
        appendUserMessage(clean);
        history.push({ role: "user", content: clean });
        input.value = "";
        if (sendBtn) sendBtn.disabled = true;

        const typingEl = appendTypingIndicator();
        try {
            const resp = await fetch("/api/ml-studio-chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: clean, history: history.slice(-6) }),
            });
            const data = await resp.json();
            typingEl.remove();
            appendBotResponse(data);
            history.push({ role: "assistant", content: data.reply });
        } catch (err) {
            typingEl.remove();
            appendBotResponse({
                reply: "Connection interrupted while querying Proxy ML Studio. Please try again.",
                confidence: 0.5,
                citations: [],
                recommended_videos: [],
            });
        } finally {
            if (sendBtn) sendBtn.disabled = false;
        }
    }

    form.addEventListener("submit", (e) => {
        e.preventDefault();
        sendChatMessage(input.value);
    });

    document.querySelectorAll(".ml-quick-prompt").forEach((btn) => {
        btn.addEventListener("click", () => {
            openBot();
            sendChatMessage(btn.dataset.prompt || btn.textContent);
        });
    });
});
