import { useMemo, useState } from 'react';

const api = '/api';
async function request(path, options = {}) {
  const response = await fetch(api + path, options);
  const raw = await response.text();
  let payload = {};
  try { payload = raw ? JSON.parse(raw) : {}; }
  catch { throw new Error('The server returned an unreadable response. Check that the backend is running.'); }
  if (!response.ok) throw new Error(payload.detail || payload.message || ('Request failed (' + response.status + ')'));
  return payload;
}
const jsonPost = (path, body) => request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

function Heading({ eyebrow, title, description, action }) {
  return <div className="section-heading"><div><div className="eyebrow">{eyebrow}</div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>;
}
function downloadText(filename, content, type = 'text/markdown') {
  const blob = new Blob([content], { type: type + ';charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url; link.download = filename; link.click();
  URL.revokeObjectURL(url);
}
function PulseContent({ markdown }) {
  const lines = (markdown || '').split('\n');
  return <div className="pulse-document">{lines.map((line, i) => {
    if (!line.trim()) return <div className="pulse-spacer" key={i}/>;
    if (/^Weekly Product Pulse/.test(line)) return <h3 className="pulse-title" key={i}>{line.replace(' — Groww Mutual Funds', '')}</h3>;
    if (/^(Top themes|Supporting user quotes|Key observation|Three actions for the product team):?$/.test(line)) return <h4 className="pulse-section-title" key={i}>{line.replace(':','')}</h4>;
    if (/^\d+\. /.test(line)) return <div className="pulse-action" key={i}><span>{line.match(/^\d+/)[0].padStart(2,'0')}</span><p>{line.replace(/^\d+\. /,'')}</p></div>;
    if (line.startsWith('- ')) return <div className="pulse-bullet" key={i}><i/>{line.slice(2)}</div>;
    return <p className="pulse-paragraph" key={i}>{line}</p>;
  })}</div>;
}
function actionDescription(action) {
  if (action.tool === 'append_to_notes_doc') return { title: 'Update local Notes', detail: 'Append the weekly pulse, top themes and fee clarification to the local Notes document.', destination: 'outputs/notes_doc.md', icon: '▤' };
  if (action.tool === 'create_email_draft') return { title: 'Create email draft', detail: 'Prepare an email containing the pulse, fee clarification and official source links. It will not be sent.', destination: 'Local .eml draft · sending disabled', icon: '✉' };
  return { title: action.tool, detail: 'Execute the reviewed local action.', destination: 'Local workspace', icon: '◇' };
}

export default function App() {
  const [file, setFile] = useState(null), [data, setData] = useState(null), [intel, setIntel] = useState(null);
  const [out, setOut] = useState(null), [preview, setPreview] = useState(null), [done, setDone] = useState(null);
  const [email, setEmail] = useState(''), [busy, setBusy] = useState(false), [err, setErr] = useState('');
  const [analysedAt, setAnalysedAt] = useState(null);
  const [copied, setCopied] = useState(false), [copiedExplainer, setCopiedExplainer] = useState(false);
  const themes = intel?.themes || [];
  const stage = done ? 4 : preview ? 3 : out ? 2 : intel ? 1 : 0;
  const topThemes = useMemo(() => themes.slice(0, 3), [themes]);
  const queuedActions = preview?.queued_actions || [];
  const executionResults = Array.isArray(done?.results) ? done.results : [];

  async function upload() {
    if (!file) return;
    setBusy(true); setErr('');
    try {
      const form = new FormData(); form.append('file', file);
      const result = await request('/reviews/upload', { method: 'POST', body: form });
      setData(result); setIntel(null); setOut(null); setPreview(null); setDone(null); setAnalysedAt(null);
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  }
  async function analyze() {
    setBusy(true); setErr('');
    try {
      const result = await jsonPost('/intelligence', { reviews: data.reviews });
      setIntel(result); setOut(await jsonPost('/outputs', { intelligence: result })); setPreview(null); setDone(null); setAnalysedAt(new Date().toISOString());
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  }
  async function prepare() {
    if (done) return;
    setBusy(true); setErr('');
    try { setPreview(await jsonPost('/mcp/preview', { intelligence: intel, pulse: out.pulse, explainer: out.explainer, recipient_email: email })); setDone(null); }
    catch (e) { setErr(e.message); } finally { setBusy(false); }
  }
  async function approve() {
    if (done || busy || !preview) return;
    if (!window.confirm('Approve these actions? This appends to the local Notes file and creates a local email draft. No email will be sent.')) return;
    setBusy(true); setErr('');
    try { setDone(await jsonPost('/mcp/execute', { approved: true, intelligence: intel, pulse: out.pulse, explainer: out.explainer, recipient_email: email })); }
    catch (e) { setErr(e.message); } finally { setBusy(false); }
  }
  async function copyPulse() {
    try { await navigator.clipboard.writeText(out.pulse.pulse_markdown); setCopied(true); window.setTimeout(() => setCopied(false), 1800); }
    catch { setErr('Clipboard access was blocked. Use Download Markdown instead.'); }
  }
  const explainerMarkdown = out ? [
    'Groww Mutual Funds — Fee Explainer',
    '',
    ...out.explainer.bullets.map((item) => '- ' + item),
    '',
    'Last checked: ' + out.explainer.last_checked,
    '',
    'Official references:',
    ...out.explainer.source_links.map((source) => '- ' + source.title + ': ' + source.url)
  ].join('\n') : '';
  async function copyExplainer() {
    try { await navigator.clipboard.writeText(explainerMarkdown); setCopiedExplainer(true); window.setTimeout(() => setCopiedExplainer(false), 1800); }
    catch { setErr('Clipboard access was blocked. Use Download Text instead.'); }
  }
  function reset() { setFile(null); setData(null); setIntel(null); setOut(null); setPreview(null); setDone(null); setErr(''); setEmail(''); setAnalysedAt(null); }

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#top"><span className="brand-mark">g</span><span><strong>groww</strong><small>PRODUCT INTELLIGENCE</small></span></a>
      <div className="side-label">WORKSPACE</div>
      <a className="side-link active" href="#overview"><span>◫</span> Weekly pulse</a>
      <a className="side-link" href="#insights"><span>⌁</span> Review insights</a>
      <a className="side-link" href="#outputs"><span>▤</span> Product outputs</a>
      <div className="sidebar-bottom"><div className="side-status"><i/> Local workspace</div><small>Milestone 02 · Prototype</small></div>
    </aside>
    <main className="main-area" id="top">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <b>Weekly pulse</b></div><div className="topbar-right"><span className="privacy-chip">◈ &nbsp;Private demo workspace</span><span className="avatar">SP</span></div></header>
      <div className="page-content">
        <section className="welcome" id="overview"><div><div className="eyebrow">CUSTOMER VOICE → PRODUCT ACTION</div><h1>Weekly product pulse<span>.</span></h1><p>Turn public customer reviews into clear product signals and practical next steps.</p></div><div className="welcome-meta"><i/> MILESTONE 02 <span/> Groww Mutual Funds</div></section>
        <section className="workflow-strip">{['Upload reviews', 'Analyse feedback', 'Review outputs', 'Approve actions'].map((label, i) => <div className={'workflow-step ' + (stage > i ? 'complete' : stage === i ? 'current' : '')} key={label}><b>{stage > i ? '✓' : '0' + (i + 1)}</b><span>{label}</span></div>)}</section>

        <section className="card upload-card">
          <Heading eyebrow="01 / DATA INPUT" title="Start with review data" description="Upload a CSV of public app reviews from a consistent 8–12 week period." action={<span className="tag">CSV · UTF-8</span>} />
          <label className={'dropzone ' + (file ? 'has-file' : '')}><input type="file" accept=".csv,text/csv" onChange={e => setFile(e.target.files?.[0] || null)} /><span className="upload-icon">↑</span><span className="dropzone-copy"><b>{file ? file.name : 'Choose a CSV file to upload'}</b><small>{file ? (file.size / 1024).toFixed(1) + ' KB · Ready to upload' : 'Browse your files to select a review dataset'}</small></span><span className="browse-button">Browse files</span></label>
          <div className="upload-footer"><span>ⓘ &nbsp;Required columns: <b>date</b> and <b>text</b> (or review)</span><button className="button primary" onClick={upload} disabled={!file || busy}>{busy ? 'Working…' : 'Upload reviews'} <span>→</span></button></div>
          {data && <div className="inline-success"><b>✓ &nbsp;{data.total_count} reviews loaded</b><small>{data.date_range.start} – {data.date_range.end} · {data.rejected_rows} rejected rows</small></div>}
          <div className="data-note"><b>Demo data note</b> The bundled sample CSV contains synthetic reviews for demonstration only, not actual Groww customer feedback.</div>
        </section>

        {data && <section className="card analysis-card">
  <div className="analysis-summary-head">
    <div><div className="eyebrow">02 / REVIEW INTELLIGENCE</div><h2>Find the patterns behind the feedback</h2><p>Classify recurring themes, surface verbatim evidence and flag repeated fee-related confusion.</p></div>
    <span className={'analysis-status ' + (busy ? 'is-running' : intel ? 'is-complete' : 'is-pending')}><i /> {busy ? 'ANALYSIS IN PROGRESS' : intel ? 'ANALYSIS COMPLETED' : 'AWAITING ANALYSIS'}</span>
  </div>
  <div className="analysis-summary-grid">
    <div className="analysis-summary-item"><small>REVIEWS ANALYSED</small><strong>{intel ? (data?.total_count ?? 0) : '—'}</strong><span>{intel ? 'Records processed' : 'Ready when you are'}</span></div>
    <div className="analysis-summary-item"><small>THEMES IDENTIFIED</small><strong>{intel ? themes.length : '—'}</strong><span>{intel ? 'Across the review set' : 'Recurring topics'}</span></div>
    <div className="analysis-summary-item"><small>FEE-RELATED MENTIONS</small><strong>{intel ? (intel.identified_fee_issue?.affected_mentions ?? 0) : '—'}</strong><span>Review-derived signal</span></div>
    <div className="analysis-summary-item analysis-time"><small>LAST ANALYSED</small><strong>{analysedAt ? new Date(analysedAt).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : 'Not yet run'}</strong><span>{intel ? 'Latest successful analysis' : 'No analysis available'}</span></div>
  </div>
  <div className="analysis-summary-footer"><span>{intel ? 'Your review intelligence is ready to explore below.' : 'Upload complete. Run analysis to reveal customer themes and signals.'}</span><button className="button primary" onClick={analyze} disabled={busy}>{busy ? 'Analysing…' : intel ? 'Refresh analysis' : 'Analyse reviews'} <span>→</span></button></div>
</section>}

        {intel && <section className="card" id="insights">
          <Heading eyebrow="03 / CUSTOMER SIGNALS" title="What customers are talking about" description="Theme counts may overlap because one review can match multiple themes." action={<span className="tag">{themes.length} themes detected</span>} />
          <div className="metric-grid">
            <div className="metric-card"><span className="metric-icon">▤</span><small>REVIEWS ANALYSED</small><strong>{data?.total_count ?? '—'}</strong><span className="metric-caption">Uploaded review records</span></div>
            <div className="metric-card"><span className="metric-icon">◉</span><small>THEMES DETECTED</small><strong>{themes.length}</strong><span className="metric-caption">Across the review set</span></div>
            <div className="metric-card emphasis"><span className="metric-icon">₹</span><small>FEE-RELATED MENTIONS</small><strong>{intel.identified_fee_issue?.affected_mentions ?? 0}</strong><span className="metric-caption">Review-derived signal only</span></div>
          </div>
          <div className="insights-grid"><div className="insight-chart"><div className="panel-title">Theme distribution <small>TOP THEMES</small></div>{topThemes.map((t, i) => <div className="theme-row" key={t.name}><div className="theme-label"><small>{String(i + 1).padStart(2, '0')}</small><b>{t.name}</b><strong>{t.count}</strong></div><div className="bar-track"><span style={{ width: Math.min(100, t.share_pct) + '%', opacity: 1 - i * .17 }}/></div><small className="share">{t.share_pct}% of uploaded reviews</small></div>)}</div>
          <div className="quote-panel"><div className="panel-title">Voice of the customer <small>VERBATIM EVIDENCE</small></div>{(intel.quotes || []).map((q, i) => <blockquote key={i}><span>“</span><p>{q.quote}</p><footer>{q.source || 'Public review'} · {q.date}{q.rating != null ? ' · ' + q.rating + ' ★' : ''}</footer></blockquote>)}</div></div>
          <div className="fee-signal"><div className="fee-symbol">₹</div><div className="fee-content"><div className="fee-heading"><div><div className="eyebrow">RECURRING FEE CONFUSION</div><h3>{intel.identified_fee_issue?.title || 'No recurring fee issue identified'}</h3></div><span className="signal-tag">{intel.identified_fee_issue ? intel.identified_fee_issue.affected_mentions + ' matching reviews' : 'No signal'}</span></div><p>{intel.identified_fee_issue?.description || 'The uploaded reviews do not provide sufficient repeated evidence to flag a fee-related issue.'}</p>{intel.identified_fee_issue?.evidence_review_ids?.length > 0 && <small>Evidence IDs: {intel.identified_fee_issue.evidence_review_ids.join(' · ')}</small>}</div></div>
          <div className="synthetic-banner">ⓘ &nbsp;<b>Demo dataset:</b> these are synthetic sample reviews for workflow demonstration, not actual Groww customer feedback.</div>
        </section>}

        {out && <section className="card" id="outputs"><Heading eyebrow="04 / PRODUCT OUTPUTS" title="From insight to action" description="Review the generated pulse and neutral fee clarification before preparing downstream actions." action={<span className="ready-tag">● READY FOR REVIEW</span>} />
          <div className="output-grid"><article className="output-panel pulse-panel"><div className="output-title"><span>↗</span><div><b>Weekly Product Pulse</b><small>PRODUCT TEAM BRIEF</small></div></div><PulseContent markdown={out.pulse.pulse_markdown}/><div className="report-actions"><button className="button secondary" onClick={copyPulse}>{copied ? '✓ Copied' : 'Copy pulse'}</button><button className="button secondary" onClick={() => downloadText('groww-weekly-product-pulse.md', out.pulse.pulse_markdown)}>Download Markdown ↓</button></div><div className="output-foot">Concise product summary <b>{out.pulse.word_count}/250 words</b></div></article>
          <article className="output-panel fee-explainer-panel"><div className="output-title"><span>₹</span><div><b>Fee Explainer</b><small>FACTS-ONLY CLARIFICATION</small></div><span className="output-status">NEUTRAL GUIDE</span></div><div className="explainer-intro"><b>What this clarification covers</b><p>A review-led signal and a neutral checklist for verifying the applicable fee. It does not determine the charge for an individual transaction.</p></div><div className="explainer-facts"><div className="explainer-label">KEY POINTS</div><ul>{out.explainer.bullets.map((b, i) => <li key={i}><span>✓</span><p>{b}</p></li>)}</ul></div><div className="source-links"><b>Official references</b><div className="source-link-list">{out.explainer.source_links.map(s => <a key={s.url} href={s.url} target="_blank" rel="noreferrer"><span>{s.title}</span><small>Open official source ↗</small></a>)}</div></div><div className="explainer-bottom"><div className="checked-date">Last checked <b>{out.explainer.last_checked}</b></div><div className="report-actions"><button className="button secondary" onClick={copyExplainer}>{copiedExplainer ? '✓ Copied' : 'Copy explainer'}</button><button className="button secondary" onClick={() => downloadText('groww-fee-explainer.txt', explainerMarkdown, 'text/plain')}>Download Text ↓</button></div></div></article></div>
          <div className="caution-note">ⓘ &nbsp;Review-derived observations are not proof of a specific fee rule. Verify official scheme disclosures before external use.</div>
        </section>}

        {out && <section className="card approval-card"><Heading eyebrow="05 / MCP REVIEW & APPROVAL" title="Prepare downstream actions" description="Review the destination and content of each action. Nothing is written until you explicitly approve." />
          <div className="approval-layout"><div><b>✓ &nbsp;Human approval required</b><p>Append this pulse to the local Notes document and create a local email draft. Email sending is disabled.</p></div><label>Draft recipient <small>OPTIONAL</small><input type="email" placeholder="name@company.com" value={email} onChange={e => setEmail(e.target.value)}/></label></div>
          <div className="approval-actions"><button className="button secondary" onClick={prepare} disabled={busy || !!done}>{done ? 'Preview completed' : busy ? 'Preparing…' : 'Preview actions'} →</button>{done && <span className="approved-label">✓ Actions completed</span>}</div>
          {preview && <div className="preview-box"><div className="preview-heading"><div><b>Approval preview</b><p>Confirm these two local actions before execution.</p></div><span>{queuedActions.length} actions queued</span></div>
            <div className="action-list">{queuedActions.map((action, i) => { const meta = actionDescription(action); return <article className="action-card" key={action.tool || i}><div className="action-icon">{meta.icon}</div><div className="action-copy"><div className="action-title"><b>{meta.title}</b><span className={'action-ready ' + (done ? 'action-complete' : '')}>{done ? 'COMPLETED' : 'READY'}</span></div><p>{meta.detail}</p><small>Destination: {meta.destination}</small></div></article>; })}</div>
            <details className="technical-details"><summary>View technical payload</summary><pre>{JSON.stringify(queuedActions, null, 2)}</pre></details>
            <div className="approval-confirm"><span>🔒 &nbsp;Local file writes only · No email will be sent</span><button className="button primary" onClick={approve} disabled={busy || !!done}>{done ? 'Actions completed ✓' : busy ? 'Executing actions…' : 'Approve & execute actions'} {!done && '→'}</button></div>
          </div>}
          {done && <div className="execution-result"><div className="execution-heading"><span className="success-check">✓</span><div><b>Execution completed</b><small>Results returned by the local MCP server</small></div></div><div className="result-list">{executionResults.map((result, i) => <div className="result-item" key={i}><span>✓</span><div><b>{i === 0 ? 'Notes updated' : 'Email draft created'}</b><p>{result}</p></div></div>)}</div></div>}
        </section>}
        {err && <div className="error-banner"><b>Something needs attention</b><p>{err}</p><button onClick={() => setErr('')}>Dismiss ×</button></div>}
        <footer className="page-footer"><span>GROWW WEEKLY PULSE · MILESTONE 02</span><span>Evidence-led intelligence &nbsp;·&nbsp; Human approval &nbsp;·&nbsp; Email sending disabled</span>{data && <button onClick={reset}>Start a new review</button>}</footer>
      </div>
    </main>
  </div>;
}