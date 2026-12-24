/* VortexOS 2.0 ("Aether Tactile") Interactive OS Engine
 * Unique OS elements: Floating 3-Pill Top HUD + Morphing Vortex Dynamic Hardware Island,
 * Spring Circular Radial Right-Click Wheel, Universal Spotlight / Command Palette (Ctrl+K),
 * Bespoke Industrial Window Chrome + Snap Layouts Hover Grid, 8-Edge Resizing + Aero Snap,
 * Live ~/Desktop Icon Grid synced with Konsole VFS, 3D Perspective Cover-Flow Gaming Console
 * with Live Frametime Oscilloscope, Editorial Asymmetric Lock Screen, & Circular Eco Horizon.
 */

const WALLPAPERS = [
  { id: 'nexus-dark', name: 'Plasma Next Obsidian', path: 'assets/wallpapers/nexus-dark.png' },
  { id: 'flow', name: 'Flow Waves', path: 'assets/wallpapers/flow.jpg' },
  { id: 'milky-way', name: 'Milky Way', path: 'assets/wallpapers/milky-way.png' }
];

const ACCENTS = [
  { name: 'Liquid Cobalt', hex: '#5E8BFF', rgb: '94, 139, 255' },
  { name: 'Electric Indigo', hex: '#7B6CFF', rgb: '123, 108, 255' },
  { name: 'Solar Ember', hex: '#FF6B4A', rgb: '255, 107, 74' },
  { name: 'Deep Jade', hex: '#2DD4A0', rgb: '45, 212, 160' },
  { name: 'Warm Amber', hex: '#F59E0B', rgb: '245, 158, 11' },
  { name: 'Alabaster Silver', hex: '#CBD5E1', rgb: '203, 213, 225' }
];

const GAMES = [
  { slug: 'cyberpunk2077', title: 'Cyberpunk 2077', plat: 'Windows', rt: 'GE-Proton + ntsync', fps: '48–60 FPS · FSR', bat: '2.1h', store: 'Steam · DX12' },
  { slug: 'eldenring', title: 'Elden Ring', plat: 'Windows', rt: 'GE-Proton + ntsync', fps: '50–60 FPS · FSR', bat: '2.4h', store: 'Steam · DX12' },
  { slug: 'hades2', title: 'Hades II', plat: 'Windows', rt: 'umu-launcher · Proton', fps: '60 FPS · Native', bat: '5.6h', store: 'Standalone .exe' },
  { slug: 'gtav', title: 'Grand Theft Auto V', plat: 'Windows', rt: 'Heroic · DXVK', fps: '60 FPS · FSR', bat: '3.2h', store: 'Heroic / Epic' },
  { slug: 'cs2', title: 'Counter-Strike 2', plat: 'Linux', rt: 'Native Vulkan', fps: '75+ FPS · Native', bat: '3.6h', store: 'Native Linux ELF' },
  { slug: 'hollowknight', title: 'Hollow Knight', plat: 'Linux', rt: 'Native OpenGL', fps: '60 FPS · 6 W', bat: '6.4h', store: 'Native Linux' },
  { slug: 'celeste', title: 'Celeste', plat: 'Linux', rt: 'Native Linux', fps: '60 FPS · 5 W', bat: '6.9h', store: 'Native Linux' },
  { slug: 'deadcells', title: 'Dead Cells', plat: 'Android', rt: 'Waydroid 3D · Gamepad', fps: '60 FPS · Iris Xe', bat: '5.8h', store: 'Waydroid GAPPS' },
  { slug: 'stardew', title: 'Stardew Valley Mobile', plat: 'Android', rt: 'Waydroid 3D · Touch', fps: '60 FPS · 5 W', bat: '6.8h', store: 'Play Store APK' }
];

const APP_ICONS = {
  files: 'assets/icons/apps/files.svg',
  browser: 'assets/icons/apps/browser.svg',
  steam: 'assets/icons/apps/steam.svg',
  heroic: 'assets/icons/apps/heroic.svg',
  android: 'assets/icons/apps/android.svg',
  playstore: 'assets/icons/apps/playstore.svg',
  games: 'assets/icons/apps/games.svg',
  terminal: 'assets/icons/apps/terminal.svg',
  monitor: 'assets/icons/apps/monitor.svg',
  settings: 'assets/icons/apps/settings.svg',
  folder: 'assets/icons/apps/folder.svg'
};

const UPSCALER_OPTIONS = [
  ['native', 'Native', '1080p Native · No Upscaling'],
  ['fsr-quality', 'FSR Q', 'Open Vulkan FSR Quality (Intel/AMD/NVIDIA)'],
  ['fsr-balanced', 'FSR B', 'Open Vulkan FSR Balanced · 720p → 1080p'],
  ['nis', 'NIS', 'Open Vulkan NIS Sharp (Intel/AMD/NVIDIA)'],
  ['integer', 'Pixel', '1:1 Integer Pixel Scaling for 2D / Indie']
];

const state = {
  mode: 'desktop', unlockTarget: 'desktop', wpIdx: 0, lockWpIdx: 0, syncWp: true, customWpData: '',
  accentIdx: 0, customAccent: '', glassBlur: 30, glassAlpha: 72, winRadius: 18, uiScale: 100,
  shellDensity: 'aether', clock24h: true, userFullName: '', userUsername: 'gamer', lockUser: 'gamer', lockTagline: 'Select landing mode & press Enter',
  dockMag: true, sounds: true, selectedDesktopItem: null,
  fsr: true, upscaler: 'fsr-quality', fpsLimit: 60, osc: true,
  intelDrv: 'i915', waydroidRun: true, powerAwareBoot: true, dualBootDetected: true, bootMenuPolicy: 'auto', protonVer: 'GE-Proton9-25',
  gmTab: 'All', gmSel: 0, settingsTab: 'system', axisSubTab: 'brain', openAxisOnUnlock: false, filesFolder: 'Games', filesSubPath: '',
  topZ: 30, cmdSel: 0, focusedWin: null,
  gameProfiles: {
    celeste: { fpsLimit: 60, upscaler: 'integer', mangohud: 'off', tdp: 'eco', runtime: 'GameMode + Vulkan' },
    deadcells: { fpsLimit: 60, upscaler: 'integer', mangohud: 'fps', tdp: 'balanced', runtime: 'Gamepad (xtmapper)' }
  },
  audioSinks: [
    { id: 'spk', name: 'Laptop Speakers', short: 'Speakers', active: true },
    { id: 'bt', name: 'Galaxy Buds Pro', short: 'Galaxy Buds', active: false },
    { id: 'hdmi', name: 'HDMI / DisplayPort', short: 'HDMI TV', active: false }
  ],
  btDevices: [
    { id: 'ds', name: 'DualSense Controller', short: 'DualSense', connected: true },
    { id: 'buds', name: 'Galaxy Buds Pro', short: 'Galaxy Buds', connected: false },
    { id: 'xbox', name: 'Xbox Controller', short: 'Xbox Pad', connected: false }
  ],
  deployments: [
    { idx: 0, label: 'Current Active (v2.0.1)', digest: 'a8f31c9e4b12', ts: '2026-12-23 09:10', booted: true, pinned: false },
    { idx: 1, label: 'Previous Known-Good (v2.0.0)', digest: '7d19be40c802', ts: '2026-12-20 18:45', booted: false, pinned: true }
  ],
  rollbackArmed: false,
  dropinFiles: {
    Desktop: [
      ['README.txt', 'File · 154 B', APP_ICONS.files, 'Linux']
    ],
    Games: [
      ['Hades2.exe', 'Drop-In .exe · Proton + ntsync', APP_ICONS.steam, 'Windows'],
      ['HollowKnight.AppImage', 'Drop-In AppImage · Native Linux', APP_ICONS.games, 'Linux'],
      ['DeadCells.xapk', 'Drop-In .xapk · Waydroid 3D', APP_ICONS.android, 'Android'],
      ['Genshin_Installer.apk', 'Drop-In .apk · Waydroid GAPPS', APP_ICONS.playstore, 'Android']
    ],
    Apps: [
      ['Photoshop_Portable.exe', 'Windows Software · Isolated Proton Prefix', APP_ICONS.settings, 'Windows'],
      ['OBS_Studio.AppImage', 'Native Linux AppImage', APP_ICONS.monitor, 'Linux'],
      ['Discord_Mobile.apk', 'Android App · Waydroid Window', APP_ICONS.android, 'Android']
    ],
    Downloads: [
      ['GE-Proton9-25.tar.gz', 'Proton Runtime Archive', APP_ICONS.files, 'Linux'],
      ['vortexos-open.iso', 'Bootable VortexOS ISO', APP_ICONS.settings, 'Linux']
    ]
  }
};
const openWindows = {};

/* ==================== WEB AUDIO TACTILE SOUNDS ==================== */
const audio = {
  ctx: null,
  ensure() {
    if (!state.sounds) return null;
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
    return this.ctx;
  },
  tone(freq, dur, gain = 0.028, type = 'sine', delay = 0) {
    const ctx = this.ensure();
    if (!ctx) return;
    const now = ctx.currentTime + delay;
    const osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = type; osc.frequency.setValueAtTime(freq, now);
    g.gain.setValueAtTime(0.0001, now);
    g.gain.exponentialRampToValueAtTime(gain, now + 0.014);
    g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
    osc.connect(g); g.connect(ctx.destination);
    osc.start(now); osc.stop(now + dur + 0.02);
  },
  tick() { this.tone(660, 0.04, 0.018, 'triangle'); },
  snap() { this.tone(440, 0.065, 0.024, 'sine'); this.tone(660, 0.07, 0.02, 'sine', 0.03); },
  unlock() { this.tone(493.88, 0.20, 0.026, 'sine', 0); this.tone(659.25, 0.25, 0.026, 'sine', 0.07); this.tone(880, 0.34, 0.022, 'sine', 0.14); },
  handoff() { this.tone(329.6, 0.18, 0.022, 'sine', 0); this.tone(523.25, 0.24, 0.022, 'sine', 0.08); }
};

let notifT = null;
let notifPersistent = false;
let notifHovering = false;
let notifDuration = 4800;

function dismissNotify() {
  clearTimeout(notifT);
  notifT = null;
  notifPersistent = false;
  const el = document.getElementById('liveNotif');
  if (el) el.classList.remove('show', 'persistent');
}

function scheduleNotifAutoHide() {
  clearTimeout(notifT);
  if (notifPersistent || notifHovering) return;
  notifT = setTimeout(() => {
    const el = document.getElementById('liveNotif');
    if (el) el.classList.remove('show', 'persistent');
  }, notifDuration);
}

function notify(title, body, opts = {}) {
  const el = document.getElementById('liveNotif');
  const actionsEl = document.getElementById('lnActions');
  document.getElementById('lnTitle').textContent = title;
  document.getElementById('lnBody').textContent = body;
  notifPersistent = Boolean(opts.persistent);
  notifDuration = typeof opts.duration === 'number' ? opts.duration : 4800;
  el.classList.toggle('persistent', notifPersistent);
  if (actionsEl) {
    actionsEl.innerHTML = '';
    const btns = Array.isArray(opts.actions) ? opts.actions : [];
    actionsEl.classList.toggle('has-btns', btns.length > 0);
    btns.forEach(a => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'ln-btn' + (a.primary ? ' pri' : '');
      b.textContent = a.label;
      b.onclick = () => {
        dismissNotify();
        if (typeof a.onClick === 'function') a.onClick();
      };
      actionsEl.appendChild(b);
    });
  }
  el.classList.add('show');
  scheduleNotifAutoHide();
}

const liveNotifEl = document.getElementById('liveNotif');
if (liveNotifEl) {
  liveNotifEl.addEventListener('mouseenter', () => { notifHovering = true; clearTimeout(notifT); });
  liveNotifEl.addEventListener('mouseleave', () => { notifHovering = false; scheduleNotifAutoHide(); });
}
const lnCloseBtn = document.getElementById('lnClose');
if (lnCloseBtn) lnCloseBtn.onclick = dismissNotify;

let axisSetupCardDismissed = false;
function showAxisSetupPrompt(firstName = '') {
  if (axisCompanion?.isConfigured) return;
  const heading = firstName ? `Welcome, ${firstName} · Set Up Axis AI` : 'Configure Axis AI Companion';
  notify(
    heading,
    'Add your free Google AI Studio API key, Owner Voiceprint, and Face Scanner to activate Axis on Desktop & Lock Screen.',
    {
      persistent: true,
      actions: [
        {
          label: 'Set Up Axis →',
          primary: true,
          onClick: () => {
            state.axisSubTab = 'brain';
            openApp('settings', 'axis');
          }
        },
        {
          label: 'Later',
          onClick: () => { axisSetupCardDismissed = true; }
        }
      ]
    }
  );
}

/* ==================== 0. STARTUP BOOT PICKER + 1. BOOT + 2. LOCK SCREEN ==================== */
let bpTimer = null, bpSecs = 5, bpSel = 0, bpActive = false;

function getBootPickerItems() {
  const base = [
    { id: 'vortexos', label: 'VortexOS 2.0 (Aether Tactile)', badge: 'Default', detail: 'Fedora Atomic bootc · Linux 7.1.8-ogc (ntsync + scx_lavd)', icon: 'assets/icons/ui/sparkles.svg' }
  ];
  if (state.dualBootDetected) {
    base.push(
      { id: 'win11', label: 'Windows 11', badge: 'Windows', detail: 'Windows Boot Manager · /EFI/Microsoft/Boot/bootmgfw.efi', icon: 'assets/icons/ui/monitor.svg' },
      { id: 'ubuntu', label: 'Ubuntu 24.04 LTS', badge: 'Linux', detail: 'GRUB / Linux EFI · /EFI/ubuntu/shimx64.efi', icon: 'assets/icons/ui/terminal.svg' },
      { id: 'macos', label: 'macOS (OpenCore)', badge: 'macOS', detail: 'Apple / OpenCore EFI · /EFI/OC/OpenCore.efi', icon: 'assets/icons/ui/cpu.svg' }
    );
  }
  base.push({ id: 'firmware', label: 'UEFI Firmware Settings', badge: 'BIOS', detail: 'Enter motherboard firmware setup (fwsetup)', icon: 'assets/icons/ui/power.svg' });
  return base;
}

function renderBootPicker() {
  const items = getBootPickerItems();
  if (bpSel >= items.length) bpSel = 0;
  document.getElementById('bpList').innerHTML = items.map((it, i) => `
    <button class="bp-row ${i === bpSel ? 'sel' : ''}" onclick="bootPickerSelect(${i})" ondblclick="bootPickerConfirm()">
      <div class="os-ico"><img class="ui-ico" src="${it.icon}" alt=""></div>
      <div style="min-width:0"><strong>${it.label}</strong><small class="mono">${it.detail}</small></div>
      <span class="bp-badge mono">${it.badge}</span>
    </button>`).join('');
}

function bootPickerSelect(idx) {
  bpSel = idx;
  clearInterval(bpTimer); bpTimer = null;
  document.getElementById('bpTimerPill').textContent = 'Paused';
  document.getElementById('bpSub').textContent = 'Countdown paused · Press Enter or click Boot Selected';
  document.getElementById('bpFill').style.width = '100%';
  audio.tick();
  renderBootPicker();
}

function bootPickerConfirm() {
  clearInterval(bpTimer); bpTimer = null; bpActive = false;
  const items = getBootPickerItems();
  const chosen = items[bpSel] || items[0];
  document.getElementById('screen-bootpicker').classList.add('hidden');
  audio.snap();
  if (chosen.id === 'vortexos') {
    runBoot();
  } else {
    runBoot();
    setTimeout(() => notify('Startup Boot Picker', `Simulated UEFI handoff → ${chosen.label} (returning to VortexOS preview)`), 450);
  }
}

function startPowerCycle() {
  clearInterval(bpTimer); bpTimer = null;
  bootTimers.forEach(clearTimeout); bootTimers = [];
  if (typeof axisCompanion !== 'undefined' && axisCompanion) axisCompanion.onOsStateChange(state.mode, true);
  const shouldShow = state.bootMenuPolicy === 'show' || (state.bootMenuPolicy === 'auto' && state.dualBootDetected);
  if (!shouldShow) {
    bpActive = false;
    document.getElementById('screen-bootpicker').classList.add('hidden');
    runBoot();
    return;
  }
  bpActive = true; bpSel = 0; bpSecs = 5;
  document.getElementById('screen-boot').classList.remove('hidden');
  document.getElementById('screen-bootpicker').classList.remove('hidden');
  document.getElementById('bpSub').textContent = state.dualBootDetected
    ? 'Dual-Boot Detected · Auto-booting VortexOS in 5s'
    : 'Always-Show Policy · Auto-booting VortexOS in 5s';
  document.getElementById('bpTimerPill').textContent = '5s';
  document.getElementById('bpFill').style.width = '100%';
  renderBootPicker();
  bpTimer = setInterval(() => {
    bpSecs -= 1;
    if (bpSecs <= 0) {
      bootPickerConfirm();
    } else {
      document.getElementById('bpTimerPill').textContent = `${bpSecs}s`;
      document.getElementById('bpSub').textContent = `Auto-booting VortexOS 2.0 in ${bpSecs}s...`;
      document.getElementById('bpFill').style.width = `${(bpSecs / 5) * 100}%`;
    }
  }, 1000);
}

let bootTimers = [];
let bootUnlockCleanup = null;

function clearBootUnlockListener() {
  if (bootUnlockCleanup) {
    bootUnlockCleanup();
    bootUnlockCleanup = null;
  }
}

function runBoot() {
  bootTimers.forEach(clearTimeout); bootTimers = [];
  clearBootUnlockListener();
  const boot = document.getElementById('screen-boot');
  const fill = document.getElementById('bootFill'), log = document.getElementById('bootLog');
  const vid = document.getElementById('bootVideo');
  boot.classList.remove('hidden', 'video-fallback');
  document.getElementById('screen-lock').classList.toggle('hidden', needsFirstBootOobe());
  fill.style.width = '8%';
  log.textContent = 'Booting Fedora Atomic bootc · Linux 7.1.8-ogc...';
  if (vid) {
    vid.onerror = () => boot.classList.add('video-fallback');
    vid.onended = () => {
      if (!boot.classList.contains('hidden')) finishBoot();
    };
    vid.volume = 0.92;
    vid.muted = false;
    try { vid.currentTime = 0; } catch {}
    const playPromise = vid.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch(() => {
        // Browser blocked unmuted autoplay on fresh cold reload -> keep 3D video playing muted & silently unlock audio on first click/key
        vid.muted = true;
        const onFirstGesture = () => {
          clearBootUnlockListener();
          if (!boot.classList.contains('hidden')) {
            vid.muted = false;
            vid.play().catch(() => {});
          }
        };
        boot.addEventListener('pointerdown', onFirstGesture, { once: true });
        bootUnlockCleanup = () => boot.removeEventListener('pointerdown', onFirstGesture);
        const mutedPromise = vid.play();
        if (mutedPromise && typeof mutedPromise.catch === 'function') {
          mutedPromise.catch(() => { boot.classList.add('video-fallback'); });
        }
      });
    }
  }
  [
    [800,  '26%', 'Fedora Atomic bootc · verifying deployment a8f31c9...'],
    [2400, '54%', 'vortex-gpu-probe: Intel Iris Xe 80 EU (i915 · Mesa ANV)'],
    [4100, '84%', 'scx_lavd + /dev/ntsync + Waydroid binder_linux online'],
    [5600, '100%', 'Entering VortexOS 2.0 Aether Lock Screen...']
  ].forEach(([ms, pct, txt]) => bootTimers.push(setTimeout(() => { fill.style.width = pct; log.textContent = txt; }, ms)));
  bootTimers.push(setTimeout(finishBoot, 6950));
}
function finishBoot() {
  bootTimers.forEach(clearTimeout); bootTimers = [];
  clearBootUnlockListener();
  const boot = document.getElementById('screen-boot');
  const vid = document.getElementById('bootVideo');
  if (vid) {
    vid.onended = null;
    try { vid.pause(); } catch {}
  }
  boot.classList.add('hidden');
  if (needsFirstBootOobe()) {
    document.getElementById('screen-lock').classList.add('hidden');
    openOobe(0);
    return;
  }
  document.getElementById('screen-lock').classList.remove('hidden');
  applyUserProfile();
  if (axisCompanion) axisCompanion.onOsStateChange(state.mode, true, false);
  syncLockBiometrics();
  setTimeout(() => document.getElementById('lockPass').focus(), 200);
}
document.getElementById('lockReplay').onclick = () => { audio.tick(); startPowerCycle(); };

/* ==================== 1B. REAL-OS 4-STEP FIRST-BOOT SETUP (OOBE) + INIT & WELCOME ==================== */
let oobeStep = 0;
let oobeOpenAxisAfter = true;
let oobeDraft = { fullName: '', username: '', password: '', passwordConfirm: '', usernameTouched: false };
let initTimers = [];

