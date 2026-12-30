/* ============================================================
   Prism · Gemini 紫猫指针 v2 · 48px 小号版 — preview runtime
   KIT is injected by build_preview.py from _src/manifest.json.
The browser replays 48px display frames (captured from Windows) as CSS cursors and
   animated previews; the real Windows kit ships .cur / .ani.
   Nothing in this page installs, uninstalls or changes the system.
   ============================================================ */
const KIT = window.__KIT__ || {};
const CURSORS = KIT.cursors || {};
const ORDER = KIT.order || [];
const ANIMATED_ORDER = KIT.animatedOrder || [];
const ARROW_HINTS = KIT.arrowHints || [];

const $ = (sel, root) => (root || document).querySelector(sel);
const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
const pad2 = (n) => String(n).padStart(2, '0');
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const mqReduce = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
const reducedMotion = !!(mqReduce && mqReduce.matches);

const stage = $('#stage');
const note = $('#note');
const infoCard = $('#infoCard');
const dragStar = $('#dragStar');
const TOTAL = ORDER.length;

const state = {
  pinnedKey: 'arrow',
  busyOn: false,
  busyTimer: null,
  loadResetTimer: null,
  hugs: 0,
  infoKey: '',
  hoverTarget: null,
  focusTarget: null,
  toastTimer: null,
  dragging: false,
  stripHover: false,
};

/* ------------------------------------------------------------
   Cursor engine: one 25 ms tick paints 48px display frames as
   real CSS cursors (hotspot + keyword fallback) on body, stage
   and the hovered/focused `[data-cursor-key]` element.
   ------------------------------------------------------------ */
function cursorValue(key, frameIndex) {
  const item = CURSORS[key];
  if (!item) return 'auto';
  const frames = item.cursorFrames;
  const i = ((frameIndex | 0) % frames.length + frames.length) % frames.length;
  return 'url("' + frames[i] + '") ' + item.hotspot[0] + ' ' + item.hotspot[1] + ', ' + item.fallback;
}

function keyFor(el) {
  if (!el) return null;
  if (el === document.body) return 'arrow';
  if (el === stage) return state.busyOn ? 'busy' : state.pinnedKey;
  if (state.busyOn && stage && stage.contains(el)) return 'busy';
  const own = el.dataset && el.dataset.cursorKey;
  if (own && CURSORS[own]) return own;
  if (stage && stage.contains(el)) return state.pinnedKey;
  return 'arrow';
}

const painted = new Map();
function paintCursors(now) {
  const want = new Map();
  want.set(document.body, 'arrow');
  if (stage) want.set(stage, state.busyOn ? 'busy' : state.pinnedKey);
  const hover = state.hoverTarget;
  if (hover && hover !== stage && hover !== document.body && hover.isConnected) want.set(hover, keyFor(hover));
  const focus = state.focusTarget;
  if (focus && focus !== hover && focus !== stage && focus !== document.body && focus.isConnected) want.set(focus, keyFor(focus));
  for (const [el, sig] of Array.from(painted)) {
    if (!want.has(el)) { el.style.cursor = ''; painted.delete(el); }
  }
  for (const [el, key] of want) {
    const item = CURSORS[key];
    if (!item) continue;
    const idx = item.animated && !reducedMotion ? Math.floor(now / item.delay) % item.frameCount : 0;
    const sig = key + '|' + idx;
    if (painted.get(el) === sig) continue;
    el.style.cursor = cursorValue(key, idx);
    painted.set(el, sig);
  }
}

/* ------------------------------------------------------------
   Info rail
   ------------------------------------------------------------ */
let infoStart = 0;
let infoFrame = -1;

