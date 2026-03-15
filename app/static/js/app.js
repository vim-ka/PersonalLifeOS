// API helper
async function api(url, method = 'GET', body = null) {
    const opts = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (body && method !== 'GET' && method !== 'DELETE') {
        opts.body = JSON.stringify(body);
    }
    const resp = await fetch(url, opts);
    if (resp.status === 401) {
        window.location.href = '/login';
        return null;
    }
    if (resp.status === 204) return true;
    if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: 'Request failed' }));
        toast(err.detail || 'Error', true);
        return null;
    }
    return resp.json();
}

// Toast notifications
function toast(message, isError = false) {
    const el = document.getElementById('toast');
    el.textContent = message;
    el.className = 'toast' + (isError ? ' error' : '');
    setTimeout(() => { el.className = 'toast hidden'; }, 3000);
}

// Modal helper
function closeModal(id) {
    document.getElementById(id).classList.add('hidden');
}

document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal')) {
        e.target.classList.add('hidden');
    }
    // Close search results on outside click
    const sw = document.getElementById('search-results');
    if (sw && !e.target.closest('.search-wrapper')) {
        sw.classList.add('hidden');
    }
});

document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal:not(.hidden)').forEach(m => m.classList.add('hidden'));
        document.getElementById('search-results')?.classList.add('hidden');
    }
});

// --- Sidebar ---

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');
    const isMobile = window.innerWidth <= 768;

    if (isMobile) {
        sidebar.classList.toggle('open');
        overlay.classList.toggle('hidden');
    } else {
        sidebar.classList.toggle('collapsed');
        localStorage.setItem('sidebar-collapsed', sidebar.classList.contains('collapsed'));
    }
}

function toggleAccount(btn) {
    const children = btn.nextElementSibling;
    children.classList.toggle('hidden');
    btn.classList.toggle('expanded');
}

// --- Theme ---

function getTheme() {
    return localStorage.getItem('theme') || 'dark';
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    const moonIcon = document.getElementById('theme-icon-moon');
    const sunIcon = document.getElementById('theme-icon-sun');
    if (moonIcon && sunIcon) {
        if (theme === 'light') {
            moonIcon.classList.add('hidden');
            sunIcon.classList.remove('hidden');
        } else {
            moonIcon.classList.remove('hidden');
            sunIcon.classList.add('hidden');
        }
    }
}

function toggleTheme() {
    const current = getTheme();
    const next = current === 'dark' ? 'light' : 'dark';
    localStorage.setItem('theme', next);
    applyTheme(next);
}

// Restore state on load
document.addEventListener('DOMContentLoaded', () => {
    applyTheme(getTheme());

    if (localStorage.getItem('sidebar-collapsed') === 'true') {
        document.getElementById('sidebar')?.classList.add('collapsed');
    }

    const path = window.location.pathname;
    document.querySelectorAll('.sidebar-nav-item[data-path]').forEach(item => {
        const itemPath = item.getAttribute('data-path');
        if (path === itemPath || (itemPath !== '/' && path.startsWith(itemPath))) {
            item.classList.add('active');
            const parent = item.closest('.sidebar-account-children');
            if (parent) {
                parent.classList.remove('hidden');
                parent.previousElementSibling?.classList.add('expanded');
            }
        }
    });
});

// --- Account management ---

function showAddAccount() {
    document.getElementById('account-modal').classList.remove('hidden');
}

async function submitAccount(e) {
    e.preventDefault();
    const data = {
        email: document.getElementById('acc-email').value,
        password: document.getElementById('acc-password').value,
    };
    const server = document.getElementById('acc-server').value;
    if (server) data.imap_server = server;

    const resp = await api('/api/accounts', 'POST', data);
    if (resp) {
        toast('Account added');
        location.reload();
    }
}

// --- Sync with SSE ---

function sidebarSync(accountId) {
    syncAccount(accountId);
}

async function syncAccount(accountId) {
    const resp = await api(`/api/sync/${accountId}`, 'POST', {});
    if (!resp) return;
    toast('Syncing...');

    const source = new EventSource(`/api/sync/${accountId}/stream`);
    source.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.status === 'done') {
            source.close();
            toast(`Sync complete: ${data.emails_processed} new emails`);
            location.reload();
        } else if (data.status === 'error') {
            source.close();
            toast('Sync error: ' + (data.errors || []).join(', '), true);
        }
    };
    source.onerror = () => {
        source.close();
    };
}

// --- Search ---

let searchTimer = null;

function onSearch(query) {
    clearTimeout(searchTimer);
    const results = document.getElementById('search-results');
    if (!query || query.length < 2) {
        results.classList.add('hidden');
        return;
    }
    searchTimer = setTimeout(async () => {
        const data = await api(`/api/emails/search?q=${encodeURIComponent(query)}&limit=10`);
        if (!data) return;
        results.innerHTML = '';
        if (data.length === 0) {
            results.innerHTML = '<div class="search-empty">No results</div>';
        } else {
            data.forEach(email => {
                const item = document.createElement('a');
                item.className = 'search-result-item';
                item.href = '#';
                item.onclick = (e) => {
                    e.preventDefault();
                    results.classList.add('hidden');
                    // Navigate to email — try to show in current page or open email detail
                    if (typeof showEmail === 'function') {
                        showEmail(email.id);
                    } else {
                        window.location.href = `/accounts/${email.account_id || 0}/emails`;
                    }
                };
                item.innerHTML = `
                    <span class="search-sender">${escHtml(email.sender?.substring(0,30) || '')}</span>
                    <span class="search-subject">${escHtml(email.subject || '(no subject)')}</span>
                    <span class="search-date">${(email.date || '').substring(0,16)}</span>
                `;
                results.appendChild(item);
            });
        }
        results.classList.remove('hidden');
    }, 300);
}