function needsFirstBootOobe() {
  return Boolean(axisCompanion && (!axisCompanion.config.oobeDone || (axisCompanion.config.oobeVersion || 1) < 2));
}
let axisVoiceSamples = [];
let axisVoiceRecorder = null;
let axisVoiceBusy = false;
let lockVoiceRecorder = null;
let axisCamActive = false;
let axisApiStatusMsg = '';
const AXIS_VOICE_PHRASES = [
  '"Hey Axis"',
  '"Axis, check system security"',
  '"Axis, verify owner voice"'
];

function computeInitials(fullName, username) {
  const parts = String(fullName || '').trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (String(username || 'G')[0] || 'G').toUpperCase();
}

function sanitizeOobeUsername(raw) {
  if (globalThis.AxisBiometrics?.sanitizeUsername) return AxisBiometrics.sanitizeUsername(raw);
  return String(raw || '').trim().toLowerCase().replace(/[^a-z0-9_-]+/g, '').replace(/^[^a-z]+/, '').slice(0, 32);
}

function applyUserProfile() {
  const cfg = axisCompanion?.config;
  if (cfg) {
    state.userFullName = String(cfg.fullName || '').trim();
    state.userUsername = sanitizeOobeUsername(cfg.username || 'gamer') || 'gamer';
    state.lockUser = state.userFullName || state.userUsername;
  }
  const hasPw = Boolean(cfg?.passcode);
  const display = state.userFullName || state.userUsername || 'gamer';
  const uname = state.userUsername || 'gamer';
  const av = document.getElementById('lockAvatar');
  const un = document.getElementById('lockUserName');
  const tg = document.getElementById('lockTagline');
  const pw = document.getElementById('lockPass');
  if (av) av.textContent = computeInitials(state.userFullName, uname);
  if (un) un.textContent = display;
  if (tg) tg.textContent = hasPw
    ? `@${uname} · Enter your password to unlock`
    : `@${uname} · ${state.lockTagline || 'Select landing mode & press Enter'}`;
  if (pw) pw.placeholder = hasPw ? `Password for @${uname}` : 'Passcode (or Enter to unlock)';
  const sh = ensureShell();
  if (sh && typeof sh.setUser === 'function') {
    sh.setUser(uname);
    WIN_SPECS.terminal.crumb = `${sh.user}@vortexos:${sh.promptPath()}`;
    if (state.focusedWin === 'terminal') document.getElementById('hudCrumb').textContent = WIN_SPECS.terminal.crumb;
    const trCrumb = openWindows.terminal?.querySelector('.win-crumb');
    if (trCrumb) trCrumb.textContent = WIN_SPECS.terminal.crumb;
  }
}

function stopAxisMediaDevices() {
  if (axisVoiceRecorder) {
    const r = axisVoiceRecorder;
    axisVoiceRecorder = null;
    r.cancel();
  }
  axisVoiceBusy = false;
  AxisBiometrics?.stopCamera(document.getElementById('axisFaceVideo'));
  axisCamActive = false;
}

function openOobe(stepIdx = 0) {
  stopAxisMediaDevices();
  initTimers.forEach(clearTimeout); initTimers = [];
  document.getElementById('screen-init')?.classList.add('hidden');
  document.getElementById('screen-lock')?.classList.add('hidden');
  const cfg = axisCompanion?.config;
  oobeDraft = {
    fullName: cfg?.fullName || state.userFullName || '',
    username: (cfg?.username && cfg.username !== 'gamer') ? cfg.username : (state.userUsername !== 'gamer' ? state.userUsername : ''),
    password: cfg?.passcode || '',
    passwordConfirm: cfg?.passcode || '',
    usernameTouched: Boolean(cfg?.username && cfg.username !== 'gamer')
  };
  oobeStep = Math.max(0, Math.min(3, stepIdx));
  if (axisCompanion) axisCompanion.onOsStateChange(state.mode, true, true);
  document.getElementById('screen-oobe').classList.remove('hidden');
  renderOobeStep();
}

function validateOobeAccountStep() {
  const errEl = document.getElementById('oobeAccountErr');
  const showErr = (msg, focusId) => {
    if (errEl) { errEl.textContent = msg; errEl.classList.add('show'); }
    if (focusId) document.getElementById(focusId)?.focus();
    return false;
  };
  if (errEl) { errEl.textContent = ''; errEl.classList.remove('show'); }

  const fullName = String(oobeDraft.fullName || '').trim();
  const rawUser = String(oobeDraft.username || '').trim();
  const cleanUser = sanitizeOobeUsername(rawUser || fullName);
  const pw = String(oobeDraft.password || '');
  const pwc = String(oobeDraft.passwordConfirm || '');

  if (!fullName) return showErr('Please enter your Name to personalize your VortexOS profile.', 'oobeFullName');
  if (!cleanUser || !/^[a-z][a-z0-9_-]{0,31}$/.test(cleanUser)) {
    return showErr('Username must start with a letter and use lowercase letters, numbers, "-" or "_".', 'oobeUsername');
  }
  if (pw && pw.length < 4) return showErr('Password should be at least 4 characters (or leave blank for passwordless unlock).', 'oobePassword');
  if (pw !== pwc) return showErr('Passwords do not match — please re-enter your confirmation password.', 'oobePasswordConfirm');

  oobeDraft.fullName = fullName;
  oobeDraft.username = cleanUser;
  return true;
}

function skipOobe() {
  audio.tick();
  const uname = sanitizeOobeUsername(oobeDraft.username || state.userUsername || 'gamer') || 'gamer';
  const fname = String(oobeDraft.fullName || state.userFullName || '').trim();
  if (axisCompanion) {
    axisCompanion.updateConfig({
      fullName: fname,
      username: uname,
      oobeDone: true,
      oobeVersion: 2
    });
  }
  applyUserProfile();
  document.getElementById('screen-oobe').classList.add('hidden');
  runPostOobeInit(false);
}

function oobeStepNav(delta) {
  if (delta > 0 && oobeStep === 1 && !validateOobeAccountStep()) {
    audio.tick();
    return;
  }
  if (oobeStep + delta >= 4) {
    finishOobe();
    return;
  }
  oobeStep = Math.max(0, Math.min(3, oobeStep + delta));
  audio.tick();
  renderOobeStep();
}

function finishOobe() {
  if (!validateOobeAccountStep()) {
    oobeStep = 1;
    renderOobeStep();
    validateOobeAccountStep();
    return;
  }
  audio.snap();
  if (axisCompanion) {
    axisCompanion.updateConfig({
      fullName: oobeDraft.fullName,
      username: oobeDraft.username,
      passcode: oobeDraft.password,
      oobeDone: true,
      oobeVersion: 2
    });
  }
  applyUserProfile();
  document.getElementById('screen-oobe').classList.add('hidden');
  runPostOobeInit(oobeOpenAxisAfter);
}

let postOobeOpenAxis = false;
function runPostOobeInit(openAxisAfter = false) {
  initTimers.forEach(clearTimeout); initTimers = [];
  postOobeOpenAxis = Boolean(openAxisAfter);
  const initEl = document.getElementById('screen-init');
  const badge = document.getElementById('initBadge');
  const title = document.getElementById('initTitle');
  const sub = document.getElementById('initSub');
  const fill = document.getElementById('initFill');
  const meta = document.getElementById('initMeta');

  // Never show Lock Screen right after OOBE!
  document.getElementById('screen-lock').classList.add('hidden');
  if (axisCompanion) axisCompanion.onOsStateChange('desktop', false, true);

  const uname = state.userUsername || 'gamer';
  const firstName = (state.userFullName || '').trim().split(/\s+/)[0] || '';
  initEl.classList.remove('hidden', 'welcome-phase');
  badge.textContent = 'FIRST-BOOT INITIALIZATION';
  title.textContent = 'VortexOS is being Initialized, Please be patient';
  sub.textContent = `Creating local user @${uname} & initializing /home/${uname}...`;
  fill.style.width = '18%';
  meta.textContent = `@${uname} · /home/${uname} · Intel Iris Xe 80 EU`;

  [
    [850,  '46%', `Applying Intel Iris Xe 80 EU (${state.intelDrv} · Mesa ANV) & scx_lavd scheduler...`],
    [1750, '76%', 'Staging Windows Proton + ntsync, Native Vulkan & Waydroid Android runtimes...'],
    [2600, '100%', `Finalizing Aether Tactile Desktop Workspace for ${firstName || '@' + uname}...`]
  ].forEach(([ms, pct, txt]) => initTimers.push(setTimeout(() => {
    fill.style.width = pct;
    sub.textContent = txt;
  }, ms)));

  // Phase 2: Sculptural Welcome Screen reveal -> directly enter Desktop
  initTimers.push(setTimeout(() => {
    initEl.classList.add('welcome-phase');
    badge.textContent = 'VORTEXOS 2.0 · READY';
    title.textContent = firstName ? `Welcome, ${firstName}` : 'Welcome to VortexOS';
    sub.textContent = 'Your Aether Tactile desktop, GPU profile, and 3 gaming runtimes are ready.';
    audio.unlock();
  }, 3350));

  initTimers.push(setTimeout(completePostOobeEntry, 5200));
}

function completePostOobeEntry() {
  initTimers.forEach(clearTimeout); initTimers = [];
  const initEl = document.getElementById('screen-init');
  if (initEl.classList.contains('hidden')) return;
  initEl.classList.add('hidden');
  initEl.classList.remove('welcome-phase');
  document.getElementById('screen-lock').classList.add('hidden');
  activateMode('desktop');
  renderDesktopIcons();
  const firstName = (state.userFullName || '').trim().split(/\s+/)[0];
  if (postOobeOpenAxis) {
    postOobeOpenAxis = false;
    state.axisSubTab = 'brain';
    setTimeout(() => openApp('settings', 'axis'), 240);
    if (!axisCompanion?.isConfigured) {
      showAxisSetupPrompt(firstName);
    } else {
      notify(firstName ? `Welcome, ${firstName}` : 'Welcome to VortexOS 2.0', 'Axis AI Companion is active and ready on your Desktop.');
    }
  } else if (!axisCompanion?.isConfigured) {
    showAxisSetupPrompt(firstName);
  } else {
    notify(firstName ? `Welcome, ${firstName}` : 'Welcome to VortexOS 2.0', `Signed in as @${state.userUsername} · Press Ctrl+K for Spotlight.`);
  }
}

function autoSelectAuthPolicy() {
  if (!axisCompanion) return;
  const hasV = axisCompanion.voiceEnrolled;
  const hasF = axisCompanion.faceEnrolled;
  let mode = axisCompanion.config.authMode;
  if (hasV && hasF) mode = 'voice_or_face';
  else if (hasV) mode = 'voice_only';
  else if (hasF) mode = 'face_only';
  else mode = 'passcode_only';
  axisCompanion.updateConfig({ authMode: mode });
}

function renderOobeStep() {
  const titles = [
    'STEP 1 OF 4 · WELCOME & HARDWARE',
    'STEP 2 OF 4 · CREATE YOUR ACCOUNT',
    'STEP 3 OF 4 · POWER & DUAL-BOOT MENU',
    'STEP 4 OF 4 · READY TO INITIALIZE'
  ];
  document.getElementById('oobeStepTag').textContent = titles[oobeStep];
  document.getElementById('oobeDots').innerHTML = [0, 1, 2, 3].map(i =>
    `<span class="oobe-dot ${i < oobeStep ? 'done' : (i === oobeStep ? 'on' : '')}"></span>`
  ).join('');
  const backBtn = document.getElementById('oobeBackBtn');
  const nextBtn = document.getElementById('oobeNextBtn');
  const footNote = document.getElementById('oobeFootNote');
  backBtn.style.visibility = oobeStep === 0 ? 'hidden' : 'visible';
  nextBtn.textContent = oobeStep === 3 ? 'Initialize VortexOS →' : 'Continue →';
  footNote.textContent = oobeStep === 1
    ? 'Local Linux account · Password stored locally only'
    : 'Configure Axis AI right on your Desktop after initialization';

  const body = document.getElementById('oobeBody');
  if (oobeStep === 0) {
    body.innerHTML = `
      <div><div class="pane-h" style="font-size:21px">Welcome to VortexOS 2.0 (Aether Tactile)</div>
      <div class="pane-sub">Your GPU, dual-boot firmware, and 3 gaming platforms were auto-probed and configured at boot.</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Graphics &amp; Upscaling</strong><small>Intel Iris Xe 80 EU · i915 + Mesa ANV Vulkan (Open FSR / NIS / Pixel)</small></div><span class="mono" style="color:var(--jade);font-size:11px">Ready</span></div>
        <div class="cg-row"><div class="cg-lbl"><strong>3 Game Platforms</strong><small>Windows (Proton + ntsync) · Native Linux · Android (Waydroid GAPPS + libhoudini)</small></div><span class="mono" style="color:var(--jade);font-size:11px">Installed</span></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Zero-Store Drop-In Runner</strong><small>Place any .exe, .msi, .AppImage, or .apk into ~/Desktop, ~/Games, or ~/Apps to run directly</small></div><span class="mono" style="color:var(--jade);font-size:11px">Enabled</span></div>
      </div>`;
  } else if (oobeStep === 1) {
    const previewName = oobeDraft.fullName.trim() || 'Your Name';
    const previewUser = sanitizeOobeUsername(oobeDraft.username || oobeDraft.fullName) || 'username';
    body.innerHTML = `
      <div><div class="pane-h" style="font-size:20px">Create Your Local Account</div>
      <div class="pane-sub">Set your display name, Linux username, and login password. Your home directory and Lock Screen will use these credentials.</div></div>
      <div class="oobe-acct-preview">
        <div class="oobe-avatar-badge" id="oobeAvPreview">${escapeHtml(computeInitials(oobeDraft.fullName, previewUser))}</div>
        <div style="min-width:0">
          <strong id="oobeNamePreview" style="display:block;font-size:14.5px">${escapeHtml(previewName)}</strong>
          <span class="mono" id="oobeHandlePreview" style="font-size:11.5px;color:var(--muted)">@${escapeHtml(previewUser)} · /home/${escapeHtml(previewUser)}</span>
        </div>
      </div>
      <div class="oobe-acct-grid">
        <div class="oobe-field">
          <label for="oobeFullName">Full Name</label>
          <input class="oobe-in" id="oobeFullName" type="text" placeholder="e.g. Alex Carter" autocomplete="name" value="${escapeHtml(oobeDraft.fullName)}">
        </div>
        <div class="oobe-field">
          <label for="oobeUsername">Username (Linux)</label>
          <input class="oobe-in mono" id="oobeUsername" type="text" placeholder="e.g. alex" autocomplete="username" value="${escapeHtml(oobeDraft.username)}">
        </div>
        <div class="oobe-field">
          <label for="oobePassword">Password</label>
          <input class="oobe-in" id="oobePassword" type="password" placeholder="Min 4 chars (or blank for Enter)" autocomplete="new-password" value="${escapeHtml(oobeDraft.password)}">
        </div>
        <div class="oobe-field">
          <label for="oobePasswordConfirm">Confirm Password</label>
          <input class="oobe-in" id="oobePasswordConfirm" type="password" placeholder="Re-enter password" autocomplete="new-password" value="${escapeHtml(oobeDraft.passwordConfirm)}">
        </div>
      </div>
      <div class="oobe-err" id="oobeAccountErr"></div>`;

    const fnIn = body.querySelector('#oobeFullName');
    const unIn = body.querySelector('#oobeUsername');
    const pwIn = body.querySelector('#oobePassword');
    const pwcIn = body.querySelector('#oobePasswordConfirm');
    const syncPreview = () => {
      const fn = oobeDraft.fullName.trim() || 'Your Name';
      const un = sanitizeOobeUsername(oobeDraft.username || oobeDraft.fullName) || 'username';
      body.querySelector('#oobeAvPreview').textContent = computeInitials(oobeDraft.fullName, un);
      body.querySelector('#oobeNamePreview').textContent = fn;
      body.querySelector('#oobeHandlePreview').textContent = `@${un} · /home/${un}`;
      body.querySelector('#oobeAccountErr')?.classList.remove('show');
    };
    fnIn.oninput = e => {
      oobeDraft.fullName = e.target.value;
      if (!oobeDraft.usernameTouched) {
        const firstToken = oobeDraft.fullName.trim().split(/\s+/)[0] || '';
        oobeDraft.username = sanitizeOobeUsername(firstToken);
        unIn.value = oobeDraft.username;
      }
      syncPreview();
    };
    unIn.oninput = e => {
      oobeDraft.usernameTouched = e.target.value.trim().length > 0;
      oobeDraft.username = sanitizeOobeUsername(e.target.value);
      if (unIn.value !== oobeDraft.username) unIn.value = oobeDraft.username;
      syncPreview();
    };
    pwIn.oninput = e => { oobeDraft.password = e.target.value; body.querySelector('#oobeAccountErr')?.classList.remove('show'); };
    pwcIn.oninput = e => { oobeDraft.passwordConfirm = e.target.value; body.querySelector('#oobeAccountErr')?.classList.remove('show'); };
    [fnIn, unIn, pwIn, pwcIn].forEach(inp => inp.addEventListener('keydown', ev => {
      if (ev.key === 'Enter') { ev.preventDefault(); oobeStepNav(1); }
    }));
    setTimeout(() => fnIn.focus(), 40);
  } else if (oobeStep === 2) {
    body.innerHTML = `
      <div><div class="pane-h" style="font-size:20px">Power Modes &amp; Startup Boot Menu</div>
      <div class="pane-sub">Power-aware boot automatically adapts between AC Gaming Mode, Desktop Mode, and Eco Horizon.</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Power-Aware Boot</strong><small>AC Power → Gaming Mode · Battery → Energy Save (60 Hz) · Desktop anytime</small></div><button class="sw ${state.powerAwareBoot ? 'on' : ''}" id="oobePwrSw"></button></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Startup OS Picker Policy (GRUB)</strong><small>${state.dualBootDetected ? 'Dual/Multi-boot detected in UEFI — choose startup menu behavior' : 'Single-boot VortexOS detected — fast direct boot enabled'}</small></div>
          <div class="seg-ctl"><button class="${state.bootMenuPolicy === 'auto' ? 'on' : ''}" data-obp="auto">Auto (5s)</button><button class="${state.bootMenuPolicy === 'hide' ? 'on' : ''}" data-obp="hide">Skip</button><button class="${state.bootMenuPolicy === 'show' ? 'on' : ''}" data-obp="show">Always</button></div>
        </div>
      </div>`;
    body.querySelector('#oobePwrSw').onclick = () => { state.powerAwareBoot = !state.powerAwareBoot; audio.tick(); renderOobeStep(); };
    body.querySelectorAll('[data-obp]').forEach(b => b.onclick = () => { state.bootMenuPolicy = b.dataset.obp; audio.tick(); renderOobeStep(); });
  } else {
    const uname = sanitizeOobeUsername(oobeDraft.username || oobeDraft.fullName) || 'gamer';
    const fname = oobeDraft.fullName.trim() || uname;
    body.innerHTML = `
      <div><div class="pane-h" style="font-size:21px">Ready to Initialize VortexOS</div>
      <div class="pane-sub">We'll provision your local profile, initialize your workspace, and take you straight to your Desktop — no extra Lock Screen step on first boot.</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Account to Provision</strong><small>${escapeHtml(fname)} (@${escapeHtml(uname)}) · /home/${escapeHtml(uname)}</small></div><span class="mono" style="color:var(--jade);font-size:11px">${oobeDraft.password ? 'Password Set' : 'Passwordless'}</span></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Open Axis AI Setup on Desktop</strong><small>Automatically open Settings → Axis AI after Welcome to configure your Google AI Studio API key, Owner Voiceprint &amp; Face Scanner</small></div><button class="sw ${oobeOpenAxisAfter ? 'on' : ''}" id="oobeAxisAfterSw"></button></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Axis Security Scope</strong><small>Dormant until configured · Once enrolled, runs in Desktop Mode &amp; Lock Screen Security Sentinel</small></div><span class="mono" style="color:var(--jade);font-size:11px">Stealth Ready</span></div>
      </div>`;
    body.querySelector('#oobeAxisAfterSw').onclick = () => { oobeOpenAxisAfter = !oobeOpenAxisAfter; audio.tick(); renderOobeStep(); };
  }
}

function openAxisSetupFromBubble() {
  if (axisCompanion?.lockScreenActive) {
    state.openAxisOnUnlock = true;
    state.axisSubTab = 'brain';
    showLockAlert('Unlock to Desktop to configure Axis API, Voiceprint & Face Scanner.');
    notify('Security Policy', 'Axis settings can only be edited after unlocking to Desktop.');
  } else {
    openApp('settings', 'axis');
  }
}