function showInfo(key, mode) {
  if (!CURSORS[key]) key = 'arrow';
  mode = mode || 'hover';
  const item = CURSORS[key];
  const prevKey = state.infoKey;
  const changed = prevKey !== key;
  state.infoKey = key;

  const kicker = $('#infoKicker');
  if (kicker) kicker.textContent = mode === 'busy' ? 'LOADING · 猫饼接管中' : mode === 'pinned' ? 'PINNED · 已钉在舞台' : 'NOW TRYING · 当前试用';
  const set = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
  set('infoTitle', item.title);
  set('infoSub', item.subtitle + (item.extra ? ' · 可选替换' : ''));
  set('infoDesc', item.note);
  set('infoFile', item.filename);
  set('infoSizes', item.sizesLabel);
  set('infoLen', item.lenLabel);
  set('infoRate', item.rateLabel);
  set('infoHot', item.hotAllLabel);
  set('infoRoles', item.roleLabel);
  set('infoTip', item.tip);
  set('infoIdx', pad2(item.index) + ' / ' + TOTAL);
  set('infoFormat', item.tag);
  const kind = $('#infoKind');
  if (kind) { kind.textContent = item.animated ? '.ani · 逐帧动画' : '.cur · 静态指针'; kind.classList.toggle('is-anim', item.animated); }
  infoCard.dataset.key = key;
  infoCard.dataset.mode = mode;

  const img = $('#infoImg');
  const prev = $('#infoPreview');
  const poster = item.animated ? item.poster : 0;
  if (img) {
    img.src = item.previewFrames[poster];
    img.alt = item.title + ' 指针预览';
    img.dataset.frame = String(poster);
  }
  infoFrame = poster;
  infoStart = performance.now() - poster * (item.delay || 0);
  if (prev) {
    prev.classList.toggle('is-anim', item.animated);
    if (changed) {
      prev.classList.remove('swap');
      void prev.offsetWidth;
      prev.classList.add('swap');
      window.setTimeout(() => prev.classList.remove('swap'), 360);
    }
  }
}

function syncInfoFromHover(el) {
  if (!el) {
    showInfo(state.busyOn ? 'busy' : state.pinnedKey, state.busyOn ? 'busy' : 'pinned');
    return;
  }
  const key = keyFor(el) || 'arrow';
  let mode = 'hover';
  if (state.busyOn && (el === stage || stage.contains(el))) mode = 'busy';
  else if (key === state.pinnedKey && (el === stage || stage.contains(el))) mode = 'pinned';
  showInfo(key, mode);
}

document.addEventListener('pointerover', (e) => {
  const t = e.target && e.target.closest ? e.target.closest('[data-cursor-key]') : null;
  state.hoverTarget = t;
  syncInfoFromHover(t);
});
document.addEventListener('pointerout', (e) => {
  if (e.relatedTarget == null) {
    state.hoverTarget = null;
    syncInfoFromHover(null);
  }
});
document.addEventListener('focusin', (e) => {
  const t = e.target && e.target.closest ? e.target.closest('[data-cursor-key]') : null;
  state.focusTarget = t;
  if (t) {
    const key = keyFor(t) || 'arrow';
    let mode = 'hover';
    if (state.busyOn && (t === stage || stage.contains(t))) mode = 'busy';
    else if (key === state.pinnedKey && (t === stage || stage.contains(t))) mode = 'pinned';
    showInfo(key, mode);
  }
});
document.addEventListener('focusout', (e) => {
  const t = e.target && e.target.closest ? e.target.closest('[data-cursor-key]') : null;
  if (t && t === state.focusTarget) state.focusTarget = null;
});

/* ------------------------------------------------------------
   Toast + pixel burst feedback
   ------------------------------------------------------------ */
function flash(text) {
  const t = $('#toast');
  if (!t) return;
  t.textContent = text;
  t.classList.add('show');
  window.clearTimeout(state.toastTimer);
  state.toastTimer = window.setTimeout(() => t.classList.remove('show'), 2600);
}

function stagePointFrom(el, e) {
  const sr = stage.getBoundingClientRect();
  const tr = el.getBoundingClientRect();
  const hasPointer = e && typeof e.clientX === 'number' && (e.clientX || e.clientY);
  const cx = hasPointer ? e.clientX : tr.left + tr.width / 2;
  const cy = hasPointer ? e.clientY : tr.top + tr.height / 2;
  return [cx - sr.left, cy - sr.top];
}

function burstAt(x, y, glyphs) {
  const palette = ['#ff80d6', '#ffd27a', '#d9cff6', '#ffe4ac', '#ffffff'];
  for (let i = 0; i < 6; i++) {
    const s = document.createElement('span');
    s.className = 'burst';
    s.setAttribute('aria-hidden', 'true');
    s.textContent = glyphs[i % glyphs.length];
    s.style.left = (x + (Math.random() - .5) * 34) + 'px';
    s.style.top = (y + (Math.random() - .5) * 12) + 'px';
    s.style.color = palette[Math.floor(Math.random() * palette.length)];
    s.style.fontSize = (15 + Math.random() * 13) + 'px';
    s.style.animationDelay = (i * 32) + 'ms';
    stage.appendChild(s);
    window.setTimeout(() => s.remove(), 1300);
  }
}
function burstFrom(el, e, glyphs) {
  const pt = stagePointFrom(el, e);
  burstAt(pt[0], pt[1], glyphs);
}

