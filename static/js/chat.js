document.addEventListener("DOMContentLoaded", function () {
    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const chatWindow = document.getElementById("chatWindow");
    const chatLoader = document.getElementById("chatLoader");
    const chatError = document.getElementById("chatError");
    const clearBtn = document.getElementById("clearChatBtn");

    function scrollToBottom() {
        chatWindow.scrollTop = chatWindow.scrollHeight;
    }

    function setLoading(isLoading) {
        chatLoader.classList.toggle("hidden", !isLoading);
        const submit = chatForm.querySelector("button[type=submit]");
        if (submit) submit.disabled = isLoading;
        if (isLoading) chatError.hidden = true;
    }

    // Render existing server-side messages (data-message attributes)
    function hydrateServerMessages() {
        const bubbles = chatWindow.querySelectorAll('.chat-bubble[data-message]');
        bubbles.forEach((bubble) => {
            const role = bubble.getAttribute('data-role');
            const text = bubble.getAttribute('data-message') || '';
            const content = bubble.querySelector('.bubble-content');
            renderMarkdownToElement(content, text);
            if (role !== 'user') attachCopyButton(bubble, text);
        });
        // highlight any existing code blocks
        if (window.hljs) window.hljs.highlightAll();
    }

    function renderMarkdownToElement(el, markdownText) {
        try {
            const raw = marked.parse(markdownText || '');
            const clean = DOMPurify.sanitize(raw);
            el.innerHTML = clean;
            if (window.hljs) window.hljs.highlightAll({});
        } catch (e) {
            el.textContent = markdownText;
        }
    }

    function attachCopyButton(bubble, text) {
        const btn = document.createElement('button');
        btn.className = 'copy-btn';
        btn.title = 'Copy response';
        btn.textContent = 'Copy';
        btn.addEventListener('click', async (e) => {
            e.preventDefault();
            try {
                await navigator.clipboard.writeText(text);
                btn.textContent = 'Copied';
                setTimeout(() => (btn.textContent = 'Copy'), 1200);
            } catch (err) {
                btn.textContent = 'Error';
                setTimeout(() => (btn.textContent = 'Copy'), 1200);
            }
        });
        // place in bubble-meta area
        const meta = bubble.querySelector('.bubble-meta');
        if (meta) meta.appendChild(btn);
    }

    function createBubble(role, text) {
        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${role === 'user' ? 'user-bubble' : 'assistant-bubble'}`;

        const meta = document.createElement('div');
        meta.className = 'bubble-meta';
        meta.textContent = role === 'user' ? 'You' : 'AI Tutor';

        const content = document.createElement('div');
        content.className = 'bubble-content';

        bubble.appendChild(meta);
        bubble.appendChild(content);
        return { bubble, content };
    }

    // Typewriter effect for assistant responses, then render markdown
    function typeThenRender(contentEl, text, onComplete) {
        const plain = text || '';
        let i = 0;
        const interval = 12; // ms per char (adjust for speed)
        const temp = document.createElement('div');
        contentEl.appendChild(temp);

        const timer = setInterval(() => {
            i += 1;
            temp.textContent = plain.slice(0, i);
            scrollToBottom();
            if (i >= plain.length) {
                clearInterval(timer);
                // replace temp with rendered markdown
                renderMarkdownToElement(contentEl, plain);
                if (onComplete) onComplete();
            }
        }, interval);
    }

    async function sendMessage(message) {
        setLoading(true);

        try {
            const response = await fetch('/chat/send', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message }),
            });

            const data = await response.json();
            if (!data.success) throw new Error(data.error || 'Failed to get response from AI.');

            // create assistant bubble with typing animation
            const { bubble, content } = createBubble('assistant', '');
            chatWindow.appendChild(bubble);
            scrollToBottom();
            typeThenRender(content, data.response, () => {
                attachCopyButton(bubble, data.response);
            });
        } catch (error) {
            chatError.textContent = error.message;
            chatError.hidden = false;
        } finally {
            setLoading(false);
        }
    }

    chatForm.addEventListener('submit', async function (event) {
        event.preventDefault();

        const message = chatInput.value.trim();
        if (!message) {
            chatError.textContent = 'Please enter a study question before sending.';
            chatError.hidden = false;
            return;
        }

        // add user bubble instantly
        const { bubble, content } = createBubble('user', '');
        renderMarkdownToElement(content, message);
        chatWindow.appendChild(bubble);
        chatInput.value = '';
        chatInput.focus();
        scrollToBottom();

        await sendMessage(message);
    });

    // Clear conversation
    if (clearBtn) {
        clearBtn.addEventListener('click', async function (e) {
            e.preventDefault();
            if (!confirm('Clear the conversation? This cannot be undone.')) return;
            try {
                setLoading(true);
                const res = await fetch('/chat/clear', { method: 'POST' });
                const data = await res.json();
                if (!data.success) throw new Error(data.error || 'Failed to clear chat');
                chatWindow.innerHTML = '<div class="chat-empty">No messages yet. Send your first question to start the chat.</div>';
            } catch (err) {
                chatError.textContent = err.message;
                chatError.hidden = false;
            } finally {
                setLoading(false);
            }
        });
    }

    // Hydrate server messages on load
    hydrateServerMessages();
    scrollToBottom();
});
