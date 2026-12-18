import { useState, useEffect, useCallback } from 'react';
import { api } from '../api/client';
import type { HistoryItem } from '../api/client';
import { History as HistoryIcon, Star, Trash2, RefreshCw, BookmarkCheck, Bookmark } from 'lucide-react';

function formatTs(ts: number) {
  return new Date(ts * 1000).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
}

const LANGS: Record<string, string> = {
  hin_Deva: 'Hindi', mar_Deva: 'Marathi', ben_Beng: 'Bengali', tam_Taml: 'Tamil',
  tel_Telu: 'Telugu', kan_Knda: 'Kannada', mal_Mlym: 'Malayalam', guj_Gujr: 'Gujarati',
  pan_Guru: 'Punjabi', ory_Orya: 'Odia', asm_Beng: 'Assamese', urd_Arab: 'Urdu',
  npi_Deva: 'Nepali', san_Deva: 'Sanskrit', mai_Deva: 'Maithili',
  gom_Deva: 'Konkani', doi_Deva: 'Dogri', mni_Beng: 'Meitei',
  sat_Olck: 'Santali', snd_Arab: 'Sindhi', kas_Arab: 'Kashmiri', brx_Deva: 'Bodo',
};

function langLabel(code: string) { return LANGS[code] ?? code; }

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  const [targetLang, setTargetLang] = useState('');
  const [savedOnly, setSavedOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState<number | null>(null);

  const PAGE_SIZE = 20;

  const load = useCallback(async (p = 1) => {
    setLoading(true);
    try {
      const res = await api.v1.history.list({
        page: p, page_size: PAGE_SIZE,

        target_lang: targetLang || undefined,
        saved_only: savedOnly || undefined,
      });
      setItems(res.items);
      setTotal(res.total);
      setPage(p);
    } catch { /* ignore */ }
    finally { setLoading(false); }
  }, [targetLang, savedOnly]);

  useEffect(() => { load(1); }, [load]);

  const handleToggleSave = async (id: number) => {
    await api.v1.history.toggleSave(id);
    setItems(prev => prev.map(it => it.id === id ? { ...it, is_saved: !it.is_saved } : it));
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Delete this translation?')) return;
    await api.v1.history.delete(id);
    setItems(prev => prev.filter(it => it.id !== id));
    setTotal(prev => prev - 1);
  };

  const totalPages = Math.ceil(total / PAGE_SIZE);

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: '1.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <HistoryIcon size={24} style={{ color: 'var(--accent-primary)' }} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Translation History</h1>
        </div>
        <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{total.toLocaleString()} translations</p>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '1.25rem' }}>
        <select
          value={targetLang}
          onChange={e => setTargetLang(e.target.value)}
          style={{
            background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)',
            color: 'var(--text-primary)', borderRadius: '8px', padding: '0.55rem 0.75rem', fontSize: '0.875rem'
          }}
        >
          <option value="">All languages</option>
          {Object.entries(LANGS).map(([code, label]) => <option key={code} value={code}>{label}</option>)}
        </select>
        <button
          onClick={() => setSavedOnly(v => !v)}
          style={{
            display: 'flex', alignItems: 'center', gap: '0.4rem', padding: '0.55rem 1rem',
            borderRadius: '8px', border: `1px solid ${savedOnly ? 'var(--accent-primary)' : 'var(--border-glass)'}`,
            background: savedOnly ? 'rgba(59,130,246,0.15)' : 'rgba(255,255,255,0.04)',
            color: savedOnly ? 'var(--accent-primary)' : 'var(--text-secondary)',
            cursor: 'pointer', fontSize: '0.875rem'
          }}
        >
          <Star size={14} /> Saved only
        </button>
      </div>

      {/* List */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-secondary)' }}>
          <RefreshCw size={20} className="spin" style={{ marginBottom: '0.75rem' }} /><br />Loading…
        </div>
      ) : items.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-secondary)' }}>
          {targetLang || savedOnly ? 'No results match your filters.' : 'No translations yet. Go translate something!'}
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {items.map(item => (
            <div key={item.id} className="glass-card" style={{ padding: '1rem 1.25rem' }}>
              <div
                style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '1rem', cursor: 'pointer' }}
                onClick={() => setExpanded(expanded === item.id ? null : item.id)}
              >
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', marginBottom: '0.35rem', flexWrap: 'wrap' }}>
                    <span style={{ fontSize: '0.72rem', background: 'rgba(59,130,246,0.15)', color: 'var(--accent-primary)', padding: '0.15rem 0.5rem', borderRadius: '99px' }}>
                      EN → {langLabel(item.target_lang)}
                    </span>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>{formatTs(item.created_at)}</span>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>⚡{item.credits_charged.toLocaleString()} cr</span>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-secondary)' }}>⏱{item.processing_ms}ms</span>
                  </div>
                  <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                    Translation text is not stored in this history. Account-linked usage metadata is retained.
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '0.4rem', flexShrink: 0 }}>
                  <button
                    onClick={e => { e.stopPropagation(); handleToggleSave(item.id); }}
                    title={item.is_saved ? 'Unsave' : 'Save'}
                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: item.is_saved ? '#f59e0b' : 'var(--text-secondary)', padding: '0.25rem' }}
                  >
                    {item.is_saved ? <BookmarkCheck size={16} /> : <Bookmark size={16} />}
                  </button>
                  <button
                    onClick={e => { e.stopPropagation(); handleDelete(item.id); }}
                    title="Delete"
                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)', padding: '0.25rem' }}
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div style={{ display: 'flex', justifyContent: 'center', gap: '0.5rem', marginTop: '1.5rem' }}>
          <button onClick={() => load(page - 1)} disabled={page === 1} className="btn-secondary" style={{ padding: '0.45rem 1rem' }}>← Prev</button>
          <span style={{ color: 'var(--text-secondary)', lineHeight: '2.1', fontSize: '0.875rem' }}>Page {page} of {totalPages}</span>
          <button onClick={() => load(page + 1)} disabled={page === totalPages} className="btn-secondary" style={{ padding: '0.45rem 1rem' }}>Next →</button>
        </div>
      )}
    </div>
  );
}