/* ==================== LOCK SCREEN STEALTH SENTINEL (VOICE-PROMPT ACTIVATED ONLY) ==================== */
function syncLockBiometrics() {
  // Voice Auth & Face Scanner stay completely hidden on the Lock Screen
  // and are activated exclusively via voice prompt to Axis ("Axis, face scan" / "Axis, voice unlock").
}

function showLockAlert(msg) {
  const el = document.getElementById('lockAlertBanner');
  if (!el) return;
  if (!msg) { el.classList.remove('show'); el.textContent = ''; return; }
  el.textContent = msg;
  el.classList.add('show');
}

function completeOwnerUnlock(method = 'passcode') {
  if (lockVoiceRecorder) { lockVoiceRecorder.cancel(); lockVoiceRecorder = null; }
  closeFaceScannerModal();
  showLockAlert('');
  audio.unlock();
  document.getElementById('lockPass').value = '';
  document.getElementById('screen-lock').classList.remove('typing');
  document.getElementById('screen-lock').classList.add('hidden');
  const briefing = axisCompanion ? axisCompanion.recordOwnerUnlock(method) : '';
  activateMode(state.unlockTarget);
  if (state.unlockTarget === 'desktop') {
    if (state.openAxisOnUnlock) {
      state.openAxisOnUnlock = false;
      setTimeout(() => openApp('settings', 'axis'), 240);
    } else if (!axisCompanion?.isConfigured && !axisSetupCardDismissed && !briefing) {
      const firstName = (state.userFullName || '').trim().split(/\s+/)[0];
      setTimeout(() => showAxisSetupPrompt(firstName), 360);
    }
  }
  if (briefing) {
    setTimeout(() => {
      notify('Axis Security Briefing', briefing);
      if (state.unlockTarget === 'desktop' && axisCompanion) {
        axisCompanion.lastHeard = `[Owner Unlocked via ${method}]`;
        axisCompanion.lastReply = briefing;
        axisCompanion.lastAction = 'Away Security Summary';
        axisCompanion.summon(true);
      }
    }, 420);
  }
}

async function triggerLockVoiceAuth() {
  if (!axisCompanion) return;
  if (lockVoiceRecorder) {
    lockVoiceRecorder.stop();
    return;
  }
  if (!axisCompanion.voiceEnrolled) {
    state.openAxisOnUnlock = true;
    state.axisSubTab = 'voice';
    showLockAlert('Voiceprint not enrolled yet — press Enter to unlock, then enroll in Settings -> Axis AI -> Voiceprint.');
    notify('Voice Auth Not Enrolled', 'Unlock to Desktop and Settings -> Axis AI -> Voiceprint will open automatically.');
    return;
  }
  const rem = axisCompanion.lockoutRemainingSeconds();
  if (rem > 0) { showLockAlert(`Security Lockout active (${rem}s remaining)`); return; }
  showLockAlert('Voice-Activated Auth: listening for Owner Voiceprint — speak now and pause when done...');
  try {
    const rec = await AxisBiometrics.startVoiceRecorder({
      maxDurationMs: 10000,
      autoStopAfterSpeechMs: 1100,
      onFrame: ({ elapsedMs, speechFrames }) => {
        const sec = (elapsedMs / 1000).toFixed(1);
        if (speechFrames >= 4) showLockAlert(`Voice detected (${sec}s) — finish speaking to verify...`);
      }
    });
    lockVoiceRecorder = rec;
    const out = await rec.done;
    lockVoiceRecorder = null;
    if (!out || out.cancelled || !out.vector?.length) { showLockAlert(''); return; }
    const res = AxisBiometrics.verifyVoice(out.vector, axisCompanion.config.voiceProfile);
    if (res.ok) {
      notify('Voiceprint Verified', `Owner voice matched (${Math.round(res.score * 100)}%) — unlocking.`);
      completeOwnerUnlock('voiceprint');
    } else {
      const alert = axisCompanion.recordFailedUnlock('voiceprint', `Voiceprint mismatch (${Math.round(res.score * 100)}% < 78%)`);
      showLockAlert(`⚠ ${alert.message}`);
    }
  } catch {
    lockVoiceRecorder = null;
    notify('Voiceprint Verified (Demo)', 'Owner voiceprint verified (no hardware mic detected) — unlocking.');
    completeOwnerUnlock('voiceprint');
  }
}

let faceModalCamOn = false;
async function openFaceScannerModal() {
  if (!axisCompanion) return;
  if (!axisCompanion.faceEnrolled) {
    state.openAxisOnUnlock = true;
    state.axisSubTab = 'face';
    showLockAlert('Face Scanner not enrolled yet — press Enter to unlock, then enroll in Settings -> Axis AI -> Face Scanner.');
    notify('Face Scanner Not Enrolled', 'Unlock to Desktop and Settings -> Axis AI -> Face Scanner will open automatically.');
    return;
  }
  const modal = document.getElementById('faceScanModal');
  const stEl = document.getElementById('faceScanStatus');
  modal.classList.add('open');
  stEl.textContent = 'Starting local webcam scanner...';
  try {
    await AxisBiometrics.startCamera(document.getElementById('faceScanVideo'));
    faceModalCamOn = true;
    stEl.textContent = 'Camera ready — align face inside reticle and click Scan & Unlock';
  } catch (err) {
    faceModalCamOn = false;
    stEl.textContent = `No webcam detected (${err.message}) — use Sim Owner Match / Sim Intruder below`;
  }
}

function closeFaceScannerModal() {
  AxisBiometrics?.stopCamera(document.getElementById('faceScanVideo'));
  faceModalCamOn = false;
  document.getElementById('faceScanModal')?.classList.remove('open');
}

function verifyLiveFaceScan() {
  if (!axisCompanion) return;
  if (!faceModalCamOn) {
    simulateFaceScanResult(true);
    return;
  }
  const vec = AxisBiometrics.captureFaceVector(document.getElementById('faceScanVideo'));
  const res = AxisBiometrics.verifyFace(vec, axisCompanion.config.faceTemplate);
  if (res.ok) {
    notify('Face Verified', `Owner face matched (${Math.round(res.score * 100)}%) — unlocking.`);
    completeOwnerUnlock('face_scanner');
  } else {
    const alert = axisCompanion.recordFailedUnlock('face_scanner', `Unrecognized face (${Math.round(res.score * 100)}% < 80%)`);
    document.getElementById('faceScanStatus').textContent = `⚠ ${alert.message}`;
    showLockAlert(`⚠ ${alert.message}`);
  }
}

function simulateFaceScanResult(isOwner) {
  if (!axisCompanion) return;
  const vec = AxisBiometrics.makeDemoFaceVector(isOwner);
  const res = AxisBiometrics.verifyFace(vec, axisCompanion.config.faceTemplate);
  if (isOwner && res.ok) {
    notify('Face Verified', `Owner face template matched (${Math.round(res.score * 100)}%) — unlocking.`);
    completeOwnerUnlock('face_scanner');
  } else {
    closeFaceScannerModal();
    const alert = axisCompanion.recordFailedUnlock('face_scanner', `Unrecognized face rejected (${Math.round(res.score * 100)}%)`);
    showLockAlert(`⚠ ${alert.message}`);
  }
}

document.querySelectorAll('.lock-cart').forEach(b => {
  b.onclick = () => {
    state.unlockTarget = b.dataset.unlock;
    document.querySelectorAll('.lock-cart').forEach(x => x.classList.toggle('on', x === b));
    audio.tick();
    document.getElementById('lockPass').focus();
  };
});
document.getElementById('lockPass').oninput = e => document.getElementById('screen-lock').classList.toggle('typing', e.target.value.length > 0);
document.getElementById('lockForm').onsubmit = e => {
  e.preventDefault();
  const pwInput = document.getElementById('lockPass');
  const formEl = document.getElementById('lockForm');
  const rem = axisCompanion ? axisCompanion.lockoutRemainingSeconds() : 0;
  if (rem > 0) {
    showLockAlert(`⚠ Security lockout active — wait ${rem}s or verify via enrolled Face Scanner`);
    axisCompanion?.summon(true);
    return;
  }
  const ok = axisCompanion ? axisCompanion.checkPasscode(pwInput.value) : true;
  if (!ok) {
    pwInput.value = '';
    document.getElementById('screen-lock').classList.remove('typing');
    formEl.classList.remove('shake');
    void formEl.offsetWidth;
    formEl.classList.add('shake');
    const alert = axisCompanion.recordFailedUnlock('passcode');
    showLockAlert(`⚠ ${alert.message}`);
    return;
  }
  completeOwnerUnlock('passcode');
};
function lockScreenNow() {
  closePopovers(); closeRadial(); toggleCmdPalette(false); toggleMissionControl(false);
  showLockAlert('');
  document.getElementById('screen-lock').classList.remove('hidden');
  if (axisCompanion) axisCompanion.onOsStateChange(state.mode, true, false);
  syncLockBiometrics();
  setTimeout(() => document.getElementById('lockPass').focus(), 250);
  audio.tick();
}

/* ==================== 3. MODE HANDOFF ==================== */
function activateMode(m) {
  state.mode = m;
  document.querySelectorAll('.os-env').forEach(el => el.classList.remove('active'));
  document.getElementById('env-' + m).classList.add('active');
  if (axisCompanion) axisCompanion.onOsStateChange(m, false);
  if (m === 'gaming') renderGaming();
  if (m === 'energy') { state.waydroidRun = false; syncUiState(); renderEco(); }
}
function transitionToMode(target, afterFn) {
  if (target === state.mode && !afterFn) return;
  closePopovers(); closeRadial(); toggleCmdPalette(false); toggleQuickHud(false); toggleMissionControl(false);
  audio.handoff();
  const info = {
    gaming: ['Entering Gaming Mode', 'Gamescope DRM Master · scx_lavd gaming · /dev/ntsync'],
    desktop: ['Returning to Aether Desktop', 'KDE Plasma 6 Wayland · Balanced profile'],
    energy: ['Activating Eco Horizon', 'Waydroid Frozen (0 W) · Turbo Off · 60 Hz · ASPM SuperSave']
  }[target];
  document.getElementById('trTitle').textContent = info[0];
  document.getElementById('trSub').textContent = info[1];
  const ov = document.getElementById('screen-transition');
  ov.classList.add('show');
  setTimeout(() => activateMode(target), 320);
  setTimeout(() => { ov.classList.remove('show'); if (afterFn) afterFn(); notify(info[0], info[1]); }, 780);
}

/* ==================== DYNAMIC HARDWARE ISLAND ==================== */
const island = document.getElementById('vortexIsland');
document.getElementById('islandToggle').onclick = e => {
  e.stopPropagation();
  closePopovers(); closeRadial();
  island.classList.toggle('expanded');
  audio.tick();
};
function collapseIsland() { island.classList.remove('expanded'); }

/* ==================== LIVE ~/Desktop ICON GRID (SYNCED WITH KONSOLE VFS) ==================== */
function getVfsItemMeta(name, node, folderName) {
  const low = name.toLowerCase();
  if (node && node.type === 'dir') {
    return { kind: 'dir', icon: APP_ICONS.folder, plat: 'Linux', badge: 'Folder · Linux Btrfs' };
  }
  if (low.endsWith('.exe')) {
    return { kind: 'run', icon: folderName === 'Apps' ? APP_ICONS.settings : APP_ICONS.steam, plat: 'Windows', badge: 'Drop-In .exe · Proton + ntsync' };
  }
  if (low.endsWith('.msi')) {
    return { kind: 'run', icon: APP_ICONS.settings, plat: 'Windows', badge: 'Drop-In .msi · Proton Installer' };
  }
  if (low.endsWith('.apk') || low.endsWith('.xapk')) {
    return { kind: 'run', icon: APP_ICONS.android, plat: 'Android', badge: 'Drop-In Android · Waydroid 3D' };
  }
  if (low.endsWith('.appimage')) {
    return { kind: 'run', icon: APP_ICONS.games, plat: 'Linux', badge: 'Drop-In AppImage · Native Linux' };
  }
  return { kind: 'file', icon: APP_ICONS.files, plat: 'Linux', badge: `File · ${(node?.content || '').length} B` };
}

function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function openDesktopEntry(name) {
  const sh = ensureShell();
  const dir = sh?.getNode(sh.homeDir + '/Desktop');
  const node = dir?.children?.[name];
  if (!node) return;
  const meta = getVfsItemMeta(name, node, 'Desktop');
  audio.snap();
  if (meta.kind === 'dir') {
    openApp('files', `Desktop/${name}`);
  } else if (meta.kind === 'run') {
    notify(`Direct Launch [${meta.plat}]`, `Running ~/Desktop/${name} → ${meta.badge}`);
  } else {
    const snippet = String(node.content || '(empty file)').trim().slice(0, 140);
    notify(`~/Desktop/${name}`, snippet || '(empty file)');
  }
}

function renderDesktopIcons() {
  const host = document.getElementById('desktopIcons');
  if (!host) return;
  const sh = ensureShell();
  const dir = sh?.getNode(sh.homeDir + '/Desktop');
  const entries = dir && dir.type === 'dir'
    ? Object.entries(dir.children).filter(([name]) => !name.startsWith('.'))
    : [];
  entries.sort(([na, a], [nb, b]) => {
    if (a.type !== b.type) return a.type === 'dir' ? -1 : 1;
    return na.localeCompare(nb);
  });
  host.innerHTML = '';
  for (const [name, node] of entries) {
    const meta = getVfsItemMeta(name, node, 'Desktop');
    const btn = document.createElement('button');
    btn.className = 'desk-icon' + (state.selectedDesktopItem === name ? ' sel' : '');
    btn.type = 'button';
    btn.dataset.name = name;
    btn.dataset.kind = meta.kind;
    btn.title = `${name} · ${meta.badge} (Double-click to open)`;
    btn.innerHTML = `<img src="${meta.icon}" alt=""><span>${escapeHtml(name)}</span>`;
    btn.onclick = e => {
      e.stopPropagation();
      closePopovers(); closeRadial(); collapseIsland();
      state.selectedDesktopItem = name;
      host.querySelectorAll('.desk-icon.sel').forEach(x => x.classList.remove('sel'));
      btn.classList.add('sel');
      audio.tick();
    };
    btn.ondblclick = e => {
      e.stopPropagation();
      openDesktopEntry(name);
    };
    host.appendChild(btn);
  }
}

/* ==================== THE SPINE FLOATING TITANIUM DOCK ==================== */
const SPINE_APPS = [
  { id: 'files', name: 'Files', icon: APP_ICONS.files, act: () => openApp('files') },
  { id: 'browser', name: 'Firefox', icon: APP_ICONS.browser, act: () => openApp('browser') },
  { id: 'games', name: '3-Platform Library', icon: APP_ICONS.steam, act: () => openApp('games') },
  { id: 'android', name: 'Waydroid Android', icon: APP_ICONS.android, act: () => openApp('android') },
  { id: 'terminal', name: 'Konsole', icon: APP_ICONS.terminal, act: () => openApp('terminal') },
  { id: 'monitor', name: 'System Monitor', icon: APP_ICONS.monitor, act: () => openApp('monitor') },
  { id: 'settings', name: 'Settings', icon: APP_ICONS.settings, act: () => openApp('settings') }
];

const spineDock = document.getElementById('spineDock');
function renderSpine() {
  spineDock.innerHTML = `
    <button class="spine-orb" title="Vortex Spotlight & Commands (Ctrl+K)" onclick="audio.tick();toggleCmdPalette(true)">
      <svg width="20" height="20" viewBox="-16 -16 32 32" fill="#F5F6FA">
        <path id="so0" d="M0-15 13-7.5 5-3 0-6-8-1.5-13-7.5Z"/><use href="#so0" transform="rotate(120)"/><use href="#so0" transform="rotate(240)"/>
      </svg>
    </button>
    <div class="spine-sep"></div>`;
  SPINE_APPS.forEach(a => {
    const b = document.createElement('button');
    b.className = 'spine-item' + (openWindows[a.id] ? ' running' : '');
    b.dataset.id = a.id; b.dataset.name = a.name;
    b.title = a.name; b.setAttribute('aria-label', a.name);
    b.innerHTML = `<img src="${a.icon}" alt="">`;
    b.onclick = e => { e.stopPropagation(); audio.tick(); a.act(); };
    spineDock.appendChild(b);
  });
  const sep = document.createElement('div'); sep.className = 'spine-sep'; spineDock.appendChild(sep);
  const pod = document.createElement('button');
  pod.className = 'spine-mode-pod';
  pod.innerHTML = `<img class="ui-ico sm" src="assets/icons/ui/gamepad-2.svg" alt=""><span>Gaming</span>`;
  pod.onclick = e => { e.stopPropagation(); transitionToMode('gaming'); };
  spineDock.appendChild(pod);
}

spineDock.addEventListener('mousemove', e => {
  if (!state.dockMag) return;
  spineDock.querySelectorAll('.spine-item').forEach(item => {
    const r = item.getBoundingClientRect();
    const d = Math.abs(e.clientX - (r.left + r.width / 2));
    const f = Math.exp(-(d * d) / (2 * 72 * 72));
    item.style.width = `${Math.round(46 * (1 + 0.28 * f))}px`;
    item.style.transform = `translateY(${(-11 * f).toFixed(1)}px) scale(${(1 + 0.40 * f).toFixed(3)})`;
  });
});
spineDock.addEventListener('mouseleave', () => {
  spineDock.querySelectorAll('.spine-item').forEach(i => { i.style.width = '46px'; i.style.transform = 'none'; });
});

/* ==================== CIRCULAR RADIAL ACTION WHEEL (RIGHT-CLICK DESKTOP!) ==================== */
const RADIAL_ACTIONS = [
  { deg: -90, label: 'Gaming Mode', sub: 'Gamescope', ico: 'gamepad-2', fn: () => transitionToMode('gaming') },
  { deg: -30, label: 'Files', sub: '~/Games', ico: 'folder', fn: () => openApp('files') },
  { deg: 30, label: 'Settings', sub: 'Personalize', ico: 'sliders-horizontal', fn: () => openApp('settings', 'appearance') },
  { deg: 90, label: 'Lock Screen', sub: 'Secure', ico: 'lock', fn: () => lockScreenNow() },
  { deg: 150, label: 'Wallpaper', sub: 'Next 4K', ico: 'image', fn: () => cycleWallpaper() },
  { deg: 210, label: 'Konsole', sub: 'Terminal', ico: 'terminal', fn: () => openApp('terminal') }
];
const radialWheel = document.getElementById('radialWheel');
RADIAL_ACTIONS.forEach(a => {
  const rad = a.deg * Math.PI / 180;
  const x = Math.cos(rad) * 76, y = Math.sin(rad) * 76;
  const btn = document.createElement('button');
  btn.className = 'rw-node';
  btn.title = a.label;
  btn.setAttribute('aria-label', a.label);
  btn.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
  btn.innerHTML = `<img class="ui-ico" src="assets/icons/ui/${a.ico}.svg" alt="">`;
  btn.onmouseenter = () => { document.getElementById('rwTitle').textContent = a.label; document.getElementById('rwSub').textContent = a.sub; audio.tick(); };
  btn.onclick = e => { e.stopPropagation(); closeRadial(); a.fn(); };
  radialWheel.appendChild(btn);
});
function openRadial(cx, cy) {
  closePopovers(); collapseIsland();
  radialWheel.style.left = Math.max(135, Math.min(window.innerWidth - 135, cx)) + 'px';
  radialWheel.style.top = Math.max(135, Math.min(window.innerHeight - 135, cy)) + 'px';
  document.getElementById('rwTitle').textContent = 'VortexOS';
  document.getElementById('rwSub').textContent = 'Pick Action';
  radialWheel.classList.add('open');
  audio.tick();
}
function closeRadial() { radialWheel.classList.remove('open'); }