/* ------------------------------------------------------------
   Pin to stage
   ------------------------------------------------------------ */
function updatePinnedUI() {
  const activePinned = state.busyOn ? null : state.pinnedKey;
  const pill = $('#pinPill');
  const name = $('#pinName');
  if (pill && name) {
    const showKey = state.busyOn ? 'busy' : state.pinnedKey;
    name.textContent = CURSORS[showKey] ? CURSORS[showKey].short : '';
    pill.classList.toggle('is-busy', state.busyOn);
    pill.title = state.busyOn ? '打盹中：猫饼小憩接管舞台' : '当前钉在舞台的指针：' + CURSORS[state.pinnedKey].title;
  }
  $$('.g-card').forEach((card) => {
    const on = activePinned !== null && card.dataset.key === activePinned;
    card.classList.toggle('is-pinned', on);
    card.setAttribute('aria-pressed', on ? 'true' : 'false');
    const pin = card.querySelector('.g-pin');
    if (pin) pin.innerHTML = on ? '已钉住 <span aria-hidden="true">✓</span>' : '钉到舞台 <span aria-hidden="true">↖</span>';
  });
  $$('.m-card').forEach((card) => {
    const on = activePinned !== null && card.dataset.key === activePinned;
    card.classList.toggle('is-pinned', on);
    const pin = card.querySelector('.m-pin');
    if (pin) pin.innerHTML = on ? '已钉住 <span aria-hidden="true">✓</span>' : '钉到舞台 <span aria-hidden="true">↖</span>';
  });
  document.body.dataset.pinned = state.busyOn ? 'busy' : state.pinnedKey;
}

function pinToStage(key, opts) {
  if (!CURSORS[key] || state.busyOn) return;
  opts = opts || {};
  state.pinnedKey = key;
  state.hoverTarget = null;
  updatePinnedUI();
  paintCursors(performance.now());
  showInfo(key, 'pinned');
  if (opts.scroll !== false) {
    const target = $('#play') || stage;
    target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
    if (stage && typeof stage.focus === 'function') {
      try { stage.focus({ preventScroll: true }); } catch (_) { try { stage.focus(); } catch (__) {} }
    }
  }
  flash('已把「' + CURSORS[key].short + '」钉到舞台 · 移进舞台试试');
}

/* ------------------------------------------------------------
   Hero pointer + 20-frame spotlight (01_arrow.ani)
   ------------------------------------------------------------ */
const arrow = CURSORS.arrow;
const spotBig = $('#spotBig');
const spotStrip = $('#spotStrip');
const spotBtns = [];
const spotReadout = $('#spotReadout');
let spotFrame = 0;
let spotPlaying = !reducedMotion;
let spotAcc = 0;
let heroFrame = -1;

function buildSpotlight() {
  if (!arrow || !spotStrip) return;
  ARROW_HINTS.forEach((hint, i) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'frame-btn';
    btn.dataset.frame = String(i);
    btn.dataset.tag = hint.tag;
    btn.setAttribute('aria-label', '第 ' + (i + 1) + ' 帧 f' + pad2(i) + '：' + hint.label + '。' + hint.status);
    const img = document.createElement('img');
    img.alt = '';
    img.draggable = false;
    img.src = arrow.previewFrames[i];
    const label = document.createElement('span');
    label.textContent = 'f' + pad2(i);
    btn.appendChild(img);
    btn.appendChild(label);
    btn.addEventListener('click', () => { setSpotPlaying(false); setSpotFrame(i); });
    spotBtns.push(btn);
    spotStrip.appendChild(btn);
  });
  spotStrip.addEventListener('pointerenter', () => { state.stripHover = true; });
  spotStrip.addEventListener('pointerleave', () => { state.stripHover = false; });
}

