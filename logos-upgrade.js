/* LOGOS upgrade layer.
   أضف هذا السطر في index.html قبل </body> (بعد وسم <script> الأخير):
   <script src="logos-upgrade.js"></script>  */
(function () {
  /* ===== 1) شكل أنظف + ثبات الشاشة ===== */
  const css = `
html{height:100%;overflow:hidden;overscroll-behavior:none}
body{position:fixed;inset:0;width:100%;overflow:hidden;overscroll-behavior:none;touch-action:pan-y}
*{overscroll-behavior:contain}
#cv,header,.top-mode-switch,#chips,#generalAdvisorStrip,.controls-row,.pre-tier-strip,.in-chat-fs-btn,#minimizedProjectPill,.ws-bar-top,.exec-brief-banner,.fin-tier-bar,.logos-ring-outer,.logos-ring-inner{display:none!important}
.bg-logos-stage{opacity:.16}
.drawer{visibility:hidden;transition:transform .28s,visibility .28s}.drawer.open{visibility:visible}
.top{padding:8px 14px 0;gap:6px}
#nbar{display:flex;align-items:center;gap:6px;height:48px}
#nbar button{height:42px;min-width:42px;border-radius:12px;border:0;background:transparent;color:#e2e8f0;display:inline-flex;align-items:center;justify-content:center;gap:6px;font:inherit;font-weight:800;font-size:16px}
#nbar button:active{background:rgba(255,255,255,.08)}
#nbTitle{flex:1;min-width:0}
#nbT{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:60vw}
#nbar svg,.sh svg{width:21px;height:21px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}
.ws-workspace-bar{background:none!important;border:0!important;padding:0!important}
.ws-tabs{background:rgba(255,255,255,.05);padding:3px;border-radius:12px;gap:2px}
.ws-tab{flex:1;justify-content:center;border:0!important;background:none!important;min-height:36px}
.ws-tab.on{background:rgba(255,255,255,.12)!important}
.ws-tab svg{display:none}
.md-rich li{unicode-bidi:normal!important}.md-rich li>p{margin:2px 0}
.md-rich table{width:100%!important;min-width:0!important}
.md-rich td,.md-rich th{white-space:normal!important;min-width:0!important;max-width:none!important;font-size:13.5px;padding:8px 9px}
.sh{position:fixed;inset:0;z-index:100000;background:rgba(0,0,0,.6);display:none;align-items:flex-end}
.sh.on{display:flex}
.shb{width:100%;max-height:78dvh;overflow-y:auto;background:#0d121d;border-radius:22px 22px 0 0;padding:10px 12px calc(14px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:2px}
.shb:before{content:"";width:38px;height:4px;border-radius:4px;background:rgba(255,255,255,.25);align-self:center;margin-bottom:8px}
.shr{display:flex;align-items:center;gap:12px;min-height:50px;padding:6px 10px;border-radius:12px;color:#f1f5f9;font:inherit;font-weight:700;font-size:15.5px;border:0;background:none;width:100%;text-align:start}
.shr:active,.shr.cur{background:rgba(255,255,255,.08)}
.shr .sp{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.shr small{color:#94a3b8;font-weight:600}
.shh{color:#94a3b8;font-size:12.5px;font-weight:800;padding:8px 10px 2px}
.shc{display:flex;gap:6px;padding:4px 10px}
.shc button{flex:1;min-height:40px;border-radius:11px;border:1px solid rgba(255,255,255,.15);background:none;color:#cbd5e1;font:inherit;font-weight:700}
.shc button.on{border-color:var(--acc);color:#fff;background:rgba(56,189,248,.15)}
.shd{width:40px;height:40px;border-radius:10px;border:0;background:none;color:#fca5a5;display:inline-flex;align-items:center;justify-content:center}
#ut{position:fixed;z-index:100010;left:12px;right:12px;bottom:calc(90px + env(safe-area-inset-bottom));display:flex;align-items:center;gap:10px;padding:12px 14px;border-radius:14px;background:#1e293b;border:1px solid rgba(255,255,255,.15);font-weight:700}
#ut button{margin-inline-start:auto;border:0;background:none;color:var(--acc);font:inherit;font-weight:800}
.rcap{max-height:300px;overflow:hidden;-webkit-mask-image:linear-gradient(#000 70%,transparent)}
.rmore{align-self:flex-start}
.bg-logos-stage,body.has-content .bg-logos-stage{opacity:.9!important;transform:none!important}
body.has-content .bg-logos-stage{opacity:.3!important}
.logos-emblem-wrap{width:210px;height:210px}
.lambda-black-medallion{width:140px;height:140px;background:#000!important;border:3px solid #fff!important;box-shadow:0 0 44px rgba(255,255,255,.28)!important}
.lambda-black-medallion svg{width:84px;height:84px}
.logos-wordmark-bg{color:#fff!important;font-size:32px!important;letter-spacing:14px!important;padding-inline-start:14px;text-shadow:0 0 18px rgba(255,255,255,.35)}
.logos-sub-bg{color:#e2e8f0!important;font-size:12.5px!important;font-weight:700}`;
  const stl = document.createElement('style');
  stl.textContent = css;
  document.head.append(stl);

  const P = {
    menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    chev: '<path d="M6 9l6 6 6-6"/>',
    up: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
    cloud: '<path d="M18 10h-1.3A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"/>',
    pen: '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>',
    chat: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    brief: '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
    bolt: '<path d="M13 2L3 14h9l-1 8 10-12h-9z"/>'
  };
  const ic = n => `<svg viewBox="0 0 24 24">${P[n]}</svg>`;

  /* ===== 2) الشريط العلوي + القوائم السفلية ===== */
  const nb = document.createElement('div');
  nb.id = 'nbar';
  nb.innerHTML = `<button id="nbMenu" aria-label="القائمة">${ic('menu')}</button><button id="nbTitle"><span id="nbT">LOGOS</span>${ic('chev')}</button><button id="nbNew" aria-label="محادثة جديدة">${ic('pen')}</button>`;
  $('.top').prepend(nb);

  const sh = document.createElement('div');
  sh.className = 'sh';
  sh.innerHTML = '<div class="shb"></div>';
  document.body.append(sh);
  const shb = sh.firstChild;
  const closeSh = () => sh.classList.remove('on');
  sh.onclick = e => { if (e.target === sh) closeSh(); };

  function row(icon, label, fn, sub) {
    const b = document.createElement('button');
    b.className = 'shr';
    b.innerHTML = ic(icon) + '<span class="sp"></span>';
    b.querySelector('.sp').textContent = label;
    if (sub) { const s = document.createElement('small'); s.textContent = sub; b.append(s); }
    b.onclick = () => { closeSh(); fn(); };
    return b;
  }
  const head = t => { const h = document.createElement('div'); h.className = 'shh'; h.textContent = t; return h; };

  function openMenu() {
    shb.replaceChildren();
    shb.append(row('up', 'رفع ملف أو قاعدة بيانات', () => $('#pick').click()));
    if (activeWorkspace) {
      shb.append(row('pen', 'تعديل المشروع', () => openEditProjectModal(activeWorkspace)));
      const ag = S.mode === 'agent';
      shb.append(row(ag ? 'bolt' : 'brief', ag ? 'التحويل إلى الرد السريع' : 'التحويل إلى فريق الخبراء', () => { setMode(ag ? 'chat' : 'agent'); toast('✓ تم التبديل'); }));
    } else {
      shb.append(row('cloud', 'خزنة الملفات', () => openD('dFiles')));
    }
    const c = document.createElement('div');
    c.className = 'shc';
    [['simple', 'مبسطة'], ['detailed', 'مفصلة'], ['concise', 'مختصرة']].forEach(([k, l]) => {
      const b = document.createElement('button');
      b.textContent = l;
      b.className = S.finTier === k ? 'on' : '';
      b.onclick = () => { setPreferredTier(k); closeSh(); };
      c.append(b);
    });
    shb.append(head('أسلوب الإجابة'), c, row('gear', 'الإعدادات', openModal));
    sh.classList.add('on');
  }

  function openSpaces() {
    shb.replaceChildren();
    const g = row('chat', 'محادثة عامة', () => { if (activeWorkspace) exitWorkspace(); });
    if (!activeWorkspace) g.classList.add('cur');
    shb.append(g, head('المشاريع'));
    ALL_PROJECTS.forEach(p => {
      const w = document.createElement('div');
      w.style.cssText = 'display:flex;align-items:center';
      const b = row('brief', p.name, () => openWorkspace(p), SECTOR_NAMES[p.industry] || '');
      b.style.flex = '1';
      if (activeWorkspace && String(activeWorkspace.id) === String(p.id)) b.classList.add('cur');
      const d = document.createElement('button');
      d.className = 'shd';
      d.innerHTML = ic('trash');
      d.setAttribute('aria-label', 'حذف المشروع');
      d.onclick = () => { closeSh(); deleteProjectPermanently(p); };
      w.append(b, d);
      shb.append(w);
    });
    shb.append(row('plus', 'مشروع جديد', () => openD('dProj')));
    sh.classList.add('on');
  }

  $('#nbMenu').onclick = openMenu;
  $('#nbTitle').onclick = openSpaces;
  $('#nbNew').onclick = () => { H = []; msgs.innerHTML = ''; setState('idle'); };
  setInterval(() => { $('#nbT').textContent = activeWorkspace ? activeWorkspace.name : 'LOGOS'; }, 500);
  window.toggleTopProjectBannerOnSwipe = () => {}; // إلغاء السحب الجانبي الذي يهز الشاشة

  /* ===== 3) الحذف السهل مع زر «تراجع» ===== */
  function undo(msg, onUndo, onCommit) {
    const old = document.getElementById('ut');
    if (old) old.remove();
    const u = document.createElement('div');
    u.id = 'ut';
    const s = document.createElement('span');
    s.textContent = msg;
    const b = document.createElement('button');
    b.textContent = 'تراجع';
    u.append(s, b);
    document.body.append(u);
    let done = false;
    const tm = setTimeout(() => { done = true; u.remove(); onCommit(); }, 6000);
    b.onclick = () => { if (done) return; clearTimeout(tm); u.remove(); onUndo(); };
  }

  // سجل الحذف يعتمد على المفتاح الكامل فقط (وليس اسم الملف) حتى لا تختفي ملفات متشابهة الاسم
  window.markFileDeletedLocally = k => {
    if (!k) return;
    const s = getDeletedFilesSet();
    s.add(k);
    try { localStorage.setItem('logos_deleted_files', JSON.stringify([...s])); } catch {}
  };

  window.deleteFilePermanently = function (f, e) {
    if (e) e.stopPropagation();
    const key = typeof f === 'string' ? f : (f.key || f.filename);
    const name = String(typeof f === 'string' ? f : (f.filename || f.key)).split('/').pop();
    const a = FILES.filter(x => x.key === key);
    const b = (wsOverviewData && wsOverviewData.files || []).filter(x => (x.key || x.filename) === key);
    FILES = FILES.filter(x => x.key !== key);
    if (wsOverviewData && wsOverviewData.files) {
      wsOverviewData.files = wsOverviewData.files.filter(x => (x.key || x.filename) !== key);
      renderWorkspaceVault(wsOverviewData.files);
    }
    renderFiles();
    undo('تم حذف «' + name + '»', () => {
      FILES = FILES.concat(a);
      if (wsOverviewData && wsOverviewData.files) {
        wsOverviewData.files = wsOverviewData.files.concat(b);
        renderWorkspaceVault(wsOverviewData.files);
      }
      renderFiles();
    }, async () => {
      try { await api('/api/files?key=' + encodeURIComponent(key), { method: 'DELETE' }); }
      catch { try { await jpost('/api/files/delete', { key }); } catch {} }
      markFileDeletedLocally(key);
    });
  };

  window.deleteProjectPermanently = function (p, e) {
    if (e) e.stopPropagation();
    if (!p) return;
    const id = String(p.id);
    ALL_PROJECTS = ALL_PROJECTS.filter(x => String(x.id) !== id);
    if (generalContextProject && String(generalContextProject.id) === id) unlinkGeneralProject(true);
    if (activeWorkspace && String(activeWorkspace.id) === id) exitWorkspace();
    syncGeneralProjectDropdown();
    renderProjectDrawerList();
    closeAll();
    undo('تم حذف مشروع «' + p.name + '»', () => {
      ALL_PROJECTS.push(p);
      syncGeneralProjectDropdown();
      renderProjectDrawerList();
    }, async () => {
      markProjectDeletedLocally(id);
      try { ['clarifications', 'file_snippets', 'saved_reports'].forEach(k => localStorage.removeItem('logos_' + k + '_' + id)); } catch {}
      try { await api('/api/projects/' + encodeURIComponent(id), { method: 'DELETE' }); }
      catch { try { await jpost('/api/projects/' + encodeURIComponent(id) + '/delete', { id }); } catch {} }
    });
  };

  /* ===== 4) عربية خالصة وبسيطة ===== */
  const G = [
    ['COGS', 'تكلفة البضاعة المباعة', 'كم دفعت لتشتري أو تحضّر ما بعته'],
    ['OPEX', 'المصاريف التشغيلية', 'ما تدفعه كل شهر ليستمر العمل كالإيجار والرواتب'],
    ['EBITDA', 'الربح التشغيلي', 'ما يبقى من المبيعات بعد مصاريف العمل اليومية'],
    ['ROI', 'عائد الاستثمار', 'كم ربحت مقابل كل دينار وضعته'],
    ['KPIs?', 'مؤشرات الأداء', 'أرقام قليلة تخبرك هل عملك يسير جيداً'],
    ['CRM', 'نظام متابعة الزبائن', 'دفتر ذكي يحفظ أسماء زبائنك ويذكّرك بهم'],
    ['mPOS|POS', 'نظام الكاشير', 'جهاز أو برنامج تسجّل فيه كل عملية بيع'],
    ['Dashboard', 'لوحة المتابعة', 'شاشة واحدة تعرض أهم أرقامك'],
    ['Quick Wins?', 'مكاسب سريعة', 'خطوات سهلة تعطي نتيجة بسرعة'],
    ['Cross-Utilization', 'الاستخدام المشترك للمواد', 'استعمال نفس المكونات في أكثر من طبق حتى لا يضيع شيء'],
    ['Central Procurement', 'الشراء المركزي', 'أن يشتري شخص واحد لكل الفروع فيحصل على سعر أرخص'],
    ['Cash ?flow', 'التدفق النقدي', 'الفلوس التي تدخل والتي تخرج'],
    ['Break-?even', 'نقطة التعادل', 'المبيعات التي لا تربح عندها ولا تخسر'],
    ['Gross margin|Margin', 'هامش الربح', 'ما يبقى لك من كل دينار بعته'],
    ['Gross profit', 'مجمل الربح', ''], ['Net profit', 'صافي الربح', ''],
    ['Revenue', 'الإيرادات', ''], ['Inventory', 'المخزون', ''], ['Budget', 'الميزانية', ''],
    ['Suppliers?', 'المورّدين', ''], ['Waste', 'الهدر', ''], ['Upsell(?:ing)?', 'البيع الإضافي', ''],
    ['Loyalty', 'برنامج الولاء', ''], ['Menu Engineering', 'تحسين قائمة الطعام', ''],
    ['Database', 'قاعدة البيانات', ''], ['Report', 'التقرير', ''], ['Analysis', 'التحليل', ''], ['Template', 'النموذج', ''],
    ['Customers?', 'الزبائن', ''], ['Sales', 'المبيعات', ''], ['Costs?', 'التكلفة', ''], ['Profitability', 'الربحية', 'كم تربح مقابل ما تصرف'],
    ['Profit', 'الربح', ''], ['Loss', 'الخسارة', ''], ['Strategy', 'الخطة', ''], ['Risks?', 'الخطر', ''], ['Stock', 'المخزون', ''],
    ['Targets?', 'الهدف', ''], ['Growth', 'النمو', ''], ['Forecast', 'التوقعات', ''], ['Audit', 'المراجعة', ''], ['Tax(?:es)?', 'الضريبة', ''],
    ['Salar(?:y|ies)', 'الرواتب', ''], ['Rent', 'الإيجار', ''], ['Cashier', 'الكاشير', ''], ['Delivery', 'التوصيل', ''], ['Online', 'عبر الإنترنت', ''],
    ['Apps?', 'التطبيق', ''], ['Software', 'البرنامج', ''], ['System', 'النظام', ''], ['Data', 'البيانات', ''], ['Team', 'الفريق', ''],
    ['Staff', 'الموظفين', ''], ['Menu', 'قائمة الطعام', ''], ['Liquidity', 'السيولة', 'قدرتك على دفع ما عليك فوراً'],
    ['ERP', 'برنامج إدارة العمل', 'برنامج واحد ينظّم المبيعات والمخزن والحسابات'],
    ['IQD', 'دينار', ''], ['USD', 'دولار', '']
  ];
  function arabize(t) {
    const seen = {};
    let o = String(t || '').replace(/\bQW-(\d+)/g, 'مكسب سريع $1').replace(/\bSM-(\d+)/g, 'خطوة استراتيجية $1');
    G.forEach(([k, a, d]) => {
      o = o.replace(new RegExp('(^|[^A-Za-z0-9])(' + k + ')(?![A-Za-z0-9])', 'gi'), (m, p) => {
        const first = !seen[a];
        seen[a] = 1;
        return p + a + (first && d ? ' (' + d + ')' : '');
      });
    });
    return o;
  }
  function scrub(t) {
    if (!/[\u0600-\u06FF]/.test(String(t || ''))) return String(t || '');
    const keep = [];
    let o = String(t || '').replace(/```[\s\S]*?```|<[^>]+>|https?:\/\/\S+|[\w\-]+\.(?:xlsx?|csv|pdf|docx?|json|sql|sqlite|db|xml|txt|zip)\b/gi, m => { keep.push(m); return '\u0001' + (keep.length - 1) + '\u0002'; });
    o = o.replace(/(^|[^\w.@\/\-])([A-Za-z][A-Za-z'’\-]*)(?![\w@\/])/g, '$1');
    o = o.replace(/\(\s*\)|（\s*）/g, '').replace(/[ \t]{2,}/g, ' ');
    return o.replace(/\u0001(\d+)\u0002/g, (m, i) => keep[+i]);
  }
  const _sc = stripCrypticAndEnglishThinking;
  window.stripCrypticAndEnglishThinking = function (s, pe) {
    let x = String(s || '').replace(/\[FILE:[^\]\n]*\|[^\]\n]*\]/g, ''); // يخفي سطر الملف الداخلي الذي ظهر في الرد
    x = _sc(x, pe);
    return pe ? x : scrub(arabize(x));
  };
  const _nz = normalizeArText;
  window.normalizeArText = s => _nz(scrub(arabize(s)));
  const _fq = filterSmartClarifyingQuestions;
  window.filterSmartClarifyingQuestions = (r, w) => _fq(r, w).map(q => scrub(arabize(q)));

  const AR = '\n[عربية بسيطة فقط، بلا أي كلمة إنجليزية. اشرح أي مصطلح صعب بين قوسين بجملة يفهمها طفل.]';
  const CH = '\n[أضف رسماً واحداً بهذه الصيغة: ```chart\n{\"type\":\"bar\",\"title\":\"عنوان\",\"labels\":[\"أ\",\"ب\"],\"values\":[1,2]}\n```]';
  const _bp = buildPromptWithStyle;
  window.buildPromptWithStyle = function (r, tier, fin, sol, pm, lk) {
    const p = _bp(r, tier, fin, sol, pm, lk);
    if (isEnglishPrompt(r)) return p;
    return p + AR + (fin && !sol ? CH : '');
  };

  /* التقرير الأولي بعد رفع الملف: قصير + نظرة عامة + حلول عامة + رسم */
  const OV = 'اكتب نظرة عامة قصيرة (أقل من 100 كلمة): نظرة عامة، أهم الأرقام مع رسم، و3 حلول عامة.';
  const _sd = send;
  window.send = function (o) {
    if (o && o.promptText && o.promptText.startsWith('تم رفع الملف')) {
      o = { ...o, tier: 'concise', promptText: o.promptText.replace('حلله واستخرج أهم المؤشرات والحلول.', OV) };
    }
    return _sd(o);
  };

  /* ===== 5) الرسوم البيانية البسيطة ===== */
  function buildChart(s) {
    const L = (s.labels || []).map(String), V = (s.values || []).map(Number);
    const C = ['#38BDF8', '#10B981', '#F59E0B', '#A78BFA', '#F472B6', '#FB7185'];
    const mk = (t, c, x) => { const e = document.createElement(t); if (c) e.style.cssText = c; if (x != null) e.textContent = x; return e; };
    const w = mk('div', 'margin:12px 0;padding:12px;border-radius:14px;border:1px solid rgba(128,128,128,.35)');
    w.className = 'rp-chart';
    w.dataset.spec = JSON.stringify(s);
    if (s.title) w.append(mk('div', 'font-weight:800;margin-bottom:8px', s.title));
    if (s.type === 'pie' || s.type === 'donut') {
      const sum = V.reduce((a, b) => a + Math.abs(b), 0) || 1, r = 45, c = 2 * Math.PI * r;
      let off = 0, g = '';
      V.forEach((v, i) => {
        const n = Math.abs(v) / sum * c;
        g += `<circle cx="60" cy="60" r="${r}" fill="none" stroke="${C[i % 6]}" stroke-width="22" stroke-dasharray="${n} ${c - n}" stroke-dashoffset="${-off}"/>`;
        off += n;
      });
      const box = mk('div', 'display:flex;gap:14px;align-items:center;flex-wrap:wrap');
      const sv = mk('div', 'flex:none');
      sv.innerHTML = `<svg viewBox="0 0 120 120" width="120" height="120" style="transform:rotate(-90deg)">${g}</svg>`;
      const lg = mk('div', 'flex:1;min-width:140px');
      V.forEach((v, i) => {
        const it = mk('div', 'display:flex;gap:8px;align-items:center;margin:4px 0;font-size:14px');
        it.append(mk('span', `width:12px;height:12px;border-radius:4px;background:${C[i % 6]};flex:none`), mk('span', 'flex:1', L[i] || ''), mk('b', '', Math.round(Math.abs(v) / sum * 100) + '%'));
        lg.append(it);
      });
      box.append(sv, lg);
      w.append(box);
      return w;
    }
    const mx = Math.max(...V.map(Math.abs), 1);
    V.forEach((v, i) => {
      const rw = mk('div', 'margin:7px 0');
      const top = mk('div', 'display:flex;justify-content:space-between;gap:8px;font-size:13.5px;margin-bottom:3px');
      top.append(mk('span', '', L[i] || ''), mk('b', '', v.toLocaleString('en-US', { maximumFractionDigits: 1 }) + (s.unit ? ' ' + s.unit : '')));
      const tr = mk('div', 'height:10px;border-radius:6px;background:rgba(128,128,128,.22);overflow:hidden');
      tr.append(mk('div', `height:100%;width:${Math.max(3, Math.abs(v) / mx * 100)}%;border-radius:6px;background:${v < 0 ? '#EF4444' : C[i % 6]}`));
      rw.append(top, tr);
      w.append(rw);
    });
    return w;
  }
  const NUM = /^[\s\-+−]*[\d٠-٩][\d٠-٩,.٬٫]*\s*%?\s*(?:دينار|د\.ع|IQD|USD|\$|دولار)?\s*$/;
  const num = s => parseFloat(String(s).replace(/[٠-٩]/g, d => d.charCodeAt(0) - 1632).replace(/[٬,]/g, '').replace(/[^\d.\-−]/g, '').replace('−', '-'));
  function autoChart(d) { // إن لم يضع الذكاء رسماً، نرسم من أول جدول أرقام بسيط
    for (const tb of d.querySelectorAll('table')) {
      const rows = [...tb.querySelectorAll('tbody tr')];
      if (rows.length < 2 || rows.length > 8) continue;
      const hs = [...tb.querySelectorAll('th')].map(x => x.textContent.trim());
      for (let c = 1; c < hs.length; c++) {
        const cells = rows.map(r => r.children[c] && r.children[c].textContent.trim());
        if (cells.every(x => x && NUM.test(x))) {
          const ch = buildChart({ type: 'bar', title: hs[c], labels: rows.map(r => r.children[0].textContent.trim()), values: cells.map(num) });
          (tb.closest('.table-scroll-wrap') || tb).before(ch);
          return;
        }
      }
    }
  }
  const _rm = renderMarkdownHTML;
  window.renderMarkdownHTML = function (raw, fs, pe) {
    const sp = [];
    const txt = String(raw || '').replace(/```chart\s*([\s\S]*?)```/g, (m, j) => {
      try { sp.push(JSON.parse(j.trim())); return '\n\n<div data-chart="' + (sp.length - 1) + '"></div>\n\n'; } catch { return ''; }
    });
    const html = _rm(txt, fs, pe);
    if (!sp.length && !html.includes('<table')) return html;
    const d = document.createElement('div');
    d.innerHTML = html;
    d.querySelectorAll('[data-chart]').forEach(n => n.replaceWith(buildChart(sp[+n.dataset.chart])));
    if (!sp.length) autoChart(d);
    return d.innerHTML;
  };

  /* التقارير الطويلة تظهر مختصرة مع زر «عرض كاملاً» */
  const _rw = renderWorkspaceReports;
  window.renderWorkspaceReports = function (b) {
    _rw(b);
    document.querySelectorAll('#wsReportsList .md-rich').forEach(m => {
      if (m.textContent.length < 700) return;
      m.classList.add('rcap');
      const bt = document.createElement('button');
      bt.className = 'exp-btn rmore';
      bt.textContent = 'عرض التقرير كاملاً';
      bt.onclick = () => { const o = m.classList.toggle('rcap'); bt.textContent = o ? 'عرض التقرير كاملاً' : 'إخفاء'; };
      m.after(bt);
    });
  };

  /* ===== 6) تنظيف لمرة واحدة ===== */
  if (!S.v2) {
    S.v2 = 1;
    if (S.lang === 'en') S.lang = 'ar';
    try { localStorage.removeItem('logos_deleted_files'); } catch {}
    save();
    const ls = $('[data-k=lang]');
    if (ls) ls.value = S.lang;
    applyUI();
  }
})();

/* ===== تصدير الملفات بتصميم أنيق: PDF / Excel / Word ===== */
(function () {
  const LOGO = '<svg viewBox="0 0 64 64" width="30" height="30" fill="none"><path d="M17 50L32 14L47 50M13 50H22M42 50H51" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const CUR = { IQD: 'دينار عراقي', USD: 'دولار أمريكي' };
  const TITLE = 'تقرير حالة المؤسسة التجارية';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const today = () => new Date().toLocaleDateString('ar-IQ', { year: 'numeric', month: 'long', day: 'numeric' });
  function meta() {
    const p = activeWorkspace || generalContextProject;
    return { name: p ? p.name : 'LOGOS', sector: p ? (SECTOR_NAMES[p.industry] || p.industry || '') : '', loc: p ? (p.location || '') : '', cur: p ? (CUR[p.currency] || p.currency || '') : '' };
  }
  const specsOf = el => [...el.querySelectorAll('[data-spec]')].map(x => { try { return JSON.parse(x.dataset.spec); } catch { return null; } }).filter(Boolean);

  const DCSS = `.rp{direction:rtl;font-family:'Cairo',Arial,sans-serif;background:#fff;color:#0f172a;width:794px;padding-bottom:18px;font-size:14px;line-height:1.9}
.rp .hd{background:linear-gradient(135deg,#000,#0b2a44);color:#fff;padding:22px 28px;display:flex;align-items:center;gap:16px}
.rp .lg{width:54px;height:54px;border-radius:14px;background:#000;border:2px solid rgba(255,255,255,.35);display:flex;align-items:center;justify-content:center;flex:none}
.rp .wm{font-size:22px;font-weight:800;letter-spacing:6px;line-height:1.3}.rp .sb{font-size:12px;color:#7dd3fc}
.rp .dt{margin-inline-start:auto;font-size:12px;color:#cbd5e1}
.rp .bar{height:4px;background:linear-gradient(90deg,#38BDF8,#10B981,#F59E0B)}
.rp .tt{padding:20px 28px 6px}.rp .tt h1{margin:0;font-size:24px;color:#0b2a44}
.rp .ch{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.rp .ch span{background:#eef6fb;border:1px solid #cfe5f3;color:#0b3b5a;border-radius:999px;padding:1px 12px;font-size:12px;font-weight:700}
.rp .tip{margin:8px 28px 0;padding:8px 14px;border-radius:10px;background:#f8fafc;border:1px dashed #cbd5e1;color:#475569;font-size:12px}
.rp .bd{padding:6px 28px}
.rp .bd h1,.rp .bd h2,.rp .bd h3{font-size:17px;color:#0b3b5a;border-inline-start:4px solid #38BDF8;background:#f1f7fb;padding:5px 12px;border-radius:8px;margin:16px 0 8px}
.rp .bd strong{color:#b45309}.rp .bd p,.rp .bd li{margin:4px 0}
.rp .bd table{width:100%;border-collapse:collapse;font-size:12.5px;margin:10px 0}
.rp .bd th{background:#0b2a44;color:#fff;padding:7px 9px;text-align:start}
.rp .bd td{padding:7px 9px;border-bottom:1px solid #e2e8f0}.rp .bd tr:nth-child(even) td{background:#f8fafc}
.rp .bd blockquote{margin:10px 0;padding:8px 14px;background:#fffbeb;border-inline-start:4px solid #F59E0B;border-radius:8px}
.rp .rp-chart{background:#fbfdff}
.rp .kp{display:flex;gap:10px;padding:12px 28px 0}
.rp .kp div{flex:1;border:1px solid #dbe7f0;border-top:3px solid #38BDF8;border-radius:12px;padding:8px 12px;background:#f8fbfd}
.rp .kp b{display:block;font-size:19px;color:#0b2a44}.rp .kp small{color:#64748b;font-size:11.5px}
.rp .ft{margin:14px 28px 0;padding-top:8px;border-top:2px solid #e2e8f0;font-size:11.5px;color:#64748b;display:flex;justify-content:space-between}`;

  function kpi(el) {
    const s = specsOf(el)[0];
    if (!s) return '';
    const V = (s.values || []).map(Number);
    return '<div class="kp">' + V.slice(0, 3).map((v, i) => `<div><small>${esc((s.labels || [])[i] || '')}</small><b>${v.toLocaleString('en-US', { maximumFractionDigits: 1 })}</b></div>`).join('') + '</div>';
  }
  const refNo = () => 'LG-' + new Date().toISOString().slice(0, 10).replace(/-/g, '') + '-' + String(Date.now()).slice(-4);
  function docHTML(el) {
    const m = meta();
    return `<style>${DCSS}</style><div class="rp"><div class="hd"><div class="lg">${LOGO}</div><div><div class="wm">LOGOS</div><div class="sb">منظومة R.A.M.I لذكاء الأعمال والمالية</div></div><div class="dt">${today()}</div></div><div class="bar"></div>
<div class="tt"><h1>${TITLE}</h1><div class="ch"><span>${esc(m.name)}</span>${m.sector ? `<span>${esc(m.sector)}</span>` : ''}${m.loc ? `<span>${esc(m.loc)}</span>` : ''}${m.cur ? `<span>${esc(m.cur)}</span>` : ''}<span>رقم التقرير: ${refNo()}</span></div></div>${kpi(el)}
<div class="tip">كيف تقرأ التقرير: الشريط الأطول يعني رقماً أكبر، والأحمر يعني خسارة أو نقصاً، والدائرة تُظهر حصة كل جزء من المجموع.</div>
<div class="bd">${el.innerHTML}</div><div class="ft"><span>أُعدّ بواسطة LOGOS — R.A.M.I</span><span>${esc(m.name)}</span></div></div>`;
  }

  async function makePdf(el) {
    const host = document.createElement('div');
    host.style.cssText = 'position:fixed;left:-10000px;top:0;width:794px;background:#fff;z-index:-1';
    host.innerHTML = docHTML(el);
    document.body.append(host);
    try {
      await new Promise(r => setTimeout(r, 150));
      return await html2pdf().set({
        margin: [8, 0, 12, 0],
        html2canvas: { scale: 2, useCORS: true, backgroundColor: '#ffffff' },
        jsPDF: { unit: 'mm', format: 'a4' },
        pagebreak: { mode: ['css', 'legacy'], avoid: ['tr', '.rp-chart', 'h2', 'h3'] }
      }).from(host.querySelector('.rp')).toPdf().get('pdf').then(p => {
        const n = p.internal.getNumberOfPages();
        for (let i = 1; i <= n; i++) { p.setPage(i); p.setFontSize(8); p.setTextColor(120); p.text('LOGOS  |  ' + i + ' / ' + n, 105, 291, { align: 'center' }); }
      }).outputPdf('blob');
    } finally { host.remove(); }
  }

  function makeXlsx(el) {
    const m = meta(), wb = XLSX.utils.book_new();
    const cov = XLSX.utils.aoa_to_sheet([['Λ  LOGOS — R.A.M.I'], [TITLE], [], ['المؤسسة', m.name], ['القطاع', m.sector], ['السوق', m.loc], ['العملة', m.cur], ['التاريخ', today()]]);
    cov['!cols'] = [{ wch: 22 }, { wch: 42 }];
    XLSX.utils.book_append_sheet(wb, cov, 'الغلاف');
    const sp = specsOf(el);
    if (sp.length) {
      const a = [['الرسوم البيانية — الشريط الأطول يعني رقماً أكبر']];
      sp.forEach(s => {
        a.push([], [s.title || 'رسم'], ['البند', 'القيمة', 'الشكل']);
        const V = (s.values || []).map(Number), mx = Math.max(...V.map(Math.abs), 1), sum = V.reduce((p, q) => p + Math.abs(q), 0) || 1;
        V.forEach((v, i) => a.push([(s.labels || [])[i] || '', v, '█'.repeat(Math.max(1, Math.round(Math.abs(v) / mx * 25))) + (s.type === 'pie' ? '  ' + Math.round(Math.abs(v) / sum * 100) + '%' : '')]));
      });
      const ws = XLSX.utils.aoa_to_sheet(a);
      ws['!cols'] = [{ wch: 28 }, { wch: 16 }, { wch: 40 }];
      XLSX.utils.book_append_sheet(wb, ws, 'الرسوم');
    }
    el.querySelectorAll('table').forEach((t, i) => {
      const ws = XLSX.utils.table_to_sheet(t);
      ws['!cols'] = Array(10).fill({ wch: 24 });
      XLSX.utils.book_append_sheet(wb, ws, 'جدول ' + (i + 1));
    });
    if (wb.SheetNames.length === 1) {
      const lines = el.innerText.split('\n').filter(l => l.trim()).map(l => [l.trim()]);
      XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet([['التقرير'], ...lines]), 'التقرير');
    }
    wb.Workbook = { Views: [{ RTL: true }] };
    return new Blob([XLSX.write(wb, { bookType: 'xlsx', type: 'array' })], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
  }

  function chartTbl(s) {
    const C = ['#38BDF8', '#10B981', '#F59E0B', '#A78BFA', '#F472B6', '#FB7185'], V = (s.values || []).map(Number);
    const mx = Math.max(...V.map(Math.abs), 1), sum = V.reduce((a, b) => a + Math.abs(b), 0) || 1;
    return `<p style="font-weight:bold;color:#0b3b5a;margin:12px 0 4px">${esc(s.title || '')}</p><table width="100%" style="border-collapse:collapse">` + V.map((v, i) => {
      const w = Math.max(3, Math.round(Math.abs(v) / mx * 100));
      return `<tr><td width="28%" style="padding:3px 6px">${esc((s.labels || [])[i] || '')}</td><td width="54%"><table width="${w}%"><tr><td height="14" bgcolor="${v < 0 ? '#EF4444' : C[i % 6]}"></td></tr></table></td><td width="18%" style="padding:3px 6px"><b>${s.type === 'pie' ? Math.round(Math.abs(v) / sum * 100) + '%' : v.toLocaleString('en-US')}</b></td></tr>`;
    }).join('') + '</table>';
  }

  function makeDoc(el) {
    const m = meta(), c = el.cloneNode(true);
    c.querySelectorAll('table').forEach(t => t.setAttribute('border', '1'));
    c.querySelectorAll('[data-spec]').forEach(n => { try { n.outerHTML = chartTbl(JSON.parse(n.dataset.spec)); } catch { n.remove(); } });
    const head = `<table width="100%" style="border-collapse:collapse"><tr><td width="70" bgcolor="#000000" align="center" style="padding:10px"><span style="font-size:30pt;color:#ffffff;font-weight:bold">Λ</span></td><td bgcolor="#0b2a44" style="padding:10px 16px;color:#ffffff"><div style="font-size:20pt;font-weight:bold;letter-spacing:4px">LOGOS</div><div style="font-size:9pt;color:#7dd3fc">منظومة R.A.M.I لذكاء الأعمال والمالية</div></td><td bgcolor="#0b2a44" align="left" style="color:#cbd5e1;font-size:9pt;padding:10px">${today()}</td></tr><tr><td colspan="3" height="4" bgcolor="#38BDF8"></td></tr></table>`;
    const html = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" dir="rtl"><head><meta charset="utf-8"><style>body{direction:rtl;font-family:Cairo,Arial,sans-serif;font-size:12pt;color:#0f172a}h1,h2,h3{color:#0b3b5a;border-right:4px solid #38BDF8;padding-right:8px}th{background:#0b2a44;color:#ffffff;padding:5px}td{padding:4px}</style></head><body>${head}<h1 style="border:0;color:#0b2a44">${TITLE}</h1><p style="color:#475569">${esc(m.name)} ${m.sector ? '— ' + esc(m.sector) : ''} ${m.loc ? '— ' + esc(m.loc) : ''} ${m.cur ? '— ' + esc(m.cur) : ''}</p>${c.innerHTML}<hr><p style="color:#64748b;font-size:9pt">أُعدّ بواسطة LOGOS — R.A.M.I</p></body></html>`;
    return new Blob(['\ufeff', html], { type: 'application/msword' });
  }

  window.__lg = { docHTML, meta, specsOf, esc, today };
  window.generateFileBlobForFormat = async function (el, format, base) {
    const nm = (meta().name || 'LOGOS').replace(/[^\w\u0600-\u06FF-]+/g, '_');
    const fb = `${nm}_${base || 'Report'}_${new Date().toISOString().slice(0, 10)}`;
    const out = (b, ext, fmt, label) => ({ filename: fb + '.' + ext, url: URL.createObjectURL(b), size: b.size, format: fmt, label });
    try {
      if (format === 'xlsx' && window.XLSX) return out(makeXlsx(el), 'xlsx', 'xlsx', 'EXCEL (XLSX)');
      if (format === 'docx') return out(makeDoc(el), 'doc', 'docx', 'WORD (DOC)');
      if (window.html2pdf) return out(await makePdf(el), 'pdf', 'pdf', 'PDF');
    } catch (e) { console.error(e); }
    return out(new Blob([el.innerText], { type: 'text/plain;charset=utf-8' }), 'txt', 'pdf', 'TEXT');
  };
})();

/* ===== سجل المحادثات + رفع بلا تحليل لحظي + معالجة خطأ 502 + حذف الإنجليزية ===== */
(function () {
  L.ar.uploaded = 'تم الرفع بنجاح';
  L.en.uploaded = 'Uploaded';

  /* التحليل عند الرفع صار خياراً (متوقف افتراضياً) */
  const chk = $('#autoAnalyzeChk');
  if (chk) { chk.checked = !!S.autoAn; chk.addEventListener('change', () => { S.autoAn = chk.checked; save(); }); }
  const nm = $('#nbMenu'), om = nm.onclick;
  nm.onclick = () => {
    om();
    const shb = document.querySelector('.shb');
    const b = document.createElement('button');
    b.className = 'shr';
    const set = () => { b.innerHTML = '<span class="sp">تحليل الملف فور رفعه: ' + (chk && chk.checked ? 'مفعّل' : 'متوقف') + '</span>'; };
    set();
    b.onclick = () => { if (chk) { chk.checked = !chk.checked; S.autoAn = chk.checked; save(); set(); } };
    shb.insertBefore(b, shb.querySelector('.shh'));
  };

  /* سجل المحادثات (المحادثات العامة تُحفظ في الجهاز) */
  const KEY = 'logos_chats';
  let cur = null;
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } };
  const put = a => { try { localStorage.setItem(KEY, JSON.stringify(a.slice(0, 40))); } catch {} };
  function saveChat() {
    if (activeWorkspace || !H.length) return;
    if (!cur) cur = 'c' + Date.now();
    const first = (H.find(m => m.role === 'user') || {}).content || 'محادثة';
    const c = { id: cur, title: String(first).replace(/\s+/g, ' ').slice(0, 40), t: Date.now(), msgs: H.slice(-40).map(m => ({ role: m.role, content: String(m.content || '').slice(0, 6000) })) };
    put([c, ...load().filter(x => x.id !== cur)]);
  }
  function restore(c) {
    if (activeWorkspace) exitWorkspace();
    H = [];
    msgs.innerHTML = '';
    c.msgs.forEach(m => { addMsg(m.role === 'user' ? 'user' : 'ai', m.content); H.push({ role: m.role, content: m.content }); });
    cur = c.id;
    setState('idle');
    scr();
  }
  ['exitWorkspace', 'openWorkspace'].forEach(n => { const f = window[n]; window[n] = function () { cur = null; return f.apply(this, arguments); }; });
  const nn = $('#nbNew'), on = nn.onclick;
  nn.onclick = () => { cur = null; on(); };
  const nt = $('#nbTitle'), ot = nt.onclick;
  const SV = p => `<svg viewBox="0 0 24 24">${p}</svg>`;
  nt.onclick = () => {
    ot();
    const shb = document.querySelector('.shb'), list = load().slice(0, 12);
    const hd = [...shb.querySelectorAll('.shh')].find(x => x.textContent === 'المشاريع');
    if (!list.length || !hd) return;
    const h = document.createElement('div');
    h.className = 'shh';
    h.textContent = 'سجل المحادثات';
    shb.insertBefore(h, hd);
    list.forEach(c => {
      const w = document.createElement('div');
      w.style.cssText = 'display:flex;align-items:center';
      const b = document.createElement('button');
      b.className = 'shr';
      b.style.flex = '1';
      b.innerHTML = SV('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>') + '<span class="sp"></span>';
      b.querySelector('.sp').textContent = c.title;
      if (c.id === cur) b.classList.add('cur');
      b.onclick = () => { document.querySelector('.sh').classList.remove('on'); restore(c); };
      const d = document.createElement('button');
      d.className = 'shd';
      d.setAttribute('aria-label', 'حذف المحادثة');
      d.innerHTML = SV('<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>');
      d.onclick = () => { put(load().filter(x => x.id !== c.id)); if (cur === c.id) cur = null; w.remove(); };
      w.append(b, d);
      shb.insertBefore(w, hd);
    });
  };

  const SHORT = 'اكتب نظرة عامة قصيرة (أقل من 100 كلمة): نظرة عامة، أهم الأرقام مع رسم، و3 حلول عامة.';
  const _s = send;
  window.send = async function (o) {
    const pt = o && o.promptText;
    if (pt && pt.startsWith('تم رفع الملف') && !(chk && chk.checked)) return; // رفع فقط بلا تحليل
    if (pt && pt.startsWith('قم بتحليل ملف')) o = { ...o, tier: 'concise', promptText: pt.replace('واستخرج أهم المؤشرات والحلول.', SHORT) };
    const r = await _s(o);
    saveChat();
    return r;
  };

  /* خطأ 502: إعادة المحاولة تلقائياً، ثم بطلب أخف، ثم رسالة واضحة */
  const _api = api;
  window.api = async function (p, o) {
    const chat = String(p).startsWith('/api/chat');
    let err;
    for (let i = 0; i < 3; i++) {
      try {
        let oo = o;
        if (i === 2 && chat && o && typeof o.body === 'string') {
          try {
            const b = JSON.parse(o.body);
            const lean = x => String(x || '').split('\n[')[0].slice(0, 2500);
            b.message = lean(b.message);
            b.prompt = lean(b.prompt);
            b.history = (b.history || []).slice(-2).map(m => ({ ...m, content: String(m.content || '').slice(0, 800) }));
            oo = { ...o, body: JSON.stringify(b) };
          } catch {}
        }
        return await _api(p, oo);
      } catch (e) {
        err = e;
        if (e.name === 'AbortError' || !chat || !/^50[234]/.test(e.message)) throw e;
        await new Promise(r => setTimeout(r, 1500));
      }
    }
    throw new Error('الخادم مشغول أو متوقف مؤقتاً (رمز ' + err.message.slice(0, 3) + '). انتظر دقيقة ثم أعد المحاولة.');
  };
})();