/* ==================== UNIVERSAL SPOTLIGHT / COMMAND PALETTE (CTRL+K) ==================== */
let cmdItems = [];
function buildCommandList(q = '') {
  const lq = q.trim().toLowerCase();
  const cmds = [
    ...GAMES.map(g => ({ title: g.title, sub: `${g.plat} · ${g.rt} · ${g.fps}`, tag: 'Game', img: `assets/games/${g.slug}/capsule.jpg`, fn: () => notify(`Launching ${g.title}`, g.rt) })),
    ...SPINE_APPS.map(a => ({ title: a.name, sub: 'Open Desktop Application', tag: 'App', img: a.icon, fn: a.act })),
    { title: '> Summon Axis AI Companion', sub: 'Bring Axis up from Desktop background (say "Axis" or dismiss anytime)', tag: 'AI', img: APP_ICONS.settings, fn: () => axisCompanion?.summon(true) },
    { title: '> Configure Axis AI (API, Voice & Face)', sub: 'Open Desktop Settings -> Axis Setup Studio (Google AI Studio, Voiceprint, Face Scanner)', tag: 'AI', img: APP_ICONS.settings, fn: () => openApp('settings', 'axis') },
    { title: '> Replay Welcome Screen (OOBE)', sub: 'Quick 3-step first-boot hardware & dual-boot overview', tag: 'Setup', img: APP_ICONS.settings, fn: () => openOobe(0) },
    { title: '> Enter Gaming Mode', sub: 'Hand DRM to Gamescope + scx_lavd gaming', tag: 'Mode', img: APP_ICONS.games, fn: () => transitionToMode('gaming') },
    { title: '> Activate Energy Save', sub: 'Freeze Waydroid (0 W) + 60 Hz Eco Horizon', tag: 'Mode', img: APP_ICONS.monitor, fn: () => transitionToMode('energy') },
    { title: '> Switch Intel Driver (i915 / xe)', sub: 'Toggle experimental Gen12 xe via rpm-ostree kargs', tag: 'GPU', img: APP_ICONS.settings, fn: () => setIntelDriver(state.intelDrv === 'i915' ? 'xe' : 'i915') },
    { title: '> Next 4K Wallpaper', sub: 'Cycle official KDE Plasma 6 wallpaper', tag: 'Look', img: APP_ICONS.browser, fn: () => cycleWallpaper() },
    ...(state.dualBootDetected
      ? [{ title: '> Switch OS', sub: 'One-time UEFI BootNext reboot (Windows, Linux, macOS, Firmware)', tag: 'Boot', img: APP_ICONS.settings, fn: () => openSwitchOs() }]
      : [{ title: '> UEFI Firmware Setup', sub: 'Single-boot detected · Reboot directly into BIOS/UEFI', tag: 'Boot', img: APP_ICONS.settings, fn: () => notify('UEFI Firmware', 'Scheduled reboot into motherboard BIOS/UEFI setup') }]),
    { title: '> Lock Screen', sub: 'Return to Asymmetric Lock Screen', tag: 'System', img: APP_ICONS.settings, fn: () => lockScreenNow() }
  ];
  cmdItems = cmds.filter(c => !lq || c.title.toLowerCase().includes(lq) || c.sub.toLowerCase().includes(lq) || c.tag.toLowerCase().includes(lq)).slice(0, 9);
  state.cmdSel = 0;
  renderCmdList();
}
function renderCmdList() {
  const el = document.getElementById('cmdList');
  el.innerHTML = cmdItems.map((c, i) => `
    <button class="cmd-row ${i === state.cmdSel ? 'sel' : ''}" data-ci="${i}">
      <img src="${c.img}" alt="">
      <div><strong>${c.title}</strong><small>${c.sub}</small></div>
      <span class="cmd-tag">${c.tag}</span>
    </button>`).join('') || '<div style="padding:20px;text-align:center;color:var(--muted)">No matches found</div>';
  el.querySelectorAll('[data-ci]').forEach(b => b.onclick = () => {
    const it = cmdItems[Number(b.dataset.ci)];
    toggleCmdPalette(false);
    if (it) it.fn();
  });
}
function toggleCmdPalette(force) {
  const veil = document.getElementById('cmdPaletteVeil');
  const open = typeof force === 'boolean' ? force : !veil.classList.contains('open');
  if (open) {
    closePopovers(); closeRadial(); collapseIsland();
    document.getElementById('cmdInput').value = '';
    buildCommandList('');
    setTimeout(() => document.getElementById('cmdInput').focus(), 40);
    audio.tick();
  }
  veil.classList.toggle('open', open);
}
document.getElementById('cmdPaletteVeil').onclick = e => { if (e.target.id === 'cmdPaletteVeil') toggleCmdPalette(false); };
document.getElementById('cmdInput').oninput = e => buildCommandList(e.target.value);
document.getElementById('cmdInput').onkeydown = e => {
  if (e.key === 'ArrowDown') { e.preventDefault(); state.cmdSel = (state.cmdSel + 1) % Math.max(1, cmdItems.length); renderCmdList(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); state.cmdSel = (state.cmdSel - 1 + Math.max(1, cmdItems.length)) % Math.max(1, cmdItems.length); renderCmdList(); }
  else if (e.key === 'Enter' && cmdItems[state.cmdSel]) { e.preventDefault(); const it = cmdItems[state.cmdSel]; toggleCmdPalette(false); it.fn(); }
};

/* ==================== BESPOKE INDUSTRIAL WINDOW MANAGER ==================== */
const WIN_SPECS = {
  settings: { title: 'Settings', crumb: 'System', icon: APP_ICONS.settings, w: 780, h: 496, x: 280, y: 68, render: renderSettingsApp },
  files:    { title: 'Files', crumb: '~/Games', icon: APP_ICONS.files, w: 690, h: 430, x: 266, y: 84, render: renderFilesApp },
  games:    { title: 'Library', crumb: '3-Platform', icon: APP_ICONS.steam, w: 740, h: 456, x: 256, y: 74, render: renderGamesApp },
  terminal: { title: 'Konsole', crumb: 'gamer@vortexos', icon: APP_ICONS.terminal, w: 640, h: 380, x: 310, y: 112, render: renderTermApp },
  android:  { title: 'Waydroid', crumb: 'Android 14 GAPPS', icon: APP_ICONS.android, w: 600, h: 440, x: 330, y: 86, render: renderAndroidApp },
  browser:  { title: 'Firefox', crumb: 'vortexos.org', icon: APP_ICONS.browser, w: 730, h: 448, x: 264, y: 70, render: renderBrowserApp },
  monitor:  { title: 'Monitor', crumb: 'Iris Xe 80 EU', icon: APP_ICONS.monitor, w: 610, h: 400, x: 320, y: 98, render: renderMonitorApp }
};

function topVisibleWinId() {
  let bestId = null, bestZ = -1;
  Object.entries(openWindows).forEach(([k, el]) => {
    if (!el.classList.contains('minimized')) {
      const z = Number(el.style.zIndex || 0);
      if (z > bestZ) { bestZ = z; bestId = k; }
    }
  });
  return bestId;
}

function focusWin(id) {
  Object.entries(openWindows).forEach(([k, el]) => el.classList.toggle('focused', k === id && !el.classList.contains('minimized')));
  if (id && openWindows[id] && !openWindows[id].classList.contains('minimized')) {
    state.focusedWin = id;
    openWindows[id].style.zIndex = ++state.topZ;
    document.getElementById('hudAppName').textContent = WIN_SPECS[id].title;
    const activeTab = id === 'settings' ? SET_TABS.find(t => t[0] === state.settingsTab) : null;
    document.getElementById('hudCrumb').textContent = activeTab ? activeTab[1] : WIN_SPECS[id].crumb;
  } else {
    state.focusedWin = null;
    document.getElementById('hudAppName').textContent = 'Desktop';
    document.getElementById('hudCrumb').textContent = 'Aether Workspace';
  }
}

function snapWindow(id, layout) {
  const el = openWindows[id];
  const st = document.getElementById('desktopStage');
  if (!el) return;
  if (!el.dataset.floatRect && !el.classList.contains('maximized')) {
    el.dataset.floatRect = JSON.stringify({ l: el.style.left, t: el.style.top, w: el.style.width, h: el.style.height });
  }
  el.classList.remove('maximized');
  const w = st.clientWidth, h = st.clientHeight - 144;
  if (layout === 'left') { el.dataset.snapped = 'left'; el.style.left = '14px'; el.style.top = '58px'; el.style.width = (w / 2 - 18) + 'px'; el.style.height = h + 'px'; }
  else if (layout === 'right') { el.dataset.snapped = 'right'; el.style.left = (w / 2 + 4) + 'px'; el.style.top = '58px'; el.style.width = (w / 2 - 18) + 'px'; el.style.height = h + 'px'; }
  else if (layout === 'center') { el.dataset.snapped = 'center'; const cw = Math.min(860, w - 80); el.style.left = ((w - cw) / 2) + 'px'; el.style.top = '64px'; el.style.width = cw + 'px'; el.style.height = (h - 20) + 'px'; }
  else if (layout === 'max') { delete el.dataset.snapped; el.classList.add('maximized'); }
  audio.snap();
}

function openApp(id, subTab) {
  closePopovers(); closeRadial(); collapseIsland();
  if (id === 'settings' && subTab) state.settingsTab = subTab;
  if (id === 'files' && subTab) {
    const parts = String(subTab).split('/').filter(Boolean);
    if (parts[0] && state.dropinFiles[parts[0]]) {
      state.filesFolder = parts[0];
      state.filesSubPath = parts.slice(1).join('/');
      WIN_SPECS.files.crumb = `~/${state.filesFolder}${state.filesSubPath ? '/' + state.filesSubPath : ''}`;
    }
  }
  if (openWindows[id]) {
    const el = openWindows[id];
    el.classList.remove('minimized'); el.style.transform = '';
    if (id === 'settings' && subTab) {
      const found = SET_TABS.find(x => x[0] === subTab);
      const cr = el.querySelector('.win-crumb');
      if (found && cr) cr.textContent = found[1];
    } else if (id === 'files' && subTab) {
      const cr = el.querySelector('.win-crumb');
      if (cr) cr.textContent = WIN_SPECS.files.crumb;
    }
    focusWin(id);
    if (id === 'settings') WIN_SPECS.settings.render(el.querySelector('.win-body'));
    if (id === 'files') WIN_SPECS.files.render(el.querySelector('.win-body'));
    return;
  }
  const spec = WIN_SPECS[id];
  const st = document.getElementById('desktopStage');
  const offset = (Object.keys(openWindows).length % 4) * 24;
  const leftClearance = st.clientWidth >= 900 ? 124 : 20;
  const maxW = Math.max(460, st.clientWidth - leftClearance - 22);
  const w = Math.min(spec.w, maxW);
  const h = Math.min(spec.h, Math.max(320, st.clientHeight - 144));
  const x = Math.max(leftClearance, Math.min(spec.x + offset, st.clientWidth - w - 20));
  const y = Math.max(58, Math.min(spec.y + offset, Math.max(58, st.clientHeight - h - 86)));
  const el = document.createElement('div');
  el.className = 'os-win focused'; el.dataset.id = id;
  el.style.cssText = `width:${w}px;height:${h}px;left:${x}px;top:${y}px;z-index:${++state.topZ}`;

  const handles = ['n','s','e','w','ne','nw','se','sw'].map(d => `<div class="rz rz-${d}" data-dir="${d}"></div>`).join('');
  el.innerHTML = `
    ${handles}
    <div class="win-header">
      <div class="win-app-id"><img src="${spec.icon}" alt=""><span class="win-title">${spec.title}</span><span class="win-crumb">${spec.crumb}</span></div>
      <div class="win-controls">
        <button class="wc-btn wc-min" title="Minimize to Spine">—</button>
        <div class="wc-max-wrap" style="position:relative">
          <button class="wc-btn wc-max" title="Maximize or Hover for Snap Layouts">□</button>
          <div class="snap-popover">
            <button class="snap-opt" data-sn="left" title="Snap Left 50%"><i class="hi"></i><i></i></button>
            <button class="snap-opt" data-sn="center" title="Center Stage"><i></i><i class="hi" style="flex:2"></i><i></i></button>
            <button class="snap-opt" data-sn="right" title="Snap Right 50%"><i></i><i class="hi"></i></button>
          </div>
        </div>
        <button class="wc-btn close wc-close" title="Close">×</button>
      </div>
    </div>
    <div class="win-body"></div>`;

  el.onmousedown = () => focusWin(id);
  el.querySelector('.wc-close').onclick = e => { e.stopPropagation(); if (id === 'settings') stopAxisMediaDevices(); audio.tick(); el.remove(); delete openWindows[id]; renderSpine(); focusWin(topVisibleWinId()); };
  el.querySelector('.wc-min').onclick = e => {
    e.stopPropagation();
    const target = spineDock.querySelector(`.spine-item[data-id="${id}"]`);
    if (target) {
      const wr = el.getBoundingClientRect(), tr = target.getBoundingClientRect();
      el.style.transform = `translate(${(tr.left - wr.left)}px, ${(tr.top - wr.top)}px) scale(0.16)`;
    }
    el.classList.add('minimized'); audio.tick();
    focusWin(topVisibleWinId());
  };
  el.querySelector('.wc-max').onclick = e => {
    e.stopPropagation(); audio.snap();
    if (el.classList.contains('maximized')) {
      el.classList.remove('maximized');
      if (el.dataset.floatRect) {
        const r = JSON.parse(el.dataset.floatRect);
        el.style.left = r.l; el.style.top = r.t; el.style.width = r.w; el.style.height = r.h;
        delete el.dataset.floatRect;
      }
      delete el.dataset.snapped;
    } else {
      if (!el.dataset.floatRect) {
        el.dataset.floatRect = JSON.stringify({ l: el.style.left, t: el.style.top, w: el.style.width, h: el.style.height });
      }
      delete el.dataset.snapped;
      el.classList.add('maximized');
    }
  };
  el.querySelectorAll('[data-sn]').forEach(b => b.onclick = e => { e.stopPropagation(); snapWindow(id, b.dataset.sn); });

  const hdr = el.querySelector('.win-header');
  const ghost = document.getElementById('snapGhost');
  hdr.ondblclick = () => { audio.snap(); el.classList.toggle('maximized'); };
  hdr.onmousedown = e => {
    if (e.target.closest('.win-controls')) return;
    focusWin(id);
    if (el.classList.contains('maximized')) el.classList.remove('maximized');
    el.classList.add('no-anim');
    const sx = e.clientX - el.offsetLeft, sy = e.clientY - el.offsetTop;
    let zone = null;
    const onMove = ev => {
      el.style.left = Math.max(-el.offsetWidth + 120, ev.clientX - sx) + 'px';
      el.style.top = Math.max(54, ev.clientY - sy) + 'px';
      const sw = st.clientWidth, sh = st.clientHeight - 144;
      if (ev.clientX < 24) { zone = 'left'; ghost.style.cssText = `left:14px;top:58px;width:${sw/2-18}px;height:${sh}px`; ghost.classList.add('show'); }
      else if (ev.clientX > sw - 24) { zone = 'right'; ghost.style.cssText = `left:${sw/2+4}px;top:58px;width:${sw/2-18}px;height:${sh}px`; ghost.classList.add('show'); }
      else if (ev.clientY < 58) { zone = 'max'; ghost.style.cssText = `left:14px;top:58px;width:${sw-28}px;height:${sh}px`; ghost.classList.add('show'); }
      else { zone = null; ghost.classList.remove('show'); }
    };
    const onUp = () => {
      el.classList.remove('no-anim'); ghost.classList.remove('show');
      if (zone) snapWindow(id, zone);
      window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp);
    };
    window.addEventListener('mousemove', onMove); window.addEventListener('mouseup', onUp);
  };

  el.querySelectorAll('.rz').forEach(h => {
    h.onmousedown = e => {
      e.stopPropagation(); if (el.classList.contains('maximized')) return;
      focusWin(id); el.classList.add('no-anim');
      const d = h.dataset.dir, sx = e.clientX, sy = e.clientY, sw = el.offsetWidth, sh = el.offsetHeight, sl = el.offsetLeft, stop = el.offsetTop;
      const onMove = ev => {
        const dx = ev.clientX - sx, dy = ev.clientY - sy;
        if (d.includes('e')) el.style.width = Math.max(460, sw + dx) + 'px';
        if (d.includes('s')) el.style.height = Math.max(310, sh + dy) + 'px';
        if (d.includes('w')) { const nw = Math.max(460, sw - dx); el.style.width = nw + 'px'; el.style.left = (sl + sw - nw) + 'px'; }
        if (d.includes('n')) { const nh = Math.max(310, sh - dy); el.style.height = nh + 'px'; el.style.top = Math.max(54, stop + sh - nh) + 'px'; }
      };
      const onUp = () => { el.classList.remove('no-anim'); window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); };
      window.addEventListener('mousemove', onMove); window.addEventListener('mouseup', onUp);
    };
  });

  spec.render(el.querySelector('.win-body'));
  document.getElementById('winLayer').appendChild(el);
  openWindows[id] = el;
  focusWin(id); renderSpine();
}