function escHtml(s) {
    const d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
}

// --- Compose ---

function showCompose(prefill) {
    const modal = document.getElementById('compose-modal');
    document.getElementById('compose-to').value = prefill?.to || '';
    document.getElementById('compose-cc').value = prefill?.cc || '';
    document.getElementById('compose-subject').value = prefill?.subject || '';
    document.getElementById('compose-body').value = prefill?.body || '';
    if (prefill?.account_id) {
        document.getElementById('compose-from').value = prefill.account_id;
    }
    modal.classList.remove('hidden');
}

async function submitCompose(e) {
    e.preventDefault();
    const data = {
        account_id: parseInt(document.getElementById('compose-from').value),
        to: document.getElementById('compose-to').value,
        subject: document.getElementById('compose-subject').value,
        body: document.getElementById('compose-body').value,
    };
    const cc = document.getElementById('compose-cc').value;
    if (cc) data.cc = cc;

    const resp = await api('/api/emails/send', 'POST', data);
    if (resp) {
        toast('Email sent');
        closeModal('compose-modal');
    }
}

// --- Auth ---

async function handleLogout() {
    await fetch('/api/auth/logout', { method: 'POST' });
    window.location.href = '/login';
}

// --- WebSocket Notifications ---

let ws = null;

function connectWebSocket() {
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${proto}//${location.host}/ws/notifications`);

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'pong') return;
        if (data.type === 'new_email') {
            toast(`New email from ${data.sender}: ${data.subject}`);
            if ('Notification' in window && Notification.permission === 'granted') {
                new Notification('New Email', { body: `${data.sender}: ${data.subject}` });
            }
        }
        if (data.type === 'deadline_reminder') {
            toast(`Deadline: ${data.title}`, true);
            if ('Notification' in window && Notification.permission === 'granted') {
                new Notification('Deadline Approaching', { body: data.title });
            }
        }
    };

    ws.onclose = () => {
        // Reconnect after 5s
        setTimeout(connectWebSocket, 5000);
    };

    ws.onerror = () => { ws.close(); };
}

// Start WS connection on authenticated pages
document.addEventListener('DOMContentLoaded', () => {
    if (document.querySelector('.sidebar')) {
        connectWebSocket();
    }
});

// --- Keyboard Shortcuts ---

document.addEventListener('keydown', (e) => {
    // Don't handle shortcuts when typing in inputs
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') return;

    switch (e.key) {
        case 'c':
            // Compose new email
            if (typeof showCompose === 'function') { e.preventDefault(); showCompose(); }
            break;
        case '/':
            // Focus search
            const search = document.getElementById('global-search');
            if (search) { e.preventDefault(); search.focus(); }
            break;
        case 'g':
            // Quick navigation: g then next key
            _waitingForNav = true;
            setTimeout(() => { _waitingForNav = false; }, 500);
            break;
        case 'd':
            if (_waitingForNav) { window.location.href = '/'; _waitingForNav = false; }
            break;
        case 't':
            if (_waitingForNav) { window.location.href = '/tasks'; _waitingForNav = false; }
            break;
        case 'l':
            if (_waitingForNav) { window.location.href = '/calendar'; _waitingForNav = false; }
            break;
        case '?':
            if (!_waitingForNav) showShortcutsHelp();
            break;
    }
});

let _waitingForNav = false;

function showShortcutsHelp() {
    const existing = document.getElementById('shortcuts-modal');
    if (existing) { existing.classList.toggle('hidden'); return; }

    const modal = document.createElement('div');
    modal.id = 'shortcuts-modal';
    modal.className = 'modal';
    modal.onclick = (e) => { if (e.target === modal) modal.classList.add('hidden'); };
    modal.innerHTML = `
        <div class="modal-content" style="max-width: 360px;">
            <h3>Keyboard Shortcuts</h3>
            <div style="font-size: 13px; line-height: 2;">
                <div><kbd>/</kbd> Focus search</div>
                <div><kbd>c</kbd> Compose email</div>
                <div><kbd>g d</kbd> Go to Dashboard</div>
                <div><kbd>g t</kbd> Go to Tasks</div>
                <div><kbd>g l</kbd> Go to Calendar</div>
                <div><kbd>Esc</kbd> Close modals</div>
                <div><kbd>?</kbd> This help</div>
            </div>
            <div class="form-actions"><button class="btn btn-sm" onclick="document.getElementById('shortcuts-modal').classList.add('hidden')">Close</button></div>
        </div>
    `;
    document.body.appendChild(modal);
}