function updateSpotUI(i) {
  const hint = ARROW_HINTS[i];
  if (!hint || !arrow) return;
  if (spotBig) {
    spotBig.src = arrow.spotFrames[i];
    spotBig.dataset.frame = String(i);
  }
  const view = $('#spotView');
  if (view) view.dataset.mood = hint.mood;
  if (spotReadout) spotReadout.dataset.mood = hint.mood;
  const stateEl = $('#spotState');
  if (stateEl) stateEl.dataset.mood = hint.mood;
  const set = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };
  set('spotPhaseTag', hint.label);
  set('spotFrameTag', 'f' + pad2(i) + ' / f' + pad2(arrow.frameCount - 1));
  set('spotLabel', hint.label);
  set('spotMood', hint.moodEn || hint.tag);
  set('spotStatus', hint.status);
  set('spotCount', '第 ' + (i + 1) + ' / ' + arrow.frameCount + ' 帧');
  set('spotFrame', 'f' + pad2(i) + ' / f' + pad2(arrow.frameCount - 1));
  const prog = $('#spotProgress');
  if (prog) prog.style.width = ((i + 1) / arrow.frameCount * 100).toFixed(1) + '%';
  spotBtns.forEach((b, bi) => {
    const on = bi === i;
    b.classList.toggle('is-current', on);
    if (on) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
  });
  const cur = spotBtns[i];
  if (!state.stripHover && cur && spotStrip.scrollWidth > spotStrip.clientWidth + 1) {
    const left = cur.offsetLeft, right = left + cur.offsetWidth;
    if (left < spotStrip.scrollLeft + 4) spotStrip.scrollLeft = Math.max(0, left - 8);
    else if (right > spotStrip.scrollLeft + spotStrip.clientWidth - 4) spotStrip.scrollLeft = right - spotStrip.clientWidth + 8;
  }
}

function setSpotFrame(i) {
  if (!arrow) return;
  spotFrame = ((i % arrow.frameCount) + arrow.frameCount) % arrow.frameCount;
  spotAcc = 0;
  updateSpotUI(spotFrame);
}

function setSpotPlaying(on) {
  spotPlaying = !!on;
  spotAcc = 0;
  const btn = $('#spotToggle');
  if (!btn) return;
  btn.classList.toggle('is-paused', !spotPlaying);
  const icon = $('.tg-icon', btn);
  if (icon) icon.textContent = spotPlaying ? '❚❚' : '▶';
  const text = $('#spotToggleText');
  if (text) text.textContent = spotPlaying ? '暂停' : '继续播放';
  btn.setAttribute('aria-label', spotPlaying ? '暂停主指针动画' : '继续播放主指针动画');
}

if ($('#spotToggle')) {
  $('#spotToggle').addEventListener('click', () => {
    setSpotPlaying(!spotPlaying);
    lastMaster = performance.now();
  });
}

/* ------------------------------------------------------------
   Gallery (18 cards) + motion showcase (12 live tiles)
   ------------------------------------------------------------ */
const galleryItems = [];
const motionSlots = [];

function buildGallery() {
  const grid = $('#galleryGrid');
  if (!grid) return;
  ORDER.forEach((key) => {
    const item = CURSORS[key];
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'g-card' + (item.animated ? ' is-anim' : '') + (item.extra ? ' is-extra' : '');
    card.dataset.cursorKey = key;
    card.dataset.key = key;
    card.setAttribute('aria-pressed', 'false');
    card.setAttribute('aria-label', item.title + '，' + (item.animated ? item.frameCount + ' 帧逐帧动画' : '静态指针') + '，Windows 角色 ' + item.roleLabel + '。悬停试用，点击钉到舞台。');
    card.innerHTML =
      '<span class="g-top"><span class="g-num">' + pad2(item.index) + '</span><span class="g-tag">' + esc(item.tag) + '</span></span>' +
      '<span class="g-icon"><img alt="" draggable="false" width="112" height="112"></span>' +
      '<span class="g-title">' + esc(item.title) + '</span>' +
      '<span class="g-sub">' + esc(item.motionShort) + '</span>' +
      '<span class="g-foot"><span class="g-role">' + esc(item.roleLabel) + '</span><span class="g-pin">钉到舞台 <span aria-hidden="true">↖</span></span></span>';
    const img = $('img', card);
    img.src = item.previewFrames[item.poster];
    img.alt = item.title + ' 指针预览';
    img.dataset.frame = String(item.poster);
    card.dataset.frame = String(item.poster);
    const entry = { key: key, el: card, img: img, item: item, active: false, frame: item.poster, start: 0 };
    const activate = () => { entry.active = true; entry.start = performance.now(); entry.frame = -1; };
    const deactivate = () => {
      entry.active = false;
      entry.frame = item.poster;
      img.src = item.previewFrames[item.poster];
      img.dataset.frame = String(item.poster);
      card.dataset.frame = String(item.poster);
    };
    card.addEventListener('pointerenter', activate);
    card.addEventListener('pointerleave', deactivate);
    card.addEventListener('focus', activate);
    card.addEventListener('blur', deactivate);
    card.addEventListener('click', () => pinToStage(key, { scroll: true }));
    galleryItems.push(entry);
    grid.appendChild(card);
  });
}