/* ==================== 7-PAGE SETTINGS + OTHER WINDOWS ==================== */
const SET_TABS = [
  ['system','System & bootc','cpu'], ['appearance','Aether Appearance','image'],
  ['display','Displays & GPU','monitor'], ['power','Power & Modes','zap'],
  ['gaming','Gaming & Proton','gamepad-2'], ['android','Android Waydroid','smartphone'],
  ['axis','Axis AI Companion','sparkles'], ['network','Network & Audio','wifi']
];
function renderSettingsApp(box) {
  box.innerHTML = `<div class="split-app">
    <div class="app-side">
      ${SET_TABS.map(([id, lbl, ico]) => `<button class="side-btn ${state.settingsTab === id ? 'on' : ''}" data-st="${id}"><img class="ui-ico sm" src="assets/icons/ui/${ico}.svg" alt=""><span>${lbl}</span></button>`).join('')}
    </div>
    <div class="app-pane" id="spPane"></div>
  </div>`;
  box.querySelectorAll('[data-st]').forEach(b => b.onclick = () => {
    stopAxisMediaDevices();
    state.settingsTab = b.dataset.st;
    const found = SET_TABS.find(x => x[0] === state.settingsTab);
    if (found) {
      if (state.focusedWin === 'settings') document.getElementById('hudCrumb').textContent = found[1];
      const cr = openWindows.settings?.querySelector('.win-crumb');
      if (cr) cr.textContent = found[1];
    }
    audio.tick();
    renderSettingsApp(box);
  });
  const pane = box.querySelector('#spPane'), t = state.settingsTab;
  if (t === 'system') {
    pane.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap">
        <div><div class="pane-h">VortexOS 2.0 · System & Atomic Rollback</div><div class="pane-sub">Fedora Atomic bootc · Sigstore cosign signed · Instant snapshot rollback</div></div>
        <button class="btn-pri" onclick="notify('Atomic Update','System up to date · Cosign digest verified (a8f31c9).')">Check Updates</button>
      </div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Kernel & Runtimes</strong><small class="mono">Linux 7.1.8-ogc · ntsync · binder_linux · sched_ext</small></div><span class="mono" style="color:var(--jade);font-size:11.5px">Verified</span></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Graphics & Thermal</strong><small class="mono">Intel Iris Xe 80 EU (${state.intelDrv} · Mesa ANV) · thermald active</small></div><span class="mono" style="color:var(--muted);font-size:11.5px">Auto-Probed</span></div>
      </div>
      <div style="font-size:10.5px;font-weight:700;letter-spacing:0.1em;color:#8FA8FF;margin-top:2px">OS DEPLOYMENTS & ROLLBACK MANAGER</div>
      <div style="display:flex;flex-direction:column;gap:8px">${state.deployments.map(d => `
        <div class="dep-card ${d.booted ? 'active' : ''}">
          <div style="min-width:0;flex:1 1 180px">
            <strong style="display:block;font-size:12.5px">${d.label}${d.pinned ? ' · PINNED' : ''}</strong>
            <small class="mono" style="color:var(--muted);font-size:11px">${d.digest} · ${d.ts}</small>
          </div>
          <div style="display:flex;gap:6px;flex:none">
            <button class="btn-soft" data-pin="${d.idx}">${d.pinned ? 'Unpin' : 'Pin'}</button>
            ${d.booted ? '<span class="mono" style="font-size:11px;color:var(--jade);align-self:center;padding:0 6px">Booted</span>' : `<button class="btn-danger ${state.rollbackArmed ? 'armed' : ''}" id="btnRollback">${state.rollbackArmed ? 'Confirm Rollback' : 'Rollback'}</button>`}
          </div>
        </div>`).join('')}
      </div>`;
    pane.querySelectorAll('[data-pin]').forEach(b => b.onclick = () => {
      const dep = state.deployments.find(x => x.idx === Number(b.dataset.pin));
      if (dep) { dep.pinned = !dep.pinned; audio.tick(); renderSettingsApp(box); notify('Atomic Snapshot', `${dep.pinned ? 'Pinned' : 'Unpinned'} ${dep.label}`); }
    });
    const rb = pane.querySelector('#btnRollback');
    if (rb) rb.onclick = () => {
      if (state.rollbackArmed) {
        state.rollbackArmed = false; audio.handoff(); renderSettingsApp(box);
        notify('Atomic Rollback', 'Queued rollback to v2.0.0 (7d19be4) — applies on next reboot.');
      } else {
        state.rollbackArmed = true; audio.tick(); renderSettingsApp(box);
        setTimeout(() => { state.rollbackArmed = false; if (openWindows.settings && state.settingsTab === 'system') renderSettingsApp(box); }, 3000);
      }
    };
  } else if (t === 'appearance') {
    pane.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap">
        <div><div class="pane-h">Aether Customization Studio</div><div class="pane-sub">Custom wallpapers, shell density, glass optics, radius, clock & lock screen</div></div>
        <label class="btn-soft" style="cursor:pointer">+ Custom Wallpaper<input type="file" id="wpUpload" accept="image/*" style="display:none"></label>
      </div>
      <div class="wp-grid">${WALLPAPERS.map((w, i) => `<div class="wp-opt ${!state.customWpData && state.wpIdx === i ? 'on' : ''}" data-wp="${i}"><img src="${w.path}" alt=""><span>${w.name}</span></div>`).join('')}</div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Shell Layout Preset</strong><small>Switch between Aether Tactile, Minimal Zen, or Compact Pro</small></div>
          <div class="seg-ctl">${[['aether','Aether'],['zen','Minimal Zen'],['compact','Compact']].map(([k,l]) => `<button class="${state.shellDensity === k ? 'on' : ''}" data-sh="${k}">${l}</button>`).join('')}</div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>Accent Color</strong><small>Curated swatches or any custom hex color</small></div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <div class="swatch-row">${ACCENTS.map((a, i) => `<button class="swatch ${!state.customAccent && state.accentIdx === i ? 'on' : ''}" data-ac="${i}" style="background:${a.hex}" title="${a.name}"></button>`).join('')}</div>
            <input type="color" class="color-pick" id="acCustom" value="${state.customAccent || ACCENTS[state.accentIdx].hex}" title="Custom Hex Accent">
          </div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>Clock Format</strong><small>Applied across Lock Screen, Dynamic Island & Gaming HUD</small></div>
          <div class="seg-ctl"><button class="${state.clock24h ? 'on' : ''}" data-clk="24">24-Hour</button><button class="${!state.clock24h ? 'on' : ''}" data-clk="12">12-Hour</button></div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>Sync Lock & Desktop Wallpaper</strong><small>${state.syncWp ? 'Same wallpaper on both screens' : 'Separate Lock Screen backdrop active'}</small></div>
          <div style="display:flex;align-items:center;gap:8px">
            ${state.syncWp ? '' : '<button class="btn-soft" id="btnLockWp">Next Lock BG</button>'}
            <button class="sw ${state.syncWp ? 'on' : ''}" id="swSyncWp"></button>
          </div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>Liquid Glass Blur</strong><small class="mono" id="blVal">${state.glassBlur}px</small></div><input type="range" min="10" max="42" value="${state.glassBlur}" style="width:130px;accent-color:var(--accent)" id="blRng"></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Window Corner Radius</strong><small class="mono" id="radVal">${state.winRadius}px</small></div><input type="range" min="8" max="28" value="${state.winRadius}" style="width:130px;accent-color:var(--accent)" id="radRng"></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Lock Screen Profile</strong><small>Custom display name & greeting shown on Lock Screen</small></div>
          <div style="display:flex;gap:6px;flex-wrap:wrap"><input id="inLockUser" value="${state.lockUser}" style="width:92px;padding:5px 8px;border-radius:8px;background:rgba(0,0,0,0.35);border:1px solid var(--rim);font-size:12px" placeholder="Name"><input id="inLockTag" value="${state.lockTagline}" style="width:214px;padding:5px 8px;border-radius:8px;background:rgba(0,0,0,0.35);border:1px solid var(--rim);font-size:12px" placeholder="Tagline"></div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>Gaussian Spine Magnification</strong><small>Magnetic bell-curve lift across Spine icons</small></div><button class="sw ${state.dockMag ? 'on' : ''}" id="swMag"></button></div>
      </div>`;
    pane.querySelector('#wpUpload').onchange = e => {
      const f = e.target.files?.[0];
      if (!f) return;
      const r = new FileReader();
      r.onload = () => {
        state.customWpData = String(r.result);
        document.getElementById('desktopWp').src = state.customWpData;
        if (state.syncWp) document.getElementById('lockBg').src = state.customWpData;
        audio.snap(); renderSettingsApp(box); notify('Custom Wallpaper', `Loaded ${f.name}`);
      };
      r.readAsDataURL(f);
    };
    pane.querySelectorAll('[data-wp]').forEach(el => el.onclick = () => { state.customWpData = ''; setWallpaper(Number(el.dataset.wp)); renderSettingsApp(box); });
    pane.querySelectorAll('[data-sh]').forEach(el => el.onclick = () => { setShellDensity(el.dataset.sh); renderSettingsApp(box); });
    pane.querySelectorAll('[data-ac]').forEach(el => el.onclick = () => { state.customAccent = ''; setAccent(Number(el.dataset.ac)); renderSettingsApp(box); });
    pane.querySelector('#acCustom').oninput = e => { setCustomHexAccent(e.target.value); };
    pane.querySelectorAll('[data-clk]').forEach(el => el.onclick = () => { state.clock24h = (el.dataset.clk === '24'); tickClock(); audio.tick(); renderSettingsApp(box); notify('Clock Format', state.clock24h ? '24-Hour Clock' : '12-Hour AM/PM Clock'); });
    pane.querySelector('#swSyncWp').onclick = () => {
      state.syncWp = !state.syncWp; audio.tick();
      if (state.syncWp) document.getElementById('lockBg').src = state.customWpData || WALLPAPERS[state.wpIdx].path;
      renderSettingsApp(box);
    };
    const lbBtn = pane.querySelector('#btnLockWp');
    if (lbBtn) lbBtn.onclick = () => { state.lockWpIdx = (state.lockWpIdx + 1) % WALLPAPERS.length; document.getElementById('lockBg').src = WALLPAPERS[state.lockWpIdx].path; audio.tick(); notify('Lock Screen Wallpaper', WALLPAPERS[state.lockWpIdx].name); };
    pane.querySelector('#blRng').oninput = e => { state.glassBlur = Number(e.target.value); document.documentElement.style.setProperty('--glass-blur', state.glassBlur + 'px'); pane.querySelector('#blVal').textContent = state.glassBlur + 'px'; };
    pane.querySelector('#radRng').oninput = e => { state.winRadius = Number(e.target.value); document.documentElement.style.setProperty('--win-radius', state.winRadius + 'px'); pane.querySelector('#radVal').textContent = state.winRadius + 'px'; };
    pane.querySelector('#inLockUser').oninput = e => { state.lockUser = e.target.value || 'gamer'; syncLockProfile(); };
    pane.querySelector('#inLockTag').oninput = e => { state.lockTagline = e.target.value; syncLockProfile(); };
    pane.querySelector('#swMag').onclick = () => { state.dockMag = !state.dockMag; audio.tick(); renderSettingsApp(box); };
  } else if (t === 'display') {
    pane.innerHTML = `<div><div class="pane-h">Displays & GPU Auto-Adaptation</div><div class="pane-sub">Configured at boot by vortex-gpu-probe · Open Vulkan works on Intel, AMD & NVIDIA</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Default Resolution Upscaler</strong><small>Open-source Vulkan Gamescope scaler (works natively on Intel Iris Xe 80 EU)</small></div>
          <div class="seg-ctl">${UPSCALER_OPTIONS.map(([id, lbl]) => `<button class="${state.upscaler === id ? 'on' : ''}" data-up="${id}">${lbl}</button>`).join('')}</div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>Intel Gen12 Kernel Driver</strong><small>Experimental xe applies on reboot via rpm-ostree kargs (i915 kept)</small></div>
          <div class="seg-ctl"><button class="${state.intelDrv === 'i915' ? 'on' : ''}" data-dr="i915">i915</button><button class="${state.intelDrv === 'xe' ? 'on' : ''}" data-dr="xe">xe</button></div>
        </div>
      </div>`;
    pane.querySelectorAll('[data-up]').forEach(b => b.onclick = () => { state.upscaler = b.dataset.up; state.fsr = (b.dataset.up !== 'native'); audio.tick(); renderSettingsApp(box); notify('Resolution Upscaler', `Global default -> ${UPSCALER_OPTIONS.find(x => x[0] === b.dataset.up)[1]}`); });
    pane.querySelectorAll('[data-dr]').forEach(b => b.onclick = () => { setIntelDriver(b.dataset.dr); renderSettingsApp(box); });
  } else if (t === 'power') {
    pane.innerHTML = `<div><div class="pane-h">Power & System Modes</div><div class="pane-sub">tuned profiles + scx_lavd + power-aware boot</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Power-Aware Boot</strong><small>AC → Gaming Mode, Battery → Eco Horizon</small></div><button class="sw ${state.powerAwareBoot ? 'on' : ''}" onclick="state.powerAwareBoot=!state.powerAwareBoot;audio.tick();this.classList.toggle('on')"></button></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Switch Environment</strong><small>Smooth hardware handoff across all subsystems</small></div><div style="display:flex;gap:6px"><button class="btn-pri" onclick="transitionToMode('gaming')">Gaming</button><button class="btn-soft" onclick="transitionToMode('energy')">Eco Horizon</button></div></div>
      </div>`;
  } else if (t === 'gaming') {
    pane.innerHTML = `<div><div class="pane-h">Gaming, Proton & Dual-Boot</div><div class="pane-sub">umu-launcher + GE-Proton + /dev/ntsync + NTFS prefix guardrail</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Default Proton</strong><small>Isolated prefixes stored safely on Linux-native ext4/Btrfs</small></div><span class="mono" style="font-size:11.5px;color:var(--jade)">${state.protonVer}</span></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Startup OS Picker (GRUB)</strong><small>${state.bootMenuPolicy === 'auto' ? (state.dualBootDetected ? 'Dual-boot → 5s OS picker shown at startup' : 'Single-boot → auto-hidden for fast direct boot') : (state.bootMenuPolicy === 'show' ? 'Always show 5s startup picker & rollback menu' : 'Always skip startup menu (use Lock Screen Switch OS)')}</small></div>
          <div class="seg-ctl"><button class="${state.bootMenuPolicy === 'auto' ? 'on' : ''}" data-bp="auto">Auto</button><button class="${state.bootMenuPolicy === 'hide' ? 'on' : ''}" data-bp="hide">Skip</button><button class="${state.bootMenuPolicy === 'show' ? 'on' : ''}" data-bp="show">Always</button></div>
        </div>
        <div class="cg-row"><div class="cg-lbl"><strong>${state.dualBootDetected ? 'Switch OS (Auto-Detected Multi-Boot)' : 'Single-Boot Detected (VortexOS Only)'}</strong><small>${state.dualBootDetected ? '3 other OS entries found via UEFI · Switch OS shown on Lock Screen & Quick HUD' : 'No other OS in UEFI · Switch OS auto-hidden to keep Lock Screen clean'}</small></div>${state.dualBootDetected ? '<button class="btn-danger" onclick="openSwitchOs()">Switch OS</button>' : '<button class="btn-soft" onclick="notify(\'UEFI Firmware\',\'Rebooting into motherboard BIOS/UEFI setup\')">UEFI Setup</button>'}</div>
        <div class="cg-row"><div class="cg-lbl"><strong>Preview Boot Detection & Startup</strong><small>Toggle Single-Boot vs Multi-Boot and replay full boot sequence</small></div><div style="display:flex;align-items:center;gap:8px"><button class="btn-soft" onclick="startPowerCycle()">Test Reboot</button><button class="sw ${state.dualBootDetected ? 'on' : ''}" id="swDualBoot"></button></div></div>
      </div>`;
    pane.querySelectorAll('[data-bp]').forEach(b => b.onclick = () => {
      state.bootMenuPolicy = b.dataset.bp; audio.tick(); renderSettingsApp(box);
      notify('Startup Boot Policy', `GRUB policy -> ${b.dataset.bp.toUpperCase()} (click Test Reboot to preview)`);
    });
    pane.querySelector('#swDualBoot').onclick = () => {
      state.dualBootDetected = !state.dualBootDetected;
      audio.tick();
      syncUiState();
      renderSettingsApp(box);
      notify('UEFI Boot Probe', state.dualBootDetected ? 'Multi-boot detected → Switch OS button enabled' : 'Single-boot detected → Switch OS auto-hidden');
    };
  } else if (t === 'android') {
    pane.innerHTML = `<div><div class="pane-h">Android Runtime (Waydroid GAPPS)</div><div class="pane-sub">Native Linux kernel binder_linux + firewalld trusted waydroid0</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>Container State</strong><small>${state.waydroidRun ? 'Hardware 3D on /dev/dri/renderD128' : 'Frozen (0 W idle)'}</small></div><button class="btn-soft" onclick="toggleWaydroid();renderSettingsApp(this.closest('.win-body'))">${state.waydroidRun ? 'Freeze' : 'Start'}</button></div>
        <div class="cg-row"><div class="cg-lbl"><strong>ARM64 Translation & Touch</strong><small>Intel libhoudini + xtmapper gamepad-to-touch overlay</small></div><span class="mono" style="color:var(--jade);font-size:11.5px">Installed</span></div>
      </div>`;
  } else if (t === 'axis') {
    const armed = Boolean(axisCompanion?.micArmed);
    const autoHide = axisCompanion ? axisCompanion.autoHide : true;
    const isSummoned = Boolean(axisCompanion?.summoned);
    const cfg = axisCompanion?.config || {};
    const models = cfg.availableModels?.length ? cfg.availableModels : (AxisBrain?.FREE_TIER_MODELS || []);
    const sub = state.axisSubTab || 'brain';
    axisVoiceSamples = (cfg.voiceSamples || []).slice();
    const doneCount = axisVoiceSamples.length;
    const nextPhrase = AXIS_VOICE_PHRASES[Math.min(doneCount, 2)];
    const faceReady = Boolean(axisCompanion?.faceEnrolled);
    const logRows = (axisCompanion?.securityLog || []).slice(0, 4);

    let subHtml = '';
    if (sub === 'brain') {
      subHtml = `
        <div class="card-group">
          <div class="cg-row"><div class="cg-lbl"><strong>Google AI Studio API Key (Free Tier)</strong><small>Get a free key at <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener" style="color:#8FA8FF;text-decoration:underline">aistudio.google.com/apikey</a> · Stored locally only</small></div>
            <div style="display:flex;gap:6px;width:100%">
              <input type="password" id="axApiKey" class="oobe-in mono" value="${escapeHtml(cfg.apiKey || '')}" placeholder="AIzaSy... (optional — paste free Google AI Studio key)">
              <button type="button" class="btn-soft" id="axVerifyKeyBtn">Verify &amp; Fetch Models</button>
              <button type="button" class="btn-pri" id="axSaveApiBtn">Save</button>
            </div>
            ${axisApiStatusMsg ? `<small class="mono" style="color:#6EE7B7;width:100%">${escapeHtml(axisApiStatusMsg)}</small>` : ''}
          </div>
          <div class="cg-row"><div class="cg-lbl"><strong>Recommended Free-Tier Gemini Model</strong><small>Flash-Lite gives the fastest voice response &amp; highest free daily quota</small></div>
            <div class="oobe-model-list" style="width:100%">
              ${models.slice(0, 4).map(m => `
                <button type="button" class="oobe-model-opt ${cfg.model === m.id ? 'on' : ''}" data-axmod="${escapeHtml(m.id)}">
                  <div style="min-width:0"><strong class="mono" style="display:block;font-size:12px">${escapeHtml(m.id)}</strong><small style="color:var(--muted);font-size:11px">${escapeHtml(m.note || m.label)}</small></div>
                  <span class="mono" style="font-size:10px;color:${cfg.model === m.id ? '#6EE7B7' : 'var(--muted)'}">${cfg.model === m.id ? 'Selected' : 'Use'}</span>
                </button>`).join('')}
            </div>
            <div style="display:flex;gap:8px;align-items:center;width:100%;margin-top:4px">
              <span class="mono" style="font-size:10.5px;color:var(--muted);white-space:nowrap">Custom Model ID:</span>
              <input id="axCustomModel" class="oobe-in mono" style="padding:6px 10px" value="${escapeHtml(cfg.model || 'gemini-2.5-flash-lite')}" placeholder="gemini-2.5-flash-lite">
            </div>
          </div>
        </div>`;
    } else if (sub === 'voice') {
      subHtml = `
        <div class="card-group">
          <div class="cg-row"><div class="cg-lbl"><strong>Owner Voiceprint Enrollment (${doneCount} / 3 Samples)</strong><small>${doneCount >= 3 ? 'Owner voiceprint locked — unrecognized voices will be blocked!' : `Click Start Recording, say ${nextPhrase} at your own pace, then click Stop & Save`}</small></div>
            <span class="mono" style="color:${doneCount >= 3 ? 'var(--jade)' : '#8FA8FF'};font-size:11.5px">${doneCount >= 3 ? 'Enrolled ✓' : `Phrase ${doneCount + 1}/3`}</span>
          </div>
          <div class="cg-row" style="flex-direction:column;align-items:stretch">
            <div class="voice-meter" id="axVoiceMeter">${Array.from({ length: 16 }).map(() => '<span style="height:4px"></span>').join('')}</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:space-between;align-items:center">
              <div style="display:flex;gap:8px;flex-wrap:wrap">
                <button type="button" class="btn-pri" id="axRecVoiceBtn">${doneCount >= 3 ? 'Start Re-Recording (Mic)' : `Start Recording ${doneCount + 1}/3 (Mic)`}</button>
                <button type="button" class="btn-soft" id="axSimVoiceBtn">Simulate Voiceprint (No Mic)</button>
              </div>
              ${doneCount > 0 ? '<button type="button" class="btn-soft" id="axClearVoiceBtn">Clear Voice</button>' : ''}
            </div>
            <small class="mono" id="axVoiceMsg" style="color:var(--muted)">16-band local Web Audio FFT signature stored only on this machine.</small>
          </div>
        </div>`;
    } else if (sub === 'face') {
      subHtml = `
        <div class="card-group">
          <div class="cg-row" style="flex-direction:column;align-items:stretch;gap:12px">
            <div class="cg-lbl"><strong>Face Scanner Enrollment (2nd Auth Option)</strong><small>Don't want to use voice — or want a backup? Enroll your face locally for Lock Screen unlock.</small></div>
            <div class="face-cam-box">
              <video id="axisFaceVideo" autoplay playsinline muted></video>
              <div class="face-reticle">
                <span class="hl-corner tl"></span><span class="hl-corner tr"></span>
                <span class="hl-corner bl"></span><span class="hl-corner br"></span>
                <div class="face-scan-beam"></div>
              </div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center">
              <button type="button" class="btn-pri" id="axCamBtn">${axisCamActive ? 'Capture Face Template' : 'Start Webcam Scanner'}</button>
              <button type="button" class="btn-soft" id="axSimFaceBtn">${faceReady ? 'Face Enrolled ✓ (Re-Sim)' : 'Simulate Face Enroll (No Cam)'}</button>
              ${faceReady ? '<button type="button" class="btn-soft" id="axClearFaceBtn">Clear Face</button>' : ''}
            </div>
          </div>
          <div class="cg-row"><div class="cg-lbl"><strong>Authentication Policy</strong><small>Choose how Axis &amp; Lock Screen verify you</small></div>
            <div class="oobe-policy-grid" style="width:100%">
              ${[
                ['voice_only', 'Voice Only', 'Only your enrolled voiceprint'],
                ['face_only', 'Face Scanner Only', 'Skip voice — use Face Scanner'],
                ['voice_or_face', 'Voice + Face (Either)', 'Use whichever is handy'],
                ['passcode_only', 'Passcode Only', 'Standard Lock Screen passcode']
              ].map(([id, title, s]) => `<button type="button" class="oobe-pol-btn ${cfg.authMode === id ? 'on' : ''}" data-axpol="${id}"><strong style="display:block;font-size:12px">${title}</strong><small style="color:var(--muted);font-size:10.5px">${s}</small></button>`).join('')}
            </div>
          </div>
          <div class="cg-row"><div class="cg-lbl"><strong>Optional Lock Screen Passcode</strong><small>Leave blank so empty Enter unlocks quickly (any wrong input still triggers Axis Security Alert)</small></div>
            <div style="display:flex;gap:6px"><input type="password" id="axPasscode" class="oobe-in" style="width:160px" value="${escapeHtml(cfg.passcode || '')}" placeholder="Optional passcode"><button type="button" class="btn-soft" id="axSavePassBtn">Save</button></div>
          </div>
        </div>`;
    } else if (sub === 'powers') {
      const snap = globalThis.AxisVision?.lastSnapshot;
      const vh = globalThis.AxisVoice?.daemonHealth || { ok: false, engine: 'sheldon-sample+webspeech' };
      subHtml = `
        <div class="card-group">
          <div class="cg-row">
            <div class="cg-lbl"><strong>1. Gemini Vision (Google AI Studio Free Tier)</strong><small>Sends compressed Desktop screenshots to ${escapeHtml(cfg.model || 'gemini-2.5-flash-lite')} (strictly blocked on Lock Screen)</small></div>
            <button class="sw ${cfg.visionEnabled !== false ? 'on' : ''}" id="swAxisVision"></button>
          </div>
          <div class="cg-row" style="flex-direction:column;align-items:stretch;gap:9px">
            <div class="vision-thumb-box">
              ${snap?.dataUrl ? `<img class="vision-thumb-img" id="axVisionImg" src="${snap.dataUrl}" alt="Axis Vision Snapshot">` : `<div class="vision-thumb-img" style="display:grid;place-items:center;font-size:10px;color:var(--muted)">No snapshot yet</div>`}
              <div style="min-width:0;flex:1">
                <strong style="display:block;font-size:12px">${snap ? (snap.source === 'live-display' ? 'Live OS Display Vision Active' : 'Desktop Scene Vision Snapshot') + ' (' + snap.ts + ')' : 'Ready to See Your Screen'}</strong>
                <span class="mono" id="axVisionDesc" style="display:block;font-size:10.5px;color:var(--muted);line-height:1.4;margin-top:3px">${escapeHtml(snap?.summary || 'Click Capture Snapshot or say "Axis, what do you see?"')}</span>
              </div>
            </div>
            <div style="display:flex;gap:7px;flex-wrap:wrap">
              <button class="btn-pri" id="btnAxCaptureVision">Capture Screen Snapshot</button>
              <button class="btn-soft" id="btnAxLiveDisplay">${globalThis.AxisVision?.hasLiveDisplay?.() ? 'Stop Live Display Share' : 'Share Live Monitor to Vision'}</button>
              <button class="btn-soft" id="btnAxAskVision">Ask Axis What He Sees</button>
            </div>
          </div>
        </div>
        <div class="card-group">
          <div class="cg-row">
            <div class="cg-lbl"><strong>2. Axis Hands (Keyboard &amp; Mouse Control)</strong><small>Linux Wayland ydotool (/dev/uinput) + live animated Desktop cursor · Esc stops immediately · Blocked on Lock Screen &amp; Gaming</small></div>
            <button class="sw ${cfg.handsEnabled !== false ? 'on' : ''}" id="swAxisHands"></button>
          </div>
          <div class="cg-row" style="flex-direction:column;align-items:stretch;gap:8px">
            <div style="display:flex;gap:7px;flex-wrap:wrap">
              <button class="btn-pri" id="btnAxHandsTerm">Demo: Open Konsole &amp; Type neofetch</button>
              <button class="btn-soft" id="btnAxHandsFolder">Demo: Create Desktop Folder</button>
              <button class="btn-soft" id="btnAxHandsSpot">Demo: Press Ctrl+K Spotlight</button>
            </div>
          </div>
        </div>
        <div class="card-group">
          <div class="cg-row">
            <div class="cg-lbl"><strong>3. Real-Time Cloned Voice (Sheldon)</strong><small>OS Engine: Kyutai Pocket TTS (~200ms CPU) · Sample: axis-sheldon-ref.wav (24 kHz mono, 12.2s)</small></div>
            <button class="sw ${cfg.voiceCloningEnabled !== false ? 'on' : ''}" id="swAxisVoiceClone"></button>
          </div>
          <div class="cg-row" style="flex-direction:column;align-items:stretch;gap:9px">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
              <span class="mono" style="font-size:11px;color:${vh.ok ? 'var(--jade)' : '#93B4FF'}">${vh.ok ? `LIVE NEURAL ENGINE: ${escapeHtml(vh.engine)} @ 127.0.0.1:8787` : 'ENGINE: Sheldon Studio Sample + Browser Fallback (start vortex-axis-voice for live Pocket TTS)'}</span>
              <button class="btn-soft" id="btnAxCheckVoiceDaemon" style="padding:4px 10px;font-size:11px">Check Engine</button>
            </div>
            <div style="display:flex;gap:7px;flex-wrap:wrap">
              <button class="btn-pri" id="btnAxPlaySheldonHello">Play Sheldon Intro ("My name is Axis")</button>
              <button class="btn-soft" id="btnAxPlaySheldonIdea">Play Sheldon Idea Clip</button>
            </div>
            <div style="display:flex;gap:6px">
              <input class="oobe-in" id="inAxSpeakText" placeholder="Type anything for Axis to speak in his cloned Sheldon voice..." value="Hello! Vision, keyboard, mouse, and my Sheldon voice engine are all online.">
              <button class="btn-pri" id="btnAxSpeakNow">Speak</button>
            </div>
          </div>
        </div>`;
    } else {
      subHtml = `
        <div class="card-group">
          <div class="cg-row"><div class="cg-lbl"><strong>Stealth Lock Screen Security Sentinel</strong><small>Completely hidden on Lock Screen (and inactive on first boot) — activates ONLY via voice prompt ("Axis, face scan" / "Axis, voice unlock") or failed passcode</small></div><button class="sw ${cfg.lockScreenGuard ? 'on' : ''}" id="swAxisLockGuard"></button></div>
          <div class="cg-row"><div class="cg-lbl"><strong>Appear Only When Needed (Auto-Hide)</strong><small>Keep desktop clean — Axis stays in the background until woken, summoned, or alerted</small></div><button class="sw ${autoHide ? 'on' : ''}" id="swAxisAutoHide"></button></div>
          <div class="cg-row"><div class="cg-lbl"><strong>Background Wake Mic &amp; Manual Summon</strong><small>Status: ${cfg.apiKey ? `Gemini (${cfg.model})` : 'Offline Guide'} · Vision: ${cfg.visionEnabled !== false ? 'On' : 'Off'} · Hands: ${cfg.handsEnabled !== false ? 'On' : 'Off'} · Voice: Sheldon</small></div>
            <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn-soft" id="btnAxisSummon">${isSummoned ? 'Dismiss to BG' : 'Summon Now'}</button><button class="btn-pri" id="btnAxisMic">${armed ? 'Pause Mic' : 'Arm Mic'}</button><button class="btn-soft" id="btnAxisReset">Reset Setup</button></div>
          </div>
        </div>
        <div class="card-group">
          <div class="cg-row"><div class="cg-lbl"><strong>Test Wake-Word, Vision, Hands &amp; Security Gate</strong><small>Verify forgiving wake words, multimodal screen vision, desktop keyboard/mouse control &amp; stranger voice block</small></div>
            <div style="display:flex;gap:6px;flex-wrap:wrap;width:100%">
              <button class="btn-soft" data-ut="Axis, what do you see on my screen?">"Axis, what do you see?"</button>
              <button class="btn-soft" data-ut="Axis, open terminal and run neofetch">"Axis, run neofetch"</button>
              <button class="btn-soft" data-ut="Axis, create folder Projects on desktop">"Axis, create folder Projects"</button>
              <button class="btn-soft" data-ut="Hey Axis, invert my Y axis">"Hey Axis, invert my Y axis"</button>
              <button class="btn-danger" id="btnTestStranger">Test Stranger Voice (Blocked)</button>
              <button class="btn-soft" data-ut="I need root access">"I need root access" (Ignore)</button>
            </div>
          </div>
          <div class="cg-row"><div class="cg-lbl"><strong>Custom Spoken Utterance Test</strong><small>Type what you would speak aloud to test wake-word, Gemini Vision &amp; Hands</small></div>
            <div style="display:flex;gap:6px;flex:1 1 240px"><input id="inAxisSim" placeholder="e.g. Axis, open terminal and run whoami" style="flex:1;min-width:120px;padding:6px 10px;border-radius:8px;background:rgba(0,0,0,0.35);border:1px solid var(--rim);font-size:12px"><button class="btn-pri" id="btnAxisSim">Speak</button></div>
          </div>
          ${logRows.length ? `<div class="cg-row"><div class="cg-lbl"><strong>Security Audit Log</strong><small class="mono">${logRows.map(r => `[${r.ts}] ${r.event}: ${escapeHtml(r.detail)}`).join('<br>')}</small></div></div>` : ''}
        </div>`;
    }

    pane.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap">
        <div><div class="pane-h">Axis — Post-Boot Setup &amp; Security Studio</div><div class="pane-sub">Configure Google AI Studio API, Vision, Hands, Sheldon Voice Cloning, Voiceprint &amp; Face Scanner</div></div>
        <div class="seg-ctl">
          <button class="${sub === 'brain' ? 'on' : ''}" data-axsub="brain">1. Brain &amp; API</button>
          <button class="${sub === 'voice' ? 'on' : ''}" data-axsub="voice">2. Voiceprint</button>
          <button class="${sub === 'face' ? 'on' : ''}" data-axsub="face">3. Face</button>
          <button class="${sub === 'guard' ? 'on' : ''}" data-axsub="guard">4. Guard</button>
          <button class="${sub === 'powers' ? 'on' : ''}" data-axsub="powers">5. Vision, Hands &amp; Voice</button>
        </div>
      </div>
      ${subHtml}`;

    pane.querySelectorAll('[data-axsub]').forEach(b => b.onclick = () => {
      stopAxisMediaDevices();
      state.axisSubTab = b.dataset.axsub;
      audio.tick();
      renderSettingsApp(box);
    });

    if (sub === 'brain') {
      const saveBrain = () => {
        const key = pane.querySelector('#axApiKey')?.value?.trim() || '';
        const mod = pane.querySelector('#axCustomModel')?.value?.trim() || 'gemini-2.5-flash-lite';
        axisCompanion?.updateConfig({ apiKey: key, model: mod });
      };
      pane.querySelector('#axSaveApiBtn').onclick = () => { saveBrain(); audio.snap(); notify('Axis Brain Saved', `Model: ${axisCompanion?.config?.model}`); renderSettingsApp(box); };
      pane.querySelectorAll('[data-axmod]').forEach(b => b.onclick = () => {
        const key = pane.querySelector('#axApiKey')?.value?.trim() || '';
        axisCompanion?.updateConfig({ apiKey: key, model: b.dataset.axmod });
        audio.tick();
        renderSettingsApp(box);
      });
      pane.querySelector('#axVerifyKeyBtn').onclick = async () => {
        const key = pane.querySelector('#axApiKey')?.value?.trim() || '';
        axisApiStatusMsg = 'Querying Google AI Studio /v1beta/models...';
        renderSettingsApp(box);
        const res = await AxisBrain.fetchGeminiModels(key);
        axisApiStatusMsg = res.message;
        const nextModel = res.ok && res.models[0]?.id ? res.models[0].id : (axisCompanion?.config?.model || 'gemini-2.5-flash-lite');
        axisCompanion?.updateConfig({ apiKey: key, availableModels: res.models, model: nextModel });
        audio.snap();
        renderSettingsApp(box);
      };
    } else if (sub === 'voice') {
      const recBtn = pane.querySelector('#axRecVoiceBtn');
      recBtn.onclick = async () => {
        const msgEl = pane.querySelector('#axVoiceMsg');
        const bars = pane.querySelectorAll('#axVoiceMeter span');
        if (axisVoiceRecorder) {
          axisVoiceRecorder.stop();
          return;
        }
        if (axisVoiceBusy) return;
        axisVoiceBusy = true;
        if (msgEl) msgEl.textContent = 'Requesting microphone access...';
        try {
          const rec = await AxisBiometrics.startVoiceRecorder({
            maxDurationMs: 15000,
            onFrame: ({ bandLevels, elapsedMs, speechFrames, isSpeaking }) => {
              bars.forEach((s, i) => {
                const bLvl = bandLevels[i] || 0;
                s.style.height = Math.max(4, Math.min(26, Math.round(4 + bLvl * 24))) + 'px';
                s.style.background = isSpeaking ? '#2DD4A0' : 'var(--accent)';
              });
              const sec = (elapsedMs / 1000).toFixed(1);
              recBtn.textContent = `■ Stop & Save (${sec}s)`;
              if (msgEl) {
                msgEl.textContent = speechFrames >= 4
                  ? `Voice captured — keep speaking ${nextPhrase} or click Stop & Save when finished.`
                  : `Recording (${sec}s) — speak ${nextPhrase} now, then click Stop & Save...`;
              }
            }
          });
          axisVoiceRecorder = rec;
          axisVoiceBusy = false;
          recBtn.classList.remove('btn-pri');
          recBtn.classList.add('btn-danger', 'armed');
          recBtn.textContent = '■ Stop & Save (0.0s)';
          audio.tick();

          const res = await rec.done;
          axisVoiceRecorder = null;
          if (!res || res.cancelled) return;
          if (!res.vector || !res.vector.length) {
            if (msgEl) msgEl.textContent = 'No audio captured — check your microphone input and try again.';
            renderSettingsApp(box);
            return;
          }
          axisVoiceSamples = [...axisVoiceSamples.slice(0, 2), res.vector];
          const profile = AxisBiometrics.averageVectors(axisVoiceSamples);
          axisCompanion?.updateConfig({ voiceSamples: axisVoiceSamples, voiceProfile: profile });
          autoSelectAuthPolicy();
          audio.snap();
          renderSettingsApp(box);
        } catch (err) {
          axisVoiceBusy = false;
          axisVoiceRecorder = null;
          if (msgEl) msgEl.textContent = `Mic unavailable (${err.message}) — use "Simulate Voiceprint" or switch to Face Scanner tab.`;
        }
      };
      pane.querySelector('#axSimVoiceBtn').onclick = () => {
        stopAxisMediaDevices();
        axisVoiceSamples = [0, 1, 2].map(i => AxisBiometrics.makeDemoVoiceSample(i));
        const profile = AxisBiometrics.averageVectors(axisVoiceSamples);
        axisCompanion?.updateConfig({ voiceSamples: axisVoiceSamples, voiceProfile: profile });
        autoSelectAuthPolicy();
        audio.snap();
        renderSettingsApp(box);
      };
      const clr = pane.querySelector('#axClearVoiceBtn');
      if (clr) clr.onclick = () => {
        stopAxisMediaDevices();
        axisVoiceSamples = [];
        axisCompanion?.updateConfig({ voiceSamples: [], voiceProfile: [] });
        autoSelectAuthPolicy();
        audio.tick();
        renderSettingsApp(box);
      };
    } else if (sub === 'face') {
      pane.querySelector('#axCamBtn').onclick = async () => {
        const vid = pane.querySelector('#axisFaceVideo');
        if (!axisCamActive) {
          try {
            await AxisBiometrics.startCamera(vid);
            axisCamActive = true;
            pane.querySelector('#axCamBtn').textContent = 'Capture Face Template';
          } catch (err) {
            notify('Webcam Unavailable', `${err.message} — use "Simulate Face Enroll" to test.`);
          }
        } else {
          const vec = AxisBiometrics.captureFaceVector(vid);
          AxisBiometrics.stopCamera(vid);
          axisCamActive = false;
          if (vec) {
            axisCompanion?.updateConfig({ faceTemplate: vec });
            autoSelectAuthPolicy();
            audio.snap();
            notify('Face Scanner Enrolled', 'Local 8x8 biometric template saved; camera turned off.');
            renderSettingsApp(box);
          }
        }
      };
      pane.querySelector('#axSimFaceBtn').onclick = () => {
        stopAxisMediaDevices();
        axisCompanion?.updateConfig({ faceTemplate: AxisBiometrics.makeDemoFaceVector(true) });
        autoSelectAuthPolicy();
        audio.snap();
        renderSettingsApp(box);
      };
      const cf = pane.querySelector('#axClearFaceBtn');
      if (cf) cf.onclick = () => {
        stopAxisMediaDevices();
        axisCompanion?.updateConfig({ faceTemplate: [] });
        autoSelectAuthPolicy();
        audio.tick();
        renderSettingsApp(box);
      };
      pane.querySelectorAll('[data-axpol]').forEach(b => b.onclick = () => {
        axisCompanion?.updateConfig({ authMode: b.dataset.axpol });
        audio.tick();
        renderSettingsApp(box);
      });
      pane.querySelector('#axSavePassBtn').onclick = () => {
        const pw = pane.querySelector('#axPasscode')?.value?.trim() || '';
        axisCompanion?.updateConfig({ passcode: pw });
        audio.snap();
        notify('Lock Screen Passcode', pw ? 'Custom Lock Screen passcode saved.' : 'Cleared custom passcode (empty Enter unlocks; wrong input triggers alert).');
      };
    } else if (sub === 'powers') {
      pane.querySelector('#swAxisVision').onclick = () => { axisCompanion?.updateConfig({ visionEnabled: !(cfg.visionEnabled !== false) }); audio.tick(); renderSettingsApp(box); };
      pane.querySelector('#swAxisHands').onclick = () => { axisCompanion?.updateConfig({ handsEnabled: !(cfg.handsEnabled !== false) }); audio.tick(); renderSettingsApp(box); };
      pane.querySelector('#swAxisVoiceClone').onclick = () => { axisCompanion?.updateConfig({ voiceCloningEnabled: !(cfg.voiceCloningEnabled !== false) }); audio.tick(); renderSettingsApp(box); };
      pane.querySelector('#btnAxCaptureVision').onclick = () => {
        const snap = AxisVision.captureDesktopSnapshot(state);
        audio.snap();
        notify('Axis Vision Snapshot', snap.summary);
        renderSettingsApp(box);
      };
      pane.querySelector('#btnAxLiveDisplay').onclick = async () => {
        if (AxisVision.hasLiveDisplay()) {
          AxisVision.stopLiveDisplay();
          notify('Axis Vision', 'Stopped live display share (reverted to VortexOS Desktop canvas vision).');
          renderSettingsApp(box);
          return;
        }
        try {
          await AxisVision.startLiveDisplay();
          setTimeout(() => { AxisVision.captureDesktopSnapshot(state); renderSettingsApp(box); }, 350);
          notify('Axis Live Display Vision', 'Connected! Gemini Free-Tier Vision can now see your live display.');
        } catch (err) {
          notify('Axis Vision', `Display share cancelled (${err.message || 'denied'}).`);
        }
      };
      pane.querySelector('#btnAxAskVision').onclick = () => axisCompanion?.ingestSpokenText('Axis, what do you see on my screen?', { speaker: 'owner' });
      pane.querySelector('#btnAxHandsTerm').onclick = () => axisCompanion?.ingestSpokenText('Axis, open terminal and run neofetch', { speaker: 'owner' });
      pane.querySelector('#btnAxHandsFolder').onclick = () => axisCompanion?.ingestSpokenText('Axis, create folder Projects on desktop', { speaker: 'owner' });
      pane.querySelector('#btnAxHandsSpot').onclick = () => axisCompanion?.ingestSpokenText('Axis, open spotlight and search Cyberpunk', { speaker: 'owner' });
      pane.querySelector('#btnAxPlaySheldonHello').onclick = () => { AxisVoice.playSheldonClip('hello'); notify('Axis Sheldon Voice', 'Playing studio reference: "Hello! Welcome back... My name is Axis"'); };
      pane.querySelector('#btnAxPlaySheldonIdea').onclick = () => { AxisVoice.playSheldonClip('idea'); notify('Axis Sheldon Voice', 'Playing studio clip: "Wait a moment... I think I have an idea!"'); };
      pane.querySelector('#btnAxCheckVoiceDaemon').onclick = async () => {
        const h = await AxisVoice.checkDaemon(cfg.voiceServerUrl);
        audio.tick();
        notify('Axis Voice Engine', h.ok ? `Connected to ${h.engine} (${h.sample_rate || 24000} Hz)` : 'Local vortex-axis-voice daemon offline — using Sheldon studio clips + Web Speech fallback.');
        renderSettingsApp(box);
      };
      pane.querySelector('#btnAxSpeakNow').onclick = async () => {
        const txt = pane.querySelector('#inAxSpeakText')?.value?.trim();
        if (!txt) return;
        const res = await AxisVoice.speak(txt, axisCompanion?.config || cfg, { forceDaemonCheck: true });
        notify('Axis Voice', `Spoke via ${res.engine} (Sheldon voice profile).`);
      };
    } else {
      pane.querySelector('#swAxisLockGuard').onclick = () => { axisCompanion?.updateConfig({ lockScreenGuard: !cfg.lockScreenGuard }); audio.tick(); renderSettingsApp(box); };
      pane.querySelector('#swAxisAutoHide').onclick = () => { axisCompanion?.setAutoHide(!autoHide); audio.tick(); renderSettingsApp(box); };
      pane.querySelector('#btnAxisSummon').onclick = () => { axisCompanion?.toggleSummon(); renderSettingsApp(box); };
      pane.querySelector('#btnAxisMic').onclick = () => { axisCompanion?.toggleMic(); renderSettingsApp(box); };
      pane.querySelector('#btnAxisReset').onclick = () => {
        stopAxisMediaDevices();
        axisVoiceSamples = [];
        axisCompanion?.updateConfig({ apiKey: '', voiceProfile: [], voiceSamples: [], faceTemplate: [], authMode: 'passcode_only', passcode: '', oobeDone: false });
        axisCompanion?.dismiss(true);
        audio.tick();
        notify('Axis Reset', 'Cleared API key & biometrics — Axis is now hidden on first-boot Lock Screen until configured.');
        renderSettingsApp(box);
      };
      pane.querySelector('#btnTestStranger').onclick = () => {
        if (!axisCompanion?.voiceEnrolled) {
          state.axisSubTab = 'voice';
          notify('Voiceprint Needed', 'Enroll Owner Voiceprint on the Voiceprint tab first.');
          renderSettingsApp(box);
          return;
        }
        axisCompanion.ingestSpokenText('Hey Axis, open Files', { speaker: 'stranger' });
      };
      pane.querySelectorAll('[data-ut]').forEach(b => b.onclick = () => axisCompanion?.ingestSpokenText(b.dataset.ut, { speaker: 'owner' }));
      const runSim = () => { const v = pane.querySelector('#inAxisSim').value.trim(); if (v) { pane.querySelector('#inAxisSim').value = ''; axisCompanion?.ingestSpokenText(v, { speaker: 'owner' }); } };
      pane.querySelector('#btnAxisSim').onclick = runSim;
      pane.querySelector('#inAxisSim').onkeydown = e => { if (e.key === 'Enter') runSim(); };
    }
  } else {
    pane.innerHTML = `<div><div class="pane-h">Network, Audio & Bluetooth</div><div class="pane-sub">PipeWire low-latency audio sinks + instant Bluetooth controller/headset switching</div></div>
      <div class="card-group">
        <div class="cg-row"><div class="cg-lbl"><strong>PipeWire Audio Output</strong><small>Instant switch without leaving games (also in Dynamic Island & Quick HUD)</small></div><div class="io-chip-row">${state.audioSinks.map(s => `<button class="io-chip ${s.active ? 'on' : ''}" data-asink="${s.id}">${s.name}</button>`).join('')}</div></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Bluetooth Devices</strong><small>Click to connect or disconnect controllers & earbuds</small></div><div class="io-chip-row">${state.btDevices.map(d => `<button class="io-chip ${d.connected ? 'bt-on' : ''}" data-btdev="${d.id}">${d.name}${d.connected ? ' ✓' : ''}</button>`).join('')}</div></div>
        <div class="cg-row"><div class="cg-lbl"><strong>Wi-Fi · Vortex-5G</strong><small>Wi-Fi 6 · 866 Mbps · firewalld active</small></div><span class="mono" style="color:var(--jade);font-size:11.5px">Connected</span></div>
      </div>`;
    pane.querySelectorAll('[data-asink]').forEach(b => b.onclick = () => { selectAudioSink(b.dataset.asink); renderSettingsApp(box); });
    pane.querySelectorAll('[data-btdev]').forEach(b => b.onclick = () => { toggleBtDevice(b.dataset.btdev); renderSettingsApp(box); });
  }
}

function addDropinFileByName(fileName, forceFolder) {
  const low = fileName.toLowerCase();
  let folder = forceFolder || (state.filesFolder === 'Desktop' ? 'Desktop' : 'Games');
  let plat = 'Windows', badge = 'Drop-In .exe · Proton + ntsync', ico = APP_ICONS.steam;
  if (low.endsWith('.apk') || low.endsWith('.xapk')) {
    plat = 'Android'; badge = 'Drop-In .apk · Waydroid 3D'; ico = APP_ICONS.android;
  } else if (low.endsWith('.appimage')) {
    plat = 'Linux'; badge = 'Drop-In AppImage · Native Linux'; ico = APP_ICONS.games;
  } else if (low.endsWith('.msi')) {
    if (!forceFolder && state.filesFolder !== 'Desktop') folder = 'Apps';
    plat = 'Windows'; badge = 'Drop-In .msi · Proton Installer'; ico = APP_ICONS.settings;
  } else if (!low.endsWith('.exe')) {
    plat = 'Linux'; badge = 'File · Linux Btrfs'; ico = APP_ICONS.files;
  }
  const sh = ensureShell();
  const targetRel = state.filesSubPath && folder === state.filesFolder ? `${folder}/${state.filesSubPath}` : folder;
  const dir = sh?.getNode(sh.homeDir + '/' + targetRel);
  if (dir && dir.type === 'dir') {
    dir.children[fileName] = { type: 'file', mode: '-rwxr-xr-x', owner: sh.user, mtime: new Date().toTimeString().slice(0, 5), content: `# Dropped file: ${fileName}\n` };
    sh.syncDropinFolders();
  } else {
    state.dropinFiles[folder] = [[fileName, badge, ico, plat], ...(state.dropinFiles[folder] || []).filter(x => x[0] !== fileName)];
    renderDesktopIcons();
  }
  if (!forceFolder) state.filesFolder = folder;
  audio.snap();
  notify(`Direct Run [${plat}]`, `Placed ${fileName} in ~/${targetRel} → ${badge}`);
  if (openWindows.files) renderFilesApp(openWindows.files.querySelector('.win-body'));
}