/* ===== صيغ إضافية للتقارير: صفحة HTML وعرض PowerPoint، وكلها بشعار لامبدا ===== */
(function () {
  const _g = window.generateFileBlobForFormat, g = window.__lg;
  const mk = (b, ext, fmt, label, base) => {
    const nm = (g.meta().name || 'LOGOS').replace(/[^\w\u0600-\u06FF-]+/g, '_');
    return { filename: `${nm}_${base || 'Report'}_${new Date().toISOString().slice(0, 10)}.${ext}`, url: URL.createObjectURL(b), size: b.size, format: fmt, label };
  };
  const loadPptx = () => window.PptxGenJS ? Promise.resolve() : new Promise((ok, no) => {
    const s = document.createElement('script');
    s.src = 'https://cdnjs.cloudflare.com/ajax/libs/pptxgenjs/3.12.0/pptxgen.bundle.js';
    s.onload = ok; s.onerror = no;
    document.head.append(s);
  });

  async function makePptx(el) {
    await loadPptx();
    const m = g.meta(), p = new PptxGenJS();
    p.layout = 'LAYOUT_WIDE';
    p.rtlMode = true;
    const band = (s, t) => {
      s.addShape(p.ShapeType.rect, { x: 0, y: 0, w: '100%', h: 0.95, fill: { color: '000000' } });
      s.addShape(p.ShapeType.rect, { x: 0, y: 0.95, w: '100%', h: 0.06, fill: { color: '38BDF8' } });
      s.addText('Λ', { x: 12.2, y: 0.12, w: 0.7, h: 0.7, fontSize: 30, bold: true, color: 'FFFFFF', align: 'center', valign: 'middle', line: { color: 'FFFFFF', width: 1.5 } });
      s.addText('LOGOS', { x: 9.6, y: 0.12, w: 2.5, h: 0.7, fontSize: 18, bold: true, color: 'FFFFFF', charSpacing: 6, align: 'right' });
      s.addText(t, { x: 0.5, y: 0.15, w: 8.8, h: 0.65, fontSize: 20, bold: true, color: '7DD3FC', align: 'right', rtlMode: true });
    };
    const c0 = p.addSlide();
    c0.background = { color: '000000' };
    c0.addText('Λ', { x: 5.9, y: 0.7, w: 1.5, h: 1.5, fontSize: 64, bold: true, color: 'FFFFFF', align: 'center', valign: 'middle', line: { color: 'FFFFFF', width: 2.5 } });
    c0.addText('LOGOS', { x: 3, y: 2.4, w: 7.3, h: 0.7, fontSize: 30, bold: true, color: 'FFFFFF', charSpacing: 12, align: 'center' });
    c0.addText('تقرير حالة المؤسسة التجارية', { x: 1.5, y: 3.4, w: 10.3, h: 0.9, fontSize: 32, bold: true, color: '7DD3FC', align: 'center', rtlMode: true });
    c0.addText([m.name, m.sector, m.loc, m.cur].filter(Boolean).join('  •  '), { x: 1.5, y: 4.5, w: 10.3, h: 0.6, fontSize: 18, color: 'E2E8F0', align: 'center', rtlMode: true });
    c0.addText(g.today(), { x: 1.5, y: 5.2, w: 10.3, h: 0.5, fontSize: 14, color: '94A3B8', align: 'center', rtlMode: true });

    g.specsOf(el).forEach(c => {
      const s = p.addSlide();
      band(s, c.title || 'رسم بياني');
      const pie = c.type === 'pie' || c.type === 'donut';
      s.addChart(pie ? p.charts.DOUGHNUT : p.charts.BAR, [{ name: c.title || '', labels: (c.labels || []).map(String), values: (c.values || []).map(Number) }], {
        x: 0.7, y: 1.3, w: 11.9, h: 5.6, barDir: 'bar', showValue: !pie, showPercent: pie, showLegend: pie, legendPos: 'r',
        chartColors: ['38BDF8', '10B981', 'F59E0B', 'A78BFA', 'F472B6', 'FB7185'], catAxisLabelFontSize: 14, valAxisLabelFontSize: 12, dataLabelFontSize: 13
      });
    });

    const tb = el.querySelector('table');
    if (tb) {
      const s = p.addSlide();
      band(s, 'الجدول');
      const rows = [...tb.querySelectorAll('tr')].slice(0, 10).map((r, i) => [...r.children].map(c => ({ text: c.textContent.trim(), options: { bold: i === 0, color: i === 0 ? 'FFFFFF' : '0F172A', fill: { color: i === 0 ? '0B2A44' : (i % 2 ? 'FFFFFF' : 'F1F7FB') }, align: 'right', rtlMode: true, fontSize: 13 } })));
      s.addTable(rows, { x: 0.6, y: 1.3, w: 12.1, border: { type: 'solid', color: 'D5E1EA', pt: 0.75 } });
    }

    const secs = [];
    let cur = null;
    el.querySelectorAll('h1,h2,h3,p,li').forEach(n => {
      if (n.closest('table,[data-spec]')) return;
      const t = n.textContent.trim();
      if (!t) return;
      if (/^H/.test(n.tagName)) { cur = { t, items: [] }; secs.push(cur); }
      else { if (!cur) { cur = { t: 'ملخص', items: [] }; secs.push(cur); } cur.items.push(t.slice(0, 220)); }
    });
    secs.filter(x => x.items.length).slice(0, 5).forEach(x => {
      const s = p.addSlide();
      band(s, x.t.slice(0, 60));
      s.addText(x.items.slice(0, 7).map(t => ({ text: t, options: { bullet: true, breakLine: true } })), { x: 0.7, y: 1.3, w: 11.9, h: 5.6, fontSize: 17, color: '0F172A', align: 'right', rtlMode: true, valign: 'top', paraSpaceAfter: 8 });
    });
    return await p.write({ outputType: 'blob' });
  }

  window.generateFileBlobForFormat = async function (el, format, base) {
    try {
      if (format === 'html') {
        const extra = '<style>body{margin:0;background:#e9eef3}.rp{width:100%!important;max-width:820px;margin:0 auto;box-shadow:0 0 30px rgba(0,0,0,.12)}@media print{body{background:#fff}.rp{box-shadow:none}}</style>';
        const html = `<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>تقرير LOGOS</title>${extra}</head><body>${g.docHTML(el)}</body></html>`;
        return mk(new Blob([html], { type: 'text/html;charset=utf-8' }), 'html', 'html', 'HTML', base);
      }
      if (format === 'pptx') return mk(await makePptx(el), 'pptx', 'pptx', 'POWERPOINT', base);
    } catch (e) { console.error(e); toast('تعذّر إنشاء هذه الصيغة، جرّب PDF', 1); }
    return _g(el, format, base);
  };

  /* أزرار الصيغتين الإضافيتين بجانب PDF / Excel / Word */
  const add = s => {
    if (s.dataset.x) return;
    s.dataset.x = 1;
    [['html', '🌐 صفحة'], ['pptx', '📽️ عرض']].forEach(([k, l]) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'exp-btn';
      b.textContent = l;
      b.onclick = () => { const c = (s.closest('.bub,.panel-card') || document).querySelector('.md-rich'); if (c) exportElementContent(c, k, 'Report'); };
      s.append(b);
    });
  };
  const scan = () => document.querySelectorAll('.export-strip').forEach(add);
  new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
  scan();
})();