function buildMotion() {
  const grid = $('#motionGrid');
  if (!grid) return;
  ANIMATED_ORDER.forEach((key, idx) => {
    const item = CURSORS[key];
    const card = document.createElement('article');
    card.className = 'm-card' + (key === 'busy' ? ' is-feature' : '');
    card.dataset.cursorKey = key;
    card.dataset.key = key;
    card.innerHTML =
      '<div class="m-view">' +
        '<span class="m-num">' + pad2(item.index) + '</span>' +
        (key === 'busy' ? '<span class="m-badge">本期主角</span>' : '') +
        '<img class="m-img" width="168" height="168" alt="' + esc(item.title) + ' 动效预览" draggable="false">' +
      '</div>' +
      '<div class="m-body">' +
        '<div class="m-top"><span class="m-fmt">' + esc(item.fmt) + '</span><span class="m-live"><i aria-hidden="true"></i>LIVE</span></div>' +
        '<h3 class="m-title">' + esc(item.title) + '</h3>' +
        '<div class="m-en">' + esc(item.motionShort) + ' · ' + esc(item.roleLabel) + '</div>' +
        '<p class="m-motion">' + esc(item.motion) + '</p>' +
        '<div class="m-foot"><span class="m-dur">' + esc(item.durShort) + '</span><button class="m-pin" type="button" aria-label="把' + esc(item.short) + '钉到舞台">钉到舞台 <span aria-hidden="true">↖</span></button></div>' +
      '</div>';
    const img = $('.m-img', card);
    img.src = item.previewFrames[item.poster];
    img.dataset.frame = String(item.poster);
    card.dataset.frame = String(item.poster);
    const slot = { key: key, card: card, img: img, item: item, frame: item.poster, offset: idx * 137 };
    motionSlots.push(slot);
    card.addEventListener('click', (e) => {
      if (e.target && e.target.closest && e.target.closest('.m-pin')) return;
      pinToStage(key, { scroll: true });
    });
    const pinBtn = $('.m-pin', card);
    pinBtn.addEventListener('click', (e) => { e.stopPropagation(); pinToStage(key, { scroll: true }); });
    grid.appendChild(card);
  });
}

/* ------------------------------------------------------------
   Master ticker
   ------------------------------------------------------------ */
function tickFrames(now) {
  if (arrow && !reducedMotion) {
    const hi = Math.floor(now / arrow.delay) % arrow.frameCount;
    if (hi !== heroFrame) {
      heroFrame = hi;
      const hero = $('#heroArrow');
      if (hero) {
        hero.src = arrow.spotFrames[hi];
        hero.dataset.frame = String(hi);
      }
    }
  }
  motionSlots.forEach((slot) => {
    const item = slot.item;
    const idx = reducedMotion ? item.poster : Math.floor((now + slot.offset) / item.delay) % item.frameCount;
    if (idx !== slot.frame) {
      slot.frame = idx;
      slot.img.src = item.previewFrames[idx];
      slot.img.dataset.frame = String(idx);
      slot.card.dataset.frame = String(idx);
    }
  });
  galleryItems.forEach((g) => {
    if (!g.active || !g.item.animated) return;
    const idx = reducedMotion ? g.item.poster : Math.floor((now - g.start) / g.item.delay) % g.item.frameCount;
    if (idx !== g.frame) {
      g.frame = idx;
      g.img.src = g.item.previewFrames[idx];
      g.img.dataset.frame = String(idx);
      g.el.dataset.frame = String(idx);
    }
  });
  const item = CURSORS[state.infoKey];
  const infoImg = $('#infoImg');
  if (item && infoImg) {
    const idx = !item.animated || reducedMotion ? item.poster : Math.floor((now - infoStart) / item.delay) % item.frameCount;
    if (idx !== infoFrame) {
      infoFrame = idx;
      infoImg.src = item.previewFrames[idx];
      infoImg.dataset.frame = String(idx);
    }
  }
}