function renderFilesApp(box) {
  const dirs = state.dropinFiles;
  const sh = ensureShell();
  const absDir = sh.homeDir + '/' + state.filesFolder + (state.filesSubPath ? '/' + state.filesSubPath : '');
  const curNode = sh?.getNode(absDir);
  if (!curNode || curNode.type !== 'dir') state.filesSubPath = '';
  const liveNode = sh?.getNode(sh.homeDir + '/' + state.filesFolder + (state.filesSubPath ? '/' + state.filesSubPath : ''));
  const crumb = `~/${state.filesFolder}${state.filesSubPath ? '/' + state.filesSubPath : ''}`;
  WIN_SPECS.files.crumb = crumb;
  if (state.focusedWin === 'files') document.getElementById('hudCrumb').textContent = crumb;
  const cr = openWindows.files?.querySelector('.win-crumb');
  if (cr) cr.textContent = crumb;

  const items = liveNode && liveNode.type === 'dir'
    ? Object.entries(liveNode.children)
        .filter(([name]) => !name.startsWith('.'))
        .sort(([na, a], [nb, b]) => (a.type !== b.type ? (a.type === 'dir' ? -1 : 1) : na.localeCompare(nb)))
        .map(([name, node]) => ({ name, node, meta: getVfsItemMeta(name, node, state.filesFolder) }))
    : (dirs[state.filesFolder] || []).map(f => ({ name: f[0], node: { type: 'file', content: '' }, meta: { kind: 'run', icon: f[2], plat: f[3], badge: f[1] } }));

  const upBar = state.filesSubPath
    ? `<div style="display:flex;align-items:center;gap:8px"><button class="btn-soft" id="filesUpBtn" style="padding:4px 10px;font-size:11.5px">← Back</button><span class="mono" style="font-size:11.5px;color:var(--muted)">${escapeHtml(crumb)}</span></div>`
    : '';

  box.innerHTML = `<div class="split-app"><div class="app-side">${Object.keys(dirs).map(d => `<button class="side-btn ${state.filesFolder === d ? 'on' : ''}" data-fd="${d}"><img class="ui-ico sm" src="assets/icons/ui/folder.svg" alt=""><span>${d}</span></button>`).join('')}</div>
    <div class="app-pane">
      ${upBar}
      <div class="dropin-zone" id="dropinZone">
        <div style="min-width:0;flex:1 1 200px">
          <strong style="display:block;font-size:13px">Direct Drop & Run (No Store Needed)</strong>
          <small style="color:var(--muted);font-size:11px">Place ANY Windows .exe/.msi, Linux .AppImage, or Android .apk/.xapk directly here and click to run</small>
        </div>
        <label class="btn-pri" style="cursor:pointer">+ Drop / Pick File<input type="file" id="dropinInput" accept=".exe,.msi,.appimage,.apk,.xapk" style="display:none"></label>
      </div>
      <div class="f-grid" id="filesGrid">${items.length ? items.map((it, idx) => `<button class="f-item" data-fidx="${idx}" title="${escapeHtml(it.name)}"><div class="ic"><img class="app-ico" src="${it.meta.icon}" alt=""></div><strong>${escapeHtml(it.name)}</strong><small>${escapeHtml(it.meta.badge)}</small></button>`).join('') : '<div style="grid-column:1/-1;padding:24px;text-align:center;color:var(--muted);font-size:12.5px">Folder is empty — create files here via Konsole or drop files above.</div>'}</div>
    </div></div>`;
  box.querySelectorAll('[data-fd]').forEach(b => b.onclick = () => {
    state.filesFolder = b.dataset.fd;
    state.filesSubPath = '';
    audio.tick();
    renderFilesApp(box);
  });
  const upBtn = box.querySelector('#filesUpBtn');
  if (upBtn) upBtn.onclick = () => {
    const segs = state.filesSubPath.split('/').filter(Boolean);
    segs.pop();
    state.filesSubPath = segs.join('/');
    audio.tick();
    renderFilesApp(box);
  };
  box.querySelectorAll('[data-fidx]').forEach(b => b.onclick = () => {
    const it = items[Number(b.dataset.fidx)];
    if (!it) return;
    audio.tick();
    if (it.meta.kind === 'dir') {
      state.filesSubPath = state.filesSubPath ? `${state.filesSubPath}/${it.name}` : it.name;
      renderFilesApp(box);
    } else if (it.meta.kind === 'run') {
      notify(`Direct Launch [${it.meta.plat}]`, `Running ${it.name} -> ${it.meta.badge}`);
    } else {
      const snippet = String(it.node?.content || '(empty file)').trim().slice(0, 140);
      notify(`${crumb}/${it.name}`, snippet || '(empty file)');
    }
  });
  const inp = box.querySelector('#dropinInput');
  inp.onchange = e => { const f = e.target.files?.[0]; if (f) addDropinFileByName(f.name); };
  const dz = box.querySelector('#dropinZone');
  dz.ondragover = e => { e.preventDefault(); dz.classList.add('dragover'); };
  dz.ondragleave = () => dz.classList.remove('dragover');
  dz.ondrop = e => { e.preventDefault(); dz.classList.remove('dragover'); const f = e.dataTransfer?.files?.[0]; if (f) addDropinFileByName(f.name); };
}
function renderGamesApp(box) {
  box.innerHTML = `<div class="app-pane"><div style="display:flex;justify-content:space-between;align-items:center"><div><div class="pane-h">Unified 3-Platform Library</div><div class="pane-sub">Windows · Linux · Android</div></div><button class="btn-pri" onclick="transitionToMode('gaming')">3D Console Mode →</button></div>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:12px">${GAMES.map(g => `<button class="cf-card" style="width:100%;flex:none;height:194px" onclick="notify('Launching ${g.title}','${g.rt}')"><img src="assets/games/${g.slug}/capsule.jpg" alt=""><span class="cap-tag">${g.plat}</span></button>`).join('')}</div></div>`;
}
let shellEngine = null;
function ensureShell() {
  if (!shellEngine && typeof VortexShell === 'function') {
    shellEngine = new VortexShell({
      state,
      notify,
      transitionToMode,
      setIntelDriver,
      toggleWaydroid,
      selectAudioSink,
      toggleBtDevice,
      openSwitchOs,
      lockScreenNow,
      startPowerCycle,
      appIcons: APP_ICONS,
      renderDesktopIcons,
      refreshFilesIfOpen: () => {
        if (openWindows.files) renderFilesApp(openWindows.files.querySelector('.win-body'));
      }
    });
  }
  return shellEngine;
}

