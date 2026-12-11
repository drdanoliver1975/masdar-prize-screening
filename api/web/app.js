/* Zayed Sustainability Prize · AI screening prototype — single-page UI (React 18 + htm, no build step).
   Visual system, user menu and colour mode follow Red Bear: Proposal Engine.
   Signs in with Entra ID (MSAL) and calls the Azure Functions API on the same origin. */
(function () {
  const { useState, useEffect, useRef, useCallback } = React;
  const html = htm.bind(React.createElement);

  /* ------------------------------------------------------------------ auth + api */
  const Auth = {
    cfg: null, msal: null, account: null,
    async init(cfg) {
      this.cfg = cfg;
      if (cfg.authMode !== 'entra') return;
      this.msal = new msal.PublicClientApplication({
        auth: { clientId: cfg.clientId, authority: 'https://login.microsoftonline.com/' + cfg.tenantId,
          redirectUri: location.origin + '/redirect.html', postLogoutRedirectUri: location.origin + '/' },
        cache: { cacheLocation: 'sessionStorage' }
      });
      await this.msal.initialize();
      const res = await this.msal.handleRedirectPromise();
      if (res && res.account) this.msal.setActiveAccount(res.account);
      this.account = this.msal.getActiveAccount() || this.msal.getAllAccounts()[0] || null;
      if (this.account) this.msal.setActiveAccount(this.account);
    },
    signedIn() { return this.cfg.authMode === 'entra' ? !!this.account : !!localStorage.getItem('zsp.demoUser'); },
    async signIn(demoOid) {
      if (this.cfg.authMode === 'entra') return this.msal.loginRedirect({ scopes: [this.cfg.apiScope] });
      localStorage.setItem('zsp.demoUser', demoOid);
    },
    async signOut() {
      if (this.cfg.authMode === 'entra') return this.msal.logoutRedirect({ account: this.account });
      localStorage.removeItem('zsp.demoUser');
    },
    async headers() {
      if (this.cfg.authMode !== 'entra') return { 'X-Demo-User': localStorage.getItem('zsp.demoUser') || '' };
      const req = { scopes: [this.cfg.apiScope], account: this.account };
      try { const r = await this.msal.acquireTokenSilent(req); return { Authorization: 'Bearer ' + r.accessToken }; }
      catch (e) { await this.msal.acquireTokenRedirect(req); return {}; }
    }
  };

  async function api(method, path, body) {
    const h = await Auth.headers();
    const r = await fetch('/api/' + path, { method, headers: { ...h, ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body ? JSON.stringify(body) : undefined });
    const ct = r.headers.get('content-type') || '';
    const data = ct.includes('json') ? await r.json() : await r.blob();
    if (!r.ok) { const e = new Error((data && data.error) || ('Request failed (' + r.status + ')')); e.status = r.status; throw e; }
    return data;
  }
  const GET = (p) => api('GET', p), POST = (p, b) => api('POST', p, b || {}), PUT = (p, b) => api('PUT', p, b || {});

  /* ------------------------------------------------------------------ theme */
  function applyTheme(t) {
    localStorage.setItem('zsp.theme', t);
    if (t === 'system') delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = t;
  }

  /* ------------------------------------------------------------------ small building blocks */
  const Badge = ({ tone = 'neutral', children, title }) => html`<span className=${'badge ' + tone} title=${title}>${children}</span>`;
  const Card = ({ title, sub, actions, children, className = '' }) => html`<section className=${'card ' + className}>
    ${(title || actions) && html`<header className="card-h"><div><h3>${title}</h3>${sub && html`<p className="muted">${sub}</p>`}</div>${actions && html`<div className="row gap wrap">${actions}</div>`}</header>`}
    ${children}</section>`;
  const Field = ({ label, children, hint }) => html`<label className="field"><span>${label}</span>${children}${hint && html`<small className="muted">${hint}</small>`}</label>`;
  const PageHead = ({ title, intro, actions }) => html`<div className="page-h"><div><h1>${title}</h1>${intro && html`<p className="lead">${intro}</p>`}</div>${actions && html`<div className="row gap wrap">${actions}</div>`}</div>`;
  const Modal = ({ title, onClose, children, footer }) => html`<div className="scrim" onClick=${onClose}>
    <div className="modal" role="dialog" aria-label=${title} onClick=${(e) => e.stopPropagation()}>
      <header className="card-h"><h3>${title}</h3><button className="btn subtle" onClick=${onClose} aria-label="Close">✕</button></header>
      <div>${children}</div>${footer && html`<footer className="row gap end">${footer}</footer>`}</div></div>`;
  const Mark = () => html`<div className="mark" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 19c0-8 6-13 16-14-1 9-6 15-16 14z" fill="var(--brand-ink)"/><path d="M4 19C8 14 11 11 16 9" stroke="var(--brand)" stroke-width="1.6" fill="none"/></svg></div>`;

  const stageTone = (s) => ({ Submitted: 'neutral', Screening: 'info', Analysing: 'info', 'In review': 'warning', Decided: 'success' }[s] || 'neutral');
  const eligTone = (e) => ({ Eligible: 'success', Check: 'warning', Ineligible: 'danger' }[e] || 'neutral');
  const statusTone = (s) => ({ Pass: 'success', Warn: 'warning', Fail: 'danger' }[s] || 'neutral');
  const assessTone = (a) => ({ Supported: 'success', 'Partly supported': 'warning', Unsupported: 'danger', Contradicted: 'danger', Evidenced: 'success', 'Weak evidence': 'warning', 'No evidence': 'danger' }[a] || 'neutral');
  const sevTone = (s) => ({ High: 'danger', Medium: 'warning', Low: 'neutral' }[s] || 'neutral');
  const qualTone = (q) => ({ Exceptional: 'success', Good: 'info', Poor: 'danger' }[q] || 'neutral');
  const decTone = (d) => ({ 'Shortlist for jury': 'success', 'Request more information': 'warning', 'Do not progress': 'danger' }[d] || 'neutral');
  const fmt = (n) => (n === null || n === undefined || n === '') ? '—' : Number(n).toLocaleString('en-GB');
  const when = (s) => s ? new Date(s).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '—';
  const initials = (n) => (n || '?').replace(/^Dr /, '').split(' ').filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase();

  /* ------------------------------------------------------------------ app shell */
  const NAV = [
    ['Screening', [['home', 'Applications'], ['new', 'New submission', 'intake'], ['queue', 'My review queue']]],
    ['Insights', [['usage', 'AI usage and cost', 'intake']]],
    ['Admin', [['users', 'Users and roles', 'intake'], ['settings', 'Criteria and AI settings']]]
  ];
  const PIPE = ['Submitted', 'Screening', 'Analysing', 'In review', 'Decided'];
  const PIPE_LABEL = { Submitted: 'Intake', Screening: 'Eligibility', Analysing: 'AI analysis', 'In review': 'Review and scoring', Decided: 'Decision' };

  function App() {
    const [cfg, setCfg] = useState(null);
    const [me, setMe] = useState(null);
    const [err, setErr] = useState('');
    const [route, setRoute] = useState(location.hash.slice(1) || 'home');
    const [toast, setToast] = useState('');
    const [navOpen, setNavOpen] = useState(false);
    const [current, setCurrent] = useState(null); // application being viewed, for the stage bar

    useEffect(() => {
      (async () => {
        try {
          const c = await fetch('/api/config').then((r) => r.json());
          await Auth.init(c); setCfg(c);
          if (Auth.signedIn()) await loadMe();
        } catch (e) { setErr(e.message); }
      })();
      const f = () => setRoute(location.hash.slice(1) || 'home');
      window.addEventListener('hashchange', f); return () => window.removeEventListener('hashchange', f);
    }, []);
    const loadMe = async () => {
      try { const m = await GET('me'); setMe(m); if (m.theme) applyTheme(m.theme); setErr(''); }
      catch (e) { setErr(e.message); if (e.status === 401 && Auth.cfg.authMode !== 'entra') localStorage.removeItem('zsp.demoUser'); }
    };
    const go = (r) => { location.hash = r; setNavOpen(false); window.scrollTo(0, 0); };
    const say = (t) => { setToast(t); clearTimeout(say._t); say._t = setTimeout(() => setToast(''), 3500); };

    if (!cfg) return html`<div className="loading">${err || 'Loading…'}</div>`;
    if (!Auth.signedIn() || (!me && !err)) return html`<${SignIn} cfg=${cfg} onDone=${loadMe}/>`;
    if (!me) return html`<${SignIn} cfg=${cfg} onDone=${loadMe} error=${err}/>`;

    const isIntake = me.roles.includes('Prize.Admin') || me.roles.includes('Prize.Intake');
    const isAdmin = me.roles.includes('Prize.Admin');
    const [base, arg, sub] = route.split('/');
    const ctx = { cfg, me, go, say, isIntake, isAdmin, setCurrent, reloadMe: loadMe };
    let screen;
    if (base === 'app' && arg) screen = html`<${AppDetail} key=${arg} id=${arg} tab=${sub || 'overview'} ...${ctx}/>`;
    else if (base === 'new') screen = isIntake ? html`<${NewSubmission} ...${ctx}/>` : html`<${Denied}/>`;
    else if (base === 'queue') screen = html`<${Home} ...${ctx} queue=${true}/>`;
    else if (base === 'usage') screen = isIntake ? html`<${Usage} ...${ctx}/>` : html`<${Denied}/>`;
    else if (base === 'users') screen = isIntake ? html`<${Users} ...${ctx}/>` : html`<${Denied}/>`;
    else if (base === 'settings') screen = html`<${Settings} ...${ctx}/>`;
    else if (base === 'profile') screen = html`<${Profile} ...${ctx}/>`;
    else screen = html`<${Home} ...${ctx}/>`;
    const viewing = base === 'app' && current && current.id === arg ? current : null;
    const ci = viewing ? PIPE.indexOf(viewing.stage) : -1;

    return html`<div className="shell">
      <header className="topbar">
        <button className="btn subtle menu-btn" aria-label="Menu" onClick=${() => setNavOpen(!navOpen)}>☰</button>
        <${Mark}/>
        <div className="brand"><b>Zayed Sustainability Prize</b><span>AI screening · prototype</span></div>
        <div className="grow"></div>
        ${cfg.aiMode === 'simulated' && html`<${Badge} tone="warning" title="No Claude API key is configured, so analyses use an offline simulation">Simulated AI<//>`}
        <${Badge}>Cycle ${cfg.cycle}<//>
        <${UserMenu} me=${me} cfg=${cfg} go=${go} onTheme=${async (t) => { applyTheme(t); setMe({ ...me, theme: t }); try { await PUT('me/preferences', { theme: t }); } catch (e) { say(e.message); } }}
          onSwitch=${async (oid) => { localStorage.setItem('zsp.demoUser', oid); setMe(null); await loadMe(); go('home'); say('Viewing the prototype as another user'); }}
          onSignOut=${async () => { await Auth.signOut(); setMe(null); go('home'); }}/>
      </header>
      <nav className="stagebar" aria-label="Screening stage">
        ${PIPE.map((s, i) => { const st = ci < 0 ? 'todo' : i < ci || viewing.stage === 'Decided' ? 'done' : i === ci ? 'now' : 'todo';
          return html`<div key=${s} className=${'stage ' + st}><span className="dot">${st === 'done' ? '✓' : i + 1}</span><span className="sl">${PIPE_LABEL[s]}</span></div>`; })}
        <span className="ver">${viewing ? viewing.id + ' · ' + viewing.orgName : 'Screening pipeline'}</span>
      </nav>
      <div className="body">
        <aside className=${'nav' + (navOpen ? ' open' : '')}>
          ${NAV.map(([group, items]) => { const vis = items.filter(([, , need]) => need !== 'intake' || isIntake); return vis.length ? html`<div key=${group} className="navg"><div className="navt">${group}</div>
            ${vis.map(([r, l]) => html`<a key=${r} className=${base === r || (r === 'home' && base === 'app') ? 'on' : ''} href=${'#' + r} onClick=${() => setNavOpen(false)}>${l}</a>`)}</div>` : null; })}
          <p className="navfoot muted">Prototype · synthetic data<br/>Azure Functions · Entra ID<br/>${cfg.model} · ${fmt(cfg.tokenBudget)}-token budget</p>
        </aside>
        <main className="main">${screen}</main>
      </div>
      ${toast && html`<div className="toast" role="status">${toast}</div>`}
    </div>`;
  }

  function UserMenu({ me, cfg, go, onTheme, onSwitch, onSignOut }) {
    const [open, setOpen] = useState(false);
    const ref = useRef(null);
    useEffect(() => { const f = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); }; const k = (e) => { if (e.key === 'Escape') setOpen(false); }; const h = () => setOpen(false);
      document.addEventListener('mousedown', f); document.addEventListener('keydown', k); window.addEventListener('hashchange', h);
      return () => { document.removeEventListener('mousedown', f); document.removeEventListener('keydown', k); window.removeEventListener('hashchange', h); }; }, []);
    const theme = me.theme || 'system';
    return html`<div className="um" ref=${ref}><button className="avatar" onClick=${() => setOpen(!open)} aria-label="Account and settings" aria-expanded=${open}>${initials(me.name)}</button>
      ${open && html`<div className="um-pop">
        <b>${me.name}</b><span className="muted small">${me.email}</span>${me.jobTitle && html`<span className="muted small">${me.jobTitle}</span>`}
        <div className="row gap wrap">${me.roleLabels.map((r) => html`<${Badge} key=${r} tone=${r === 'Admin' ? 'brand' : 'neutral'}>${r}<//>`)}</div>
        <hr/><span className="muted small">Colour mode</span>
        <div className="seg" role="radiogroup" aria-label="Colour mode">${[['system', 'System'], ['light', 'Light'], ['dark', 'Dark']].map(([k, l]) => html`<button key=${k} role="radio" aria-checked=${theme === k} className=${theme === k ? 'on' : ''} onClick=${() => onTheme(k)}>${l}</button>`)}</div>
        <hr/><button className="btn subtle left" onClick=${() => { setOpen(false); go('profile'); }}>My profile</button>
        ${cfg.authMode === 'demo' && html`<hr/><span className="muted small">View the prototype as</span>
          ${cfg.demoUsers.map((u) => html`<button key=${u.oid} className="btn subtle left" disabled=${u.oid === me.oid} onClick=${() => { setOpen(false); onSwitch(u.oid); }}><span className="stack"><span>${u.name}</span><span className="muted small">${u.roleLabels.join(', ')}</span></span></button>`)}`}
        <hr/><button className="btn subtle left" onClick=${onSignOut}>Sign out</button></div>`}</div>`;
  }

  function SignIn({ cfg, onDone, error }) {
    const [who, setWho] = useState((cfg.demoUsers[0] || {}).oid);
    const [busy, setBusy] = useState(false);
    const entra = cfg.authMode === 'entra';
    return html`<div className="signin"><div className="signin-card">
      <div className="logos"><img src="/assets/masdar-logo.svg" alt="Masdar"/><img src="/assets/inception42-logo.svg" alt="Inception42"/></div>
      <h1>AI screening for the Zayed Sustainability Prize</h1>
      <p className="lead">Submit applications, check eligibility and evidence, review the AI's findings against the Prize criteria, and record your decision.</p>
      ${error && html`<div className="callout bad">${error}</div>`}
      ${!entra && html`<${Field} label="Prototype: sign in as"><select value=${who} onChange=${(e) => setWho(e.target.value)}>${cfg.demoUsers.map((u) => html`<option key=${u.oid} value=${u.oid}>${u.name} (${u.roleLabels.join(', ')})</option>`)}</select><//>`}
      <button className="btn primary big" disabled=${busy} onClick=${async () => { setBusy(true); await Auth.signIn(who); if (!entra) await onDone(); setBusy(false); }}>
        <svg viewBox="0 0 21 21" width="18" height="18" aria-hidden="true"><rect x="1" y="1" width="9" height="9" fill="#f25022"/><rect x="11" y="1" width="9" height="9" fill="#7fba00"/><rect x="1" y="11" width="9" height="9" fill="#00a4ef"/><rect x="11" y="11" width="9" height="9" fill="#ffb900"/></svg>
        ${busy ? 'Signing in…' : 'Sign in with Microsoft'}</button>
      <p className="muted small">${entra ? 'Access is limited to people assigned a Prize role (Admin, Intake officer or Reviewer) on this app in Entra ID.' : 'Demo sign-in for local testing. Deployed environments use Entra ID.'} All applications are synthetic.</p>
    </div></div>`;
  }

  const Denied = () => html`<div><${PageHead} title="Not available" intro="This screen is for Prize admins and intake officers."/></div>`;

  /* ------------------------------------------------------------------ home / queue */
  function Home({ me, go, isIntake, queue }) {
    const [apps, setApps] = useState(null);
    const [filter, setFilter] = useState('All');
    const [err, setErr] = useState('');
    useEffect(() => { let t; const load = () => GET('applications').then((d) => { setApps(d.applications); if (d.applications.some((a) => ['Screening', 'Analysing'].includes(a.stage))) t = setTimeout(load, 4000); }).catch((e) => setErr(e.message)); load(); return () => clearTimeout(t); }, []);
    if (!apps) return html`<div className="loading">${err || 'Loading applications…'}</div>`;
    let list = queue ? apps.filter((a) => a.assignedTo === me.oid) : apps;
    const counts = { All: list.length };
    PIPE.forEach((s) => { counts[s] = list.filter((a) => a.stage === s).length; });
    const shown = filter === 'All' ? list : list.filter((a) => a.stage === filter);
    return html`<div>
      <${PageHead} title=${queue ? 'My review queue' : 'Applications'} intro=${queue ? 'Applications assigned to you. Act on every AI finding, set your scores, then record a decision.' : 'Welcome, ' + me.name.replace(/^Dr /, '').split(' ')[0] + (me.roles.includes('Prize.Admin') || me.roles.includes('Prize.Intake') ? '. Every application in this cycle, from intake to decision.' : '. The applications assigned to you for review.')}
        actions=${isIntake && html`<button className="btn primary" onClick=${() => go('new')}>New submission</button>`}/>
      <div className="stats">
        <div className="stat"><b>${counts.Submitted + counts.Screening + counts.Analysing}</b><span>Submitted or in analysis</span></div>
        <div className="stat"><b>${counts['In review']}</b><span>Awaiting review</span></div>
        <div className="stat"><b>${counts.Decided}</b><span>Decided</span></div>
        <div className="stat"><b>${list.filter((a) => a.eligibility === 'Ineligible').length}</b><span>Failed eligibility</span></div>
      </div>
      <div className="row gap wrap" style=${{ marginBottom: '12px' }}>${['All', ...PIPE].map((s) => html`<button key=${s} className=${'btn sm' + (filter === s ? ' primary' : '')} onClick=${() => setFilter(s)}>${s === 'All' ? 'All' : PIPE_LABEL[s]} (${counts[s]})</button>`)}</div>
      <${Card}>${shown.length === 0 ? html`<div className="empty"><b>${queue ? 'Nothing assigned to you yet.' : 'No applications yet.'}</b>${isIntake && !queue && html`<p className="muted">Submit one of the ten synthetic applications to start.</p><button className="btn primary" onClick=${() => go('new')}>New submission</button>`}</div>` :
        html`<div className="scroll"><table className="tbl stack"><thead><tr><th>Reference</th><th>Organisation</th><th>Category</th><th>Eligibility</th><th className="num">AI suggested</th><th className="num">Final</th><th>Stage</th><th>Reviewer</th></tr></thead>
        <tbody>${shown.map((a) => html`<tr key=${a.id} className="click" onClick=${() => go('app/' + a.id)}>
          <td data-l="Reference"><b>${a.id}</b><br/><span className="muted small">${when(a.submittedAt)}</span></td>
          <td data-l="Organisation"><b>${a.orgName}</b><br/><span className="muted small">${a.orgType} · ${a.country}</span></td>
          <td data-l="Category">${a.category}</td>
          <td data-l="Eligibility">${a.eligibility ? html`<${Badge} tone=${eligTone(a.eligibility)}>${a.eligibility}<//>` : html`<span className="muted">—</span>`}</td>
          <td data-l="AI suggested" className="num">${a.aiSuggestedTotal ?? '—'}</td>
          <td data-l="Final" className="num"><b>${a.finalTotal ?? '—'}</b></td>
          <td data-l="Stage">${a.decision ? html`<${Badge} tone=${decTone(a.decision)}>${a.decision}<//>` : html`<${Badge} tone=${stageTone(a.stage)}>${PIPE_LABEL[a.stage] || a.stage}<//>`}${a.error && html`<br/><span className="small bad-t">Analysis failed</span>`}</td>
          <td data-l="Reviewer">${a.assignedToName || html`<span className="muted">Unassigned</span>`}</td></tr>`)}</tbody></table></div>`}<//>
    </div>`;
  }

  /* ------------------------------------------------------------------ intake */
  function NewSubmission({ go, say, me }) {
    const [samples, setSamples] = useState(null);
    const [pick, setPick] = useState(null);
    const [detail, setDetail] = useState(null);
    const [users, setUsers] = useState([]);
    const [reviewer, setReviewer] = useState('');
    const [busy, setBusy] = useState(false);
    useEffect(() => { GET('samples').then((d) => setSamples(d.samples)); GET('users').then((d) => setUsers(d.users.filter((u) => u.roles.includes('Prize.Reviewer')))).catch(() => {}); }, []);
    useEffect(() => { if (pick) { setDetail(null); GET('samples/' + pick).then(setDetail); } }, [pick]);
    if (!samples) return html`<div className="loading">Loading sample applications…</div>`;
    const submit = async () => {
      setBusy(true);
      try { const a = await POST('applications', { sampleId: pick, assignedTo: reviewer, analyse: true }); say('Submitted ' + a.id + '. Eligibility checks and AI analysis have started.'); go('app/' + a.id); }
      catch (e) { say(e.message); setBusy(false); }
    };
    return html`<div>
      <${PageHead} title="New submission" intro="Choose one of the ten synthetic, completed application forms and submit it as if it came through the application portal. Submitting stores the form and its attachments, runs the eligibility and evidence checks, then the AI analysis."/>
      <div className="samples">${samples.map((s) => html`<button key=${s.id} className=${'sample' + (pick === s.id ? ' on' : '')} onClick=${() => setPick(s.id)}>
        <div className="row gap wrap"><${Badge} tone=${qualTone(s.quality)}>${s.quality}<//><${Badge}>${s.category}<//><span className="muted small">${s.id}</span></div>
        <b>${s.orgName}</b><span className="small">${s.solution}</span><span className="muted small">${s.orgType} · ${s.country} · ${s.attachments} attachment${s.attachments === 1 ? '' : 's'}</span></button>`)}</div>
      <p className="muted small">The quality label is for testing only. It is not sent to the AI.</p>
      ${pick && html`<div className="split">
        <${Card} title="Submit this application" sub=${detail ? detail.organisation.name : ''}>
          <${Field} label="Assign a reviewer" hint="Reviewers see only the applications assigned to them."><select value=${reviewer} onChange=${(e) => setReviewer(e.target.value)}>
            <option value="">Assign later</option>${users.map((u) => html`<option key=${u.oid} value=${u.oid}>${u.name}</option>`)}</select><//>
          ${users.length === 0 && html`<p className="muted small">No reviewers have signed in yet. You can assign one later from the application.</p>`}
          <button className="btn primary big" disabled=${busy || !detail} onClick=${submit}>${busy ? 'Submitting…' : 'Submit and start analysis'}</button><//>
        <${Card} title="Application preview">${!detail ? html`<p className="muted">Loading…</p>` : html`<${FormView} form=${detail} compact=${true}/>`}<//></div>`}
    </div>`;
  }

  /* ------------------------------------------------------------------ application detail */
  const TABS = [['overview', 'Overview'], ['form', 'Application form'], ['checks', 'Eligibility and evidence checks'], ['findings', 'AI findings'], ['claims', 'Claims'], ['decision', 'Scoring and decision'], ['audit', 'Audit trail']];

  function AppDetail({ id, tab, go, say, isIntake, isAdmin, setCurrent }) {
    const [d, setD] = useState(null);
    const [err, setErr] = useState('');
    const [users, setUsers] = useState([]);
    const load = useCallback(() => GET('applications/' + id).then((x) => { setD(x); setCurrent(x.application); return x; }).catch((e) => setErr(e.message)), [id]);
    useEffect(() => { load(); if (isIntake) GET('users').then((u) => setUsers(u.users.filter((x) => x.roles.includes('Prize.Reviewer')))).catch(() => {}); return () => setCurrent(null); }, [id]);
    const running = d && ['Screening', 'Analysing'].includes(d.application.stage);
    useEffect(() => { if (running) { const t = setTimeout(load, 3000); return () => clearTimeout(t); } }, [d]);
    if (!d) return html`<div className="loading">${err || 'Loading application…'}</div>`;
    const a = d.application, run = d.run;
    const findingIds = run ? run.analysis.criteria.flatMap((c) => c.findings.map((f) => f.id)) : [];
    const open = findingIds.filter((f) => !((d.review.findings || {})[f]) || d.review.findings[f].state === 'open').length;
    const setTab = (t) => go('app/' + id + '/' + t);
    const rerun = async () => { try { await POST('applications/' + id + '/analyse'); say('Analysis restarted'); load(); } catch (e) { say(e.message); } };
    return html`<div>
      <${PageHead} title=${a.orgName} intro=${a.id + ' · ' + a.category + ' · ' + a.orgType + ' · ' + a.country + ' · submitted ' + when(a.submittedAt) + ' by ' + (a.submittedByName || '—')}
        actions=${html`${a.eligibility && html`<${Badge} tone=${eligTone(a.eligibility)}>${a.eligibility}<//>`}${a.decision ? html`<${Badge} tone=${decTone(a.decision)}>${a.decision}<//>` : html`<${Badge} tone=${stageTone(a.stage)}>${PIPE_LABEL[a.stage]}<//>`}
          ${(isIntake || d.canReview) && a.stage !== 'Decided' && !running && html`<button className="btn" onClick=${rerun}>${run ? 'Run analysis again' : 'Run analysis'}</button>`}
          ${isAdmin && a.stage === 'Decided' && html`<button className="btn" onClick=${async () => { const reason = prompt('Reason for reopening'); if (reason) { await POST('applications/' + id + '/reopen', { reason }); load(); } }}>Reopen</button>`}`}/>
      ${a.error && html`<div className="callout bad"><b>The last analysis failed.</b>${a.error}<div className="row gap"><button className="btn" onClick=${rerun}>Try again</button></div></div>`}
      ${running && html`<${Running} a=${a}/>`}
      ${isIntake && a.stage !== 'Decided' && html`<div className="row gap wrap" style=${{ marginBottom: '12px' }}><span className="muted small">Reviewer:</span>
        <select style=${{ maxWidth: '260px' }} value=${a.assignedTo || ''} onChange=${async (e) => { try { await POST('applications/' + id + '/assign', { assignedTo: e.target.value }); say('Reviewer assigned'); load(); } catch (x) { say(x.message); } }}>
          <option value="">Unassigned</option>${users.map((u) => html`<option key=${u.oid} value=${u.oid}>${u.name}</option>`)}</select></div>`}
      <div className="tabs" role="tablist">${TABS.map(([k, l]) => html`<button key=${k} role="tab" aria-selected=${tab === k} className=${tab === k ? 'on' : ''} onClick=${() => setTab(k)}>${l}${k === 'findings' && run && open > 0 && html`<span className="count">${open}</span>`}</button>`)}</div>
      ${tab === 'overview' && html`<${Overview} d=${d} open=${open} total=${findingIds.length} setTab=${setTab}/>`}
      ${tab === 'form' && html`<${Card}><${FormView} form=${d.form} appId=${id}/><//>`}
      ${tab === 'checks' && html`<${Checks} run=${run}/>`}
      ${tab === 'findings' && html`<${Findings} d=${d} id=${id} reload=${load} say=${say}/>`}
      ${tab === 'claims' && html`<${Claims} run=${run}/>`}
      ${tab === 'decision' && html`<${Decision} d=${d} id=${id} open=${open} reload=${load} say=${say} setTab=${setTab}/>`}
      ${tab === 'audit' && html`<${Card} title="Audit trail" sub="Every action on this application, newest last."><ul className="list">${d.audit.map((x, i) => html`<li key=${i} className="li"><div className="grow"><b>${x.action}</b><span className="small">${x.detail}</span><span className="muted small">${x.who} · ${when(x.at)}</span></div></li>`)}</ul><//>`}
    </div>`;
  }

  function Running({ a }) {
    const steps = ['Application stored', 'Eligibility and evidence checks', 'AI analysis against the Prize criteria', 'Ready for review'];
    const n = a.stage === 'Screening' ? 1 : 2;
    return html`<${Card} title="Analysing this application" sub="This usually takes one to three minutes. The page updates itself.">
      <ol className="progress">${steps.map((s, i) => html`<li key=${s} className=${i < n ? 'done' : i === n ? 'now' : ''}><span className="dot">${i < n ? '✓' : i + 1}</span>${s}</li>`)}</ol><//>`;
  }

  function Overview({ d, open, total, setTab }) {
    const run = d.run, a = d.application;
    if (!run) return html`<${Card}><div className="empty"><b>No analysis yet.</b><p className="muted">Run the analysis to see eligibility, findings and a suggested score.</p></div><//>`;
    const r = run.analysis, m = run.meta;
    const used = m.usage.total_tokens, pct = Math.min(100, Math.round((used / m.budget_tokens) * 100));
    return html`<div>
      ${m.engine === 'simulated' && html`<div className="callout warn"><b>Simulated analysis.</b> No Claude API key is configured, so this result comes from an offline heuristic for demonstration only. Add the key to run the real analysis.</div>`}
      <div className="grid3">
        <${Card} title="AI suggested score"><p className="score">${run.suggestedTotal}<small> / 100</small></p>
          <p className="muted small">${r.criteria.map((c) => c.criterion + ' ' + c.suggested_score + '/10').join(' · ')}</p><p className="muted small">Advisory only. The reviewer sets every final score.</p><//>
        <${Card} title="AI recommendation"><p className="verdict"><${Badge} tone=${decTone(r.recommendation)}>${r.recommendation}<//></p><p className="small">${r.recommendation_reason}</p><//>
        <${Card} title="Reviewer progress"><p className="score">${total - open}<small> / ${total} findings</small></p>
          <div className="bar"><i className="ok" style=${{ width: (total ? (total - open) / total * 100 : 0) + '%' }}></i></div>
          ${a.decision ? html`<p>Decision: <${Badge} tone=${decTone(a.decision)}>${a.decision}<//> · final ${a.finalTotal}/100</p>` : html`<button className="btn sm" onClick=${() => setTab(open ? 'findings' : 'decision')}>${open ? 'Review findings' : 'Score and decide'}</button>`}<//>
      </div>
      <${Card} title="Summary"><p className="lead">${r.summary}</p><//>
      <div className="grid2">
        <${Card} title="Gaps" sub=${r.gaps.length + ' found'}>${r.gaps.length === 0 ? html`<p className="muted">None.</p>` : html`<ul className="list">${r.gaps.map((g, i) => html`<li key=${i} className="li"><${Badge} tone=${sevTone(g.severity)}>${g.severity}<//><div className="grow"><span>${g.gap}</span><span className="muted small">${g.criterion}</span></div></li>`)}</ul>`}<//>
        <${Card} title="Red flags" sub=${r.red_flags.length + ' found'}>${r.red_flags.length === 0 ? html`<p className="muted">None.</p>` : html`<ul className="list">${r.red_flags.map((g, i) => html`<li key=${i} className="li"><${Badge} tone=${sevTone(g.severity)}>${g.severity}<//><div className="grow"><span>${g.flag}</span><span className="muted small">${g.evidence_refs.join(', ')}</span></div></li>`)}</ul>`}<//>
      </div>
      <div className="grid2">
        <${Card} title="Questions for the applicant">${r.questions_for_applicant.length ? html`<ol className="ul">${r.questions_for_applicant.map((q, i) => html`<li key=${i}>${q}</li>`)}</ol>` : html`<p className="muted">None.</p>`}<//>
        <${Card} title="AI run" sub=${'Run ' + run.runId + ' · ' + when(run.at)}>
          <dl className="kv"><dt>Engine</dt><dd>${m.engine === 'anthropic' ? 'Claude API' : 'Offline simulation'}</dd><dt>Model</dt><dd>${m.model} (effort ${m.effort})</dd>
            <dt>Tokens</dt><dd>${fmt(used)} of ${fmt(m.budget_tokens)} budget (${fmt(m.usage.input_tokens)} in, ${fmt(m.usage.output_tokens)} out${m.usage.cache_read_input_tokens ? ', ' + fmt(m.usage.cache_read_input_tokens) + ' cached' : ''})</dd>
            <dt>Estimated cost</dt><dd>USD ${m.cost_usd.toFixed(2)}</dd><dt>Time</dt><dd>${m.elapsed_s} s</dd>
            ${m.trimmed_attachments.length > 0 && html`<dt>Not analysed</dt><dd className="warn-t">${m.trimmed_attachments.join(', ')} (over the token budget)</dd>`}</dl>
          <div className="bar"><i className=${pct > 100 ? 'bad' : pct > 85 ? 'warn' : ''} style=${{ width: pct + '%' }}></i></div><//>
      </div></div>`;
  }

  function FormView({ form, appId, compact }) {
    const o = form.organisation, s = form.solution;
    const [busy, setBusy] = useState('');
    const open = async (a) => { setBusy(a.id); try { const b = await GET('applications/' + appId + '/files/' + encodeURIComponent('attachments/' + a.id + '-' + a.filename).replace(/%2F/g, '/')); window.open(URL.createObjectURL(b), '_blank'); } catch (e) { alert(e.message); } setBusy(''); };
    return html`<div>
      <h4 style=${{ marginTop: 0 }}>Organisation</h4>
      <dl className="kv"><dt>Name</dt><dd>${o.name}</dd><dt>Type</dt><dd>${o.type} · ${o.legal_form}</dd><dt>Country</dt><dd>${o.hq_city}, ${o.country}</dd>
        <dt>Founded</dt><dd>${o.founded_year} (${o.years_operating} years operating)</dd><dt>Registration</dt><dd>${o.registration_number}</dd><dt>Employees</dt><dd>${fmt(o.employees)}</dd>
        <dt>Stated annual revenue</dt><dd>USD ${fmt(o.stated_annual_revenue_usd)}</dd><dt>Previous winner</dt><dd>${o.previous_winner ? 'Yes' : 'No'}</dd>${!compact && html`<dt>Contact</dt><dd>${o.contact.name}, ${o.contact.title}</dd>`}</dl>
      <h4>Solution</h4>
      <dl className="kv"><dt>Category</dt><dd>${form.category}</dd><dt>Name</dt><dd>${s.name}</dd><dt>Summary</dt><dd>${s.tagline}</dd><dt>Stage</dt><dd>${s.stage} · TRL ${s.trl}</dd><dt>Markets</dt><dd>${(s.markets || []).join(', ')}</dd>
        <dt>Headline beneficiaries</dt><dd>${fmt(form.headline.beneficiaries_total)} · ${form.headline.beneficiaries_description}</dd></dl>
      <h4>Answers</h4>
      ${form.answers.map((a) => html`<div key=${a.id} className="form-a"><div className="q"><${Badge}>${a.id}<//> ${a.question}</div><div className="a">${a.answer}</div></div>`)}
      <h4>Impact metrics</h4>
      <div className="scroll"><table className="tbl"><thead><tr><th>Id</th><th>Metric</th><th className="num">Value</th><th>Unit</th><th>Period</th><th>Evidence</th></tr></thead>
        <tbody>${form.impact_metrics.map((m) => html`<tr key=${m.id}><td>${m.id}</td><td>${m.metric}</td><td className="num">${fmt(m.value)}</td><td>${m.unit}</td><td>${m.period}</td><td>${m.evidence || html`<span className="warn-t">None</span>`}</td></tr>`)}</tbody></table></div>
      <h4>Financials (USD)</h4>
      <div className="scroll"><table className="tbl"><thead><tr><th>Year</th><th className="num">Revenue</th><th className="num">Net income</th><th className="num">Total assets</th><th>Audited</th></tr></thead>
        <tbody>${form.financials.map((f) => html`<tr key=${f.year}><td>${f.year}</td><td className="num">${fmt(f.revenue_usd)}</td><td className="num">${fmt(f.net_income_usd)}</td><td className="num">${fmt(f.total_assets_usd)}</td><td>${f.audited ? 'Yes' : html`<span className="warn-t">No</span>`}</td></tr>`)}</tbody></table></div>
      <h4>Prize money plan</h4>
      <ul className="ul">${form.prize_plan.map((p, i) => html`<li key=${i}>${p.item}: USD ${fmt(p.amount_usd)}</li>`)}</ul>
      <h4>Attachments</h4>
      <ul className="list">${form.attachments.map((a) => html`<li key=${a.id} className="li"><${Badge}>${a.id}<//><div className="grow"><b>${a.title}</b><span className="muted small">${a.filename}${a.size ? ' · ' + Math.max(1, Math.round(a.size / 1024)) + ' KB' : ''}</span></div>
        ${appId && html`<button className="btn sm" disabled=${busy === a.id} onClick=${() => open(a)}>Open</button>`}</li>`)}</ul>
      <p className="small">Video: ${form.video_url || html`<span className="muted">none</span>`}</p>
    </div>`;
  }

  function Checks({ run }) {
    if (!run) return html`<${Card}><p className="muted">The checks run as part of the analysis.</p><//>`;
    const groups = ['Eligibility', 'Due diligence'];
    return html`<div>
      <div className="callout ${run.checks.eligibility === 'Ineligible' ? 'bad' : run.checks.eligibility === 'Check' ? 'warn' : 'ok'}"><b>Eligibility: ${run.checks.eligibility}</b>
        <span>${run.checks.counts.Pass} passed, ${run.checks.counts.Warn} flagged, ${run.checks.counts.Fail} failed. These checks are rule-based and repeatable; the AI reads them as context.</span></div>
      ${groups.map((g) => html`<${Card} key=${g} title=${g === 'Eligibility' ? 'Eligibility checks' : 'Due diligence evidence checks'}>
        <div className="scroll"><table className="tbl stack"><thead><tr><th>Check</th><th>Result</th><th>Detail</th><th>Source</th></tr></thead>
        <tbody>${run.checks.checks.filter((c) => c.group === g).map((c) => html`<tr key=${c.id}><td data-l="Check"><b>${c.id}</b> ${c.name}</td><td data-l="Result"><${Badge} tone=${statusTone(c.status)}>${c.status}<//></td><td data-l="Detail">${c.detail}</td><td data-l="Source" className="small muted">${c.ref}</td></tr>`)}</tbody></table></div><//>`)}
    </div>`;
  }

  function Claims({ run }) {
    if (!run) return html`<${Card}><p className="muted">No analysis yet.</p><//>`;
    const cl = run.analysis.claims;
    return html`<${Card} title="Claims checked against the evidence" sub=${cl.length + ' material claims extracted by the AI'}>
      <div className="scroll"><table className="tbl stack"><thead><tr><th>Id</th><th>Claim</th><th>Type</th><th>Evidence</th><th>Note</th></tr></thead>
      <tbody>${cl.map((c) => html`<tr key=${c.id}><td data-l="Id"><b>${c.id}</b></td><td data-l="Claim">${c.claim}<br/><span className="muted small">Source: ${c.source_ref}</span></td><td data-l="Type">${c.claim_type}</td>
        <td data-l="Evidence"><${Badge} tone=${assessTone(c.evidence_status)}>${c.evidence_status}<//><br/><span className="muted small">${c.evidence_refs.join(', ')}</span></td><td data-l="Note" className="small">${c.note}</td></tr>`)}</tbody></table></div><//>`;
  }

  function Findings({ d, id, reload, say }) {
    const run = d.run;
    const [edit, setEdit] = useState(null);
    if (!run) return html`<${Card}><p className="muted">No analysis yet.</p><//>`;
    const rv = d.review.findings || {};
    const can = d.canReview && d.application.stage === 'In review';
    const save = async (findings) => { try { await PUT('applications/' + id + '/review', { findings }); await reload(); } catch (e) { say(e.message); } };
    return html`<div>
      ${!can && html`<div className="callout">${d.application.stage === 'Decided' ? 'A decision has been recorded; findings are read-only.' : 'Only the assigned reviewer can act on findings. You can read them.'}</div>`}
      ${run.analysis.criteria.map((c) => { const w = (d.form && 0) || null; const crit = (window.__cfg || {}).criteria; const openIds = c.findings.filter((f) => !rv[f.id] || rv[f.id].state === 'open').map((f) => f.id);
        return html`<${Card} key=${c.criterion} title=${c.criterion} sub=${c.rationale}
          actions=${html`<div className="crit-h"><span className="score">${c.suggested_score}<small> / 10 suggested</small></span><${Badge} tone=${c.confidence === 'High' ? 'success' : c.confidence === 'Medium' ? 'info' : 'warning'}>${c.confidence} confidence<//>
            ${can && openIds.length > 0 && html`<button className="btn sm" onClick=${() => save(Object.fromEntries(openIds.map((f) => [f, { state: 'accepted' }])))}>Accept remaining ${openIds.length}</button>`}</div>`}>
          ${(c.strengths.length > 0 || c.weaknesses.length > 0) && html`<div className="grid2" style=${{ marginBottom: '12px' }}><div><b className="small">Strengths</b><ul className="ul small">${c.strengths.map((s, i) => html`<li key=${i}>${s}</li>`)}</ul></div><div><b className="small">Weaknesses</b><ul className="ul small">${c.weaknesses.map((s, i) => html`<li key=${i}>${s}</li>`)}</ul></div></div>`}
          <div className="items">${c.findings.map((f) => { const st = rv[f.id] || { state: 'open' };
            return html`<article key=${f.id} className=${'item ' + st.state}>
              <div className="row gap wrap"><b className="ref">${f.id}</b><${Badge}>${f.indicator}<//><${Badge} tone=${assessTone(f.assessment)}>${f.assessment}<//>${st.state !== 'open' && html`<${Badge} tone=${st.state === 'rejected' ? 'danger' : 'success'}>${st.state}<//>`}</div>
              <p>${st.state === 'amended' ? st.text : f.finding}</p>
              ${st.state === 'amended' && html`<p className="muted small"><s>${f.finding}</s></p>`}
              ${f.quote && html`<div className="quote">“${f.quote}”</div>`}
              <span className="muted small">Evidence: ${f.evidence_refs.join(', ') || 'none cited'}</span>
              ${st.rationale && html`<p className="small"><b>Reviewer's reason:</b> ${st.rationale} <span className="muted">(${st.by})</span></p>`}
              ${can && html`<div className="row gap wrap acts">
                <button className="btn sm" onClick=${() => save({ [f.id]: { state: 'accepted' } })}>Accept</button>
                <button className="btn sm" onClick=${() => setEdit({ f, mode: 'amended', text: st.text || f.finding, rationale: st.rationale || '' })}>Amend</button>
                <button className="btn sm danger" onClick=${() => setEdit({ f, mode: 'rejected', text: '', rationale: st.rationale || '' })}>Reject</button>
                ${st.state !== 'open' && html`<button className="btn sm subtle" onClick=${() => save({ [f.id]: { state: 'open' } })}>Undo</button>`}</div>`}
            </article>`; })}</div><//>`; })}
      ${edit && html`<${Modal} title=${(edit.mode === 'amended' ? 'Amend ' : 'Reject ') + edit.f.id} onClose=${() => setEdit(null)}>
        <form onSubmit=${async (e) => { e.preventDefault(); const el = e.target.elements; await save({ [edit.f.id]: { state: edit.mode, text: el.t ? el.t.value : '', rationale: el.r.value } }); setEdit(null); }}>
          <p className="muted small">${edit.f.finding}</p>
          ${edit.mode === 'amended' && html`<${Field} label="Amended finding"><textarea name="t" rows="4" required defaultValue=${edit.text}></textarea><//>`}
          <${Field} label="Reason *" hint="Required. Saved in the audit trail."><textarea name="r" rows="3" required defaultValue=${edit.rationale} placeholder=${edit.mode === 'rejected' ? 'e.g. The evidence in A2 does support this claim.' : 'e.g. The beneficiary figure is self-reported; wording adjusted.'}></textarea><//>
          <div className="row gap end"><button type="button" className="btn" onClick=${() => setEdit(null)}>Cancel</button><button className=${'btn ' + (edit.mode === 'rejected' ? 'danger' : 'primary')}>Save</button></div></form><//>`}
    </div>`;
  }

  function Decision({ d, id, open, reload, say, setTab }) {
    const run = d.run, a = d.application;
    const cfg = window.__cfg;
    const [scores, setScores] = useState(d.review.scores || {});
    const [notes, setNotes] = useState(d.review.notes || '');
    const [dec, setDec] = useState('');
    const [why, setWhy] = useState('');
    const [qs, setQs] = useState(run ? run.analysis.questions_for_applicant.join('\n') : '');
    const [busy, setBusy] = useState(false);
    const [record, setRecord] = useState(null);
    if (!run) return html`<${Card}><p className="muted">No analysis yet.</p><//>`;
    const can = d.canReview && a.stage === 'In review';
    const sugg = run.suggestedScores;
    const total = cfg.criteria.every((c) => scores[c.key] !== undefined && scores[c.key] !== '') ? Math.round(cfg.criteria.reduce((s, c) => s + Number(scores[c.key]) / 10 * c.weight, 0) * 10) / 10 : null;
    const saveScores = async () => { try { await PUT('applications/' + id + '/review', { scores, notes }); say('Scores saved'); reload(); } catch (e) { say(e.message); } };
    const missing = cfg.criteria.filter((c) => scores[c.key] === undefined || scores[c.key] === '').length;
    const blocked = open > 0 || missing > 0;
    return html`<div>
      <${Card} title="Scores" sub="Set your own score for each criterion. The AI's suggestion is shown for reference; the final score is yours."
        actions=${can && html`<button className="btn" onClick=${saveScores}>Save scores</button>`}>
        <div className="scroll"><table className="tbl"><thead><tr><th>Criterion</th><th className="num">Weight</th><th className="num">AI suggested</th><th>Your score (0-10)</th><th className="num">Weighted</th></tr></thead>
        <tbody>${cfg.criteria.map((c) => html`<tr key=${c.key}><td><b>${c.key}</b><br/><span className="muted small">${c.summary}</span></td><td className="num">${c.weight}%</td><td className="num">${sugg[c.key]}</td>
          <td><input type="number" min="0" max="10" step="0.5" style=${{ maxWidth: '110px' }} disabled=${!can} value=${scores[c.key] ?? ''} onInput=${(e) => setScores({ ...scores, [c.key]: e.target.value === '' ? '' : Number(e.target.value) })} aria-label=${'Your score for ' + c.key}/></td>
          <td className="num">${scores[c.key] !== undefined && scores[c.key] !== '' ? (Number(scores[c.key]) / 10 * c.weight).toFixed(1) : '—'}</td></tr>`)}
          <tr><td><b>Total</b></td><td className="num">100%</td><td className="num">${run.suggestedTotal}</td><td></td><td className="num"><b>${total ?? '—'}</b></td></tr></tbody></table></div>
        <${Field} label="Reviewer notes"><textarea rows="3" disabled=${!can} value=${notes} onInput=${(e) => setNotes(e.target.value)}></textarea><//><//>
      ${a.stage === 'Decided' ? html`<${Card} title="Decision recorded"><p className="verdict"><${Badge} tone=${decTone(a.decision)}>${a.decision}<//></p>
          <p>Final score ${a.finalTotal}/100 (AI suggested ${a.aiSuggestedTotal}/100). Recorded by ${a.decisionBy}, ${when(a.decisionAt)}. The rationale is in the audit trail.</p>
          <button className="btn" onClick=${() => setTab('audit')}>Open audit trail</button><//>` : can && html`<${Card} title="Decision">
        ${blocked && html`<div className="callout warn"><b>Deciding is locked.</b> ${open > 0 ? open + ' AI finding' + (open === 1 ? '' : 's') + ' still need accept, amend or reject. ' : ''}${missing > 0 ? 'Set and save your score for ' + missing + ' criteri' + (missing === 1 ? 'on.' : 'a.') : ''}
          <div className="row gap wrap">${open > 0 && html`<button className="btn" onClick=${() => setTab('findings')}>Review findings</button>`}</div></div>`}
        <div className="row gap wrap" role="radiogroup" style=${{ marginBottom: '12px' }}>${cfg.decisions.map((x) => html`<label key=${x} className="row gap"><input type="radio" name="dec" checked=${dec === x} onChange=${() => setDec(x)}/>${x}${x === run.analysis.recommendation && html` <span className="muted small">(AI recommendation)</span>`}</label>`)}</div>
        <${Field} label="Rationale *" hint="Why you reached this decision. Saved with the decision and the audit trail."><textarea rows="4" value=${why} onInput=${(e) => setWhy(e.target.value)}></textarea><//>
        ${dec === 'Request more information' && html`<${Field} label="Questions for the applicant (one per line)"><textarea rows="5" value=${qs} onInput=${(e) => setQs(e.target.value)}></textarea><//>`}
        <button className="btn primary" disabled=${blocked || busy || !dec || why.trim().length < 20} onClick=${async () => { setBusy(true);
          try { await PUT('applications/' + id + '/review', { scores, notes }); await POST('applications/' + id + '/decision', { decision: dec, rationale: why, questions: qs.split('\n') }); say('Decision recorded'); reload(); } catch (e) { say(e.message); } setBusy(false); }}>Record decision</button><//>`}
    </div>`;
  }

  /* ------------------------------------------------------------------ insights + admin */
  function Usage() {
    const [u, setU] = useState(null);
    useEffect(() => { GET('usage').then(setU); }, []);
    if (!u) return html`<div className="loading">Loading…</div>`;
    return html`<div><${PageHead} title="AI usage and cost" intro=${'Tokens and estimated cost for each analysis. The planning budget is ' + fmt(u.budget) + ' tokens per application.'}/>
      <div className="stats"><div className="stat"><b>${u.totals.runs}</b><span>Analyses</span></div><div className="stat"><b>${fmt(u.totals.tokens)}</b><span>Tokens used</span></div>
        <div className="stat"><b>${u.totals.avgTokens ? fmt(u.totals.avgTokens) : '—'}</b><span>Average tokens per Claude analysis</span></div><div className="stat"><b>USD ${u.totals.costUsd.toFixed(2)}</b><span>Estimated cost</span></div></div>
      ${u.totals.overBudget > 0 && html`<div className="callout warn">${u.totals.overBudget} analyses went over the ${fmt(u.budget)}-token budget.</div>`}
      <${Card}><div className="scroll"><table className="tbl stack"><thead><tr><th>When</th><th>Application</th><th>Engine</th><th className="num">Input</th><th className="num">Output</th><th className="num">Total</th><th className="num">USD</th><th className="num">Seconds</th></tr></thead>
        <tbody>${u.runs.map((r, i) => html`<tr key=${i}><td data-l="When">${when(r.at)}</td><td data-l="Application"><a href=${'#app/' + r.appId}>${r.appId}</a> ${r.orgName}</td><td data-l="Engine">${r.engine === 'anthropic' ? r.model : html`<${Badge} tone="warning">Simulated<//>`}</td>
          <td data-l="Input" className="num">${fmt(r.inputTokens)}</td><td data-l="Output" className="num">${fmt(r.outputTokens)}</td><td data-l="Total" className=${'num' + (r.tokens > u.budget ? ' bad-t' : '')}>${fmt(r.tokens)}</td><td data-l="USD" className="num">${(r.costUsd || 0).toFixed(2)}</td><td data-l="Seconds" className="num">${r.elapsed}</td></tr>`)}</tbody></table></div><//></div>`;
  }

  function Users({ cfg }) {
    const [u, setU] = useState(null);
    useEffect(() => { GET('users').then(setU); }, []);
    if (!u) return html`<div className="loading">Loading…</div>`;
    return html`<div><${PageHead} title="Users and roles" intro="Sign-in is through Entra ID. People must be assigned a Prize app role; roles are managed in Entra ID, not here."/>
      <${Card}><div className="scroll"><table className="tbl stack"><thead><tr><th>Name</th><th>Email</th><th>Title</th><th>Roles</th><th>Last seen</th></tr></thead>
        <tbody>${u.users.map((x) => html`<tr key=${x.oid}><td data-l="Name"><b>${x.name}</b></td><td data-l="Email">${x.email}</td><td data-l="Title">${x.jobTitle}</td><td data-l="Roles">${x.roleLabels.map((r) => html`<${Badge} key=${r} tone=${r === 'Admin' ? 'brand' : 'neutral'}>${r}<//> `)}</td><td data-l="Last seen">${when(x.lastSeen)}</td></tr>`)}</tbody></table></div>
        <p className="muted small">App roles: Prize.Admin (everything), Prize.Intake (submit, assign, see all), Prize.Reviewer (assigned applications only). ${cfg.authMode === 'demo' ? 'Demo mode: personas are built in.' : ''}</p><//></div>`;
  }

  function ApiKeyCard({ say }) {
    const [st, setSt] = useState(null);
    const [key, setKey] = useState('');
    const [busy, setBusy] = useState(false);
    const [err, setErr] = useState('');
    const load = () => GET('settings/ai-key').then(setSt).catch((e) => setErr(e.message));
    useEffect(() => { load(); }, []);
    const save = async () => {
      setBusy(true); setErr('');
      try { await PUT('settings/ai-key', { key }); setKey(''); say('API key saved to Key Vault'); setTimeout(() => location.reload(), 800); }
      catch (e) { setErr(e.message); }
      setBusy(false);
    };
    const remove = async () => {
      if (!confirm('Remove the Anthropic API key from Key Vault? Analyses will fall back to the offline simulation.')) return;
      setBusy(true); setErr('');
      try { await POST('settings/ai-key/remove'); say('API key removed'); setTimeout(() => location.reload(), 800); } catch (e) { setErr(e.message); }
      setBusy(false);
    };
    if (!st) return html`<${Card} title="Anthropic API key"><p className="muted">${err || 'Loading…'}</p><//>`;
    const src = { keyvault: 'Azure Key Vault', environment: 'Environment variable (local override)', none: 'Not set' }[st.source] || st.source;
    return html`<${Card} title="Anthropic API key" sub="Stored only in Azure Key Vault. It is never shown again after you save it.">
      <dl className="kv"><dt>Status</dt><dd>${st.configured ? html`<${Badge} tone="success">Set<//>` : html`<${Badge} tone="warning">Not set: analyses are simulated<//>`}</dd>
        <dt>Source</dt><dd>${src}</dd>
        ${st.last4 && html`<dt>Key</dt><dd>sk-ant-…${st.last4}</dd>`}
        ${st.setBy && html`<dt>Set by</dt><dd>${st.setBy}${st.setAt ? ', ' + new Date(st.setAt).toLocaleString() : ''}</dd>`}
        ${st.vault && html`<dt>Vault</dt><dd className="small">${st.vault}</dd>`}</dl>
      ${st.error && html`<div className="callout bad">${st.error}. Check that you (locally, via az login) or the app (in Azure) has access to the vault.</div>`}
      ${st.source === 'environment' && html`<p className="muted small">A key in the ANTHROPIC_API_KEY environment variable overrides Key Vault. Remove it from the environment to use the vault.</p>`}
      ${st.canManage ? html`<div>
        <${Field} label=${st.configured ? 'Replace the key' : 'Paste the key'} hint="The key is checked with Anthropic before it is saved."><input type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-…" value=${key} onInput=${(e) => setKey(e.target.value)}/><//>
        ${err && html`<div className="callout bad">${err}</div>`}
        <div className="row gap"><button className="btn primary" disabled=${busy || key.trim().length < 30} onClick=${save}>${busy ? 'Saving…' : 'Save to Key Vault'}</button>
          ${st.source === 'keyvault' && html`<button className="btn" disabled=${busy} onClick=${remove}>Remove</button>`}</div></div>`
        : html`<p className="muted small">No Key Vault is configured for this environment (KEY_VAULT_URL). Deploy the infrastructure, or set KEY_VAULT_URL for the local app.</p>`}<//>`;
  }

  function Settings({ cfg, isAdmin, say }) {
    return html`<div><${PageHead} title="Criteria and AI settings" intro="The framework the AI and reviewers use, and the Claude API key."/>
      ${isAdmin && html`<${ApiKeyCard} say=${say}/>`}
      <div className="grid2"><${Card} title="AI"><dl className="kv"><dt>Engine</dt><dd>${cfg.aiMode === 'anthropic' ? 'Claude API' : html`<${Badge} tone="warning">Offline simulation (no API key)<//>`}</dd><dt>Model</dt><dd>${cfg.model}</dd><dt>Effort</dt><dd>${cfg.effort}</dd>
          <dt>Token budget</dt><dd>${fmt(cfg.tokenBudget)} per application (up to ${fmt(cfg.maxOutputTokens)} output)</dd><dt>Prize award</dt><dd>USD ${fmt(cfg.prizeAmountUsd)}</dd></dl><//>
        <${Card} title="Human oversight"><ul className="ul"><li>The AI suggests; the assigned reviewer accepts, amends or rejects every finding.</li><li>The reviewer sets every final score and records the decision with a rationale.</li><li>Application text is treated as untrusted data; embedded instructions are reported as red flags.</li><li>Every action is written to the audit trail.</li></ul><//></div>
      ${cfg.criteria.map((c) => html`<${Card} key=${c.key} title=${c.key + ' (' + c.weight + '%)'} sub=${c.summary}><ul className="ul">${c.indicators.map((i) => html`<li key=${i}>${i}</li>`)}</ul><p className="muted small">Application sections: ${c.sections.join(', ')}</p><//>`)}</div>`;
  }

  function Profile({ me, reloadMe, say, cfg }) {
    const [title, setTitle] = useState(me.jobTitle || '');
    return html`<div><${PageHead} title="My profile" intro="Your details come from Entra ID. Your colour mode and job title are saved with your profile."/>
      <div className="grid2"><${Card}><div className="row gap"><button className="avatar lg" aria-hidden="true">${initials(me.name)}</button><div><h3>${me.name}</h3><p className="muted">${me.email}</p>
          <div className="row gap wrap">${me.roleLabels.map((r) => html`<${Badge} key=${r} tone=${r === 'Admin' ? 'brand' : 'neutral'}>${r}<//>`)}</div></div></div>
        <h4>Job title</h4><form className="row gap" onSubmit=${async (e) => { e.preventDefault(); await PUT('me/preferences', { jobTitle: title }); await reloadMe(); say('Profile saved'); }}><input value=${title} onInput=${(e) => setTitle(e.target.value)}/><button className="btn primary">Save</button></form><//>
        <${Card} title="Colour mode" sub="System follows your device. Change it any time from the menu under your initials."><p>Current: <b>${(me.theme || 'system').replace(/^./, (c) => c.toUpperCase())}</b></p>
          <dl className="kv"><dt>Signed in with</dt><dd>${cfg.authMode === 'entra' ? 'Microsoft Entra ID' : 'Prototype demo sign-in'}</dd><dt>First seen</dt><dd>${when(me.firstSeen)}</dd></dl><//></div></div>`;
  }

  /* ------------------------------------------------------------------ mount */
  fetch('/api/config').then((r) => r.json()).then((c) => { window.__cfg = c; }).finally(() => ReactDOM.createRoot(document.getElementById('root')).render(html`<${App}/>`));
})();