let lastMaster = performance.now();
function masterTick() {
  const now = performance.now();
  const dt = clamp(now - lastMaster, 0, 120);
  lastMaster = now;
  paintCursors(now);
  if (arrow && spotPlaying) {
    spotAcc += dt;
    let moved = false;
    while (spotAcc >= arrow.delay) {
      spotAcc -= arrow.delay;
      spotFrame = (spotFrame + 1) % arrow.frameCount;
      moved = true;
    }
    if (moved) updateSpotUI(spotFrame);
  }
  tickFrames(now);
}

/* ------------------------------------------------------------
   Playground interactions
   ------------------------------------------------------------ */
const heartBtn = $('#heartBtn');
const helpBtn = $('#helpBtn');
const closedBtn = $('#closedBtn');
const signSpot = $('#signSpot');
const targetSpot = $('#targetSpot');
const loadBtn = $('#loadBtn');
const saveChip = $('#saveChip');
const LOAD_LABEL = '开始打盹 <span aria-hidden="true">✦</span>';
let NAP_MS = 2400;
if (CURSORS.busy) NAP_MS = CURSORS.busy.frameCount * CURSORS.busy.delay;

if (helpBtn) helpBtn.addEventListener('click', () => {
  flash('移到哪个控件，右侧档案就换成哪一枚；点图鉴或动效卡片，还能把它钉到舞台。');
});

if (saveChip) saveChip.addEventListener('click', () => {
  flash('后台保存中 · AppStarting 小步巡游：小短腿换步，三点加载灯一亮一灭');
});

if (heartBtn) heartBtn.addEventListener('click', (e) => {
  state.hugs += 1;
  const c = $('#hugCount');
  if (c) c.textContent = String(state.hugs);
  burstFrom(heartBtn, e, ['♥', '♡', '✦', '♥']);
  flash(state.hugs === 1 ? '呼噜 +1 · 指尖轻点在你手上晃了一下，紫猫开心地摇尾巴' : '呼噜 +' + state.hugs + ' · 紫猫被摸得很开心');
});

if (closedBtn) closedBtn.addEventListener('click', (e) => {
  e.preventDefault();
  burstFrom(closedBtn, e, ['✕', '✦']);
  flash('「已打烊」不可用 · 但这枚禁止猫可以看：红圈在晃，猫在抖飞机耳');
});

if (signSpot) signSpot.addEventListener('click', (e) => {
  burstFrom(signSpot, e, ['✎', '✦', '～']);
  flash('执笔猫的笔尖是热点 · 细笔斜斜落下来，紫猫在旁边舔毛陪写');
});

if (targetSpot) targetSpot.addEventListener('click', (e) => {
  burstFrom(targetSpot, e, ['✦', '★', '✧']);
  targetSpot.classList.remove('hit');
  void targetSpot.offsetWidth;
  targetSpot.classList.add('hit');
  flash('精准命中 · 极简准星的中心 (24, 24) 就是 Crosshair 的热点');
  window.setTimeout(() => targetSpot.classList.remove('hit'), 480);
});

function startNap(e) {
  if (state.busyOn || !loadBtn) return;
  state.busyOn = true;
  if (stage) stage.dataset.busy = '1';
  loadBtn.classList.remove('is-done');
  loadBtn.classList.add('is-loading');
  loadBtn.setAttribute('aria-disabled', 'true');
  loadBtn.innerHTML = '打盹中<span class="load-dots" aria-hidden="true"></span>';
  window.clearTimeout(state.loadResetTimer);
  updatePinnedUI();
  paintCursors(performance.now());
  showInfo('busy', 'busy');
  burstFrom(loadBtn, e, ['✦', 'Z', '✧']);
  flash('猫饼上岗 · ' + CURSORS.busy.frameCount + ' 帧 × ' + (Math.round(CURSORS.busy.delay * 100) / 100) + ' ms ＝ ' + (NAP_MS / 1000).toFixed(1) + ' 秒，慢慢呼吸不着急');
  window.clearTimeout(state.busyTimer);
  state.busyTimer = window.setTimeout(finishNap, NAP_MS);
}

