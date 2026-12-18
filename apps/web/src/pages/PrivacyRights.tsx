import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { useAuth } from '../contexts/auth';

type RequestItem = { id: number; kind: string; details: string; status: string; response: string; due_at: number };
export default function PrivacyRights() {
  const { user, logout, refreshUser } = useAuth();
  const [items, setItems] = useState<RequestItem[]>([]);
  const [notice, setNotice] = useState<{version: string; adult_only: boolean; operator_name: string; contact_email: string} | null>(null);
  const [ack, setAck] = useState(false);
  const [adult, setAdult] = useState(false);
  const [name, setName] = useState(user?.name || '');
  const [closeConfirmation, setCloseConfirmation] = useState('');
  const [kind, setKind] = useState('access');
  const [details, setDetails] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [responses, setResponses] = useState<Record<number, string>>({});
  const [statuses, setStatuses] = useState<Record<number, string>>({});
  const load = useCallback(async () => {
    const result = user?.is_admin ? await api.v1.privacy.adminList() : await api.v1.privacy.list();
    setItems(result.items);
  }, [user?.is_admin]);
  useEffect(() => { api.v1.privacy.notice().then(setNotice).catch(() => setMessage('Unable to load privacy notice')); load().catch(() => setMessage('Unable to load requests. Please retry.')); }, [load]);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setMessage('');
    try {
      await api.v1.privacy.submit(kind, details);
      setDetails(''); setMessage('Request recorded. Our response target is 30 days.'); await load();
    } catch (e) { setMessage(e instanceof Error ? e.message : 'Unable to submit request'); }
    finally { setBusy(false); }
  };
  const resolve = async (id: number) => {
    setBusy(true); setMessage('');
    try { await api.v1.privacy.resolve(id, statuses[id] || 'in_review', responses[id] || ''); await load(); }
    catch (e) { setMessage(e instanceof Error ? e.message : 'Unable to save response'); }
    finally { setBusy(false); }
  };
  const action = async (work: () => Promise<unknown>, success: string) => {
    setBusy(true); setMessage('');
    try { await work(); setMessage(success); }
    catch (e) { setMessage(e instanceof Error ? e.message : 'Request failed'); }
    finally { setBusy(false); }
  };
  const download = async () => {
    const data = await api.v1.privacy.export();
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
    const link = document.createElement('a'); link.href=url; link.download='indicsetu-account.json'; link.click();
    setTimeout(() => URL.revokeObjectURL(url),1000);
  };
  return <div style={{ maxWidth: 800 }}>
    <h1>Privacy &amp; rights</h1>
    <p>Read our <Link to="/privacy">privacy notice</Link>. Request access, correction, erasure, grievance review, or nomination here. Do not include passwords, API keys, identity documents, or translation content.</p>
    <p>Withdrawal stops new translations for your account and organisations you own. Requests remain accessible. Erasure and legally retained records need operator review; submitting a request does not mean it is completed.</p>
    {notice && <section className="glass-card" style={{ padding: '1rem', marginBottom: '1rem' }}>
      <h2>Current privacy notice</h2>
      {notice.operator_name && <p>Operator: {notice.operator_name}</p>}
      {notice.contact_email && <p>Privacy contact: <a href={`mailto:${notice.contact_email}`}>{notice.contact_email}</a></p>}
      <p>Notice version {notice.version}. Existing accounts must acknowledge the current notice before further translations.</p>
      <label><input type="checkbox" checked={ack} onChange={e => setAck(e.target.checked)} /> I have read the <Link to="/privacy">privacy notice</Link> and request these services.</label>
      {notice.adult_only && <label style={{ display: 'block' }}><input type="checkbox" checked={adult} onChange={e => setAdult(e.target.checked)} /> I am 18 or older.</label>}
      <button className="btn-secondary" disabled={busy || !ack || (notice.adult_only && !adult)} onClick={() => action(() => api.v1.privacy.acknowledge(notice.version, adult), 'Notice acknowledged. Any previous withdrawal remains in effect.')}>Acknowledge notice</button>
    </section>}
    <section className="glass-card" style={{ padding: '1rem', marginBottom: '1rem' }}>
      <h2>Translation processing</h2>
      <button className="btn-secondary" disabled={busy} onClick={() => action(() => api.v1.privacy.withdraw(), 'Withdrawal recorded. New translations are blocked; privacy rights remain available.')}>Withdraw translation processing</button>
    </section>
    <section className="glass-card" style={{ padding: '1rem', marginBottom: '1rem' }}>
      <h2>Access and correction</h2>
      <button className="btn-secondary" disabled={busy} onClick={() => action(download, 'Account export downloaded. Keep it secure.')}>Download account data</button>
      <label htmlFor="profile-name" style={{ display: 'block' }}>Profile name</label>
      <input id="profile-name" className="input-field" maxLength={100} value={name} onChange={e => setName(e.target.value)} />
      <button className="btn-secondary" disabled={busy} onClick={() => action(async () => { await api.v1.privacy.correctName(name); await refreshUser(); }, 'Profile updated.')}>Save name</button>
    </section>
    <form onSubmit={submit} className="glass-card" style={{ padding: '1.5rem' }}>
      <label htmlFor="privacy-kind">Request type</label>
      <select id="privacy-kind" className="input-field" value={kind} onChange={e => setKind(e.target.value)}>
        {['access', 'correction', 'erasure', 'grievance', 'nomination', 'withdrawal'].map(k => <option key={k} value={k}>{k}</option>)}
      </select>
      <label htmlFor="privacy-details">Describe your request</label>
      <textarea id="privacy-details" className="input-field" required maxLength={4000} value={details} onChange={e => setDetails(e.target.value)} />
      <button className="btn-primary" disabled={busy || !details.trim()}>Submit request</button>
    </form>
    <p role="status">{message}</p>
    <button className="btn-secondary" onClick={() => load().catch(() => setMessage('Unable to load requests'))}>Refresh requests</button>
    <section className="glass-card" style={{ padding: '1rem', marginTop: '1rem' }}>
      <h2>Close account</h2>
      <p>Closure disables account access and keys immediately. Erasure is reviewed separately for retention, legal holds, processors and backups. Transfer owned organisations and cancel recurring subscriptions first.</p>
      <label htmlFor="close-account">Type CLOSE to confirm</label>
      <input id="close-account" className="input-field" value={closeConfirmation} onChange={e => setCloseConfirmation(e.target.value)} autoComplete="off" />
      <button disabled={busy || closeConfirmation !== 'CLOSE'} onClick={() => action(async () => { await api.v1.privacy.closeAccount(); logout(); }, 'Account closed. Erasure review queued.')}>Close my account</button>
    </section>
    <h2>{user?.is_admin ? 'Privacy review queue' : 'Your requests'}</h2>
    {items.map(item => <article className="glass-card" key={item.id} style={{ padding: '1rem', marginTop: '1rem' }}>
      <strong>#{item.id} · {item.kind} · {item.status}</strong>
      <p style={{ whiteSpace: 'pre-wrap' }}>{item.details}</p>
      <p>Response target: {new Date(item.due_at * 1000).toLocaleDateString('en-IN')}</p>
      {item.response && <p style={{ whiteSpace: 'pre-wrap' }}>Response: {item.response}</p>}
      {user?.is_admin && <div>
        <label htmlFor={`status-${item.id}`}>Status</label>
        <select id={`status-${item.id}`} value={statuses[item.id] || 'in_review'} onChange={e => setStatuses({ ...statuses, [item.id]: e.target.value })}>
          <option value="in_review">In review</option><option value="completed">Completed</option><option value="declined">Declined</option>
        </select>
        <label htmlFor={`response-${item.id}`}>Response (complete the underlying work before marking completed)</label>
        <textarea id={`response-${item.id}`} className="input-field" maxLength={4000} value={responses[item.id] || ''} onChange={e => setResponses({ ...responses, [item.id]: e.target.value })} />
        <button disabled={busy || !responses[item.id]?.trim()} onClick={() => resolve(item.id)}>Save response</button>
      </div>}
    </article>)}
  </div>;
}