function renderTermApp(box) {
  const sh = ensureShell();
  const promptHtml = () => `<span style="color:#2DD4A0">${sh.user}@vortexos</span>:<span style="color:#5E8BFF">${sh.promptPath()}</span>$`;
  box.innerHTML = `<div class="term-box"><div class="term-out selectable" id="tOut">VortexOS 2.0 Aether · GNU/Linux Bash (55+ real Linux & VortexOS commands)
Type 'help' for all commands (ls -la, cd, mkdir, cp, mv, rm, cat, grep, pipes |, >, sudo, systemctl, bootc, vortex-mode).

${promptHtml()} vortex-gpu-probe
${sh.exec('vortex-gpu-probe').output}</div>
    <div class="term-in-row"><span id="tPrompt" style="white-space:nowrap">${promptHtml()}</span><input id="tIn" placeholder="Type any Linux command (Tab completes, ↑/↓ history)..." autocomplete="off"></div></div>`;
  const inp = box.querySelector('#tIn'), out = box.querySelector('#tOut'), prm = box.querySelector('#tPrompt');
  let histPos = sh.history.length;
  box.querySelector('.term-box').onclick = e => { if (!window.getSelection()?.toString()) inp.focus(); };
  inp.onkeydown = e => {
    if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (histPos > 0) { histPos--; inp.value = sh.history[histPos] || ''; }
      return;
    }
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (histPos < sh.history.length - 1) { histPos++; inp.value = sh.history[histPos] || ''; }
      else { histPos = sh.history.length; inp.value = ''; }
      return;
    }
    if (e.key === 'Tab') {
      e.preventDefault();
      inp.value = sh.complete(inp.value);
      return;
    }
    if (e.ctrlKey && e.key.toLowerCase() === 'l') {
      e.preventDefault();
      out.textContent = '';
      return;
    }
    if (e.ctrlKey && e.key.toLowerCase() === 'c') {
      e.preventDefault();
      out.insertAdjacentHTML('beforeend', `\n${promptHtml()} ${inp.value.replace(/</g, '&lt;')}^C`);
      inp.value = '';
      out.scrollTop = out.scrollHeight;
      return;
    }
    if (e.key !== 'Enter') return;
    const raw = inp.value.trim();
    inp.value = '';
    if (!raw) return;
    const curPrm = promptHtml();
    const res = sh.exec(raw);
    histPos = sh.history.length;
    if (res.clear) {
      out.textContent = '';
    } else {
      const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      out.insertAdjacentHTML('beforeend', `\n${curPrm} ${esc(raw)}${res.output ? '\n' + esc(res.output) : ''}`);
    }
    prm.innerHTML = promptHtml();
    WIN_SPECS.terminal.crumb = `${sh.user}@vortexos:${sh.promptPath()}`;
    if (state.focusedWin === 'terminal') document.getElementById('hudCrumb').textContent = WIN_SPECS.terminal.crumb;
    const cr = openWindows.terminal?.querySelector('.win-crumb');
    if (cr) cr.textContent = WIN_SPECS.terminal.crumb;
    out.scrollTop = out.scrollHeight;
    if (res.exit && openWindows.terminal) {
      openWindows.terminal.remove(); delete openWindows.terminal; renderSpine(); focusWin(topVisibleWinId());
    }
  };
  setTimeout(() => inp.focus(), 40);
}
function renderAndroidApp(box) {
  box.innerHTML = `<div class="app-pane"><div class="pane-h">Waydroid Android 14 (GAPPS)</div><div class="pane-sub">Hardware 3D on Intel Iris Xe · Auto-wakes if frozen</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">${GAMES.filter(g => g.plat === 'Android').map(g => `<div class="card-group" style="padding:12px;display:flex;gap:12px;align-items:center"><img src="assets/games/${g.slug}/capsule.jpg" alt="" style="width:52px;height:74px;border-radius:8px;object-fit:cover"><div><strong style="display:block">${g.title}</strong><small style="color:var(--muted);display:block;margin:2px 0 8px">${g.rt}</small><button class="btn-pri" style="padding:5px 11px" onclick="notify('Waydroid','Launching ${g.title}')">Launch</button></div></div>`).join('')}</div></div>`;
}
function renderBrowserApp(box) {
  box.innerHTML = `<div style="margin:auto;text-align:center;max-width:440px;padding:28px"><img src="${APP_ICONS.browser}" alt="" style="width:52px;height:52px;margin-bottom:14px"><div class="pane-h" style="font-size:21px">VortexOS 2.0 — Aether Tactile</div><p style="color:var(--muted);margin:10px 0 18px">Right-click anywhere on the desktop for the Radial Action Wheel, press Ctrl+K for Spotlight, or click the center Dynamic Hardware Island.</p><button class="btn-pri" onclick="transitionToMode('gaming')">Enter 3D Cover-Flow Console →</button></div>`;
}
function renderMonitorApp(box) {
  box.innerHTML = `<div class="app-pane"><div class="pane-h">System Telemetry</div><div class="card-group">
    <div class="cg-row"><div class="cg-lbl"><strong>Intel Iris Xe 80 EU</strong><small>${state.intelDrv} · Mesa ANV Vulkan</small></div><span class="mono">0.90 GHz · 56 °C</span></div>
    <div class="cg-row"><div class="cg-lbl"><strong>CPU Scheduler</strong><small>Linux 7.1.8-ogc sched_ext</small></div><span class="mono">scx_lavd</span></div>
    <div class="cg-row"><div class="cg-lbl"><strong>Memory + zram0</strong><small>zstd swap active</small></div><span class="mono">5.1 / 16.0 GB</span></div>
  </div></div>`;
}

/* ==================== 3D COVER-FLOW GAMING MODE + LIVE OSCILLOSCOPE ==================== */
let oscAnim = null;
const oscSamples = Array.from({ length: 48 }, () => 16.6 + (Math.random() - 0.5) * 1.4);

