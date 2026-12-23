const CAB_API = '/api/v1';
const CAB_TOKEN_KEY = 'parent_token';

const cabGetToken  = () => localStorage.getItem(CAB_TOKEN_KEY);
const cabSetToken  = (t) => localStorage.setItem(CAB_TOKEN_KEY, t);
const cabClearToken = () => localStorage.removeItem(CAB_TOKEN_KEY);

function cabShowError(el, msg) {
    if (!el) return;
    if (!msg) { el.style.display = 'none'; el.textContent = ''; return; }
    el.style.display = 'block';
    el.textContent = msg;
}

async function cabFetch(path, opts = {}) {
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    const t = cabGetToken();
    if (t) headers['Authorization'] = `Bearer ${t}`;
    const res = await fetch(`${CAB_API}${path}`, { ...opts, headers });
    if (res.status === 401) {
        cabClearToken();
        window.location.href = '/cabinet/login/';
        throw new Error('unauthorized');
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
}

/* ============ LOGIN ============ */
function initCabinetLogin() {
    const form = document.getElementById('cabinetLoginForm');
    if (!form) return;
    const errBox = document.getElementById('cabinetLoginError');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;
        cabShowError(errBox, '');

        try {
            const res = await fetch(`${CAB_API}/parent-auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: form.email.value.trim(),
                    password: form.password.value,
                }),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.detail || 'Неверный email или пароль');
            cabSetToken(data.access_token);
            window.location.href = '/cabinet/';
        } catch (err) {                     // ← параметр err
            cabShowError(errBox, err?.message || 'Ошибка входа');
        } finally {
            btn.disabled = false;
        }
    });
}

/* ============ REGISTER ============ */
function initCabinetRegister() {
    const form = document.getElementById('cabinetRegisterForm');
    if (!form) return;
    const errBox = document.getElementById('cabinetRegisterError');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;
        cabShowError(errBox, '');

        try {
            const res = await fetch(`${CAB_API}/parent-auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: form.email.value.trim(),
                    password: form.password.value,
                    full_name: form.full_name.value.trim(),
                    phone: form.phone.value.trim(),
                    invite_code: form.invite_code.value.trim(),
                }),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(
                Array.isArray(data.detail)
                    ? data.detail.map(d => `${d.loc?.[-1]}: ${d.msg}`).join('; ')
                    : (data.detail || 'Ошибка регистрации')
            );
            cabSetToken(data.access_token);
            window.location.href = '/cabinet/';
        } catch (err) {                     // ← параметр err
            cabShowError(errBox, err?.message || 'Ошибка регистрации');
        } finally {
            btn.disabled = false;
        }
    });
}

/* ============ PROFILE ============ */
async function loadCabinetProfile() {
    const host = document.getElementById('playerCard');
    if (!host) return;
    if (!cabGetToken()) { window.location.href = '/cabinet/login/'; return; }

    try {
        const p = await cabFetch('/me/player');
        host.innerHTML = `
            <div class="player-header">
                ${p.photo_url
                    ? `<img class="player-photo" src="${p.photo_url}" alt="">`
                    : `<div class="player-photo"></div>`}
                <div>
                    <h1 style="margin: 0;">${p.first_name} ${p.last_name}</h1>
                    ${p.birth_date ? `<p>Дата рождения: ${p.birth_date}</p>` : ''}
                    ${p.is_hidden ? `<p><span class="badge">Скрыт из публичных рейтингов</span></p>` : ''}
                </div>
            </div>
        `;
    } catch (e) {
        host.innerHTML = `<p class="form-hint">${e.message}</p>`;
    }
}

/* ============ RESULTS ============ */
async function loadCabinetResults() {
    const host = document.getElementById('resultsTable');
    if (!host) return;
    if (!cabGetToken()) { window.location.href = '/cabinet/login/'; return; }

    try {
        const rows = await cabFetch('/me/player/results');
        if (!rows.length) { host.innerHTML = '<p>Пока нет результатов.</p>'; return; }
        host.innerHTML = `
            <table>
                <thead><tr>
                    <th>Дата</th><th>Тест</th><th>Раздел</th>
                    <th>Качество</th><th>Результат</th>
                </tr></thead>
                <tbody>
                    ${rows.map(r => `
                        <tr>
                            <td>${r.test_date}</td>
                            <td>${r.test_name}</td>
                            <td>${r.section || '—'}</td>
                            <td>${r.physical_quality || '—'}</td>
                            <td>${r.value}${r.unit ? ' ' + r.unit : ''}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (e) {
        host.innerHTML = `<p class="form-hint">${e.message}</p>`;
    }
}

/* ============ PROGRESS ============ */
async function loadCabinetProgress() {
    const host = document.getElementById('progressList');
    if (!host) return;
    if (!cabGetToken()) { window.location.href = '/cabinet/login/'; return; }

    try {
        const items = await cabFetch('/me/player/progress');
        if (!items.length) { host.innerHTML = '<p>Пока нет данных о прогрессе.</p>'; return; }
        host.innerHTML = items.map(it => `
            <div class="progress-block">
                <h3>${it.test_name}</h3>
                <div class="progress-points">
                    ${it.points.map(p => `
                        <div class="progress-point">
                            <span class="date">${p.date}</span>${p.value}
                        </div>
                    `).join('')}
                </div>
            </div>
        `).join('');
    } catch (e) {
        host.innerHTML = `<p class="form-hint">${e.message}</p>`;
    }
}

/* ============ LOGOUT ============ */
function initCabinetLogout() {
    document.querySelectorAll('[data-cabinet-logout]').forEach(el => {
        el.addEventListener('click', (e) => {
            e.preventDefault();
            cabClearToken();
            window.location.href = '/cabinet/login/';
        });
    });
}

/* ============ BOOTSTRAP ============ */
document.addEventListener('DOMContentLoaded', () => {
    initCabinetLogin();
    initCabinetRegister();
    initCabinetLogout();
    loadCabinetProfile();
    loadCabinetResults();
    loadCabinetProgress();
});