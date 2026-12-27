const audioPlayer = document.getElementById('audio-player');
class WindowManager {
    constructor() {
        this.windows = new Map();
        this.zIndexBase = 3000;
        this.nextId = 1;
        this.activeAppKey = null;
    }
    open(app, options) {
        options = options || {};
        const appKey = String(app.id);
        if (this.windows.has(appKey)) {
            const win = this.windows.get(appKey);
            if (win.element.classList.contains('minimized')) {
                win.element.classList.remove('minimized');
            }
            this._focusWindow(win);
            return win;
        }
        if (this._isBlockedFromIframe(app.url)) {
            window.open(app.url, '_blank');
            return null;
        }
        const id = this.nextId++;
        const win = this._createWindowElement(id, app, options);
        document.body.appendChild(win.element);
        this.windows.set(appKey, win);
        this._focusWindow(win);
        this._bindWindowEvents(win);
        return win;
    }
    close(appKey) {
        const win = this.windows.get(String(appKey));
        if (!win) return;
        if (win.element.classList.contains('closing')) return;
        fetch('/api/ui/sound/close').catch(() => {});
        win.element.classList.add('closing');
        setTimeout(() => {
            try {
                const iframe = win.element.querySelector('iframe');
                if (iframe) iframe.src = 'about:blank';
            } catch (e) {}
            win.element.remove();
            this.windows.delete(String(appKey));
            if (this.activeAppKey === String(appKey)) {
                this.activeAppKey = null;
            }
        }, 200);
    }
    openInNewTab(appKey) {
        const win = this.windows.get(String(appKey));
        if (!win || !win.app || !win.app.url) return false;
        window.open(win.app.url, '_blank');
        return true;
    }
    _createWindowElement(id, app, options) {
        const element = document.createElement('div');
        element.className = 'free-window';
        element.dataset.windowId = String(id);
        element.dataset.appId = String(app.id);
        const defaultW = Math.min(1280, window.innerWidth - 40);
        const defaultH = Math.min(720, window.innerHeight - 120);
        const w = options.width || defaultW;
        const h = options.height || defaultH;
        const offset = (this.windows.size % 6) * 32;
        const x = options.x !== undefined ? options.x : (60 + offset);
        const y = options.y !== undefined ? options.y : (70 + offset);
        const maxLeft = Math.max(10, window.innerWidth - w - 10);
        const maxTop  = Math.max(10, window.innerHeight - h - 10);
        element.style.cssText =
            'width:' + w + 'px;' +
            'height:' + h + 'px;' +
            'left:' + Math.min(x, maxLeft) + 'px;' +
            'top:' + Math.min(y, maxTop) + 'px;';
        const safeTitle = this._escapeHtml(app.title || app.name);
        const safeUrl = this._escapeAttr(app.url);
        element.innerHTML =
            '<div class="free-window-header">' +
                '<div class="free-window-drag-dots"><span></span><span></span><span></span></div>' +
                '<div class="free-window-title">' + safeTitle + '</div>' +
                '<div class="free-window-controls">' +
                    '<button class="free-window-btn newtab" title="在新标签页打开">⧉</button>' +
                    '<div class="free-window-divider"></div>' +
                    '<button class="free-window-btn minimize" title="最小化">─</button>' +
                    '<button class="free-window-btn maximize" title="最大化">\ue067</button>' +
                    '<button class="free-window-btn close" title="关闭">\ue019</button>' +
                '</div>' +
            '</div>' +
            '<div class="free-window-body">' +
                '<iframe src="' + safeUrl + '" ' +
                    'sandbox="allow-same-origin allow-scripts allow-popups allow-forms allow-modals" ' +
                    'loading="lazy" ' +
                    'referrerpolicy="no-referrer" ' +
                    'allow="camera; microphone; geolocation; fullscreen; autoplay">' +
                '</iframe>' +
            '</div>' +
            '<div class="free-window-resize-handle"></div>';
        return { element: element, app: app, id: id };
    }
    _bindWindowEvents(win) {
        const header = win.element.querySelector('.free-window-header');
        const resizeHandle = win.element.querySelector('.free-window-resize-handle');
        const btnNewTab = win.element.querySelector('.newtab');
        const btnMin = win.element.querySelector('.minimize');
        const btnMax = win.element.querySelector('.maximize');
        const btnClose = win.element.querySelector('.close');
        win.element.addEventListener('mousedown', (e) => {
            this._focusWindow(win);
        }, true);
        win.element.addEventListener('touchstart', (e) => {
            this._focusWindow(win);
        }, { passive: true, capture: true });
        this._bindDrag(header, win.element, win);
        this._bindResize(resizeHandle, win.element, win);
        btnNewTab.addEventListener('click', (e) => {
            e.stopPropagation();
            e.preventDefault();
            if (win.app && win.app.url) {
                window.open(win.app.url, '_blank');
            }
        });
        btnNewTab.addEventListener('mousedown', (e) => e.stopPropagation());
        btnNewTab.addEventListener('dblclick', (e) => e.stopPropagation());
        btnMin.addEventListener('click', (e) => {
            e.stopPropagation();
            win.element.classList.remove('maximized');
            const nowMinimized = win.element.classList.toggle('minimized');
            if (!nowMinimized) {
                this._focusWindow(win);
            }
        });
        btnMax.addEventListener('click', (e) => {
            e.stopPropagation();
            win.element.classList.remove('minimized');
            win.element.classList.toggle('maximized');
            win.element.classList.remove('win-pop');
            void win.element.offsetWidth;
            win.element.classList.add('win-pop');
            if (!win.element.classList.contains('maximized')) {
                this._focusWindow(win);
            }
        });
        btnClose.addEventListener('click', (e) => {
            e.stopPropagation();
            this.close(String(win.app.id));
        });
    }
    _bindDrag(handle, target, win) {
        let startX, startY, startLeft, startTop, dragging = false;
        const self = this;
        const onStart = (clientX, clientY) => {
            if (target.classList.contains('maximized')) return;
            dragging = true;
            startX = clientX;
            startY = clientY;
            startLeft = target.offsetLeft;
            startTop = target.offsetTop;
            target.classList.add('dragging');
            self._focusWindow(win);
            document.body.style.userSelect = 'none';
        };
        const onMove = (clientX, clientY) => {
            if (!dragging) return;
            const dx = clientX - startX;
            const dy = clientY - startY;
            let newLeft = startLeft + dx;
            let newTop = startTop + dy;
            const maxLeft = window.innerWidth - 60;
            const maxTop = window.innerHeight - 60;
            newLeft = Math.max(-target.offsetWidth + 100, Math.min(newLeft, maxLeft));
            newTop = Math.max(0, Math.min(newTop, maxTop));
            target.style.left = newLeft + 'px';
            target.style.top = newTop + 'px';
        };
        const onEnd = () => {
            if (!dragging) return;
            dragging = false;
            target.classList.remove('dragging');
            document.body.style.userSelect = '';
        };
        handle.addEventListener('mousedown', (e) => {
            if (e.button !== 0) return;
            if (e.target.closest('.free-window-btn')) return;
            e.preventDefault();
            onStart(e.clientX, e.clientY);
            const moveHandler = (ev) => onMove(ev.clientX, ev.clientY);
            const upHandler = () => {
                onEnd();
                document.removeEventListener('mousemove', moveHandler);
                document.removeEventListener('mouseup', upHandler);
            };
            document.addEventListener('mousemove', moveHandler);
            document.addEventListener('mouseup', upHandler);
        });
        handle.addEventListener('touchstart', (e) => {
            if (e.target.closest('.free-window-btn')) return;
            const touch = e.touches[0];
            if (!touch) return;
            onStart(touch.clientX, touch.clientY);
            const moveHandler = (ev) => {
                const t = ev.touches[0];
                if (!t) return;
                onMove(t.clientX, t.clientY);
                ev.preventDefault();
            };
            const upHandler = () => {
                onEnd();
                document.removeEventListener('touchmove', moveHandler);
                document.removeEventListener('touchend', upHandler);
            };
            document.addEventListener('touchmove', moveHandler, { passive: false });
            document.addEventListener('touchend', upHandler);
        }, { passive: false });
    }
    _bindResize(handle, target, win) {
        let startX, startY, startW, startH, resizing = false;
        const self = this;
        const onStart = (clientX, clientY) => {
            if (target.classList.contains('maximized')) return;
            resizing = true;
            startX = clientX;
            startY = clientY;
            startW = target.offsetWidth;
            startH = target.offsetHeight;
            target.classList.add('resizing');
            self._focusWindow(win);
            document.body.style.userSelect = 'none';
        };
        const onMove = (clientX, clientY) => {
            if (!resizing) return;
            const dw = clientX - startX;
            const dh = clientY - startY;
            const newW = Math.max(260, startW + dw);
            const newH = Math.max(160, startH + dh);
            target.style.width = newW + 'px';
            target.style.height = newH + 'px';
        };
        const onEnd = () => {
            if (!resizing) return;
            resizing = false;
            target.classList.remove('resizing');
            document.body.style.userSelect = '';
        };
        handle.addEventListener('mousedown', (e) => {
            e.preventDefault();
            e.stopPropagation();
            onStart(e.clientX, e.clientY);
            const moveHandler = (ev) => onMove(ev.clientX, ev.clientY);
            const upHandler = () => {
                onEnd();
                document.removeEventListener('mousemove', moveHandler);
                document.removeEventListener('mouseup', upHandler);
            };
            document.addEventListener('mousemove', moveHandler);
            document.addEventListener('mouseup', upHandler);
        });
        handle.addEventListener('touchstart', (e) => {
            e.stopPropagation();
            const touch = e.touches[0];
            if (!touch) return;
            onStart(touch.clientX, touch.clientY);
            const moveHandler = (ev) => {
                const t = ev.touches[0];
                if (!t) return;
                onMove(t.clientX, t.clientY);
                ev.preventDefault();
            };
            const upHandler = () => {
                onEnd();
                document.removeEventListener('touchmove', moveHandler);
                document.removeEventListener('touchend', upHandler);
            };
            document.addEventListener('touchmove', moveHandler, { passive: false });
            document.addEventListener('touchend', upHandler);
        }, { passive: false });
    }
    _focusWindow(win) {
        if (!win || !win.element) return;
        for (const entry of this.windows.values()) {
            if (entry.element) entry.element.classList.remove('active');
        }
        win.element.classList.add('active');
        this.zIndexBase++;
        win.element.style.zIndex = this.zIndexBase;
        this.activeAppKey = String(win.app.id);
    }
    _isBlockedFromIframe(url) {
        if (!url) return false;
        const blockedPatterns = ['ys.mihoyo.com', 'sr.mihoyo.com', 'slowroads.io'];
        const lower = String(url).toLowerCase();
        return blockedPatterns.some(p => lower.indexOf(p) !== -1);
    }
    _escapeHtml(str) {
        if (str === null || str === undefined) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }
    _escapeAttr(str) {
        if (str === null || str === undefined) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/"/g, '&quot;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }
}
const windowManager = new WindowManager();
let isLockscreenActive = false;
let loopMode = 0;
let lastPlayedIndex = null;
let lyricLines = [];
let lyricIndex = -1;
let lyricKey = null;
let dockFirstRender = true;
let lastGearBadgeValue = null;
const carStaticImg = document.getElementById('car-static-img');
const carDriveVideo = document.getElementById('car-drive-video');
const carReverseVideo = document.getElementById('car-reverse-video');
const carLeftVideo = document.getElementById('car-left-video');
const carRightVideo = document.getElementById('car-right-video');
let dragState = {
    draggedCard: null,
    ghostElement: null,
    dragData: null,
    isDragging: false
};
const LOCKABLE_CATEGORIES = ['影音', '游戏', '健康'];
let currentGearCache = 'P';
const VOICE_USER_AVATAR = '/api/static/ch/user_head.png';
const VOICE_ASST_AVATAR = '/api/static/ch/asst_head.png';
let _lastVoicePhase = null;
function _renderVoiceAvatar(phase) {
    if (phase === _lastVoicePhase) return;
    _lastVoicePhase = phase;
    const emojiEl = document.getElementById('voice-bubble-emoji');
    if (!emojiEl) return;
    emojiEl.classList.remove('thinking-avatar');
    if (phase === 'listening') {
        emojiEl.classList.remove('has-avatar');
        emojiEl.textContent = '\ue03d';
    } else if (phase === 'thinking') {
        emojiEl.classList.add('has-avatar', 'thinking-avatar');
        emojiEl.innerHTML = `<span class="avatar-ring"></span><img src="${VOICE_USER_AVATAR}" alt="用户" onerror="this.parentElement.classList.remove('has-avatar','thinking-avatar');this.parentElement.textContent='\ue066'">`;
    } else if (phase === 'user_text') {
        emojiEl.classList.add('has-avatar');
        emojiEl.innerHTML = `<img src="${VOICE_USER_AVATAR}" alt="用户" onerror="this.parentElement.classList.remove('has-avatar');this.parentElement.textContent='\ue066'">`;
    } else if (phase === 'ai_reply') {
        emojiEl.classList.add('has-avatar');
        emojiEl.innerHTML = `<img src="${VOICE_ASST_AVATAR}" alt="助手" onerror="this.parentElement.classList.remove('has-avatar');this.parentElement.textContent='\ue007'">`;
    } else {
        emojiEl.classList.remove('has-avatar');
        emojiEl.textContent = '\ue011';
    }
}
function updateVoiceBubble(state) {
    const bubble = document.getElementById('voice-bubble');
    if (!bubble) return;
    const bar = document.querySelector('.status-bar');
    const voiceActive = !!(state && state.awake && state.phase && state.phase !== 'idle');
    if (bar) bar.classList.toggle('voice-active', voiceActive);
    if (!voiceActive) {
        bubble.classList.remove('active');
        bubble.classList.remove('thinking');
        return;
    }
    let text = '';
    if (state.phase === 'listening') {
        text = '我在听，您请说';
    } else if (state.phase === 'thinking') {
        text = state.user_text || '让我想想';
    } else if (state.phase === 'user_text') {
        text = state.user_text || '';
    } else if (state.phase === 'ai_reply') {
        text = state.ai_text || '';
    }
    if (!text) {
        bubble.classList.remove('active');
        return;
    }
    bubble.classList.toggle('thinking', state.phase === 'thinking');
    _renderVoiceAvatar(state.phase);
    const textEl = bubble.querySelector('.voice-bubble-text');
    if (textEl) textEl.textContent = text;
    bubble.classList.add('active');
}
async function pollVoiceUiStatus() {
    try {
        const data = await fetchApi('/api/voice/ui-status');
        updateVoiceBubble(data);
    } catch (e) {
    }
}
async function fetchTimeWallpaper() {
    try {
        const r = await fetch('/api/wallpaper/time', { cache: 'no-store' });
        const d = await r.json();
        if (d && d.url) {
            const wall = document.getElementById('lockscreen-wallpaper');
            if (wall) {
                wall.style.backgroundImage = `url('${d.url}?v=${Date.now()}')`;
                wall.style.backgroundSize = 'cover';
                wall.style.backgroundPosition = 'center';
                wall.style.backgroundRepeat = 'no-repeat';
            }
        }
    } catch (e) {
        console.warn('壁纸获取失败', e);
    }
}
function initDragSort() {
    const container = document.getElementById('main-content');
    const cards = container.querySelectorAll('.card[draggable="true"]');
    cards.forEach(card => {
        card.addEventListener('dragstart', onDragStart);
        card.addEventListener('dragend', onDragEnd);
        card.addEventListener('dragover', onDragOver);
        card.addEventListener('dragleave', onDragLeave);
        card.addEventListener('drop', onDrop);
    });
}
function onDragStart(e) {
    const card = e.target.closest('.card');
    if (!card) return;
    dragState.draggedCard = card;
    dragState.dragData = {
        index: Array.from(document.getElementById('main-content').children).indexOf(card)
    };
    dragState.isDragging = true;
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', card.dataset.card);
    card.classList.add('dragging');
    const ghost = card.cloneNode(true);
    ghost.classList.add('drag-ghost');
    ghost.style.width = card.offsetWidth + 'px';
    ghost.style.height = card.offsetHeight + 'px';
    ghost.style.position = 'fixed';
    ghost.style.pointerEvents = 'none';
    ghost.style.opacity = '0.95';
    ghost.style.transform = 'rotate(2deg) scale(1.02)';
    ghost.style.zIndex = '9999';
    ghost.style.borderColor = '#60a5fa';
    ghost.style.borderWidth = '2px';
    ghost.style.borderStyle = 'solid';
    ghost.style.borderRadius = '14px';
    ghost.style.background = 'rgba(30,41,59,0.9)';
    ghost.style.backdropFilter = 'blur(15px)';
    ghost.style.boxShadow = '0 20px 60px rgba(0,0,0,0.6)';
    document.body.appendChild(ghost);
    dragState.ghostElement = ghost;
    const rect = card.getBoundingClientRect();
    ghost.style.left = rect.left + 'px';
    ghost.style.top = rect.top + 'px';
    ghost.style.width = rect.width + 'px';
    ghost.style.height = rect.height + 'px';
    e.dataTransfer.setDragImage(ghost, rect.width/2, rect.height/2);
    setTimeout(() => {
        if (dragState.ghostElement) {
            dragState.ghostElement.remove();
            dragState.ghostElement = null;
        }
    }, 0);
}
function onDragEnd(e) {
    const card = e.target.closest('.card');
    if (card) {
        card.classList.remove('dragging');
    }
    document.querySelectorAll('.card.drag-over, .card.drag-over-before, .card.drag-over-after').forEach(el => {
        el.classList.remove('drag-over', 'drag-over-before', 'drag-over-after');
    });
    dragState.draggedCard = null;
    dragState.dragData = null;
    dragState.isDragging = false;
    if (dragState.ghostElement) {
        dragState.ghostElement.remove();
        dragState.ghostElement = null;
    }
}
function onDragOver(e) {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    const targetCard = e.target.closest('.card');
    if (!targetCard || targetCard === dragState.draggedCard) return;
    const container = document.getElementById('main-content');
    const cards = container.querySelectorAll('.card');
    const targetIndex = Array.from(cards).indexOf(targetCard);
    const draggedIndex = dragState.dragData ? dragState.dragData.index : -1;
    cards.forEach(c => c.classList.remove('drag-over', 'drag-over-before', 'drag-over-after'));
    const rect = targetCard.getBoundingClientRect();
    const midY = rect.top + rect.height / 2;
    if (e.clientY < midY) {
        targetCard.classList.add('drag-over-before');
        if (draggedIndex > targetIndex) {
            targetCard.classList.add('drag-over');
        }
    } else {
        targetCard.classList.add('drag-over-after');
        if (draggedIndex < targetIndex) {
            targetCard.classList.add('drag-over');
        }
    }
}
function onDragLeave(e) {
    const targetCard = e.target.closest('.card');
    if (!targetCard) return;
    const related = e.relatedTarget;
    if (related && targetCard.contains(related)) return;
    targetCard.classList.remove('drag-over', 'drag-over-before', 'drag-over-after');
}
function onDrop(e) {
    e.preventDefault();
    const targetCard = e.target.closest('.card');
    if (!targetCard || targetCard === dragState.draggedCard) {
        document.querySelectorAll('.card.drag-over, .card.drag-over-before, .card.drag-over-after').forEach(el => {
            el.classList.remove('drag-over', 'drag-over-before', 'drag-over-after');
        });
        return;
    }
    const container = document.getElementById('main-content');
    const cards = container.querySelectorAll('.card');
    const targetIndex = Array.from(cards).indexOf(targetCard);
    const draggedIndex = dragState.dragData ? dragState.dragData.index : -1;
    if (draggedIndex === -1 || draggedIndex === targetIndex) {
        cards.forEach(c => c.classList.remove('drag-over', 'drag-over-before', 'drag-over-after'));
        return;
    }
    const rect = targetCard.getBoundingClientRect();
    const midY = rect.top + rect.height / 2;
    let insertBefore = e.clientY < midY;
    if (draggedIndex > targetIndex && insertBefore) {
        container.insertBefore(dragState.draggedCard, targetCard);
    } else if (draggedIndex < targetIndex && !insertBefore) {
        container.insertBefore(dragState.draggedCard, targetCard.nextSibling);
    } else if (draggedIndex > targetIndex && !insertBefore) {
        container.insertBefore(dragState.draggedCard, targetCard.nextSibling);
    } else if (draggedIndex < targetIndex && insertBefore) {
        container.insertBefore(dragState.draggedCard, targetCard);
    } else {
        if (insertBefore) {
            container.insertBefore(dragState.draggedCard, targetCard);
        } else {
            container.insertBefore(dragState.draggedCard, targetCard.nextSibling);
        }
    }
    cards.forEach(c => c.classList.remove('drag-over', 'drag-over-before', 'drag-over-after'));
    dragState.draggedCard.classList.remove('dragging');
    saveCardOrder();
    const newIndex = Array.from(container.children).indexOf(dragState.draggedCard);
    dragState.dragData.index = newIndex;
    adjustCardFlex();
}
function saveCardOrder() {
    const container = document.getElementById('main-content');
    const cards = container.querySelectorAll('.card');
    const order = Array.from(cards).map(card => card.dataset.card);
    try {
        localStorage.setItem('cardOrder', JSON.stringify(order));
    } catch (e) {}
}
function loadCardOrder() {
    try {
        const saved = localStorage.getItem('cardOrder');
        if (!saved) return false;
        const order = JSON.parse(saved);
        const container = document.getElementById('main-content');
        const cards = container.querySelectorAll('.card');
        const cardMap = {};
        cards.forEach(card => {
            cardMap[card.dataset.card] = card;
        });
        let allFound = true;
        order.forEach(id => {
            if (!cardMap[id]) allFound = false;
        });
        if (!allFound || order.length !== cards.length) return false;
        const fragment = document.createDocumentFragment();
        order.forEach(id => {
            if (cardMap[id]) {
                fragment.appendChild(cardMap[id]);
            }
        });
        container.innerHTML = '';
        container.appendChild(fragment);
        return true;
    } catch (e) {
        return false;
    }
}
function adjustCardFlex() {
    const container = document.getElementById('main-content');
    const cards = container.querySelectorAll('.card');
    cards.forEach(card => {
        card.style.flex = '';
    });
    if (cards.length === 0) return;
    cards.forEach(card => {
        const type = card.dataset.card;
        let flexValue = '1';
        if (type === 'vehicle') flexValue = '0.79';
        else if (type === 'radar') flexValue = '2';
        else if (type === 'music') flexValue = '1';
        card.style.flex = flexValue;
    });
}
async function init() {
    loadCardOrder();
    adjustCardFlex();
    initDragSort();
    bindEvents();
    (function bindAvatarMenu(){
        const avatarBtn = document.getElementById('user-avatar-btn');
        const dropdown  = document.getElementById('avatarDropdown');
        if (!avatarBtn || !dropdown) return;
        avatarBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            dropdown.classList.toggle('show');
        });
        document.addEventListener('click', (e) => {
            if (!dropdown.contains(e.target) && !avatarBtn.contains(e.target)) {
                dropdown.classList.remove('show');
            }
        });
        dropdown.querySelectorAll('.avatar-dropdown-item').forEach(btn => {
            btn.addEventListener('click', () => dropdown.classList.remove('show'));
        });
    })();
    bindMobilePromptEvents();
    checkMobilePrompt();
    fetchTimeWallpaper();
    setInterval(() => { if (isLockscreenActive) fetchTimeWallpaper(); }, 60000);
    await fetchLoopMode();
    await Promise.all([
        fetchWeatherData(),
        fetchAppsData(),
        fetchPlaylist(),
        fetchVehicleData()
    ]);
    setInterval(fetchWeatherData, 600000);
    setInterval(fetchAppsData, 600000);
    setInterval(() => fetchVehicleData(), 1000);
    setInterval(fetchRadarData, 1000);
    setInterval(fetchSystemStatus, 1000);
    setInterval(pollVoiceUiStatus, 1000);
    pollVoiceUiStatus();
    syncCarVideoSuspension();
}
let lastCarVideoKey = null;
let carVideoSuspended = false;
const carVideos = () => [carDriveVideo, carReverseVideo, carLeftVideo, carRightVideo];
function syncCarVideoSuspension() {
    const desktop = document.getElementById('osDesktop');
    const suspend = isLockscreenActive || document.hidden || !!(desktop && desktop.classList.contains('active'));
    if (suspend === carVideoSuspended) return;
    carVideoSuspended = suspend;
    carVideos().forEach(v => {
        if (!v) return;
        if (suspend) {
            if (!v.paused) v.pause();
        } else if (v.style.display === 'block' && v.paused) {
            v.play().catch(() => {});
        }
    });
}
function playCarVideo(video, label) {
    if (!video || carVideoSuspended) return;
    video.play().catch(e => console.log(label + '视频播放失败:', e));
}
function updateCarDisplayByGear(gear, direction) {
    const key = (gear || '') + '|' + (direction || '');
    if (lastCarVideoKey === key) return;
    lastCarVideoKey = key;
    carStaticImg.style.display = 'none';
    carVideos().forEach(v => {
        v.style.display = 'none';
        if (!v.paused) v.pause();
    });
    if (gear === 'P') {
        carStaticImg.style.display = 'block';
        return;
    }
    if (direction === 'left') {
        carLeftVideo.style.display = 'block';
        playCarVideo(carLeftVideo, '左转');
    } else if (direction === 'right') {
        carRightVideo.style.display = 'block';
        playCarVideo(carRightVideo, '右转');
    } else if (gear === 'D') {
        carDriveVideo.style.display = 'block';
        playCarVideo(carDriveVideo, '前进');
    } else if (gear === 'R') {
        carReverseVideo.style.display = 'block';
        playCarVideo(carReverseVideo, '后退');
    } else {
        carStaticImg.style.display = 'block';
    }
}
function setCarVideoRateBySpeed() {
    if (!carDriveVideo) return;
    const gear = globalState.vehicle.gear;
    const speedStr = globalState.vehicle.speed_x;
    if (gear !== 'D') {
        if (carDriveVideo.playbackRate !== 1.0) {
            carDriveVideo.playbackRate = 1.0;
        }
        return;
    }
    let speedKmh = 0;
    if (speedStr) {
        const match = speedStr.match(/(\d+(?:\.\d+)?)/);
        if (match) speedKmh = parseFloat(match[1]);
    }
    let rate = speedKmh * (12 / 120);
    if (rate < 0.5) rate = 0.5;
    if (rate > 120) rate = 120;
    if (isNaN(rate)) rate = 1.0;
    if (Math.abs(carDriveVideo.playbackRate - rate) > 0.01) {
        carDriveVideo.playbackRate = rate;
    }
}
function getLoopModeIcon() {
    switch(loopMode) {
        case 0: return '\ue056';
        case 1: return '\ue057';
        case 2: return '\ue060';
        default: return '\ue056';
    }
}
function updateLoopModeButton() {
    const loopBtns = document.querySelectorAll('#loop-mode-btn, #extended-loop-mode-btn');
    loopBtns.forEach(btn => {
        if (btn) btn.textContent = getLoopModeIcon();
    });
}
function toggleLoopMode() {
    loopMode = (loopMode + 1) % 3;
    updateLoopModeButton();
    fetchApi('/api/media/loop-mode', 'POST', { mode: loopMode });
}
function getNextSongIndex(currentIndex, playlistLength) {
    if (playlistLength === 0) return -1;
    switch(loopMode) {
        case 1:
            return currentIndex;
        case 2: {
            let nextIndex;
            do {
                nextIndex = Math.floor(Math.random() * playlistLength);
            } while (playlistLength > 1 && nextIndex === lastPlayedIndex);
            lastPlayedIndex = nextIndex;
            return nextIndex;
        }
        case 0:
        default:
            return (currentIndex + 1) % playlistLength;
    }
}
async function checkAppLockedByGear(app) {
    if (!app || !app.category) return false;
    if (LOCKABLE_CATEGORIES.indexOf(app.category) === -1) return false;
    if (currentGearCache && currentGearCache !== 'P') {
        return true;
    }
    try {
        const d = await fetchApi('/api/apps/check-lock');
        if (d && d.gear) {
            currentGearCache = d.gear;
            return d.gear !== 'P';
        }
    } catch (e) { }
    return false;
}
function showGearLockedToast(app) {
    const category = (app && app.category) ? app.category : '该';
    alert('车辆行驶中\n\n' + category + '类应用（' + (app ? app.name : '') + '）仅在停车 P 档时可使用');
}
async function checkAndExecuteAppAction(app) {
    try {
        const locked = await checkAppLockedByGear(app);
        if (locked) {
            showGearLockedToast(app);
            return;
        }
    } catch (e) {
        console.warn('挡位校验失败:', e);
    }
    executeAppAction(app);
}
function executeAppAction(app) {
    const action = app.action;
    const url = app.url;
    const title = app.title || app.name;
    switch(action) {
        case 'window':
        case 'embedded':
            if (url) {
                fetch('/api/ui/sound/open').catch(() => {});
                windowManager.open({
                    id: app.id,
                    name: app.name,
                    icon: app.icon,
                    action: action,
                    url: url,
                    title: title
                });
            }
            break;
        case 'player_extended':
            document.getElementById('player-extended').classList.add('active');
            break;
        case 'os_desktop':
            openosDesktop();
            break;
        default:
            console.warn('未知的app动作:', action);
    }
}
function updateTime() {
    const now = new Date();
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    const timeStr = `${hours}:${minutes}`;
    document.getElementById('current-time').textContent = timeStr;
    const lockscreenTime = document.getElementById('lockscreen-time');
    if (lockscreenTime) lockscreenTime.textContent = timeStr;
    const lockscreenDate = document.getElementById('lockscreen-date');
    if (lockscreenDate) {
        const month = now.getMonth() + 1;
        const day = now.getDate();
        const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
        const weekday = weekdays[now.getDay()];
        lockscreenDate.innerHTML = `${weekday} ${month}/${day}`;
    }
}
setInterval(updateTime, 1000);
updateTime();
function toggleLockscreen() {
    const lockscreen = document.getElementById('lockscreen');
    isLockscreenActive = !isLockscreenActive;
    lockscreen.classList.toggle('active', isLockscreenActive);
    document.body.classList.toggle('lockscreen-open', isLockscreenActive);
    syncCarVideoSuspension();
    fetch('/api/ui/sound/' + (isLockscreenActive ? 'lock' : 'unlock')).catch(() => {});
    if (isLockscreenActive) {
        updateTime();
        fetchTimeWallpaper();
    }
}
let globalState = {
    vehicle: {},
    apps: [],
    allApps: [],
    playlist: [],
    currentVolume: 90,
    isPlaying: false,
    currentProgress: 0,
    isSeeking: false,
    currentSongUrl: null,
    systemStatus: { cpu_percent: 0, lan_ping_ms: 0 }
};
const radarConfig = {
    rings: 5,
    centerColor: '#00ff00',
    ringColor: 'rgba(0, 255, 0, 0.3)',
    trailLines: 35,
    trailAngleStep: 2
};
const radarState = {
    startTime: performance.now(),
    targets: [],
    carImg: null,
    lastDrawTime: 0
};
function initRadar(canvasId) {
    const canvas = document.getElementById(canvasId);
    const ctx = canvas.getContext('2d');
    const resize = () => {
        const size = canvas.parentElement.clientWidth;
        canvas.width = size;
        canvas.height = size;
    };
    window.addEventListener('resize', resize);
    resize();
    if (!radarState.carImg) {
        radarState.carImg = new Image();
        radarState.carImg.src = '/api/static/car_model.png';
    }
    return { canvas, ctx };
}
const mainRadar = initRadar('main-radar');
function drawRadar(radarObj) {
    const ctx = radarObj.ctx;
    const size = radarObj.canvas.width;
    if (!size || size < 60) return;
    const center = size / 2;
    const maxRadius = center - 25;
    ctx.clearRect(0, 0, size, size);
    ctx.lineWidth = 1;
    ctx.strokeStyle = radarConfig.ringColor;
    for (let i = 1; i <= radarConfig.rings; i++) {
        const r = (maxRadius / radarConfig.rings) * i;
        ctx.beginPath();
        ctx.arc(center, center, r, 0, Math.PI * 2);
        ctx.stroke();
    }
    ctx.beginPath();
    ctx.moveTo(center, 0); ctx.lineTo(center, size);
    ctx.moveTo(0, center); ctx.lineTo(size, center);
    ctx.stroke();
    const carImg = radarState.carImg;
    if (carImg && carImg.complete && carImg.naturalWidth > 0) {
        ctx.drawImage(carImg, center - 35, center - 50, 70, 100);
    } else {
        ctx.fillStyle = radarConfig.centerColor;
        ctx.beginPath();
        ctx.arc(center, center, 6, 0, Math.PI * 2);
        ctx.fill();
    }
    const elapsed = (performance.now() - radarState.startTime) / 1000;
    const totalDegrees = (elapsed * 180) % 360;
    for (let i = 0; i <= radarConfig.trailLines; i++) {
        let trailAngle = totalDegrees - i * radarConfig.trailAngleStep;
        const rad = (trailAngle - 90) * (Math.PI / 180);
        const opacity = 1 - (i / radarConfig.trailLines);
        ctx.strokeStyle = `rgba(0, 255, 0, ${opacity * 0.5})`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(center, center);
        ctx.lineTo(center + Math.cos(rad) * maxRadius, center + Math.sin(rad) * maxRadius);
        ctx.stroke();
    }
    radarState.targets.forEach(t => {
        const r = Math.min(t.dist, 1.0) * maxRadius;
        const rad = t.angle * (Math.PI / 180);
        const x = center + Math.cos(rad) * r;
        const y = center + Math.sin(rad) * r;
        const heightRatio = t.height_ratio || 0.1;
        const minFontSize = 26;
        const maxFontSize = 130;
        const fontSize = minFontSize + (maxFontSize - minFontSize) * Math.max(0, Math.min(1, (heightRatio - 0.1) / 0.9));
        ctx.font = `${fontSize}px Arial`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(t.emoji, x, y);
    });
}
function isRadarVisible() {
    if (document.hidden || isLockscreenActive) return false;
    const desktop = document.getElementById('osDesktop');
    if (desktop && desktop.classList.contains('active')) return false;
    const canvas = mainRadar && mainRadar.canvas;
    if (!canvas || !canvas.width) return false;
    return canvas.offsetParent !== null;
}
function animateRadar(timestamp) {
    requestAnimationFrame(animateRadar);
    if (!isRadarVisible()) return;
    if (radarState.lastDrawTime && timestamp - radarState.lastDrawTime < 33) return;
    radarState.lastDrawTime = timestamp;
    drawRadar(mainRadar);
}
requestAnimationFrame(animateRadar);
async function fetchApi(url, method = 'GET', data = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
    };
    if (data) options.body = JSON.stringify(data);
    try {
        const response = await fetch(url, options);
        return await response.json();
    } catch (error) {
        console.error(`请求${url}失败:`, error);
        return null;
    }
}
async function fetchRadarData() {
    try {
        const response = await fetch('/api/radar');
        const data = await response.json();
        radarState.targets = data.targets || [];
        const total = radarState.targets.length;
        document.getElementById('radar-total').innerHTML = `\ue06c 发现目标: ${total} 个`;
        const classNames = {0:"行人",1:"自行车",2:"汽车",3:"摩托车",5:"公交",6:"火车",7:"卡车",9:"红绿灯",11:"停车标志"};
        const classEmojis = {0:"\ue07c",1:"\ue005",2:"\ue00e",3:"\ue041",5:"\ue00c",6:"\ue070",7:"\ue072","9":"\ue06f","11":"\ue068"};
        let detail = "";
        for (const [cid, num] of Object.entries(data.counts || {})) {
            if (num > 0) detail += `${classEmojis[cid]} ${classNames[cid]}:${num} `;
        }
        document.getElementById('radar-detail').innerHTML = detail || "暂无目标";
    } catch (error) {
        console.error('获取雷达数据失败:', error);
    }
}
async function fetchWeatherData() {
    const data = await fetchApi('/api/weather');
    if (data) {
        document.getElementById('weather-info').textContent = data.display_text;
    }
}
async function fetchSystemStatus() {
    const data = await fetchApi('/api/system-status');
    if (data) {
        globalState.systemStatus = data;
        const cpuElement = document.getElementById('cpu-info');
        if (cpuElement) cpuElement.textContent = `\ue020 ${Math.round(data.cpu_percent)}%`;
        const tempElement = document.getElementById('temp-info');
        if (tempElement) {
            const temp = data.hardware_temp;
            if (temp !== undefined && temp !== null && temp !== '-' && temp !== '') {
                tempElement.textContent = `\ue06d ${temp}℃`;
                if (temp > 80) {
                    tempElement.style.color = '#ff0000';
                } else if (temp > 70) {
                    tempElement.style.color = '#ff8800';
                } else if (temp > 60) {
                    tempElement.style.color = '#ffcc00';
                } else {
                    tempElement.style.color = '#e2e8f0';
                }
            } else {
                tempElement.textContent = `\ue06d --℃`;
                tempElement.style.color = '#e2e8f0';
            }
        }
        const pingLevel = (ms) => {
            if (ms === undefined || ms === null || ms < 0 || ms >= 999) return 0;
            if (ms < 50) return 4;
            if (ms <= 100) return 3;
            if (ms <= 200) return 2;
            return 1;
        };
        const pingColor = (level) => level === 4 ? '#00ff00' : (level === 3 ? '#ffff00' : '#ff0000');
        const LanPingElement = document.getElementById('lan-ping-info');
        if (LanPingElement) {
            const level = pingLevel(data.lan_ping_ms);
            LanPingElement.innerHTML = level ? `${ico('wifi-' + level)} ${data.lan_ping_ms}ms` : ico('wifi-off');
            LanPingElement.style.color = pingColor(level);
        }
        const WanPingElement = document.getElementById('wan-ping-info');
        if (WanPingElement) {
            const level = pingLevel(data.wan_ping_ms);
            WanPingElement.innerHTML = level ? `${ico('signal-' + level)} ${data.wan_ping_ms}ms` : ico('signal-off');
            WanPingElement.style.color = pingColor(level);
        }
    }
}
function openosDesktop() {
    const desktop = document.getElementById('osDesktop');
    const grid = document.getElementById('osDesktopGrid');
    grid.innerHTML = '';
    globalState.allApps.forEach((app, idx) => {
        const appItem = document.createElement('div');
        appItem.className = 'desktop-app-item';
        appItem.style.animationDelay = Math.min(idx * 22, 420) + 'ms';
        const iconWrap = document.createElement('div');
        iconWrap.style.cssText =
            'position:relative;' +
            'display:inline-block;' +
            'line-height:0;' +
            'overflow:visible;';
        const iconContainer = document.createElement('div');
        iconContainer.className = 'desktop-app-icon';
        const iconImg = document.createElement('img');
        iconImg.src = `/api/icon/${app.icon}.png`;
        iconImg.className = 'desktop-app-icon-img';
        iconImg.alt = app.name;
        iconImg.onerror = function() {
            this.style.display = 'none';
            const fallback = document.createElement('div');
            fallback.className = 'desktop-app-icon-fallback';
            fallback.textContent = '\ue03f';
            this.parentElement.appendChild(fallback);
        };
        iconContainer.appendChild(iconImg);
        iconWrap.appendChild(iconContainer);
        if (app.category && LOCKABLE_CATEGORIES.indexOf(app.category) !== -1) {
            const pBadge = document.createElement('span');
            pBadge.textContent = 'P';
            pBadge.title = '仅停车 P 档可用';
            pBadge.style.cssText =
                'position:absolute;' +
                'right:-4px;' +
                'bottom:-4px;' +
                'width:22px;' +
                'height:22px;' +
                'border-radius:50%;' +
                'background:#007aff;' +
                'color:#ffffff;' +
                'font-size:12px;' +
                'font-weight:700;' +
                'line-height:1;' +
                'display:flex;' +
                'align-items:center;' +
                'justify-content:center;' +
                'border:2px solid #0f172a;' +
                'box-shadow:0 2px 8px rgba(0,122,255,0.6);' +
                'z-index:5;' +
                'pointer-events:none;' +
                'user-select:none;' +
                'box-sizing:border-box;' +
                'letter-spacing:0;';
            iconWrap.appendChild(pBadge);
        }
        const label = document.createElement('div');
        label.className = 'desktop-app-label';
        label.textContent = app.name;
        appItem.appendChild(iconWrap);
        appItem.appendChild(label);
        appItem.addEventListener('click', (e) => {
            e.stopPropagation();
            checkAndExecuteAppAction(app);
        });
        grid.appendChild(appItem);
    });
    desktop.classList.add('active');
    syncCarVideoSuspension();
}
function closeosDesktop() {
    document.getElementById('osDesktop').classList.remove('active');
    syncCarVideoSuspension();
}
async function fetchAppsData() {
    const data = await fetchApi('/api/apps');
    if (!data) return;
    globalState.allApps = data;
    globalState.apps = data.slice(0, 6);
    const dockContainer = document.getElementById('dock-apps');
    dockContainer.innerHTML = '';
    globalState.apps.forEach((app, idx) => {
        const dockItem = document.createElement('div');
        dockItem.className = 'dock-item';
        if (dockFirstRender) {
            dockItem.style.animationDelay = (idx * 45) + 'ms';
        } else {
            dockItem.style.animation = 'none';
        }
        const iconImg = document.createElement('img');
        iconImg.src = `/api/icon/${app.icon}.png`;
        iconImg.className = 'dock-icon-img';
        iconImg.alt = app.name;
        iconImg.onerror = function() {
            this.style.display = 'none';
            const fallback = document.createElement('span');
            fallback.className = 'dock-icon';
            fallback.textContent = '\ue03f';
            this.parentElement.insertBefore(fallback, this);
            this.remove();
        };
        const iconContainer = document.createElement('div');
        iconContainer.className = 'dock-icon';
        iconContainer.appendChild(iconImg);
        dockItem.appendChild(iconContainer);
        dockItem.addEventListener('click', (e) => {
            e.stopPropagation();
            checkAndExecuteAppAction(app);
        });
        dockContainer.appendChild(dockItem);
    });
    dockFirstRender = false;
}
async function fetchPlaylist() {
    const data = await fetchApi('/api/playlist');
    if (data) {
        globalState.playlist = data;
        renderPlaylist();
    }
}
let lastPlaylistSignature = null;
function renderPlaylist() {
    const container = document.getElementById('playlist-container');
    if (!container) return;
    const media = globalState.vehicle.media || {};
    const signature = JSON.stringify([
        globalState.playlist.map(s => [s.song, s.artist, s.album_art]),
        media.current_index,
        globalState.isPlaying
    ]);
    if (signature === lastPlaylistSignature) return;
    lastPlaylistSignature = signature;
    container.innerHTML = '';
    globalState.playlist.forEach((song, index) => {
        const isActive = index === (globalState.vehicle.media && globalState.vehicle.media.current_index);
        const item = document.createElement('div');
        item.className = `playlist-item ${isActive ? 'active' : ''}`;
        item.innerHTML = `
            <div class="playlist-item-cover">${song.album_art ? `<img src="${song.album_art}" onerror="this.parentElement.innerHTML='\ue042'">` : '\ue042'}</div>
            <div class="playlist-item-info">
                <div class="playlist-item-title">${escapeHtml(song.song)}</div>
                <div class="playlist-item-artist">${escapeHtml(song.artist)}</div>
            </div>
            ${isActive && globalState.isPlaying ? '<div class="playlist-item-playing">\ue04e 播放中</div>' : ''}
        `;
        item.addEventListener('click', () => playSongByIndex(index));
        container.appendChild(item);
    });
}
async function playSongByIndex(index) {
    const result = await fetchApi('/api/media/play-index', 'POST', { index: index });
    if (result) {
        await fetchVehicleData();
        loadAndPlaySong();
        renderPlaylist();
    }
}
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
let lastAlbumArtKey = null;
function updateAlbumArt(albumArtUrl) {
    const albumArtDiv = document.getElementById('album-art');
    const extendedCover = document.getElementById('extended-cover');
    if (!albumArtDiv || !extendedCover) return;
    const key = (albumArtUrl && albumArtUrl !== 'null') ? albumArtUrl : '';
    if (key === lastAlbumArtKey) return;
    lastAlbumArtKey = key;
    const content = key
        ? `<img src="${albumArtUrl}" style="width:100%;height:100%;object-fit:cover;" onerror="this.parentElement.innerHTML='\ue042'">`
        : '\ue042';
    albumArtDiv.innerHTML = content;
    extendedCover.innerHTML = content;
}
function loadAndPlaySong() {
    const currentIndex = globalState.vehicle.media && globalState.vehicle.media.current_index;
    if (currentIndex !== undefined && globalState.playlist[currentIndex]) {
        const song = globalState.playlist[currentIndex];
        const songUrl = `/api/music/${encodeURIComponent(song.filename)}`;
        if (globalState.currentSongUrl !== songUrl) {
            globalState.currentSongUrl = songUrl;
            audioPlayer.src = songUrl;
            audioPlayer.load();
        }
        if (globalState.isPlaying) {
            audioPlayer.play().catch(e => console.log('播放失败:', e));
        }
        const totalMinutes = Math.floor(song.duration / 60);
        const totalSeconds = song.duration % 60;
        const totalTimeStr = `${totalMinutes}:${String(totalSeconds).padStart(2, '0')}`;
        document.getElementById('total-time').textContent = totalTimeStr;
        document.getElementById('extended-total-time').textContent = totalTimeStr;
        if (lyricKey !== song.filename) {
            loadLyrics(song);
        }
    }
}
function syncProgressFromAudio() {
    if (!globalState.isSeeking && audioPlayer.duration && !isNaN(audioPlayer.duration)) {
        const progress = (audioPlayer.currentTime / audioPlayer.duration) * 100;
        globalState.currentProgress = progress;
        document.getElementById('progress').style.width = `${progress}%`;
        document.getElementById('extended-progress').style.width = `${progress}%`;
        const currentMinutes = Math.floor(audioPlayer.currentTime / 60);
        const currentSeconds = Math.floor(audioPlayer.currentTime % 60);
        const timeStr = `${currentMinutes}:${String(currentSeconds).padStart(2, '0')}`;
        document.getElementById('current-time-music').textContent = timeStr;
        document.getElementById('extended-current-time').textContent = timeStr;
        syncLyrics(audioPlayer.currentTime);
    }
}
function setAudioProgress(percent) {
    if (audioPlayer.duration && !isNaN(audioPlayer.duration)) {
        audioPlayer.currentTime = (percent / 100) * audioPlayer.duration;
    }
}
function renderLyricPane(index) {
    const prevEl = document.getElementById('lyrics-prev');
    const curEl = document.getElementById('lyrics-current');
    const nextEl = document.getElementById('lyrics-next');
    if (!prevEl || !curEl || !nextEl) return;
    if (!lyricLines.length) {
        prevEl.textContent = '';
        nextEl.textContent = '';
        curEl.classList.add('empty');
        curEl.textContent = '暂无歌词';
        return;
    }
    curEl.classList.remove('empty');
    if (index < 0) {
        prevEl.textContent = '';
        curEl.textContent = '· · ·';
        nextEl.textContent = lyricLines[0] ? lyricLines[0].text : '';
        return;
    }
    prevEl.textContent = index > 0 ? lyricLines[index - 1].text : '';
    curEl.textContent = lyricLines[index].text;
    nextEl.textContent = lyricLines[index + 1] ? lyricLines[index + 1].text : '';
    curEl.classList.remove('tick');
    void curEl.offsetWidth;
    curEl.classList.add('tick');
}
async function loadLyrics(song) {
    if (!song || !song.filename) {
        lyricKey = null;
        lyricLines = [];
        lyricIndex = -1;
        renderLyricPane(-1);
        return;
    }
    lyricKey = song.filename;
    lyricLines = [];
    lyricIndex = -1;
    renderLyricPane(-1);
    try {
        const r = await fetch('/api/lyrics/' + encodeURIComponent(song.filename), { cache: 'no-store' });
        const d = await r.json();
        if (lyricKey !== song.filename) return;
        lyricLines = (d && d.lyrics) ? d.lyrics : [];
    } catch (e) {
        lyricLines = [];
    }
    renderLyricPane(-1);
}
function syncLyrics(currentTime) {
    if (!lyricLines.length) return;
    let next = -1;
    for (let i = 0; i < lyricLines.length; i++) {
        if (lyricLines[i].time <= currentTime + 0.15) next = i;
        else break;
    }
    if (next !== lyricIndex) {
        lyricIndex = next;
        renderLyricPane(next);
    }
}
function updateGearDisplay(gear, direction) {
    const gearBadge = document.getElementById('gear-badge');
    if (gearBadge) {
        gearBadge.textContent = gear || 'P';
        const colors = {
            'P': 'rgba(0,0,0,0.6)',
            'R': 'rgba(255,100,0,0.6)',
            'N': 'rgba(0,0,0,0.6)',
            'D': 'rgba(16,185,129,0.6)'
        };
        gearBadge.style.background = colors[gear] || 'rgba(0,0,0,0.6)';
        gearBadge.style.borderColor = colors[gear] || 'rgba(0,0,0,0.6)';
        if (lastGearBadgeValue !== null && lastGearBadgeValue !== gear) {
            gearBadge.classList.remove('gear-pop');
            void gearBadge.offsetWidth;
            gearBadge.classList.add('gear-pop');
        }
        lastGearBadgeValue = gear;
    }
    updateCarDisplayByGear(gear, direction);
}
async function fetchVehicleData() {
    const data = await fetchApi('/api/vehicle');
    if (!data) return;
    globalState.vehicle = data;
    currentGearCache = data.gear || 'P';
    document.getElementById('battery-level-bar').style.width = `${data.battery}%`;
    document.getElementById('battery-percent').textContent = `${Math.floor(data.battery)}%`;
    document.getElementById('range-status').textContent = `${data.range} km`;
    document.getElementById('speed-x').textContent = data.speed_x;
    const wasPlaying = globalState.isPlaying;
    globalState.isPlaying = data.media.playing;
    globalState.currentVolume = data.media.volume;
    document.getElementById('song-title').textContent = data.media.song;
    document.getElementById('song-artist').textContent = data.media.artist;
    document.getElementById('extended-title').textContent = data.media.song;
    document.getElementById('extended-artist').textContent = data.media.artist;
    audioPlayer.volume = globalState.currentVolume / 100;
    document.getElementById('volume-level').style.width = `${globalState.currentVolume}%`;
    document.getElementById('extended-volume-level').style.width = `${globalState.currentVolume}%`;
    updateAlbumArt(data.media.album_art);
    const playIcon = globalState.isPlaying ? '\ue049' : '\ue04e';
    document.getElementById('play-btn').textContent = playIcon;
    document.getElementById('extended-play').textContent = playIcon;
    const currentIdx = data.media.current_index;
    const currentSong = globalState.playlist[currentIdx];
    const expectedUrl = currentSong ? `/api/music/${encodeURIComponent(currentSong.filename)}` : null;
    if (!globalState.currentSongUrl || (expectedUrl && globalState.currentSongUrl !== expectedUrl)) {
        loadAndPlaySong();
    } else if (wasPlaying !== globalState.isPlaying) {
        if (globalState.isPlaying) {
            audioPlayer.play().catch(e => console.log('播放失败:', e));
        } else {
            audioPlayer.pause();
        }
    }
    setCarVideoRateBySpeed();
    if (data.gear) updateGearDisplay(data.gear, data.direction || 'neutral');
    renderPlaylist();
}
async function togglePlayPause() {
    await fetchApi('/api/media/play-pause', 'POST', { playing: !globalState.isPlaying });
    fetchVehicleData();
}
async function nextSong() {
    const currentIndex = globalState.vehicle.media && globalState.vehicle.media.current_index;
    const playlistLength = globalState.playlist.length;
    if (playlistLength === 0) return;
    const nextIndex = getNextSongIndex(currentIndex, playlistLength);
    if (nextIndex !== -1 && nextIndex !== currentIndex) {
        await playSongByIndex(nextIndex);
    } else if (nextIndex === currentIndex && loopMode === 1) {
        audioPlayer.currentTime = 0;
        if (globalState.isPlaying) {
            audioPlayer.play().catch(e => console.log('播放失败:', e));
        }
    } else if (loopMode === 0 && nextIndex === 0 && currentIndex === playlistLength - 1) {
        await playSongByIndex(0);
    }
}
async function prevSong() {
    const currentIndex = globalState.vehicle.media && globalState.vehicle.media.current_index;
    const playlistLength = globalState.playlist.length;
    if (playlistLength === 0) return;
    if (loopMode === 2) {
        const prevIndex = Math.floor(Math.random() * playlistLength);
        await playSongByIndex(prevIndex);
    } else {
        const prevIndex = (currentIndex - 1 + playlistLength) % playlistLength;
        await playSongByIndex(prevIndex);
    }
}
async function updateVolume(volume) {
    globalState.currentVolume = Math.min(100, Math.max(0, volume));
    audioPlayer.volume = globalState.currentVolume / 100;
    await fetchApi('/api/update-media', 'POST', { volume: globalState.currentVolume });
    document.getElementById('volume-level').style.width = `${globalState.currentVolume}%`;
    document.getElementById('extended-volume-level').style.width = `${globalState.currentVolume}%`;
}
function createProgressHandler(isExtended = false) {
    return (e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        let percent = ((e.clientX - rect.left) / rect.width) * 100;
        percent = Math.min(100, Math.max(0, percent));
        globalState.isSeeking = true;
        setAudioProgress(percent);
        const progressElement = document.getElementById(isExtended ? 'extended-progress' : 'progress');
        if (progressElement) progressElement.style.width = `${percent}%`;
        setTimeout(() => {
            globalState.isSeeking = false;
            fetchApi('/api/update-media', 'POST', { progress: Math.floor(audioPlayer.currentTime) });
        }, 100);
    };
}
function createVolumeHandler() {
    return (e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        const volume = Math.floor(((e.clientX - rect.left) / rect.width) * 100);
        updateVolume(volume);
    };
}
function onSongEnded() {
    const currentIndex = globalState.vehicle.media && globalState.vehicle.media.current_index;
    if (loopMode === 1) {
        audioPlayer.currentTime = 0;
        audioPlayer.play().catch(e => console.log('播放失败:', e));
    } else {
        nextSong();
    }
}
function bindEvents() {
    audioPlayer.addEventListener('timeupdate', syncProgressFromAudio);
    audioPlayer.addEventListener('ended', onSongEnded);
    audioPlayer.addEventListener('play', () => {
        if (!globalState.isPlaying) {
            globalState.isPlaying = true;
            fetchApi('/api/media/play-pause', 'POST', { playing: true });
        }
    });
    document.getElementById('play-btn').addEventListener('click', togglePlayPause);
    document.getElementById('next-btn').addEventListener('click', nextSong);
    document.getElementById('prev-btn').addEventListener('click', prevSong);
    document.getElementById('extended-play').addEventListener('click', togglePlayPause);
    document.getElementById('extended-next').addEventListener('click', nextSong);
    document.getElementById('extended-prev').addEventListener('click', prevSong);
    document.getElementById('close-player-extended').addEventListener('click', () => {
        document.getElementById('player-extended').classList.remove('active');
    });
    document.getElementById('music-card').addEventListener('click', (e) => {
        if (!e.target.closest('button')) {
            document.getElementById('player-extended').classList.add('active');
        }
    });
    document.getElementById('progress-bar').addEventListener('click', createProgressHandler(false));
    document.getElementById('extended-progress-bar').addEventListener('click', createProgressHandler(true));
    const volumeHandler = createVolumeHandler();
    document.getElementById('volume-slider').addEventListener('click', volumeHandler);
    document.getElementById('extended-volume-slider').addEventListener('click', volumeHandler);
    document.getElementById('show-playlist-btn').addEventListener('click', (e) => {
        e.stopPropagation();
        document.getElementById('playlist-modal').classList.add('active');
        document.getElementById('overlay').classList.add('active');
        renderPlaylist();
    });
    document.getElementById('close-playlist').addEventListener('click', () => {
        document.getElementById('playlist-modal').classList.remove('active');
        document.getElementById('overlay').classList.remove('active');
    });
    document.getElementById('closeDesktopBtn').addEventListener('click', closeosDesktop);
    document.getElementById('osDesktop').addEventListener('click', (e) => {
        if (e.target === document.getElementById('osDesktop')) closeosDesktop();
    });
    const homeBtn = document.getElementById('home-btn');
    if (homeBtn) homeBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        toggleLockscreen();
    });
    const lockscreen = document.getElementById('lockscreen');
    if (lockscreen) {
        lockscreen.addEventListener('click', (e) => {
            if (e.target === lockscreen || e.target.classList.contains('lockscreen-wallpaper') ||
                e.target.classList.contains('lockscreen-overlay')) {
                if (isLockscreenActive) toggleLockscreen();
            }
        });
    }
    const loopBtns = document.querySelectorAll('#loop-mode-btn, #extended-loop-mode-btn');
    loopBtns.forEach(btn => {
        if (btn) btn.addEventListener('click', toggleLoopMode);
    });
}
async function fetchLoopMode() {
    const data = await fetchApi('/api/media/loop-mode');
    if (data && data.mode !== undefined) {
        loopMode = data.mode;
        updateLoopModeButton();
    }
}
function isMobileBrowser() {
    const ua = (navigator.userAgent || navigator.vendor || window.opera || '').toLowerCase();
    const uaMobile = /android|webos|iphone|ipad|ipod|blackberry|iemobile|opera mini|mobile|harmonyos|miuibrowser|huaweibrowser|windows phone/.test(ua);
    const touchDevice = (('ontouchstart' in window) || (navigator.maxTouchPoints && navigator.maxTouchPoints > 0)) &&
                        window.matchMedia('(max-width: 768px)').matches;
    return uaMobile || touchDevice;
}
function showMobilePrompt() {
    const prompt = document.getElementById('mobile-prompt');
    if (prompt) prompt.classList.add('active');
}
function hideMobilePrompt() {
    const prompt = document.getElementById('mobile-prompt');
    if (prompt) prompt.classList.remove('active');
}
function checkMobilePrompt() {
    if (!isMobileBrowser()) return;
    setTimeout(showMobilePrompt, 300);
}
function bindMobilePromptEvents() {
    const prompt = document.getElementById('mobile-prompt');
    if (!prompt) return;
    const confirmBtn = document.getElementById('mobile-prompt-confirm');
    const cancelBtn = document.getElementById('mobile-prompt-cancel');
    if (confirmBtn) {
        confirmBtn.addEventListener('click', () => {
            hideMobilePrompt();
            window.open('/mobile', '_blank');
        });
    }
    if (cancelBtn) {
        cancelBtn.addEventListener('click', hideMobilePrompt);
    }
}
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && windowManager.activeAppKey) {
        windowManager.close(windowManager.activeAppKey);
    }
    if ((e.ctrlKey || e.metaKey) && (e.key === 'w' || e.key === 'W') && windowManager.activeAppKey) {
        e.preventDefault();
        windowManager.close(windowManager.activeAppKey);
    }
    if ((e.ctrlKey || e.metaKey) && e.shiftKey && (e.key === 'T' || e.key === 't') && windowManager.activeAppKey) {
        e.preventDefault();
        windowManager.openInNewTab(windowManager.activeAppKey);
    }
});
window.addEventListener('resize', () => {
    for (const entry of windowManager.windows.values()) {
        const el = entry.element;
        if (!el) continue;
        if (el.classList.contains('maximized')) continue;
        const rect = el.getBoundingClientRect();
        if (rect.right > window.innerWidth) {
            el.style.left = Math.max(0, window.innerWidth - rect.width - 10) + 'px';
        }
        if (rect.bottom > window.innerHeight) {
            el.style.top = Math.max(0, window.innerHeight - rect.height - 10) + 'px';
        }
        if (rect.left < -rect.width + 100) {
            el.style.left = (-rect.width + 100) + 'px';
        }
        if (rect.top < 0) {
            el.style.top = '0px';
        }
    }
});
function openDebugLog() {
    const dd = document.getElementById('avatarDropdown');
    if (dd) dd.classList.remove('show');
    windowManager.open({
        id: 'debug_log',
        name: '调试日志',
        title: '\ue017 调试日志',
        url: '/log',
        action: 'window'
    });
}
document.addEventListener('visibilitychange', syncCarVideoSuspension);
(function initWelcomeDialog() {
    const overlay = document.getElementById('welcome-overlay');
    if (!overlay) return;
    const STORAGE_KEY = 'lunaxy_welcome_api_dismissed';
    let dismissed = false;
    try {
        dismissed = localStorage.getItem(STORAGE_KEY) === '1';
    } catch (e) {
        dismissed = false;
    }
    if (dismissed) return;
    const noMore = document.getElementById('welcome-no-more');
    const go = document.getElementById('welcome-go');
    if (noMore) {
        noMore.addEventListener('click', () => {
            try {
                localStorage.setItem(STORAGE_KEY, '1');
            } catch (e) {
            }
            overlay.classList.remove('active');
        });
    }
    if (go) {
        go.addEventListener('click', () => {
            window.open('/settings', '_blank');
            overlay.classList.remove('active');
        });
    }
    setTimeout(() => overlay.classList.add('active'), 1600);
})();
init();
(function initBootSplash() {
    const splash = document.getElementById('bootSplash');
    if (!splash) return;
    const SHOW_MS = 1000;
    const FADE_MS = 500;
    setTimeout(() => {
        splash.classList.add('hide');
        setTimeout(() => {
            if (splash && splash.parentNode) splash.parentNode.removeChild(splash);
        }, FADE_MS);
    }, SHOW_MS);
})();