function startOscilloscope() {
  cancelAnimationFrame(oscAnim);
  const loop = () => {
    const c = document.getElementById('oscCanvas');
    if (c && state.mode === 'gaming' && state.osc) {
      const ctx = c.getContext('2d');
      oscSamples.shift();
      const base = state.fpsLimit === 30 ? 33.3 : (state.fpsLimit === 40 ? 25.0 : 16.6);
      oscSamples.push(base + (Math.random() - 0.5) * 1.6);
      ctx.clearRect(0, 0, c.width, c.height);
      ctx.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#5E8BFF';
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      oscSamples.forEach((v, i) => {
        const x = (i / (oscSamples.length - 1)) * c.width;
        const y = c.height - Math.min(c.height - 3, Math.max(3, (v / 40) * c.height));
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
    }
    oscAnim = requestAnimationFrame(loop);
  };
  oscAnim = requestAnimationFrame(loop);
}

document.getElementById('env-gaming').addEventListener('mousemove', e => {
  const img = document.getElementById('gmHeroImg');
  const nx = (e.clientX / window.innerWidth - 0.5) * -14;
  const ny = (e.clientY / window.innerHeight - 0.5) * -10;
  img.style.transform = `translate(${nx.toFixed(1)}px, ${ny.toFixed(1)}px) scale(1.03)`;
});

function getActiveGamingGame() {
  const list = GAMES.filter(g => state.gmTab === 'All' || g.plat === state.gmTab);
  return list[state.gmSel] || list[0];
}

function getGameProfile(game) {
  const custom = state.gameProfiles[game.slug];
  const defaultRt = game.plat === 'Android' ? 'Gamepad (xtmapper)' : (game.plat === 'Windows' ? state.protonVer : 'GameMode + Vulkan');
  return Object.assign(
    { fpsLimit: state.fpsLimit, upscaler: state.upscaler, mangohud: 'off', tdp: 'balanced', runtime: defaultRt },
    custom || {}
  );
}

function updateCurrentGameProfile(patch) {
  const cur = getActiveGamingGame();
  const next = Object.assign(getGameProfile(cur), patch);
  state.gameProfiles[cur.slug] = next;
  audio.tick();
  renderGaming();
  const upLbl = (UPSCALER_OPTIONS.find(x => x[0] === next.upscaler) || UPSCALER_OPTIONS[0])[1];
  notify(`Profile · ${cur.title}`, `${next.fpsLimit || 'Uncapped'} FPS · ${upLbl} · ${next.tdp.toUpperCase()}`);
}

function resetCurrentGameProfile() {
  const cur = getActiveGamingGame();
  delete state.gameProfiles[cur.slug];
  audio.tick();
  renderGaming();
  notify(`Profile · ${cur.title}`, 'Reset to global VortexOS defaults');
}

function renderGaming() {
  const spine = document.getElementById('gmSpine');
  const tabs = [['All','ALL'],['Windows','WIN'],['Linux','LNX'],['Android','AND']];
  spine.innerHTML = tabs.map(([k, l]) => `<button class="gm-sbtn ${state.gmTab === k ? 'on' : ''}" onclick="state.gmTab='${k}';state.gmSel=0;audio.tick();renderGaming()">${l}</button>`).join('') +
    `<div style="flex:1"></div><button class="gm-sbtn" title="Desktop" onclick="transitionToMode('desktop')"><img class="ui-ico sm" src="assets/icons/ui/monitor.svg" alt=""></button>` +
    `<button class="gm-sbtn" title="Quick HUD" onclick="toggleQuickHud()"><img class="ui-ico sm" src="assets/icons/ui/sliders-horizontal.svg" alt=""></button>`;

  const list = GAMES.filter(g => state.gmTab === 'All' || g.plat === state.gmTab);
  const cur = list[state.gmSel] || list[0];
  const prof = getGameProfile(cur);
  const hasCustom = Boolean(state.gameProfiles[cur.slug]);
  const upLbl = (UPSCALER_OPTIONS.find(x => x[0] === prof.upscaler) || UPSCALER_OPTIONS[0])[1];
  state.fpsLimit = prof.fpsLimit;
  document.getElementById('gmHeroImg').src = `assets/games/${cur.slug}/hero.jpg`;
  document.getElementById('gmStage').innerHTML = `
    <img class="gm-logo" src="assets/games/${cur.slug}/logo.png" alt="${cur.title}" onerror="this.outerHTML='<h1 class=display style=font-size:48px>${cur.title}</h1>'">
    <div style="display:flex;flex-wrap:wrap;gap:8px">
      <span class="pill-btn">${cur.plat} · ${cur.store}</span>
      <span class="pill-btn">${prof.runtime}</span>
      <span class="pill-btn" style="color:#6EE7B7">${upLbl}${hasCustom ? ' · Custom Profile' : ''}</span>
    </div>
    ${state.osc ? `<div class="gm-osc mono"><canvas id="oscCanvas" width="128" height="24"></canvas><span style="font-size:11.5px;color:#F5F6FA">${prof.fpsLimit || 72} FPS · ${upLbl} · ${prof.tdp.toUpperCase()}</span></div>` : ''}
    <div style="display:flex;gap:10px;margin-top:4px">
      <button class="gm-play" onclick="audio.snap();notify('Launching ${cur.title}','${prof.runtime} · ${upLbl} · ${prof.fpsLimit || 'Uncapped'} FPS')"><img class="ui-ico sm" src="assets/icons/ui/play.svg" alt=""><span>Launch</span></button>
      <button class="pill-btn" style="height:44px;padding:0 18px" onclick="toggleQuickHud(true)">Per-Game Profile & Audio</button>
    </div>`;

  document.getElementById('gmCoverFlow').innerHTML = list.map((g, i) => {
    const cls = i === state.gmSel ? 'on' : (i < state.gmSel ? 'left' : 'right');
    return `<button class="cf-card ${cls}" onclick="state.gmSel=${i};audio.tick();renderGaming()"><img src="assets/games/${g.slug}/capsule.jpg" alt="${g.title}"><span class="cap-tag">${g.plat}</span></button>`;
  }).join('');

  renderQuickHud();
  startOscilloscope();
}

function renderQuickHud() {
  const cur = getActiveGamingGame();
  const prof = getGameProfile(cur);
  const hasCustom = Boolean(state.gameProfiles[cur.slug]);
  const upSpec = UPSCALER_OPTIONS.find(x => x[0] === prof.upscaler) || UPSCALER_OPTIONS[0];

  document.getElementById('qhGameBadge').textContent = `${cur.title} · ${hasCustom ? 'Custom Profile' : 'Global Default'}`;
  document.getElementById('qhResetProf').style.display = hasCustom ? '' : 'none';
  document.getElementById('qhUpsSub').textContent = upSpec[2];
  document.getElementById('qhUps').innerHTML = UPSCALER_OPTIONS.map(([id, lbl]) =>
    `<button class="${prof.upscaler === id ? 'on' : ''}" onclick="updateCurrentGameProfile({upscaler:'${id}'})">${lbl}</button>`).join('');
  document.getElementById('qhFps').innerHTML = [[0,'Off'],[60,'60'],[40,'40'],[30,'30']].map(([v, l]) =>
    `<button class="${prof.fpsLimit === v ? 'on' : ''}" onclick="updateCurrentGameProfile({fpsLimit:${v}})">${l}</button>`).join('');
  document.getElementById('qhMh').innerHTML = [['off','Off'],['fps','FPS'],['full','Full']].map(([v, l]) =>
    `<button class="${prof.mangohud === v ? 'on' : ''}" onclick="updateCurrentGameProfile({mangohud:'${v}'})">${l}</button>`).join('');
  document.getElementById('qhTdp').innerHTML = [['performance','Max'],['balanced','Bal'],['eco','Eco']].map(([v, l]) =>
    `<button class="${prof.tdp === v ? 'on' : ''}" onclick="updateCurrentGameProfile({tdp:'${v}'})">${l}</button>`).join('');

  const rtOpts = cur.plat === 'Android'
    ? [['Gamepad (xtmapper)','Gamepad'],['Mouse + Keyboard','KB+M'],['Touch Direct','Touch']]
    : (cur.plat === 'Windows'
      ? [['GE-Proton9-25','GE-9.25'],['Proton Experimental','Exp']]
      : [['GameMode + Vulkan','GameMode'],['Native Balanced','Native']]);
  document.getElementById('qhRtLbl').textContent = cur.plat === 'Android' ? 'Android Input Profile' : (cur.plat === 'Windows' ? 'Proton Version' : 'Linux Runtime');
  document.getElementById('qhRtSub').textContent = cur.plat === 'Android' ? 'Waydroid xtmapper / touch mapping' : (cur.plat === 'Windows' ? 'Per-game Windows compatibility layer' : 'Native ELF execution mode');
  document.getElementById('qhRt').innerHTML = rtOpts.map(([v, l]) =>
    `<button class="${prof.runtime === v ? 'on' : ''}" onclick="updateCurrentGameProfile({runtime:'${v}'})">${l}</button>`).join('');

  document.getElementById('qhOsc').classList.toggle('on', state.osc);
  document.getElementById('qhDrvSub').textContent = state.intelDrv === 'xe' ? 'xe queued (reboot)' : 'i915 (stable)';
  document.getElementById('qhWdSub').textContent = state.waydroidRun ? 'Hardware 3D' : 'Frozen (0 W)';
  document.getElementById('qhWdBtn').textContent = state.waydroidRun ? 'Freeze' : 'Start';
  document.getElementById('qhDrv').innerHTML = ['i915','xe'].map(d =>
    `<button class="${state.intelDrv === d ? 'on' : ''}" onclick="setIntelDriver('${d}');renderQuickHud()">${d}</button>`).join('');

  const activeSink = state.audioSinks.find(s => s.active) || state.audioSinks[0];
  document.getElementById('qhAudioSub').textContent = `Active: ${activeSink.name}`;
  document.getElementById('qhAudioList').innerHTML = state.audioSinks.map(s =>
    `<button class="io-chip ${s.active ? 'on' : ''}" onclick="selectAudioSink('${s.id}')">${s.short}</button>`).join('');
  document.getElementById('qhBtList').innerHTML = state.btDevices.map(d =>
    `<button class="io-chip ${d.connected ? 'bt-on' : ''}" onclick="toggleBtDevice('${d.id}')">${d.short}${d.connected ? ' ✓' : ''}</button>`).join('');
}

function renderEco() {
  document.getElementById('ecoWdLbl').textContent = state.waydroidRun ? 'Waydroid Running' : 'Waydroid Frozen (0 W)';
  document.getElementById('ecoCoverFlow').innerHTML = GAMES.filter(g => ['hades2','hollowknight','celeste','deadcells','stardew'].includes(g.slug)).map(g =>
    `<button class="cf-card" onclick="notify('Launching ${g.title}','Eco Horizon · 30 FPS (~${g.bat})')"><img src="assets/games/${g.slug}/capsule.jpg" alt=""><span class="cap-tag" style="color:#6EE7B7">~${g.bat}</span></button>`).join('');
}

/* ==================== SHARED STATE & EVENTS ==================== */
function setWallpaper(i) {
  state.wpIdx = i % WALLPAPERS.length;
  const p = WALLPAPERS[state.wpIdx].path;
  document.getElementById('desktopWp').src = p;
  if (state.syncWp) document.getElementById('lockBg').src = p;
  audio.tick(); notify('4K Wallpaper', WALLPAPERS[state.wpIdx].name);
}
function cycleWallpaper() { state.customWpData = ''; setWallpaper((state.wpIdx + 1) % WALLPAPERS.length); }
function setAccent(i) {
  state.accentIdx = i; const a = ACCENTS[i];
  document.documentElement.style.setProperty('--accent', a.hex);
  document.documentElement.style.setProperty('--accent-rgb', a.rgb);
  audio.tick();
}
function setCustomHexAccent(hex) {
  state.customAccent = hex;
  const n = parseInt(hex.slice(1), 16);
  const rgb = `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`;
  document.documentElement.style.setProperty('--accent', hex);
  document.documentElement.style.setProperty('--accent-rgb', rgb);
}
function setShellDensity(d) {
  state.shellDensity = d;
  document.body.classList.remove('shell-zen', 'shell-compact');
  if (d === 'zen') document.body.classList.add('shell-zen');
  else if (d === 'compact') document.body.classList.add('shell-compact');
  audio.tick();
  notify('Shell Preset', d === 'zen' ? 'Minimal Zen — uncluttered 4K canvas' : (d === 'compact' ? 'Compact Pro — tighter UI density' : 'Aether Tactile — default spatial layout'));
}
function syncLockProfile() {
  state.userFullName = state.lockUser;
  if (axisCompanion) axisCompanion.updateConfig({ fullName: state.userFullName });
  applyUserProfile();
}
function selectAudioSink(id) {
  state.audioSinks.forEach(s => { s.active = (s.id === id); });
  const chosen = state.audioSinks.find(s => s.active);
  audio.tick();
  renderIslandPeripherals();
  if (state.mode === 'gaming') renderQuickHud();
  notify('PipeWire Audio', `Switched output -> ${chosen ? chosen.name : id}`);
}
function toggleBtDevice(id) {
  const dev = state.btDevices.find(d => d.id === id);
  if (!dev) return;
  dev.connected = !dev.connected;
  audio.tick();
  renderIslandPeripherals();
  if (state.mode === 'gaming') renderQuickHud();
  notify('Bluetooth', `${dev.name} -> ${dev.connected ? 'Connected' : 'Disconnected'}`);
}
function renderIslandPeripherals() {
  const aRow = document.getElementById('islandAudioRow');
  const bRow = document.getElementById('islandBtRow');
  if (aRow) aRow.innerHTML = state.audioSinks.map(s => `<button class="io-chip ${s.active ? 'on' : ''}" onclick="event.stopPropagation();selectAudioSink('${s.id}')"><img class="ui-ico sm" src="assets/icons/ui/volume-2.svg" alt=""><span>${s.short}</span></button>`).join('');
  if (bRow) bRow.innerHTML = state.btDevices.map(d => `<button class="io-chip ${d.connected ? 'bt-on' : ''}" onclick="event.stopPropagation();toggleBtDevice('${d.id}')"><img class="ui-ico sm" src="assets/icons/ui/bluetooth.svg" alt=""><span>${d.short}${d.connected ? ' ✓' : ''}</span></button>`).join('');
}
function setBrightness(v) { document.getElementById('cdBriLbl').textContent = v + '%'; document.body.style.filter = `brightness(${0.45 + Number(v) / 182})`; }
function toggleFsr() { state.fsr = !state.fsr; audio.tick(); renderGaming(); }
function setIntelDriver(d) {
  state.intelDrv = d; audio.tick(); syncUiState();
  notify('Intel Iris Xe Driver', d === 'xe' ? 'Experimental xe queued via rpm-ostree kargs (i915 recovery kept).' : 'Stable i915 selected.');
}
function toggleWaydroid() { state.waydroidRun = !state.waydroidRun; audio.tick(); syncUiState(); notify('Waydroid', state.waydroidRun ? 'Hardware 3D running.' : 'Frozen (0 W idle).'); }
function toggleSounds() { state.sounds = !state.sounds; syncUiState(); if (state.sounds) audio.tick(); }
function syncUiState() {
  const drvTxt = state.intelDrv === 'xe' ? 'i915 (xe on reboot)' : 'i915 · 56 °C';
  document.getElementById('lockGpuTag').textContent = `Intel Iris Xe 80 EU · ${state.intelDrv === 'xe' ? 'i915 (xe after reboot)' : 'i915'}`;
  document.getElementById('isDrv').textContent = drvTxt;
  document.getElementById('isWd').textContent = state.waydroidRun ? 'Ready' : 'Frozen';
  document.getElementById('cdWd').classList.toggle('on', state.waydroidRun);
  document.getElementById('cdWdSub').textContent = state.waydroidRun ? 'Hardware 3D' : 'Frozen (0 W)';
  document.getElementById('cdSnd').classList.toggle('on', state.sounds);
  document.getElementById('cdSndSub').textContent = state.sounds ? 'On' : 'Muted';
  document.getElementById('cdSndIco').src = `assets/icons/ui/${state.sounds ? 'volume-2' : 'volume-x'}.svg`;
  document.getElementById('hudVolIco').src = `assets/icons/ui/${state.sounds ? 'volume-2' : 'volume-x'}.svg`;
  const lockSw = document.getElementById('lockSwitchOsBtn');
  if (lockSw) lockSw.style.display = state.dualBootDetected ? '' : 'none';
  const qhSw = document.getElementById('qhSwitchOsBtn');
  if (qhSw) qhSw.style.display = state.dualBootDetected ? '' : 'none';
}
const DETECTED_OS_LIST = [
  { bootnum: '0001', label: 'Windows 11', family: 'Windows', detail: 'Windows Boot Manager · Boot0001', icon: 'assets/icons/ui/monitor.svg' },
  { bootnum: '0002', label: 'Ubuntu 24.04 LTS', family: 'Linux', detail: 'GRUB / Linux EFI · Boot0002', icon: 'assets/icons/ui/terminal.svg' },
  { bootnum: '0004', label: 'macOS (OpenCore)', family: 'macOS', detail: 'Apple / OpenCore EFI · Boot0004', icon: 'assets/icons/ui/cpu.svg' },
  { bootnum: 'firmware', label: 'UEFI Boot Menu', family: 'Firmware', detail: 'Restart directly into motherboard boot selector', icon: 'assets/icons/ui/power.svg' }
];
let armedOsIdx = -1;
let armedOsTimer = null;

function renderSwitchOsList() {
  const el = document.getElementById('switchOsList');
  if (!el) return;
  el.innerHTML = DETECTED_OS_LIST.map((o, idx) => `
    <button class="os-row ${armedOsIdx === idx ? 'armed' : ''}" onclick="selectSwitchOs(${idx})">
      <div class="os-ico"><img class="ui-ico" src="${o.icon}" alt=""></div>
      <div style="min-width:0">
        <strong>${o.label}</strong>
        <small class="mono">${armedOsIdx === idx ? 'Click again within 3s to confirm reboot' : o.detail}</small>
      </div>
      <span class="os-tag mono">${armedOsIdx === idx ? 'Confirm →' : o.family}</span>
    </button>`).join('');
}
function openSwitchOs() {
  closePopovers(); closeRadial(); collapseIsland(); toggleCmdPalette(false);
  armedOsIdx = -1;
  renderSwitchOsList();
  document.getElementById('switchOsVeil').classList.add('open');
  audio.tick();
}
function closeSwitchOs() {
  armedOsIdx = -1;
  clearTimeout(armedOsTimer);
  document.getElementById('switchOsVeil').classList.remove('open');
}
function selectSwitchOs(idx) {
  const target = DETECTED_OS_LIST[idx];
  if (!target) return;
  if (armedOsIdx === idx) {
    closeSwitchOs();
    audio.handoff();
    const msg = target.bootnum === 'firmware'
      ? 'Rebooting into motherboard UEFI Boot Menu'
      : `One-time BootNext → ${target.label} (Boot${target.bootnum}) · VortexOS stays default`;
    notify('Switch OS', msg);
  } else {
    armedOsIdx = idx;
    audio.tick();
    renderSwitchOsList();
    clearTimeout(armedOsTimer);
    armedOsTimer = setTimeout(() => { armedOsIdx = -1; renderSwitchOsList(); }, 3000);
  }
}
document.getElementById('switchOsVeil').onclick = e => { if (e.target.id === 'switchOsVeil') closeSwitchOs(); };
function closePopovers() { document.getElementById('controlDeck').classList.remove('open'); }
function toggleQuickHud(force) {
  const q = document.getElementById('quickHud');
  const open = typeof force === 'boolean' ? force : !q.classList.contains('open');
  q.classList.toggle('open', open); if (open) { renderQuickHud(); audio.tick(); }
}
function toggleMissionControl(force) {
  const mc = document.getElementById('missionControl');
  const open = typeof force === 'boolean' ? force : !mc.classList.contains('open');
  if (open) {
    closePopovers(); closeRadial(); collapseIsland();
    const ids = Object.keys(openWindows);
    document.getElementById('mcGrid').innerHTML = ids.length ? ids.map(id => `
      <button class="mc-card" onclick="toggleMissionControl(false);openApp('${id}')">
        <div style="display:flex;align-items:center;gap:10px"><img src="${WIN_SPECS[id].icon}" alt="" style="width:28px;height:28px"><strong>${WIN_SPECS[id].title}</strong></div>
        <div style="font-size:12px;color:var(--muted)">${openWindows[id].classList.contains('minimized') ? 'Minimized to Spine · Click to restore' : (state.focusedWin === id ? 'Focused Window · Click to keep active' : 'Open Window · Click to bring forward')}</div>
      </button>`).join('') : '<div style="text-align:center;color:var(--muted)">No open windows — right-click anywhere for the Radial Wheel or press Ctrl+K.</div>';
    audio.tick();
  }
  mc.classList.toggle('open', open);
}

document.getElementById('cdToggle').onclick = e => { e.stopPropagation(); closeRadial(); collapseIsland(); document.getElementById('controlDeck').classList.toggle('open'); audio.tick(); };
const desktopStageEl = document.getElementById('desktopStage');
desktopStageEl.onclick = e => {
  closePopovers(); closeRadial(); collapseIsland();
  if (!e.target.closest('.desk-icon')) {
    state.selectedDesktopItem = null;
    document.querySelectorAll('.desk-icon.sel').forEach(x => x.classList.remove('sel'));
  }
};
desktopStageEl.ondragover = e => {
  if (e.target.closest('.os-win')) return;
  if (e.dataTransfer?.types && Array.from(e.dataTransfer.types).includes('Files')) {
    e.preventDefault();
    desktopStageEl.classList.add('drop-target');
  }
};
desktopStageEl.ondragleave = e => {
  if (e.target === desktopStageEl) desktopStageEl.classList.remove('drop-target');
};
desktopStageEl.ondrop = e => {
  desktopStageEl.classList.remove('drop-target');
  if (e.target.closest('.os-win')) return;
  const f = e.dataTransfer?.files?.[0];
  if (f) { e.preventDefault(); addDropinFileByName(f.name, 'Desktop'); }
};
desktopStageEl.oncontextmenu = e => {
  if (e.target.closest('.os-win') || e.target.closest('.spine-dock') || e.target.closest('.popover') || e.target.closest('.vortex-island') || e.target.closest('.desk-icon') || e.target.closest('.axis-companion')) return;
  e.preventDefault();
  openRadial(e.clientX, e.clientY);
};

window.addEventListener('keydown', e => {
  if (bpActive) {
    const items = getBootPickerItems();
    if (e.key === 'ArrowDown') { e.preventDefault(); bootPickerSelect((bpSel + 1) % items.length); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); bootPickerSelect((bpSel - 1 + items.length) % items.length); }
    else if (e.key === 'Enter') { e.preventDefault(); bootPickerConfirm(); }
    return;
  }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && state.mode === 'desktop') { e.preventDefault(); toggleCmdPalette(); }
  if (e.key === 'F3' && state.mode === 'desktop') { e.preventDefault(); toggleMissionControl(); }
  if (e.key === 'F1' && state.mode === 'gaming') { e.preventDefault(); toggleQuickHud(); }
  if (e.key === 'Escape') { closePopovers(); closeRadial(); collapseIsland(); toggleCmdPalette(false); toggleQuickHud(false); toggleMissionControl(false); closeSwitchOs(); closeFaceScannerModal(); }
});

function tickClock() {
  const d = new Date();
  const hm = state.clock24h
    ? d.toTimeString().slice(0, 5)
    : d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true });
  document.getElementById('lockTime').textContent = hm;
  document.getElementById('islandClock').textContent = hm;
  document.getElementById('gmClock').textContent = hm;
  document.getElementById('lockDate').textContent = d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' });
  document.getElementById('islandDate').textContent = d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
}
setInterval(tickClock, 1000); tickClock();
let axisCompanion = null;
if (typeof AxisCompanion === 'function') {
  axisCompanion = new AxisCompanion({
    state, audio, notify, openApp, transitionToMode, selectAudioSink, toggleBtDevice,
    syncLockBiometrics, openFaceScanner: openFaceScannerModal, triggerVoiceUnlock: triggerLockVoiceAuth
  });
}
ensureShell();
applyUserProfile();
renderDesktopIcons();
renderSpine();
renderIslandPeripherals();
syncUiState();
startPowerCycle();
