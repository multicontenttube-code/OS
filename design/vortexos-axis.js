/* VortexOS 2.0 — "Axis" Animated Pixel Tactical Visor Drone Companion
 * - Runs in the background ONLY in Desktop Mode AND Lock Screen (Security Sentinel);
 *   strictly suspended in Gaming Mode & Energy Save Mode.
 * - Hidden off-screen until woken/summoned or triggered by a Lock Screen security alert.
 * - Built-in Google AI Studio (Gemini API) Brain with Free-Tier model presets
 *   (`gemini-2.5-flash-lite`, `gemini-2.5-flash`) + live `/v1beta/models` fetcher.
 * - Local Owner Biometrics:
 *   1) Owner Voiceprint Enrollment (3-sample Web Audio FFT spectral profile) — Voice-Only gate
 *   2) Face Scanner Enrollment (live webcam 8x8 normalized luminance template) — 2nd auth method
 * - Strict 2-State Forgiving Wake-Word Machine (zero wake/prompt collision).
 */
(function (global) {
  const STORAGE_KEY = 'vortexos_axis_cfg_v1';
  const DEFAULT_GEMINI_MODEL = 'gemini-2.5-flash-lite';
  const FREE_TIER_MODELS = [
    {
      id: 'gemini-2.5-flash-lite',
      label: 'Gemini 2.5 Flash-Lite (Recommended Free Tier)',
      note: 'Fastest voice latency & highest free-tier daily quota on Google AI Studio.'
    },
    {
      id: 'gemini-2.5-flash',
      label: 'Gemini 2.5 Flash (Balanced Free Tier)',
      note: 'Stronger reasoning & guidance on Google AI Studio Free Tier.'
    }
  ];

  const WAKE_VARIANTS = new Set([
    'axis', 'access', 'axes', 'axys', 'aksis', 'axess', 'axus', 'axiz', 'acsis', 'exis', 'axcis', 'akxis', 'axces'
  ]);
  const GREETINGS = new Set(['hey', 'ok', 'okay', 'yo', 'hi', 'hello', 'uh', 'um']);
  const TWO_WORD_SPLITS = new Set(['ax is', 'ack sis', 'act sis', 'axe is']);

  function levenshtein(a, b) {
    if (a === b) return 0;
    if (!a.length) return b.length;
    if (!b.length) return a.length;
    let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const curr = [i];
      for (let j = 1; j <= b.length; j++) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        curr.push(Math.min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost));
      }
      prev = curr;
    }
    return prev[b.length];
  }

  function isForgivingWakeToken(word) {
    const clean = String(word || '').toLowerCase().replace(/[^a-z]/g, '');
    if (clean.length < 3 || clean.length > 7) return false;
    if (WAKE_VARIANTS.has(clean)) return true;
    if ((clean[0] === 'a' || clean[0] === 'e') && /[xck]/.test(clean) && /[sz]$/.test(clean)) {
      return levenshtein(clean, 'axis') <= 1 || levenshtein(clean, 'access') <= 1;
    }
    return false;
  }

  function parseWakeUtterance(rawText, currentlyAwake = false) {
    const text = String(rawText || '').trim();
    if (!text) return { triggered: false, wakePhrase: '', prompt: '', nextState: currentlyAwake ? 'listening' : 'sleeping', reason: 'empty' };
    if (currentlyAwake) {
      return { triggered: true, wakePhrase: '', prompt: text, nextState: 'processing', reason: 'awake_prompt_capture' };
    }

    const spans = [];
    const re = /[A-Za-z0-9']+/g;
    let m;
    while ((m = re.exec(text)) !== null) spans.push({ word: m[0].toLowerCase(), start: m.index, end: m.index + m[0].length });
    if (!spans.length) return { triggered: false, wakePhrase: '', prompt: '', nextState: 'sleeping', reason: 'no_words' };

    const w0 = spans[0].word;
    const w1 = spans[1]?.word || '';
    const w2 = spans[2]?.word || '';
    let wakeEnd = null;

    if (GREETINGS.has(w0) && spans.length >= 2) {
      if (isForgivingWakeToken(w1)) wakeEnd = spans[1].end;
      else if (spans.length >= 3 && TWO_WORD_SPLITS.has(`${w1} ${w2}`)) wakeEnd = spans[2].end;
    } else if (isForgivingWakeToken(w0)) {
      if (w0 === 'access' && ['denied', 'granted', 'token', 'key', 'point', 'code', 'to', 'for'].includes(w1)) {
        return { triggered: false, wakePhrase: '', prompt: '', nextState: 'sleeping', reason: 'conversational_noun_guard' };
      }
      if (w0 === 'axis' && ['of', 'is', 'was', 'inverted', 'powers'].includes(w1)) {
        return { triggered: false, wakePhrase: '', prompt: '', nextState: 'sleeping', reason: 'conversational_noun_guard' };
      }
      wakeEnd = spans[0].end;
    } else if (spans.length >= 2 && TWO_WORD_SPLITS.has(`${w0} ${w1}`)) {
      wakeEnd = spans[1].end;
    }

    if (wakeEnd === null) {
      return { triggered: false, wakePhrase: '', prompt: '', nextState: 'sleeping', reason: 'no_leading_wake_word' };
    }

    const wakePhrase = text.slice(0, wakeEnd).trim();
    const remainder = text.slice(wakeEnd).replace(/^[\s,.:;!?-]+/, '');
    if (!remainder) {
      return { triggered: true, wakePhrase, prompt: '', nextState: 'listening', reason: 'bare_wake_listening' };
    }
    return { triggered: true, wakePhrase, prompt: remainder, nextState: 'processing', reason: 'leading_wake_with_prompt' };
  }

  /* ---- Local Biometric Vector Math & Browser Mic/Webcam Capture ---- */
  function normalizeVec(arr) {
    if (!Array.isArray(arr) || !arr.length) return [];
    const floats = arr.map(x => Number(x) || 0);
    const norm = Math.sqrt(floats.reduce((acc, v) => acc + v * v, 0));
    if (norm <= 1e-9) return floats.map(() => 0);
    return floats.map(v => Number((v / norm).toFixed(5)));
  }

  function cosineSim(a, b) {
    if (!Array.isArray(a) || !Array.isArray(b) || !a.length || a.length !== b.length) return 0;
    const na = normalizeVec(a);
    const nb = normalizeVec(b);
    let dot = 0;
    for (let i = 0; i < na.length; i++) dot += na[i] * nb[i];
    return Math.max(-1, Math.min(1, dot));
  }

  function averageVectors(samples) {
    const valid = samples.map(normalizeVec).filter(v => v.length > 0);
    if (!valid.length) return [];
    const dim = valid[0].length;
    const aligned = valid.filter(v => v.length === dim);
    const out = new Array(dim).fill(0);
    for (const s of aligned) {
      for (let i = 0; i < dim; i++) out[i] += s[i] / aligned.length;
    }
    return normalizeVec(out);
  }

  const AxisBiometrics = {
    _camStream: null,
    normalizeVec,
    cosineSim,
    averageVectors,

    sanitizeUsername(raw) {
      let s = String(raw || '').trim().toLowerCase().replace(/[^a-z0-9_-]+/g, '');
      s = s.replace(/^[^a-z]+/, '');
      return s.slice(0, 32);
    },

    loadConfig() {
      const fallback = {
        fullName: '',
        username: 'gamer',
        apiKey: '',
        model: DEFAULT_GEMINI_MODEL,
        availableModels: FREE_TIER_MODELS.slice(),
        authMode: 'passcode_only', // voice_only | face_only | voice_or_face | passcode_only
        voiceProfile: [],
        voiceSamples: [],
        faceTemplate: [],
        lockScreenGuard: true,
        oobeDone: false,
        oobeVersion: 1,
        passcode: '',
        visionEnabled: true,
        handsEnabled: true,
        voiceCloningEnabled: true,
        voiceServerUrl: 'http://127.0.0.1:8787',
        voiceSampleName: 'Sheldon (Quirky, Clever, Enthusiastic)'
      };
      try {
        const raw = global.localStorage?.getItem(STORAGE_KEY);
        if (!raw) return fallback;
        const parsed = JSON.parse(raw);
        return { ...fallback, ...parsed };
      } catch {
        return fallback;
      }
    },

    saveConfig(cfg) {
      try {
        global.localStorage?.setItem(STORAGE_KEY, JSON.stringify(cfg));
      } catch {}
    },

    /**
     * Manual Start/Stop Web Audio FFT voice recorder (never cuts off mid-sentence!).
     * Returns a controller `{ stop(), cancel(), done }` where `stop()` finishes and resolves
     * `{ vector, durationMs, speechFrames }`, and `done` resolves on manual stop or safety cap.
     * Supports optional `autoStopAfterSpeechMs` (VAD) for hands-free Lock Screen verification.
     */
    async startVoiceRecorder({ onFrame = null, maxDurationMs = 15000, autoStopAfterSpeechMs = 0 } = {}) {
      if (!global.navigator?.mediaDevices?.getUserMedia) {
        throw new Error('Microphone API unavailable in this browser.');
      }
      const stream = await global.navigator.mediaDevices.getUserMedia({ audio: true });
      const AC = global.AudioContext || global.webkitAudioContext;
      const ctx = new AC();
      if (ctx.state === 'suspended') {
        await ctx.resume();
      }
      const src = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      analyser.smoothingTimeConstant = 0.72;
      src.connect(analyser);

      const bins = new Uint8Array(analyser.frequencyBinCount);
      const allBands = new Array(16).fill(0);
      const speechBands = new Array(16).fill(0);
      let allFrames = 0;
      let speechFrames = 0;
      let lastSpeechAt = 0;
      let finished = false;
      let rafId = 0;
      const start = performance.now();

      let resolveDone;
      const done = new Promise(res => { resolveDone = res; });

      const cleanup = () => {
        if (rafId) cancelAnimationFrame(rafId);
        stream.getTracks().forEach(t => t.stop());
        try { ctx.close(); } catch {}
      };

      const finish = (cancelled = false) => {
        if (finished) return null;
        finished = true;
        cleanup();
        if (cancelled) {
          resolveDone({ cancelled: true, vector: null, durationMs: performance.now() - start, speechFrames });
          return null;
        }
        const useSpeech = speechFrames >= 4;
        const srcBands = useSpeech ? speechBands : allBands;
        const denom = Math.max(1, useSpeech ? speechFrames : allFrames);
        const vector = normalizeVec(srcBands.map(v => v / denom));
        const result = {
          cancelled: false,
          vector,
          durationMs: Math.round(performance.now() - start),
          speechFrames
        };
        resolveDone(result);
        return result;
      };

      const step = () => {
        if (finished) return;
        analyser.getByteFrequencyData(bins);
        const now = performance.now();
        const elapsedMs = now - start;
        const stepSize = Math.floor(bins.length / 16);
        const frameBands = new Array(16);
        let energy = 0;
        for (let b = 0; b < 16; b++) {
          let sum = 0;
          for (let k = 0; k < stepSize; k++) sum += bins[b * stepSize + k];
          const avg = sum / stepSize;
          frameBands[b] = avg;
          allBands[b] += avg;
          energy += avg;
        }
        allFrames++;
        const level = Math.min(1, energy / (16 * 95));
        // Voice activity threshold so leading/trailing silence does not dilute voiceprint
        const isSpeaking = level >= 0.08;
        if (isSpeaking) {
          for (let b = 0; b < 16; b++) speechBands[b] += frameBands[b];
          speechFrames++;
          lastSpeechAt = now;
        }

        if (typeof onFrame === 'function') {
          onFrame({
            level,
            bandLevels: frameBands.map(v => Math.min(1, v / 150)),
            elapsedMs,
            speechFrames,
            isSpeaking
          });
        }

        // Optional VAD auto-stop ONLY after user has started speaking AND paused
        if (autoStopAfterSpeechMs > 0 && speechFrames >= 8 && lastSpeechAt > 0 && (now - lastSpeechAt) >= autoStopAfterSpeechMs) {
          finish(false);
          return;
        }
        if (elapsedMs >= maxDurationMs) {
          finish(false);
          return;
        }
        rafId = requestAnimationFrame(step);
      };
      rafId = requestAnimationFrame(step);

      return {
        stop: () => finish(false),
        cancel: () => finish(true),
        done
      };
    },

    /** Convenience VAD-enabled voice capture (waits for speech + pause, never cuts off early). */
    async captureVoiceSample(maxDurationMs = 10000, onLevel = null) {
      const rec = await this.startVoiceRecorder({
        maxDurationMs,
        autoStopAfterSpeechMs: 950,
        onFrame: typeof onLevel === 'function' ? f => onLevel(f.level, f) : null
      });
      const res = await rec.done;
      return res?.vector || [];
    },

    makeDemoVoiceSample(variant = 0) {
      const base = [0.42, 0.68, 0.91, 0.85, 0.64, 0.51, 0.39, 0.32, 0.27, 0.21, 0.17, 0.14, 0.11, 0.08, 0.06, 0.05];
      return normalizeVec(base.map((v, i) => v + ((i % 3 === variant % 3) ? 0.025 : -0.01)));
    },

    makeDemoFaceVector(isOwner = true) {
      const vec = [];
      for (let y = 0; y < 8; y++) {
        for (let x = 0; x < 8; x++) {
          const dx = x - 3.5, dy = y - 3.5;
          const dist = Math.sqrt(dx * dx + dy * dy);
          vec.push(isOwner ? Math.max(0.05, 1.0 - dist * 0.22) : ((x + y) % 2 === 0 ? 0.05 : 0.95) * (y < 4 ? 0.15 : 1.0));
        }
      }
      return normalizeVec(vec);
    },

    async startCamera(videoEl) {
      this.stopCamera();
      if (!global.navigator?.mediaDevices?.getUserMedia) {
        throw new Error('Webcam API unavailable in this browser.');
      }
      const stream = await global.navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user', width: { ideal: 480 }, height: { ideal: 360 } },
        audio: false
      });
      this._camStream = stream;
      if (videoEl) {
        videoEl.srcObject = stream;
        await videoEl.play().catch(() => {});
      }
      return stream;
    },

    stopCamera(videoEl = null) {
      if (this._camStream) {
        this._camStream.getTracks().forEach(t => t.stop());
        this._camStream = null;
      }
      if (videoEl) videoEl.srcObject = null;
    },

    /** Extract a local 8x8 centered face luminance/contrast vector from a live <video> element. */
    captureFaceVector(videoEl) {
      if (!videoEl || videoEl.videoWidth < 16 || videoEl.videoHeight < 16) return null;
      const cv = document.createElement('canvas');
      cv.width = 8; cv.height = 8;
      const ctx = cv.getContext('2d', { willReadFrequently: true });
      const vw = videoEl.videoWidth, vh = videoEl.videoHeight;
      const side = Math.min(vw, vh) * 0.62;
      const sx = (vw - side) / 2, sy = (vh - side) / 2;
      ctx.drawImage(videoEl, sx, sy, side, side, 0, 0, 8, 8);
      const data = ctx.getImageData(0, 0, 8, 8).data;
      const lum = [];
      let mean = 0;
      for (let i = 0; i < data.length; i += 4) {
        const g = (0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]) / 255;
        lum.push(g);
        mean += g;
      }
      mean /= lum.length;
      // Zero-mean illumination compensation + slight DC floor so flat lighting still works stably
      const centered = lum.map(v => (v - mean) + 0.35);
      return normalizeVec(centered);
    },

    verifyVoice(sample, enrolled, threshold = 0.78) {
      if (!sample?.length || !enrolled?.length) return { ok: false, score: 0 };
      const score = cosineSim(sample, enrolled);
      return { ok: score >= threshold, score: Number(score.toFixed(3)) };
    },

    verifyFace(sample, enrolled, threshold = 0.80) {
      if (!sample?.length || !enrolled?.length) return { ok: false, score: 0 };
      const score = cosineSim(sample, enrolled);
      return { ok: score >= threshold, score: Number(score.toFixed(3)) };
    }
  };

  /* ---- Lock-Screen Security Guardrail ---- */
  function isPromptAllowedWhileLocked(prompt) {
    const low = ` ${String(prompt || '').trim().toLowerCase()} `;
    if (!low.trim()) return true;
    // Allow explicit voice-activated biometric unlock commands ("Hey Axis, open face scanner" / "voice unlock")
    if (/(face\s*scan|face\s*unlock|scan\s*(my\s*)?face|voice\s*(auth|unlock)|unlock\s*(with|by)?\s*(face|voice)|^\s*unlock\s*$)/.test(low)) {
      return true;
    }
    const blocked = ['open ', 'launch ', 'run ', 'delete ', 'remove ', 'rm ', 'terminal', 'konsole', 'files', 'folder', 'password', 'passcode', 'api key', 'settings', 'install', 'exe', 'apk', 'rollback'];
    if (blocked.some(k => low.includes(k))) return false;
    const safe = ['time', 'date', 'battery', 'power', 'status', 'security', 'log', 'attempt', 'intruder', 'lock', 'sleep', 'shutdown', 'reboot', 'switch os', 'face', 'voice', 'scan', 'unlock', 'verify', 'who are you', 'help'];
    return safe.some(k => low.includes(k));
  }

  /* ---- Axis Vision (Multimodal Gemini Vision + Desktop/Display/Webcam Snapshot) ---- */
  const AxisVision = {
    _displayStream: null,
    _displayVideo: null,
    lastSnapshot: null,

    hasLiveDisplay() {
      return Boolean(this._displayStream && this._displayStream.active);
    },

    async startLiveDisplay() {
      this.stopLiveDisplay();
      if (!global.navigator?.mediaDevices?.getDisplayMedia) {
        throw new Error('Display capture API unavailable in this browser.');
      }
      const stream = await global.navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 5 }, audio: false });
      const vid = document.createElement('video');
      vid.muted = true;
      vid.playsInline = true;
      vid.srcObject = stream;
      await vid.play().catch(() => {});
      this._displayStream = stream;
      this._displayVideo = vid;
      stream.getVideoTracks()[0]?.addEventListener('ended', () => this.stopLiveDisplay());
      return true;
    },

    stopLiveDisplay() {
      if (this._displayStream) {
        this._displayStream.getTracks().forEach(t => t.stop());
        this._displayStream = null;
      }
      if (this._displayVideo) {
        this._displayVideo.srcObject = null;
        this._displayVideo = null;
      }
    },

    describeDesktopScene(stateObj = {}) {
      const wins = Array.from(document.querySelectorAll('.os-win')).filter(w => !w.classList.contains('minimized')).map(w => {
        const title = w.querySelector('.win-title')?.textContent?.trim() || w.dataset.id || 'Window';
        const crumb = w.querySelector('.win-crumb')?.textContent?.trim() || '';
        const focused = w.classList.contains('focused');
        return { id: w.dataset.id, title, crumb, focused, rect: w.getBoundingClientRect() };
      });
      const icons = Array.from(document.querySelectorAll('#desktopIcons .desk-icon span')).map(el => el.textContent.trim());
      const termLines = Array.from(document.querySelectorAll('#tOut > div')).slice(-4).map(el => el.textContent.trim()).filter(Boolean);
      const clock = document.getElementById('islandClock')?.textContent?.trim() || '';
      const winList = wins.length ? wins.map(w => `${w.title}${w.crumb ? ' (' + w.crumb + ')' : ''}${w.focused ? ' [focused]' : ''}`).join(', ') : 'clean desktop (no open windows)';
      return {
        wins,
        icons,
        termLines,
        clock,
        mode: stateObj.mode || 'desktop',
        summary: `Mode: ${(stateObj.mode || 'desktop').toUpperCase()} | Open windows: ${winList} | Desktop items (${icons.length}): ${icons.join(', ') || 'none'} | Clock: ${clock}${termLines.length ? ' | Recent Konsole: ' + termLines.slice(-2).join(' ; ') : ''}`
      };
    },

    captureDesktopSnapshot(stateObj = {}) {
      const scene = this.describeDesktopScene(stateObj);
      const cv = document.createElement('canvas');
      cv.width = 640;
      cv.height = 360;
      const ctx = cv.getContext('2d');

      if (this._displayVideo && this._displayVideo.videoWidth >= 32 && this.hasLiveDisplay()) {
        ctx.drawImage(this._displayVideo, 0, 0, cv.width, cv.height);
        const dataUrl = cv.toDataURL('image/jpeg', 0.76);
        this.lastSnapshot = {
          dataUrl,
          base64: dataUrl.split(',')[1] || '',
          mimeType: 'image/jpeg',
          source: 'live-display',
          summary: `Live OS Display Capture · ${scene.summary}`,
          scene,
          ts: new Date().toTimeString().slice(0, 8)
        };
        return this.lastSnapshot;
      }

      // Render high-contrast live visual map of current VortexOS Desktop for Gemini Vision & thumbnail
      const grad = ctx.createLinearGradient(0, 0, cv.width, cv.height);
      grad.addColorStop(0, '#090D18');
      grad.addColorStop(0.55, '#131D38');
      grad.addColorStop(1, '#080C14');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, cv.width, cv.height);

      const wpImg = document.getElementById('desktopWp');
      if (wpImg && wpImg.complete && wpImg.naturalWidth > 0) {
        try {
          ctx.save();
          ctx.globalAlpha = 0.65;
          ctx.drawImage(wpImg, 0, 0, cv.width, cv.height);
          ctx.restore();
        } catch {}
      }

      const vw = Math.max(window.innerWidth, 1);
      const vh = Math.max(window.innerHeight, 1);
      const sx = cv.width / vw;
      const sy = cv.height / vh;

      // Top HUD pills
      ctx.fillStyle = 'rgba(13,17,28,0.88)';
      ctx.fillRect(10, 8, 128, 18);
      ctx.fillRect(240, 8, 160, 18);
      ctx.fillRect(496, 8, 134, 18);
      ctx.fillStyle = '#E2E8F8';
      ctx.font = 'bold 9px sans-serif';
      ctx.fillText(`VortexOS · ${scene.clock}`, 268, 20);

      // Desktop icons
      scene.icons.slice(0, 12).forEach((name, idx) => {
        const ix = 14;
        const iy = 38 + idx * 36;
        ctx.fillStyle = 'rgba(94,139,255,0.28)';
        ctx.fillRect(ix, iy, 22, 20);
        ctx.fillStyle = '#F5F6FA';
        ctx.font = '8px monospace';
        ctx.fillText(name.slice(0, 14), ix, iy + 30);
      });

      // Open windows at real proportional coordinates
      scene.wins.forEach(w => {
        const rx = Math.max(4, w.rect.left * sx);
        const ry = Math.max(28, w.rect.top * sy);
        const rw = Math.max(80, w.rect.width * sx);
        const rh = Math.max(50, w.rect.height * sy);
        ctx.fillStyle = w.focused ? 'rgba(15,20,34,0.95)' : 'rgba(12,16,26,0.85)';
        ctx.fillRect(rx, ry, rw, rh);
        ctx.strokeStyle = w.focused ? '#5E8BFF' : 'rgba(255,255,255,0.22)';
        ctx.lineWidth = w.focused ? 1.5 : 1;
        ctx.strokeRect(rx, ry, rw, rh);
        ctx.fillStyle = 'rgba(255,255,255,0.08)';
        ctx.fillRect(rx, ry, rw, 16);
        ctx.fillStyle = '#F5F6FA';
        ctx.font = 'bold 9px sans-serif';
        ctx.fillText(`${w.title}${w.crumb ? ' — ' + w.crumb : ''}`.slice(0, 44), rx + 6, ry + 11);
        if (w.id === 'terminal' && scene.termLines.length) {
          ctx.fillStyle = '#6EE7B7';
          ctx.font = '8px monospace';
          scene.termLines.slice(-4).forEach((ln, li) => {
            ctx.fillText(ln.slice(0, 52), rx + 8, ry + 30 + li * 12);
          });
        }
      });

      // Bottom Spine dock
      ctx.fillStyle = 'rgba(15,19,32,0.9)';
      ctx.fillRect(190, 326, 260, 26);

      const dataUrl = cv.toDataURL('image/jpeg', 0.78);
      this.lastSnapshot = {
        dataUrl,
        base64: dataUrl.split(',')[1] || '',
        mimeType: 'image/jpeg',
        source: 'desktop-canvas',
        summary: scene.summary,
        scene,
        ts: new Date().toTimeString().slice(0, 8)
      };
      return this.lastSnapshot;
    }
  };

  /* ---- Axis Hands (Keyboard & Mouse Automation Engine with Safety Guardrails) ---- */
  const AxisHands = {
    running: false,
    _abortFlag: false,

    stop() {
      this._abortFlag = true;
      this.running = false;
      const cur = document.getElementById('axisCursor');
      if (cur) cur.classList.remove('active', 'clicking');
    },

    _sleep(ms) {
      return new Promise(res => setTimeout(res, ms));
    },

    _ripple(x, y) {
      const r = document.getElementById('axisClickRipple');
      if (!r) return;
      r.style.left = x + 'px';
      r.style.top = y + 'px';
      r.classList.remove('pop');
      void r.offsetWidth;
      r.classList.add('pop');
    },

    _resolveTarget(target) {
      if (!target) return null;
      if (typeof target === 'string') return document.querySelector(target);
      if (target instanceof Element) return target;
      return null;
    },

    async moveTo(targetOrXY, label = 'Axis Hands') {
      if (this._abortFlag) return null;
      const cur = document.getElementById('axisCursor');
      const lbl = document.getElementById('axisCursorLbl');
      let x = window.innerWidth * 0.5, y = window.innerHeight * 0.5;
      const el = this._resolveTarget(targetOrXY);
      if (el) {
        const rect = el.getBoundingClientRect();
        x = Math.max(12, Math.min(window.innerWidth - 20, rect.left + rect.width * 0.5));
        y = Math.max(12, Math.min(window.innerHeight - 20, rect.top + rect.height * 0.5));
      } else if (targetOrXY && typeof targetOrXY.x === 'number' && typeof targetOrXY.y === 'number') {
        x = targetOrXY.x; y = targetOrXY.y;
      }
      if (cur) {
        cur.style.left = x + 'px';
        cur.style.top = y + 'px';
        if (lbl) lbl.textContent = label;
        cur.classList.add('active');
      }
      await this._sleep(420);
      return { el, x, y };
    },

    async click(targetOrXY, host, label = 'Click') {
      const pos = await this.moveTo(targetOrXY, label);
      if (!pos || this._abortFlag) return false;
      const cur = document.getElementById('axisCursor');
      cur?.classList.add('clicking');
      this._ripple(pos.x, pos.y);
      host?.audio?.snap();
      await this._sleep(110);
      cur?.classList.remove('clicking');
      if (pos.el) {
        if (typeof pos.el.focus === 'function') pos.el.focus();
        pos.el.click();
        return true;
      }
      return false;
    },

    async typeInto(selector, text, host, { submit = false, clear = false, speedMs = 34 } = {}) {
      if (this._abortFlag) return false;
      if (/\b(rm\s+-[a-z]*r[a-z]*f|mkfs|dd\s+if=|shutdown|poweroff)\b/i.test(text)) {
        host?.notify?.('Axis Hands Safety Guard', `Blocked potentially destructive command: ${text}`);
        return false;
      }
      const pos = await this.moveTo(selector, 'Typing...');
      if (!pos?.el || this._abortFlag) return false;
      const input = pos.el;
      this._ripple(pos.x, pos.y);
      input.focus();
      if (clear) input.value = '';
      for (const ch of String(text || '')) {
        if (this._abortFlag) return false;
        input.value = (input.value || '') + ch;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        await this._sleep(speedMs);
      }
      if (submit && !this._abortFlag) {
        await this._sleep(120);
        input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true, cancelable: true }));
        host?.audio?.snap();
      }
      return true;
    },

    async pressKey(combo, host) {
      if (this._abortFlag) return false;
      const c = String(combo || '').toLowerCase().trim();
      const cur = document.getElementById('axisCursor');
      const lbl = document.getElementById('axisCursorLbl');
      if (cur) {
        if (lbl) lbl.textContent = `Key: ${combo}`;
        cur.classList.add('active');
      }
      host?.audio?.tick();
      if (c === 'ctrl+k' || c === 'meta+k') {
        global.toggleCmdPalette?.(true);
      } else if (c === 'f3') {
        global.toggleMissionControl?.(true);
      } else if (c === 'escape' || c === 'esc') {
        window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      } else if (c === 'enter' || c === 'return') {
        const ae = document.activeElement;
        if (ae) ae.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true, cancelable: true }));
      }
      await this._sleep(260);
      return true;
    },

    async executePlan(actions, host, { locked = false, handsEnabled = true, mode = 'desktop' } = {}) {
      if (!Array.isArray(actions) || !actions.length) return { ok: true, executed: 0 };
      if (locked) {
        host?.notify?.('Axis Hands Blocked', 'Keyboard & mouse control is disabled on the Lock Screen.');
        return { ok: false, executed: 0, reason: 'locked' };
      }
      if (mode !== 'desktop' && mode !== 'normal') {
        host?.notify?.('Axis Hands Paused', 'Hands automation only runs in Desktop Mode.');
        return { ok: false, executed: 0, reason: 'mode_restricted' };
      }
      if (!handsEnabled) {
        host?.notify?.('Axis Hands Off', 'Enable Axis Hands in Settings -> Axis AI -> Vision, Hands & Voice.');
        return { ok: false, executed: 0, reason: 'disabled' };
      }
      this._abortFlag = false;
      this.running = true;
      let executed = 0;
      try {
        for (const act of actions.slice(0, 8)) {
          if (this._abortFlag) break;
          const t = String(act.type || '').toLowerCase();
          if (t === 'open_app' && act.app) {
            const spineBtn = document.querySelector(`.spine-item[data-id="${act.app}"]`);
            if (spineBtn) await this.click(spineBtn, host, `Open ${act.app}`);
            else host?.openApp?.(act.app, act.tab);
            await this._sleep(240);
            executed++;
          } else if (t === 'move') {
            await this.moveTo(act.selector || { x: act.x, y: act.y }, act.label || 'Move');
            executed++;
          } else if (t === 'click' || t === 'double_click') {
            await this.click(act.selector || { x: act.x, y: act.y }, host, act.label || 'Click');
            if (t === 'double_click' && act.selector) {
              document.querySelector(act.selector)?.dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
            }
            await this._sleep(200);
            executed++;
          } else if (t === 'type') {
            const targetSel = (act.selector === '#termIn' ? '#tIn' : (act.selector === '#cmdIn' ? '#cmdInput' : act.selector)) || '#tIn';
            if (!document.querySelector(targetSel) && targetSel === '#tIn') {
              host?.openApp?.('terminal');
              await this._sleep(260);
            }
            await this.typeInto(targetSel, act.text || '', host, { submit: Boolean(act.submit), clear: Boolean(act.clear) });
            executed++;
          } else if (t === 'key') {
            await this.pressKey(act.combo || 'Enter', host);
            executed++;
          }
        }
      } finally {
        this.running = false;
        setTimeout(() => {
          if (!this.running) document.getElementById('axisCursor')?.classList.remove('active', 'clicking');
        }, 1200);
      }
      return { ok: !this._abortFlag, executed };
    }
  };

  /* ---- Axis Voice (Real-Time Zero-Shot Cloned Sheldon Voice via Kyutai Pocket TTS Daemon + Studio Fallback) ---- */
  const AxisVoice = {
    _audioEl: null,
    daemonHealth: { ok: false, engine: 'studio-sample', checked: false },

    stop() {
      if (this._audioEl) {
        try { this._audioEl.pause(); this._audioEl.currentTime = 0; } catch {}
        this._audioEl = null;
      }
      try { global.speechSynthesis?.cancel(); } catch {}
    },

    async checkDaemon(serverUrl = 'http://127.0.0.1:8787') {
      const base = String(serverUrl || 'http://127.0.0.1:8787').replace(/\/$/, '');
      try {
        const ctrl = new AbortController();
        const t = setTimeout(() => ctrl.abort(), 1400);
        const res = await fetch(`${base}/health`, { signal: ctrl.signal });
        clearTimeout(t);
        if (res.ok) {
          const data = await res.json();
          this.daemonHealth = { ...data, ok: Boolean(data.ok), checked: true };
          return this.daemonHealth;
        }
      } catch {}
      this.daemonHealth = {
        ok: false,
        engine: 'sheldon-sample+webspeech',
        voice_name: 'Sheldon (Quirky, Clever, Enthusiastic)',
        checked: true,
        note: 'Start local vortex-axis-voice daemon (127.0.0.1:8787) for live neural Pocket TTS cloning; using Sheldon studio clips + Web Speech fallback.'
      };
      return this.daemonHealth;
    },

    playSheldonClip(kind = 'hello') {
      this.stop();
      const map = {
        hello: 'assets/voices/axis-sheldon-hello.mp3',
        idea: 'assets/voices/axis-sheldon-idea.mp3',
        ready: 'assets/voices/axis-sheldon-ready.mp3',
        sample: 'assets/voices/axis-sheldon-sample.mp3'
      };
      const a = new Audio(map[kind] || map.hello);
      a.volume = 0.94;
      this._audioEl = a;
      return a.play().catch(() => {});
    },

    async speak(text, cfg = {}, opts = {}) {
      if (cfg.voiceCloningEnabled === false) return { ok: false, engine: 'muted' };
      const clean = String(text || '').replace(/[^\S\r\n]+/g, ' ').replace(/[⚠✓→]/g, '').trim();
      if (!clean) return { ok: false, engine: 'empty' };
      this.stop();

      // 1. Try real-time neural voice cloning daemon (vortex-axis-voice -> Kyutai Pocket TTS / NeuTTS-Air)
      const base = String(cfg.voiceServerUrl || 'http://127.0.0.1:8787').replace(/\/$/, '');
      if (this.daemonHealth.ok || opts.forceDaemonCheck) {
        try {
          const ctrl = new AbortController();
          const timer = setTimeout(() => ctrl.abort(), 8000);
          const res = await fetch(`${base}/speak`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: clean, play: false }),
            signal: ctrl.signal
          });
          clearTimeout(timer);
          if (res.ok) {
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = new Audio(url);
            a.volume = 0.95;
            a.onended = () => URL.revokeObjectURL(url);
            this._audioEl = a;
            await a.play().catch(() => {});
            const eng = res.headers.get('X-Axis-Voice-Engine') || 'pocket-tts';
            this.daemonHealth = { ok: true, engine: eng, checked: true };
            return { ok: true, engine: eng };
          }
        } catch {}
      }

      // 2. Authentic Sheldon studio clip for greetings / wake acknowledgements when offline
      if (opts.clipHint) {
        await this.playSheldonClip(opts.clipHint);
        return { ok: true, engine: 'sheldon-studio-clip' };
      }

      // 3. Browser SpeechSynthesis fallback tuned to Sheldon's crisp, upbeat cadence
      if (global.speechSynthesis && typeof SpeechSynthesisUtterance === 'function') {
        try {
          const u = new SpeechSynthesisUtterance(clean);
          const voices = global.speechSynthesis.getVoices() || [];
          const pick = voices.find(v => /en-US/i.test(v.lang) && /(Guy|David|Mark|Google US English|Natural)/i.test(v.name))
            || voices.find(v => /en/i.test(v.lang));
          if (pick) u.voice = pick;
          u.rate = 1.07;
          u.pitch = 1.12;
          u.volume = 0.94;
          global.speechSynthesis.speak(u);
          return { ok: true, engine: 'webspeech-fallback' };
        } catch {}
      }
      return { ok: false, engine: 'unavailable' };
    }
  };

  function parseActionPlanFromReply(rawReply) {
    const str = String(rawReply || '').trim();
    const m = str.match(/\[ACTIONS:\s*(\[[\s\S]*?\])\s*\]/);
    if (!m) return { text: str, actions: [] };
    const cleanText = (str.slice(0, m.index) + str.slice(m.index + m[0].length)).trim();
    try {
      const parsed = JSON.parse(m[1]);
      if (Array.isArray(parsed)) {
        return { text: cleanText || 'Executing your desktop action now.', actions: parsed.filter(a => a && a.type) };
      }
    } catch {}
    return { text: cleanText || str, actions: [] };
  }

  /* ---- Pluggable Brain Adapter + Built-In Google AI Studio (Gemini API + Multimodal Vision + Hands) ---- */
  const AxisBrain = {
    _provider: null,
    _geminiKey: '',
    _geminiModel: DEFAULT_GEMINI_MODEL,
    FREE_TIER_MODELS,
    DEFAULT_GEMINI_MODEL,

    setProvider(fn) { this._provider = typeof fn === 'function' ? fn : null; },
    setGeminiConfig({ apiKey, model } = {}) {
      if (typeof apiKey === 'string') this._geminiKey = apiKey.trim();
      if (typeof model === 'string' && model.trim()) this._geminiModel = model.trim();
    },
    getGeminiModel() { return this._geminiModel || DEFAULT_GEMINI_MODEL; },
    hasGeminiKey() { return Boolean(this._geminiKey); },
    hasCustomProvider() { return Boolean(this._provider || this._geminiKey); },

    async fetchGeminiModels(apiKey) {
      const key = String(apiKey || this._geminiKey || '').trim();
      if (!key) {
        return { ok: false, models: FREE_TIER_MODELS.slice(), message: 'Paste your Google AI Studio API key first.' };
      }
      try {
        const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models?key=${encodeURIComponent(key)}`);
        if (!res.ok) {
          return { ok: false, models: FREE_TIER_MODELS.slice(), message: `Google AI Studio returned HTTP ${res.status} — double-check your API key.` };
        }
        const data = await res.json();
        const found = [];
        for (const item of (data.models || [])) {
          if (!Array.isArray(item.supportedGenerationMethods) || !item.supportedGenerationMethods.includes('generateContent')) continue;
          const id = String(item.name || '').replace(/^models\//, '');
          if (!id.startsWith('gemini-')) continue;
          const low = id.toLowerCase();
          let note = 'Gemini API model';
          if (low.includes('flash-lite')) note = 'Best Free Tier speed & daily quota for voice assistant';
          else if (low.includes('flash')) note = 'Fast multimodal Free Tier Flash model';
          found.push({ id, label: item.displayName || id, note });
        }
        found.sort((a, b) => {
          const rank = id => {
            const l = id.toLowerCase();
            if (l.includes('flash-lite') && !l.includes('preview') && !l.includes('exp')) return 0;
            if (l.includes('flash-lite')) return 1;
            if (l.includes('flash') && !l.includes('preview') && !l.includes('exp')) return 2;
            if (l.includes('flash')) return 3;
            return 4;
          };
          const d = rank(a.id) - rank(b.id);
          return d !== 0 ? d : a.id.localeCompare(b.id);
        });
        if (!found.length) {
          return { ok: true, models: FREE_TIER_MODELS.slice(), message: 'Key verified; using default free-tier Flash-Lite & Flash models.' };
        }
        return { ok: true, models: found.slice(0, 12), message: `Key verified — loaded ${found.length} live Gemini models.` };
      } catch (err) {
        return { ok: false, models: FREE_TIER_MODELS.slice(), message: `Could not reach Google AI Studio (${err.message || 'offline'}); defaults kept.` };
      }
    },

    async callGemini(prompt, ctx = {}) {
      if (!this._geminiKey) return null;
      const locked = Boolean(ctx.locked);
      const handsAllowed = Boolean(ctx.handsEnabled) && !locked && (ctx.state?.mode || 'desktop') === 'desktop';
      let sysPrompt = locked
        ? 'You are Axis, the VortexOS 2.0 Lock Screen Security Sentinel. The workstation is locked. Never leak private files, passwords, or execute apps. Keep replies under 2 concise tactical sentences.'
        : 'You are Axis, the witty, clever, enthusiastic tactical engineer AI companion for VortexOS 2.0 (a Linux gaming OS running Windows/Proton, Native Linux, and Waydroid Android). Keep replies sharp, lively, and under 2 concise sentences unless asked for detail.';
      if (handsAllowed) {
        sysPrompt += ' You have desktop Hands (mouse & keyboard). If the user asks you to open an app, click, search Spotlight, or run a terminal command, append a JSON block at the end: [ACTIONS: [{"type":"open_app","app":"terminal"},{"type":"type","selector":"#tIn","text":"neofetch","submit":true}]] (valid types: open_app, click, type, key, move; terminal input is #tIn, spotlight input is #cmdInput). Never issue destructive commands.';
      }
      const model = encodeURIComponent(this._geminiModel || DEFAULT_GEMINI_MODEL);
      const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(this._geminiKey)}`;
      const userParts = [{ text: ctx.sceneSummary && !locked ? `[Desktop Scene Context: ${ctx.sceneSummary}]\nUser: ${prompt}` : prompt }];
      if (ctx.visionImageB64 && !locked) {
        userParts.push({ inline_data: { mime_type: ctx.visionMime || 'image/jpeg', data: ctx.visionImageB64 } });
      }
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          system_instruction: { parts: [{ text: sysPrompt }] },
          contents: [{ role: 'user', parts: userParts }],
          generationConfig: { temperature: 0.4, maxOutputTokens: 260 }
        })
      });
      if (res.status === 429) {
        return { error: 'rate_limited_429' };
      }
      if (!res.ok) {
        return { error: `http_${res.status}` };
      }
      const data = await res.json();
      const parts = data?.candidates?.[0]?.content?.parts || [];
      const text = parts.map(p => p.text || '').join('').trim();
      return text ? { text } : { error: 'empty_response' };
    },

    async ask(prompt, ctx = {}) {
      const locked = Boolean(ctx.locked);
      if (locked && !ctx.ownerVerified && !isPromptAllowedWhileLocked(prompt)) {
        return {
          reply: 'Security Hold: Workstation is locked. Verify with your enrolled Voice, Face Scanner, or Passcode before opening apps or accessing files.',
          selector: '#lockPass',
          callout: 'Lock Screen Security Gate',
          securityAlert: true
        };
      }
      if (this._provider) {
        const out = await this._provider(prompt, ctx);
        return {
          reply: String(out?.reply || 'Standing by.'),
          selector: locked ? null : (out?.selector || null),
          callout: out?.callout || (locked ? 'Lock Screen Guard' : 'Axis Guide'),
          beforeGuide: (!locked && typeof out?.beforeGuide === 'function') ? out.beforeGuide : null,
          actions: locked ? [] : (out?.actions || [])
        };
      }

      let snap = null;
      if (!locked && ctx.visionEnabled) {
        snap = AxisVision.captureDesktopSnapshot(ctx.state || {});
      }
      const enrichedCtx = {
        ...ctx,
        visionImageB64: snap?.base64 || '',
        visionMime: snap?.mimeType || 'image/jpeg',
        sceneSummary: snap?.summary || ''
      };

      const localGuide = defaultSpatialGuide(prompt, enrichedCtx);
      if (this._geminiKey) {
        try {
          const gem = await this.callGemini(prompt, enrichedCtx);
          if (gem?.text) {
            const parsed = parseActionPlanFromReply(gem.text);
            const actions = locked ? [] : (parsed.actions.length ? parsed.actions : (localGuide.actions || []));
            return {
              reply: parsed.text,
              selector: locked ? null : localGuide.selector,
              callout: locked
                ? `Gemini (${this._geminiModel}) · Guard`
                : (snap ? `Gemini Vision (${this._geminiModel})${actions.length ? ' + Hands' : ''}` : (localGuide.callout || `Gemini (${this._geminiModel})`)),
              beforeGuide: locked ? null : localGuide.beforeGuide,
              actions,
              usedVision: Boolean(snap)
            };
          }
          if (gem?.error === 'rate_limited_429') {
            localGuide.reply = `(Google AI Studio Free Tier 429 limit — local fallback) ${localGuide.reply}`;
          }
        } catch {}
      }
      return { ...localGuide, usedVision: Boolean(snap && localGuide.usedVision) };
    }
  };

  function defaultSpatialGuide(prompt, ctx) {
    const low = prompt.toLowerCase();
    if (ctx.locked) {
      if (/(face|scan)/.test(low)) {
        return {
          reply: 'Voice command verified — launching the hidden Face Scanner overlay on the Lock Screen.',
          beforeGuide: () => ctx.openFaceScanner?.(),
          selector: null,
          callout: 'Voice-Activated Face Scanner'
        };
      }
      if (/(voice\s*(auth|unlock)|verify\s*(my\s*)?voice|unlock)/.test(low)) {
        return {
          reply: 'Voice command verified — running Owner Voiceprint verification now.',
          beforeGuide: () => ctx.triggerVoiceUnlock?.(),
          selector: null,
          callout: 'Voice-Activated Auth'
        };
      }
      if (/(security|log|attempt|intruder|status)/.test(low)) {
        const count = ctx.securityFailed || 0;
        return {
          reply: count > 0
            ? `Lock Screen Sentinel active — ${count} failed unlock attempt(s) logged and blocked.`
            : 'Lock Screen Sentinel active in stealth mode. Zero unauthorized attempts detected.',
          selector: null,
          callout: 'Lock Screen Sentinel'
        };
      }
      if (/(time|date)/.test(low)) {
        return {
          reply: `System clock reads ${new Date().toTimeString().slice(0, 5)} — workstation remains locked.`,
          selector: '#lockTime',
          callout: 'Lock Screen Clock'
        };
      }
      return {
        reply: 'Lock Screen Sentinel standing by. Say "Axis, face scan", "Axis, voice unlock", or enter your passcode.',
        selector: '#lockPass',
        callout: 'Owner Verification'
      };
    }

    if (/(what.*see|look at.*screen|on my screen|see.*screen|describe.*screen|vision|read.*screen|inspect.*screen)/.test(low)) {
      const desc = ctx.sceneSummary || AxisVision.describeDesktopScene(ctx.state || {}).summary;
      return {
        reply: `Vision snapshot captured! Here is what I see right now: ${desc}.`,
        selector: '#vortexIsland',
        callout: 'Axis Vision Snapshot',
        usedVision: true,
        clipHint: 'idea'
      };
    }
    const folderMatch = prompt.match(/(?:create|make)\s+(?:a\s+)?folder\s+(?:called\s+|named\s+)?([A-Za-z0-9._-]+)/i);
    if (folderMatch) {
      const folderName = folderMatch[1];
      return {
        reply: `On it! Using my keyboard & mouse hands to open Konsole and create ~/Desktop/${folderName} for you.`,
        callout: `Axis Hands · mkdir ${folderName}`,
        actions: [
          { type: 'open_app', app: 'terminal' },
          { type: 'type', selector: '#tIn', text: `mkdir -p ~/Desktop/${folderName} && ls ~/Desktop`, submit: true }
        ]
      };
    }
    const termCmdMatch = prompt.match(/(?:run|type|execute)\s+['"`]?([^'"`]+?)['"`]?\s+(?:in\s+)?(?:terminal|konsole)/i)
      || prompt.match(/(?:open\s+)?(?:terminal|konsole)\s+(?:and\s+)?(?:run|type|execute)\s+(.+)/i);
    if (termCmdMatch) {
      const cmd = termCmdMatch[1].trim();
      return {
        reply: `Taking control of the mouse & keyboard — opening Konsole and running "${cmd}" now.`,
        callout: `Axis Hands · ${cmd.slice(0, 22)}`,
        actions: [
          { type: 'open_app', app: 'terminal' },
          { type: 'type', selector: '#tIn', text: cmd, submit: true }
        ]
      };
    }
    const spotMatch = prompt.match(/(?:open\s+spotlight|spotlight|search\s+for)\s+(?:and\s+search\s+|for\s+)?(.+)/i);
    if (spotMatch) {
      const q = spotMatch[1].trim();
      return {
        reply: `Pressing Ctrl+K to open Vortex Spotlight and typing "${q}" for you.`,
        callout: `Axis Hands · Spotlight`,
        actions: [
          { type: 'key', combo: 'Ctrl+K' },
          { type: 'type', selector: '#cmdInput', text: q, submit: false }
        ]
      };
    }
    if (/(upscal|fsr|nis|pixel|resolution|fps|sharp)/.test(low)) {
      return {
        reply: 'Opening Displays & GPU. Right here is your open-source Vulkan Resolution Upscaler—works natively on Intel Iris Xe 80 EU.',
        beforeGuide: () => ctx.openApp('settings', 'display'),
        selector: '#spPane .seg-ctl',
        callout: 'Open Vulkan Upscaler (Intel/AMD/NVIDIA)'
      };
    }
    if (/(wallpaper|theme|accent|clock|zen|appearance|blur|custom)/.test(low)) {
      return {
        reply: 'Bringing up the Aether Customization Studio. Highlighting your wallpapers, shell presets, and live accent controls.',
        beforeGuide: () => ctx.openApp('settings', 'appearance'),
        selector: '#spPane .wp-grid',
        callout: '4K & Custom Wallpapers'
      };
    }
    if (/(exe|apk|appimage|drop|file|software|install|run)/.test(low)) {
      return {
        reply: 'No store download needed. Place any Windows .exe/.msi, Linux .AppImage, or Android .apk onto this highlighted zone to run directly.',
        beforeGuide: () => ctx.openApp('files'),
        selector: '#dropinZone',
        callout: 'Direct Drop & Run Zone'
      };
    }
    if (/(switch os|dual boot|dual-boot|windows|grub|boot)/.test(low)) {
      return {
        reply: 'Highlighting your GRUB startup OS picker and Switch OS controls. Single-boot installs auto-hide Switch OS automatically.',
        beforeGuide: () => ctx.openApp('settings', 'gaming'),
        selector: '#spPane .card-group',
        callout: 'Dual-Boot & GRUB Policy'
      };
    }
    if (/(audio|speaker|headphone|buds|bluetooth|earbud)/.test(low)) {
      return {
        reply: 'Expanding the Dynamic Hardware Island—your 1-click PipeWire audio outputs and Bluetooth toggles live right here.',
        beforeGuide: () => { const is = document.getElementById('vortexIsland'); if (is) is.classList.add('expanded'); },
        selector: '#islandAudioRow',
        callout: '1-Click Audio & Bluetooth'
      };
    }
    if (/(rollback|update|snapshot|bootc|pin)/.test(low)) {
      return {
        reply: 'Pointing to your immutable Fedora Atomic bootc deployments. Pin known-good snapshots or roll back cleanly here.',
        beforeGuide: () => ctx.openApp('settings', 'system'),
        selector: '#spPane .dep-card',
        callout: 'Atomic Rollback Snapshots'
      };
    }
    if (/(terminal|konsole|bash|command|ls|shell)/.test(low)) {
      return {
        reply: 'Pointing to Konsole on The Spine—55+ real Linux commands, pipes, and live Files sync are ready.',
        selector: '.spine-item[data-id="terminal"]',
        callout: 'Konsole Bash Shell'
      };
    }
    if (/(gaming|game|console|cover|play)/.test(low)) {
      return {
        reply: 'Right here on The Spine—one click launches 3D Cover-Flow Gaming Mode with Gamescope and per-game profiles.',
        selector: '.spine-mode-pod',
        callout: 'Enter Gaming Mode'
      };
    }
    if (/(y axis|x axis|z axis|invert|controller)/.test(low)) {
      return {
        reply: `Parsed "${prompt}" cleanly—no wake-word collision. Your controller and Waydroid input mapping sits right here.`,
        beforeGuide: () => ctx.openApp('settings', 'android'),
        selector: '#spPane .card-group',
        callout: 'Waydroid & Controller Mapping'
      };
    }
    return {
      reply: AxisBrain.hasGeminiKey()
        ? `Copy that: "${prompt}".`
        : `Copy that: "${prompt}". Configure your Google AI Studio free-tier API key in OOBE or Settings -> Axis AI for full Gemini intelligence.`,
      selector: '#vortexIsland',
      callout: 'Vortex Dynamic Island'
    };
  }

  /* ---- Crisp 24x24 Pixel-Art Tactical Visor Drone Renderer ---- */
  function drawPixelDrone(canvas, mood, frame, lookDx, lookDy, accentHex) {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, 24, 24);
    const px = (x, y, w, h, c) => { ctx.fillStyle = c; ctx.fillRect(x, y, w, h); };

    const bob = (frame % 40 < 20) ? 0 : 1;
    const accent = accentHex || '#5E8BFF';
    const isAlert = mood === 'alert';
    const visorGlow = isAlert
      ? (frame % 10 < 5 ? '#F87171' : '#F59E0B')
      : (mood === 'listening' ? '#2DD4A0' : (mood === 'thinking' ? '#8FA8FF' : accent));

    // Top antenna + pulsing beacon
    px(11, 2 + bob, 2, 3, '#636A80');
    const beaconOn = isAlert ? (frame % 6 < 3) : (mood === 'listening' ? (frame % 10 < 5) : (mood === 'thinking' ? (frame % 6 < 3) : (frame % 50 < 8)));
    px(11, 1 + bob, 2, 1, beaconOn ? visorGlow : '#989FB4');

    // Outer titanium drone chassis
    px(6, 5 + bob, 12, 1, '#3A4154');
    px(5, 6 + bob, 14, 1, '#262B38');
    px(4, 7 + bob, 16, 9, '#191D28');
    px(5, 16 + bob, 14, 1, '#12151E');
    px(7, 17 + bob, 10, 1, '#0E1018');
    px(6, 6 + bob, 10, 1, '#4C556E');
    px(4, 7 + bob, 1, 7, '#2E3446');
    px(19, 7 + bob, 1, 7, '#11141C');

    // Side tactical ear pods
    px(2, 9 + bob, 2, 5, '#2A3040');
    px(20, 9 + bob, 2, 5, '#2A3040');
    px(2, 10 + bob, 1, 3, isAlert ? '#F87171' : (mood === 'listening' ? '#2DD4A0' : accent));
    px(21, 10 + bob, 1, 3, isAlert ? '#F87171' : (mood === 'listening' ? '#2DD4A0' : accent));

    // Recessed obsidian visor screen
    px(6, 8 + bob, 12, 6, '#07090F');
    px(6, 8 + bob, 12, 1, '#111522');

    // Expressive glowing pixel visor eyes
    const blinking = mood === 'sleeping' && (frame % 90 > 85);
    const ox = Math.max(-1, Math.min(1, Math.round(lookDx || 0)));
    const oy = Math.max(-1, Math.min(1, Math.round(lookDy || 0)));

    if (isAlert) {
      // Tactical warning chevron / alert scanner eyes
      px(7, 9 + bob, 4, 2, '#F87171');
      px(13, 9 + bob, 4, 2, '#F87171');
      px(9, 11 + bob, 6, 1, '#F59E0B');
    } else if (mood === 'listening') {
      const h1 = 2 + (frame % 5);
      const h2 = 2 + ((frame + 2) % 4);
      const h3 = 2 + ((frame + 4) % 5);
      px(8, 13 + bob - h1, 2, h1, '#2DD4A0');
      px(11, 13 + bob - h2, 2, h2, '#F5F6FA');
      px(14, 13 + bob - h3, 2, h3, '#2DD4A0');
    } else if (mood === 'thinking') {
      const pos = Math.floor(frame / 4) % 3;
      px(8 + pos * 3, 10 + bob, 2, 2, '#F5F6FA');
      px(8 + ((pos + 1) % 3) * 3, 10 + bob, 2, 2, accent);
    } else if (blinking) {
      px(8 + ox, 11 + bob, 3, 1, accent);
      px(13 + ox, 11 + bob, 3, 1, accent);
    } else {
      const eyeH = mood === 'guiding' ? 3 : 2;
      px(8 + ox, 10 + bob + oy, 3, eyeH, visorGlow);
      px(13 + ox, 10 + bob + oy, 3, eyeH, visorGlow);
      px(9 + ox, 10 + bob + oy, 1, 1, '#F5F6FA');
      px(14 + ox, 10 + bob + oy, 1, 1, '#F5F6FA');
    }

    // Tiny thruster plasma sparks underneath
    const spark = frame % 8 < 4;
    px(9, 18 + bob, 2, 1, '#2E3446');
    px(13, 18 + bob, 2, 1, '#2E3446');
    px(9, 19 + bob, 2, spark ? 2 : 1, isAlert ? '#F87171' : accent);
    px(13, 19 + bob, 2, spark ? 1 : 2, isAlert ? '#F59E0B' : accent);
    if (spark) px(10, 21 + bob, 1, 1, '#F5F6FA');
  }

  /* ---- Axis Companion Controller ---- */
  class AxisCompanion {
    constructor(hostApi) {
      this.host = hostApi;
      this.config = AxisBiometrics.loadConfig();
      AxisBrain.setGeminiConfig({ apiKey: this.config.apiKey, model: this.config.model });

      this.mode = 'sleeping'; // sleeping | listening | thinking | guiding | alert
      this.micArmed = false;
      this.recognition = null;
      this.awakeTimer = null;
      this.highlightTimer = null;
      this.idleDismissTimer = null;
      this.frame = 0;
      this.lookDx = 0;
      this.lookDy = 0;
      this.autoHide = true;
      this.summoned = false;
      this.desktopActive = false;
      this.lockScreenActive = false;
      this.hovered = false;

      // Lock Screen Security Sentinel state
      this.failedAttempts = 0;
      this.pendingAwayAlerts = 0;
      this.lockoutUntil = 0;
      this.securityLog = [];

      this.lastHeard = '';
      this.lastReply = 'Standing by in background (Desktop + Lock Screen Guard). Say "Axis..." when you need me.';
      this.lastAction = 'Background Standby · Desktop & Lock Screen';

      this.dockEl = document.getElementById('axisCompanion');
      this.hudBtn = document.getElementById('hudAxisBtn');
      this.canvas = document.getElementById('axisCanvas');
      this.bubble = document.getElementById('axisBubble');
      this.statusEl = document.getElementById('axisStatus');
      this.youEl = document.getElementById('axisYouText');
      this.replyEl = document.getElementById('axisReplyText');
      this.actEl = document.getElementById('axisActionTag');
      this.micBtn = document.getElementById('axisMicBtn');
      this.cursorEl = document.getElementById('axisCursor');
      this.cursorLbl = document.getElementById('axisCursorLbl');
      this.hlEl = document.getElementById('axisHighlight');
      this.hlTag = document.getElementById('axisHighlightTag');

      if (this.dockEl) {
        this.dockEl.addEventListener('mouseenter', () => {
          this.hovered = true;
          clearTimeout(this.idleDismissTimer);
        });
        this.dockEl.addEventListener('mouseleave', () => {
          this.hovered = false;
          if (this.summoned && this.autoHide && (this.mode === 'sleeping' || this.mode === 'alert')) {
            this._scheduleIdleDismiss(5500);
          }
        });
      }

      this._initDrag();
      this._applyVisibility();
      this._renderText();
      this._startAnimLoop();
      AxisVoice.checkDaemon(this.config.voiceServerUrl);
      window.addEventListener('keydown', e => {
        if (e.key === 'Escape' && AxisHands.running) {
          AxisHands.stop();
          this.lastAction = 'Axis Hands halted (Esc emergency stop)';
          this._renderText();
        }
      });
    }

    get isConfigured() {
      return Boolean(this.config.apiKey || this.voiceEnrolled || this.faceEnrolled);
    }

    get isActiveScope() {
      // Never active or visible on first-boot Lock Screen before Axis has been configured!
      return this.desktopActive || (this.lockScreenActive && this.config.lockScreenGuard && this.isConfigured);
    }

    get voiceEnrolled() {
      return Array.isArray(this.config.voiceProfile) && this.config.voiceProfile.length > 0;
    }

    get faceEnrolled() {
      return Array.isArray(this.config.faceTemplate) && this.config.faceTemplate.length > 0;
    }

    updateConfig(partial) {
      this.config = { ...this.config, ...partial };
      AxisBrain.setGeminiConfig({ apiKey: this.config.apiKey, model: this.config.model });
      AxisBiometrics.saveConfig(this.config);
      this._applyVisibility();
      this._renderText();
      this.host.syncLockBiometrics?.();
    }

    checkPasscode(candidate) {
      const clean = String(candidate || '').trim();
      if (!this.config.passcode) return clean === '';
      return clean === this.config.passcode;
    }

    lockoutRemainingSeconds() {
      return Math.max(0, Math.ceil((this.lockoutUntil - Date.now()) / 1000));
    }

    _logSecurity(event, detail) {
      const ts = new Date().toTimeString().slice(0, 8);
      this.securityLog.unshift({ ts, event, detail });
      if (this.securityLog.length > 20) this.securityLog.length = 20;
    }

    recordFailedUnlock(method = 'passcode', detail = '') {
      this.failedAttempts += 1;
      this.pendingAwayAlerts += 1;
      let msg = detail || `Unauthorized ${method} attempt #${this.failedAttempts} blocked`;
      if (this.failedAttempts >= 3) {
        this.lockoutUntil = Date.now() + 15000;
        msg = `15s security lockout triggered after ${this.failedAttempts} failed ${method} attempts`;
      }
      this._logSecurity('ALERT', msg);
      if (this.config.lockScreenGuard && this.isConfigured) {
        const lockEl = document.getElementById('screen-lock');
        if (lockEl && !lockEl.classList.contains('hidden')) this.lockScreenActive = true;
        this.mode = 'alert';
        this.lastHeard = `[Security Sensor] Failed ${method} attempt #${this.failedAttempts}`;
        this.lastReply = `⚠ ${msg}. Say "Axis, face scan", "Axis, voice unlock", or enter valid passcode.`;
        this.lastAction = 'Lock Screen Security Alert Active';
        this.summoned = true;
        this._applyVisibility();
        this.bubble?.classList.add('open');
        this._renderText();
        this.host.audio?.snap();
        this._scheduleIdleDismiss(20000);
      }
      return {
        failedAttempts: this.failedAttempts,
        lockedOut: this.lockoutRemainingSeconds() > 0,
        lockoutRemaining: this.lockoutRemainingSeconds(),
        message: msg
      };
    }

    recordOwnerUnlock(method = 'passcode') {
      const alerts = this.pendingAwayAlerts;
      const lastTs = this.securityLog[0]?.ts || '';
      this.failedAttempts = 0;
      this.pendingAwayAlerts = 0;
      this.lockoutUntil = 0;
      this._logSecurity('UNLOCK', `Owner verified via ${method}`);
      if (alerts > 0) {
        const noun = alerts === 1 ? 'attempt' : 'attempts';
        return `Security Briefing: ${alerts} failed unlock ${noun} blocked while locked (last at ${lastTs}).`;
      }
      return '';
    }

    _startAnimLoop() {
      const tick = () => {
        this.frame++;
        const onScreen = this.isActiveScope && (this.summoned || !this.autoHide);
        if (this.canvas && onScreen) {
          const accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#5E8BFF';
          drawPixelDrone(this.canvas, this.mode, this.frame, this.lookDx, this.lookDy, accent);
        }
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }

    _initDrag() {
      const spriteBtn = document.getElementById('axisSpriteBtn');
      if (!spriteBtn || !this.dockEl) return;
      let dragging = false, moved = false, sx = 0, sy = 0, ox = 0, oy = 0;
      spriteBtn.onmousedown = e => {
        dragging = true; moved = false;
        const r = this.dockEl.getBoundingClientRect();
        sx = e.clientX; sy = e.clientY; ox = r.left; oy = r.top;
        const onMove = ev => {
          if (!dragging) return;
          if (Math.abs(ev.clientX - sx) > 4 || Math.abs(ev.clientY - sy) > 4) moved = true;
          if (!moved) return;
          this.dockEl.style.right = 'auto';
          this.dockEl.style.bottom = 'auto';
          this.dockEl.style.left = Math.max(12, Math.min(window.innerWidth - 88, ox + ev.clientX - sx)) + 'px';
          this.dockEl.style.top = Math.max(58, Math.min(window.innerHeight - 100, oy + ev.clientY - sy)) + 'px';
        };
        const onUp = () => {
          dragging = false;
          window.removeEventListener('mousemove', onMove);
          window.removeEventListener('mouseup', onUp);
          if (!moved) {
            clearTimeout(this.idleDismissTimer);
            this.bubble.classList.toggle('open');
            this.host.audio?.tick();
          }
        };
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
      };
    }

    _applyVisibility() {
      const show = this.isActiveScope && (this.summoned || (!this.autoHide && this.desktopActive));
      if (this.dockEl) {
        this.dockEl.classList.toggle('summoned', show);
        this.dockEl.classList.toggle('alert-mode', this.mode === 'alert');
      }
      if (!show) {
        this.bubble?.classList.remove('open');
        this.clearGuide(true);
      }
      this._syncHudPills();
    }

    _syncHudPills() {
      const isActive = this.isActiveScope && (this.summoned || (!this.autoHide && this.desktopActive));
      if (this.hudBtn) {
        this.hudBtn.classList.toggle('summoned', isActive && this.desktopActive);
        this.hudBtn.classList.toggle('armed', this.desktopActive && this.micArmed);
        this.hudBtn.title = isActive
          ? 'Axis active on screen — Click to send back to background'
          : (this.micArmed
            ? 'Axis running in background (Desktop Mode · Listening for "Axis") — Click to summon'
            : 'Axis standby in background (Desktop & stealth Lock Screen) — Click to summon');
      }
    }

    _scheduleIdleDismiss(delayMs = 5000) {
      clearTimeout(this.idleDismissTimer);
      if (!this.autoHide && this.desktopActive) return;
      this.idleDismissTimer = setTimeout(() => {
        if (this.hovered || this.mode === 'listening' || this.mode === 'thinking' || this.mode === 'guiding') return;
        this.dismiss(true);
      }, delayMs);
    }

    setAutoHide(enabled) {
      this.autoHide = Boolean(enabled);
      clearTimeout(this.idleDismissTimer);
      if (this.autoHide && this.mode === 'sleeping') {
        this.summoned = false;
      } else if (!this.autoHide && this.desktopActive) {
        this.summoned = true;
      }
      this._applyVisibility();
      this._renderText();
    }

    summon(openBubble = true) {
      if (!this.isActiveScope) {
        this.host.notify('Axis Background Daemon', 'Axis only runs in Desktop Mode & Lock Screen (paused in Gaming & Energy Save).');
        return false;
      }
      clearTimeout(this.idleDismissTimer);
      this.summoned = true;
      this._applyVisibility();
      if (openBubble) this.bubble?.classList.add('open');
      this.host.audio?.tick();
      this._renderText();
      return true;
    }

    dismiss(silent = false) {
      clearTimeout(this.idleDismissTimer);
      clearTimeout(this.awakeTimer);
      this.clearGuide(true);
      this.mode = 'sleeping';
      this.bubble?.classList.remove('open');
      if (this.autoHide || this.lockScreenActive) {
        this.summoned = false;
      }
      this._applyVisibility();
      this.lastAction = this.lockScreenActive
        ? 'Lock Screen Sentinel guarding in background'
        : (this.micArmed ? 'Running in background (Desktop Mode · Say "Axis")' : 'Standby in background (Desktop + Lock Screen)');
      this._renderText();
      if (!silent) this.host.audio?.tick();
    }

    toggleSummon() {
      if (!this.isActiveScope) return;
      if (this.summoned && this.bubble?.classList.contains('open')) {
        this.dismiss();
      } else {
        this.summon(true);
      }
    }

    /**
     * Active ONLY in Desktop Mode AND Lock Screen (when lockScreenGuard is ON).
     * Strictly paused & hidden in Gaming Mode, Energy Save Mode, or during OOBE.
     */
    onOsStateChange(osMode, isLocked = false, oobeOpen = false) {
      const wasScope = this.isActiveScope;
      this.lockScreenActive = Boolean(isLocked && !oobeOpen);
      this.desktopActive = Boolean(osMode === 'desktop' && !isLocked && !oobeOpen);
      const nowScope = this.isActiveScope;

      if (!nowScope) {
        clearTimeout(this.idleDismissTimer);
        clearTimeout(this.awakeTimer);
        this.clearGuide(true);
        this.mode = 'sleeping';
        this.summoned = false;
        this.bubble?.classList.remove('open');
        try { this.recognition?.stop(); } catch {}
        this._applyVisibility();
        this._renderText();
        return;
      }

      if (!wasScope || this.lockScreenActive) {
        this.summoned = (!this.autoHide && this.desktopActive);
      }
      this._applyVisibility();
      if (this.micArmed) this._startRecognition();
      this._renderText();
    }

    _startRecognition() {
      const SpeechRec = global.SpeechRecognition || global.webkitSpeechRecognition;
      if (!SpeechRec || !this.isActiveScope || !this.micArmed) return false;
      if (this.recognition) {
        try { this.recognition.stop(); } catch {}
      }
      const rec = new SpeechRec();
      rec.continuous = true;
      rec.interimResults = false;
      rec.lang = 'en-US';
      rec.onresult = ev => {
        if (!this.isActiveScope) return;
        const last = ev.results[ev.results.length - 1];
        if (!last || !last.isFinal) return;
        const transcript = last[0]?.transcript || '';
        if (transcript.trim()) this.ingestSpokenText(transcript, { speaker: 'owner' });
      };
      rec.onerror = err => {
        if (err.error === 'not-allowed' || err.error === 'service-not-allowed') {
          this.micArmed = false;
          this.lastAction = 'Mic permission denied — allow mic or use Settings -> Axis AI';
          this._renderText();
          this._syncHudPills();
        }
      };
      rec.onend = () => {
        if (this.micArmed && this.isActiveScope) {
          setTimeout(() => {
            if (this.micArmed && this.isActiveScope) {
              try { rec.start(); } catch {}
            }
          }, 250);
        }
      };
      this.recognition = rec;
      try {
        rec.start();
        return true;
      } catch {
        return false;
      }
    }

    _renderText() {
      if (!this.statusEl) return;
      const badgeMap = {
        sleeping: this.lockScreenActive
          ? 'LOCK GUARD · ACTIVE'
          : (this.micArmed ? 'BG ARMED · SAY "AXIS"' : 'STANDBY · DESKTOP+LOCK'),
        listening: this.lockScreenActive ? 'LOCK GUARD · LISTENING...' : 'AWAKE · LISTENING...',
        thinking: AxisBrain.hasGeminiKey() ? 'GEMINI THINKING...' : 'ANALYZING...',
        guiding: this.lockScreenActive ? 'LOCK GUARD · ACTIVE' : 'GUIDING & HIGHLIGHTING',
        alert: 'SECURITY ALERT'
      };
      this.statusEl.textContent = badgeMap[this.mode] || 'STANDBY';
      this.statusEl.dataset.mood = this.mode;
      this.youEl.textContent = this.lastHeard || (this.lockScreenActive
        ? 'Lock Screen Sentinel active — verify via Voice, Face, or Passcode.'
        : 'Say "Axis..." in Desktop Mode to summon me.');
      this.replyEl.textContent = this.lastReply;
      this.actEl.textContent = this.lastAction;
      if (this.micBtn) {
        this.micBtn.classList.toggle('armed', this.micArmed);
        this.micBtn.textContent = this.micArmed ? 'Mic Armed' : 'Arm Wake Mic';
      }
      this._syncHudPills();
    }

    toggleMic() {
      if (!this.isActiveScope) {
        this.host.notify('Axis Wake Mic', 'Background listening only runs in Desktop Mode & Lock Screen.');
        return;
      }
      if (this.micArmed) {
        this.micArmed = false;
        this.mode = 'sleeping';
        clearTimeout(this.awakeTimer);
        try { this.recognition?.stop(); } catch {}
        this.lastAction = 'Background wake mic paused';
        this._renderText();
        this.host.notify('Axis Wake Mic', 'Paused background wake-word listener.');
        return;
      }

      const SpeechRec = global.SpeechRecognition || global.webkitSpeechRecognition;
      if (!SpeechRec) {
        this.host.notify('Axis Wake Mic', 'Web Speech API unavailable in this browser — test wake phrases in Settings -> Axis AI.');
        return;
      }

      this.micArmed = true;
      this.mode = 'sleeping';
      this.lastAction = 'Running in background (Desktop + Lock Screen · Say "Axis")';
      if (!this._startRecognition()) {
        this.micArmed = false;
        this._renderText();
        return;
      }
      this._renderText();
      this.host.audio?.tick();
      this.host.notify('Axis Background Armed', 'Listening in Desktop & Lock Screen background — say "Axis" anytime.');
    }

    /**
     * Ingests spoken utterance with owner voiceprint gate + Lock Screen Security Sentinel.
     * `opts.speaker`: 'owner' (default for owner mic/test) or 'stranger' (to verify voice-only rejection).
     */
    async ingestSpokenText(rawTranscript, opts = {}) {
      if (!this.isActiveScope) {
        return { triggered: false, reason: 'inactive_mode' };
      }
      const parsed = parseWakeUtterance(rawTranscript, this.mode === 'listening');
      if (!parsed.triggered) {
        this.lastAction = `Ignored in background: "${rawTranscript.slice(0, 38)}"`;
        this._renderText();
        return parsed;
      }

      clearTimeout(this.awakeTimer);
      clearTimeout(this.idleDismissTimer);

      // Owner Voice-Only Biometric Gate!
      const voiceGateOn = this.voiceEnrolled && (this.config.authMode === 'voice_only' || this.config.authMode === 'voice_or_face');
      const speaker = opts.speaker || 'owner';
      if (voiceGateOn && speaker === 'stranger') {
        this._logSecurity('VOICE_REJECT', `Unrecognized voice blocked: "${rawTranscript.slice(0, 36)}"`);
        this.mode = 'alert';
        this.summoned = true;
        this._applyVisibility();
        this.bubble.classList.add('open');
        this.lastHeard = `[Unverified Voice] "${rawTranscript}"`;
        this.lastReply = this.faceEnrolled
          ? '⚠ Voiceprint mismatch — Axis is locked to the owner\'s voice only (or verify via Face Scanner).'
          : '⚠ Voiceprint mismatch — Axis is locked to the enrolled owner\'s voice only.';
        this.lastAction = 'Biometric Voice Gate · Non-Owner Blocked';
        this._renderText();
        this.host.audio?.snap();
        this._scheduleIdleDismiss(6000);
        return { ...parsed, blocked: true, reason: 'voice_mismatch' };
      }

      // Voice dismissal command
      if (parsed.prompt && /^(dismiss|hide|close|go away|bye|sleep|never\s*mind)\b/i.test(parsed.prompt)) {
        this.dismiss();
        this.host.notify('Axis', 'Returned to background.');
        return parsed;
      }

      // Summon Axis on screen
      this.summoned = true;
      this._applyVisibility();
      this.bubble.classList.add('open');

      if (parsed.nextState === 'listening') {
        this.mode = 'listening';
        this.lastHeard = `[Wake: "${parsed.wakePhrase}"] Listening for your prompt...`;
        this.lastReply = this.lockScreenActive ? 'Lock Screen Sentinel listening. Go ahead.' : 'Standing by. Go ahead.';
        this.lastAction = 'Awake (8s capture window — "axis" in prompt safe)';
        this.host.audio?.tick();
        this._renderText();
        this.awakeTimer = setTimeout(() => {
          if (this.mode === 'listening') {
            this.mode = 'sleeping';
            this.lastAction = 'Returned to background';
            this._renderText();
            if (this.autoHide || this.lockScreenActive) this.dismiss(true);
          }
        }, 8000);
        return parsed;
      }

      this.mode = 'thinking';
      this.lastHeard = parsed.wakePhrase
        ? `[Wake: "${parsed.wakePhrase}"]  ${parsed.prompt}`
        : parsed.prompt;
      this.lastAction = AxisBrain.hasGeminiKey()
        ? `Querying Gemini${this.config.visionEnabled && !this.lockScreenActive ? ' Vision' : ''} (${AxisBrain.getGeminiModel()})...`
        : (this.config.visionEnabled && !this.lockScreenActive ? 'Analyzing screen & routing...' : 'Routing locally...');
      this._renderText();

      const resp = await AxisBrain.ask(parsed.prompt, {
        ...this.host,
        locked: this.lockScreenActive,
        ownerVerified: false,
        securityFailed: this.failedAttempts,
        visionEnabled: Boolean(this.config.visionEnabled),
        handsEnabled: Boolean(this.config.handsEnabled)
      });
      if (!this.isActiveScope) return parsed;

      this.lastReply = resp.reply;
      this.mode = resp.securityAlert ? 'alert' : 'guiding';
      this.lastAction = resp.actions?.length
        ? `Axis Hands -> ${resp.callout || 'Executing desktop action'}`
        : (resp.callout ? `${resp.usedVision ? 'Vision · ' : ''}Highlighting -> ${resp.callout}` : 'Ready');
      this._applyVisibility();
      this._renderText();

      if (this.config.voiceCloningEnabled && !resp.securityAlert) {
        AxisVoice.speak(resp.reply, this.config, { clipHint: resp.clipHint });
      }

      if (resp.actions?.length && !this.lockScreenActive) {
        await AxisHands.executePlan(resp.actions, this.host, {
          locked: this.lockScreenActive,
          handsEnabled: Boolean(this.config.handsEnabled),
          mode: this.host.state?.mode || 'desktop'
        });
        this.mode = 'sleeping';
        this.lastAction = 'Axis Hands complete · Esc stops anytime';
        this._renderText();
        this._scheduleIdleDismiss(5500);
      } else if (resp.beforeGuide) {
        resp.beforeGuide();
        setTimeout(() => {
          if (this.isActiveScope) this.pointAndHighlight(resp.selector, resp.callout);
        }, 180);
      } else {
        this.pointAndHighlight(resp.selector, resp.callout);
      }
      return parsed;
    }

    pointAndHighlight(selector, callout = 'Axis Guide') {
      clearTimeout(this.highlightTimer);
      const target = selector ? document.querySelector(selector) : null;
      if (!target || !this.cursorEl || !this.hlEl) {
        if (this.mode !== 'alert') this.mode = 'sleeping';
        this._renderText();
        this._scheduleIdleDismiss(5500);
        return;
      }
      const rect = target.getBoundingClientRect();
      if (rect.width < 4 || rect.height < 4) {
        if (this.mode !== 'alert') this.mode = 'sleeping';
        this._renderText();
        this._scheduleIdleDismiss(5500);
        return;
      }

      const pad = 6;
      this.hlEl.style.left = (rect.left - pad) + 'px';
      this.hlEl.style.top = (rect.top - pad) + 'px';
      this.hlEl.style.width = (rect.width + pad * 2) + 'px';
      this.hlEl.style.height = (rect.height + pad * 2) + 'px';
      this.hlTag.textContent = `AXIS · ${callout}`;
      this.hlEl.classList.add('active');

      const cx = Math.min(window.innerWidth - 28, rect.left + Math.min(rect.width * 0.72, rect.width - 12));
      const cy = Math.min(window.innerHeight - 28, rect.top + Math.min(rect.height * 0.65, rect.height - 10));
      this.cursorEl.style.left = cx + 'px';
      this.cursorEl.style.top = cy + 'px';
      this.cursorLbl.textContent = 'Axis';
      this.cursorEl.classList.add('active');

      const dr = this.dockEl?.getBoundingClientRect();
      if (dr) {
        this.lookDx = cx > dr.left + dr.width / 2 ? 1 : -1;
        this.lookDy = cy > dr.top + dr.height / 2 ? 1 : -1;
      }

      this.host.audio?.snap();
      this.highlightTimer = setTimeout(() => this.clearGuide(false), 6500);
    }

    clearGuide(suppressAutoHide = false) {
      clearTimeout(this.highlightTimer);
      this.cursorEl?.classList.remove('active');
      this.hlEl?.classList.remove('active');
      this.lookDx = 0;
      this.lookDy = 0;
      if (this.mode === 'guiding' || this.mode === 'alert') {
        this.mode = 'sleeping';
        this.lastAction = this.lockScreenActive ? 'Lock Screen Sentinel guarding in background' : 'Done · Returning to background...';
        this._applyVisibility();
        this._renderText();
        if (!suppressAutoHide && (this.autoHide || this.lockScreenActive)) {
          this._scheduleIdleDismiss(4500);
        }
      }
    }
  }

  global.AxisWake = { parseWakeUtterance, isForgivingWakeToken };
  global.AxisBiometrics = AxisBiometrics;
  global.AxisVision = AxisVision;
  global.AxisHands = AxisHands;
  global.AxisVoice = AxisVoice;
  global.AxisBrain = AxisBrain;
  global.AxisCompanion = AxisCompanion;
})(typeof window !== 'undefined' ? window : globalThis);