function finishNap() {
  state.busyOn = false;
  if (stage) delete stage.dataset.busy;
  state.pinnedKey = 'arrow';
  if (loadBtn) {
    loadBtn.classList.remove('is-loading');
    loadBtn.classList.add('is-done');
    loadBtn.removeAttribute('aria-disabled');
    loadBtn.innerHTML = '醒啦 <span aria-hidden="true">✓</span>';
  }
  updatePinnedUI();
  paintCursors(performance.now());
  if (loadBtn) burstFrom(loadBtn, null, ['✦', '★', '✓', 'Z']);
  flash('猫饼睡醒啦 · 舞台回到主指针，继续陪你点来点去');
  const focusedOther = state.hoverTarget && state.hoverTarget !== loadBtn && state.hoverTarget !== stage && stage && stage.contains(state.hoverTarget);
  if (focusedOther) syncInfoFromHover(state.hoverTarget);
  else showInfo('arrow', 'pinned');
  window.clearTimeout(state.loadResetTimer);
  state.loadResetTimer = window.setTimeout(() => {
    if (state.busyOn || !loadBtn) return;
    loadBtn.classList.remove('is-done');
    loadBtn.innerHTML = LOAD_LABEL;
  }, 1700);
}

if (loadBtn) loadBtn.addEventListener('click', (e) => {
  if (state.busyOn) return;
  startNap(e);
});

/* ------------------------------------------------------------
   Drag star (SizeAll) — pointer drag + arrow keys
   ------------------------------------------------------------ */
(function initDragStar() {
  if (!dragStar || !stage) return;
  let drag = null;
  function moveTo(x, y) {
    const sr = stage.getBoundingClientRect();
    const w = dragStar.offsetWidth, h = dragStar.offsetHeight;
    x = clamp(x, 8, Math.max(8, sr.width - w - 8));
    y = clamp(y, 58, Math.max(58, sr.height - h - 8));
    dragStar.style.left = Math.round(x) + 'px';
    dragStar.style.top = Math.round(y) + 'px';
    dragStar.style.right = 'auto';
    dragStar.style.bottom = 'auto';
  }
  dragStar.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    e.preventDefault();
    const r = dragStar.getBoundingClientRect();
    drag = { id: e.pointerId, dx: e.clientX - r.left, dy: e.clientY - r.top };
    state.dragging = true;
    dragStar.classList.add('dragging');
    try { dragStar.setPointerCapture(e.pointerId); } catch (_) {}
  });
  dragStar.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const sr = stage.getBoundingClientRect();
    moveTo(e.clientX - sr.left - drag.dx, e.clientY - sr.top - drag.dy);
    e.preventDefault();
  });
  function endDrag() {
    if (!drag) return;
    drag = null;
    state.dragging = false;
    dragStar.classList.remove('dragging');
    flash('四向星标 · 拖到喜欢的位置就松手');
  }
  dragStar.addEventListener('pointerup', endDrag);
  dragStar.addEventListener('pointercancel', endDrag);
  dragStar.addEventListener('keydown', (e) => {
    const step = 16;
    let dx = 0, dy = 0;
    if (e.key === 'ArrowLeft') dx = -step;
    else if (e.key === 'ArrowRight') dx = step;
    else if (e.key === 'ArrowUp') dy = -step;
    else if (e.key === 'ArrowDown') dy = step;
    else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      flash('按住我用鼠标拖，或按方向键挪动 · SizeAll 四向移动');
      return;
    } else return;
    e.preventDefault();
    const sr = stage.getBoundingClientRect();
    const r = dragStar.getBoundingClientRect();
    moveTo(r.left - sr.left + dx, r.top - sr.top + dy);
    flash('SizeAll · 星星已挪到 ' + Math.round(dragStar.offsetLeft) + ', ' + Math.round(dragStar.offsetTop));
  });
})();

/* ------------------------------------------------------------
   Resizable note (SizeNWSE) — pointer drag + arrow keys
   ------------------------------------------------------------ */
function noteBounds() {
  const sr = stage.getBoundingClientRect();
  const starR = dragStar.getBoundingClientRect();
  const mobile = window.innerWidth <= 680;
  const noteLeft = note.offsetLeft, noteTop = note.offsetTop;
  let maxW, maxH;
  if (mobile) {
    maxW = sr.width - noteLeft - 16;
    maxH = Math.min(sr.height - noteTop - 78, starR.top - sr.top - noteTop - 12);
  } else {
    maxW = Math.min(sr.width - noteLeft - 20, starR.left - sr.left - noteLeft - 16);
    maxH = sr.height - noteTop - 84;
  }
  const minW = mobile ? 236 : 320;
  return { minW: minW, minH: 200, maxW: Math.max(minW, maxW), maxH: Math.max(200, maxH), mobile: mobile };
}

(function initResize() {
  const grip = $('#noteGrip');
  if (!grip || !note || !stage) return;
  let rs = null;
  function sizeTo(w, h) {
    const b = noteBounds();
    w = clamp(w, b.minW, b.maxW);
    h = clamp(h, b.minH, b.maxH);
    note.style.width = Math.round(w) + 'px';
    note.style.height = Math.round(h) + 'px';
  }
  grip.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    const nr = note.getBoundingClientRect();
    note.style.width = Math.round(nr.width) + 'px';
    note.style.height = Math.round(nr.height) + 'px';
    note.style.right = 'auto';
    note.classList.add('note-resizing');
    rs = { id: e.pointerId, sx: e.clientX, sy: e.clientY, w: nr.width, h: nr.height };
    try { grip.setPointerCapture(e.pointerId); } catch (_) {}
  });
  grip.addEventListener('pointermove', (e) => {
    if (!rs || e.pointerId !== rs.id) return;
    sizeTo(rs.w + e.clientX - rs.sx, rs.h + e.clientY - rs.sy);
    e.preventDefault();
  });
  function endResize() {
    if (!rs) return;
    rs = null;
    note.classList.remove('note-resizing');
    flash('便签右下角斜向拉一拉：这枚是 SizeNWSE 双头晶箭');
  }
  grip.addEventListener('pointerup', endResize);
  grip.addEventListener('pointercancel', endResize);
  grip.addEventListener('keydown', (e) => {
    const step = 16;
    let dw = 0, dh = 0;
    if (e.key === 'ArrowRight') dw = step;
    else if (e.key === 'ArrowLeft') dw = -step;
    else if (e.key === 'ArrowDown') dh = step;
    else if (e.key === 'ArrowUp') dh = -step;
    else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      flash('拖动右下角把手，或按方向键缩放便签 · SizeNWSE');
      return;
    } else return;
    e.preventDefault();
    const nr = note.getBoundingClientRect();
    note.style.right = 'auto';
    sizeTo(nr.width + dw, nr.height + dh);
    flash('SizeNWSE · 便签尺寸 ' + Math.round(note.offsetWidth) + ' × ' + Math.round(note.offsetHeight) + ' px');
  });
})();

function clampLayout() {
  if (!stage || !note || !dragStar) return;
  const sr = stage.getBoundingClientRect();
  if (!sr.width) return;
  if (note.style.width) {
    const b = noteBounds();
    note.style.width = Math.min(parseFloat(note.style.width) || note.offsetWidth, b.maxW) + 'px';
    note.style.height = Math.min(parseFloat(note.style.height) || note.offsetHeight, b.maxH) + 'px';
  }
  const r = dragStar.getBoundingClientRect();
  const left = r.left - sr.left, top = r.top - sr.top;
  const maxX = sr.width - r.width - 8, maxY = sr.height - r.height - 8;
  if (left < 8 || left > maxX || top < 58 || top > maxY) {
    dragStar.style.left = clamp(left, 8, Math.max(8, maxX)) + 'px';
    dragStar.style.top = clamp(top, 58, Math.max(58, maxY)) + 'px';
    dragStar.style.right = 'auto';
    dragStar.style.bottom = 'auto';
  }
}
window.addEventListener('resize', clampLayout);

/* ------------------------------------------------------------
   Boot
   ------------------------------------------------------------ */
function boot() {
  buildGallery();
  buildMotion();
  buildSpotlight();
  updateSpotUI(spotFrame);
  setSpotPlaying(spotPlaying);
  updatePinnedUI();
  showInfo('arrow', 'pinned');
  tickFrames(performance.now());

  if (reducedMotion) {
    const grid = $('#motionGrid');
    if (grid) grid.classList.add('is-static');
    const ms = $('#motionStatus');
    if (ms) ms.classList.add('is-static');
    const mst = $('#motionStatusText');
    if (mst) mst.textContent = '减少动态 · 停在首帧';
    const lede = $('#motionLede');
    if (lede) lede.textContent += '（检测到系统开启了「减少动态效果」：动效默认停在首帧；主指针逐帧条仍可点任意一帧手动查看。）';
  }

  lastMaster = performance.now();
  paintCursors(lastMaster);
  window.setInterval(masterTick, 25);
}
boot();
