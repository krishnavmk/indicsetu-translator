import { useState, useEffect } from 'react';
import { api } from '../api/client';
import { useAuth } from '../contexts/auth';
import { Languages, Copy, Check, Loader2, Info, Zap } from 'lucide-react';

const LANGUAGES = [
  { code: 'eng_Latn', label: 'English' },
  { code: 'asm_Beng', label: 'Assamese' },
  { code: 'ben_Beng', label: 'Bengali' },
  { code: 'brx_Deva', label: 'Bodo' },
  { code: 'doi_Deva', label: 'Dogri' },
  { code: 'guj_Gujr', label: 'Gujarati' },
  { code: 'hin_Deva', label: 'Hindi' },
  { code: 'kan_Knda', label: 'Kannada' },
  { code: 'kas_Arab', label: 'Kashmiri (Arabic)' },
  { code: 'gom_Deva', label: 'Konkani' },
  { code: 'mai_Deva', label: 'Maithili' },
  { code: 'mal_Mlym', label: 'Malayalam' },
  { code: 'mni_Beng', label: 'Meitei' },
  { code: 'mar_Deva', label: 'Marathi' },
  { code: 'npi_Deva', label: 'Nepali' },
  { code: 'ory_Orya', label: 'Odia' },
  { code: 'pan_Guru', label: 'Punjabi' },
  { code: 'san_Deva', label: 'Sanskrit' },
  { code: 'sat_Olck', label: 'Santali' },
  { code: 'snd_Arab', label: 'Sindhi' },
  { code: 'tam_Taml', label: 'Tamil' },
  { code: 'tel_Telu', label: 'Telugu' },
  { code: 'urd_Arab', label: 'Urdu' },
];

export default function Translate() {
  const { user, refreshUser } = useAuth();
  const [sourceText, setSourceText] = useState('');
  const [sourceLang, setSourceLang] = useState('auto');
  const [targetLang, setTargetLang] = useState('hin_Deva');
  const [result, setResult] = useState<null | {
    translated_text: string;
    credits_charged: number;
    wallet_balance: number;
    processing_ms: number;
    model: string;
    detected_languages?: string[];
    warnings?: { segment: number; message: string }[];
  }>(null);
  const [preserveTerms, setPreserveTerms] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [estimate, setEstimate] = useState<{ estimated_credits: number; can_translate: boolean } | null>(null);
  // Discard estimates after the input or language selection changes.
  useEffect(() => {
    let active = true;
    setEstimate(null);
    if (!sourceText.trim() || sourceText.length > 5000) return;
    const timer = setTimeout(async () => {
      try {
        const res = await api.v1.translate.estimate({ text: sourceText, source_lang: sourceLang, target_lang: targetLang });
        if (active) setEstimate(res);
      } catch { /* Translation remains available if estimation fails. */ }
    }, 400);
    return () => { active = false; clearTimeout(timer); };
  }, [sourceText, sourceLang, targetLang]);

  const handleTranslate = async () => {
    if (loading || !sourceText.trim() || sourceText.length > 5000) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.v1.translate.run({ text: sourceText, source_lang: sourceLang, target_lang: targetLang, preserve_technical_terms: preserveTerms });
      setResult(res);
      refreshUser(); // update wallet balance in header
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Translation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (result?.translated_text) {
      navigator.clipboard.writeText(result.translated_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    }
  };

  const charCount = sourceText.length;
  const overLimit = charCount > 5000;

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <img src="/favicon.png" alt="IndicSetu Icon" style={{ width: '28px', height: '28px', borderRadius: '6px' }} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Translate</h1>
        </div>
        <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          English ↔ 22 Indian languages · Indic ↔ Indic · Powered by IndicTrans2
        </p>
        <div style={{ marginTop: '0.75rem', fontSize: '0.8rem', background: 'rgba(59, 130, 246, 0.1)', color: 'var(--accent-secondary)', padding: '0.5rem 0.75rem', borderRadius: '6px', display: 'inline-block', border: '1px solid rgba(59, 130, 246, 0.2)' }}>
          <strong>Playground Note:</strong> This page uses your active login session to translate. 
          Use <strong>API Keys</strong> when integrating translations into your own external apps!
        </div>
      </div>

      {/* Wallet balance bar */}
      {user && (
        <div className="glass-card" style={{ padding: '0.75rem 1.25rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
            <Zap size={15} style={{ color: 'var(--accent-primary)' }} />
            Credits available:&nbsp;
            <strong style={{ color: user.wallet_balance > 0 ? 'var(--accent-primary)' : '#ef4444' }}>
              {user.wallet_balance.toLocaleString()}
            </strong>
          </div>
          {user.wallet_balance === 0 && (
            <a href="/dashboard/wallet" style={{ fontSize: '0.8rem', color: 'var(--accent-primary)', textDecoration: 'none' }}>
              Top up →
            </a>
          )}
        </div>
      )}

      {/* Editor */}
      <div className="glass-card" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
        {/* Language selectors */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
          <label style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
            Source: <select
              aria-label="Source language"
              value={sourceLang}
              disabled={loading}
              onChange={e => setSourceLang(e.target.value)}
              style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', color: 'var(--text-primary)', borderRadius: '8px', padding: '0.4rem 0.75rem', fontSize: '0.875rem' }}
            >
              <option value="auto">Auto-detect</option>
              {LANGUAGES.map(l => <option key={l.code} value={l.code}>{l.label}</option>)}
            </select>
          </label>
          <span style={{ color: 'var(--text-secondary)' }}>→</span>
          <select
            aria-label="Target language"
            disabled={loading}
            value={targetLang}
            onChange={e => setTargetLang(e.target.value)}
            style={{
              background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)',
              color: 'var(--text-primary)', borderRadius: '8px', padding: '0.4rem 0.75rem',
              fontSize: '0.875rem', cursor: 'pointer'
            }}
          >
            {LANGUAGES.map(l => <option key={l.code} value={l.code}>{l.label}</option>)}
          </select>
        </div>

        <label style={{ display: 'block', marginBottom: '1rem' }}>
          <input type="checkbox" checked={preserveTerms} disabled={loading} onChange={e => setPreserveTerms(e.target.checked)} /> Preserve technical terms
        </label>
        {/* Source textarea */}
        <textarea
          aria-label="Text to translate"
          disabled={loading}
          value={sourceText}
          onChange={e => setSourceText(e.target.value)}
          placeholder="Type or paste text in English or any Indic language here…"
          rows={8}
          style={{
            width: '100%', resize: 'vertical', minHeight: '180px',
            background: 'rgba(255,255,255,0.04)', border: `1px solid ${overLimit ? '#ef4444' : 'var(--border-glass)'}`,
            borderRadius: '8px', color: 'var(--text-primary)', fontSize: '1rem',
            padding: '1rem', lineHeight: 1.6, fontFamily: 'inherit', boxSizing: 'border-box',
          }}
        />

        {/* Footer bar */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span style={{ color: overLimit ? '#ef4444' : 'var(--text-secondary)' }}>{charCount}/5000</span>
            {estimate && !overLimit && (
              <span style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                <Info size={13} />
                ~{estimate.estimated_credits.toLocaleString()} credits
                {!estimate.can_translate && (
                  <span style={{ color: '#ef4444', marginLeft: '0.25rem' }}>· Insufficient balance</span>
                )}
              </span>
            )}
          </div>
          <button
            onClick={handleTranslate}
            disabled={loading || overLimit || !sourceText.trim() || (estimate ? !estimate.can_translate : false)}
            className="btn-primary"
            style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', minWidth: '130px', justifyContent: 'center' }}
          >
            {loading ? <><Loader2 size={16} className="spin" /> Translating…</> : <><Languages size={16} /> Translate</>}
          </button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.4)', borderRadius: '10px', padding: '1rem', marginBottom: '1rem', color: '#f87171' }}>
          {error}
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="glass-card" style={{ padding: '1.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', gap: '1.25rem' }}>
              <span>⏱ {result.processing_ms}ms</span>
              <span>⚡ {result.credits_charged.toLocaleString()} credits</span>
              <span>💳 Balance: {result.wallet_balance.toLocaleString()}</span>
            </div>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                onClick={handleCopy}
                style={{ background: 'none', border: '1px solid var(--border-glass)', borderRadius: '6px', padding: '0.35rem 0.75rem', color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.8rem' }}
              >
                {copied ? <Check size={14} /> : <Copy size={14} />} {copied ? 'Copied' : 'Copy'}
              </button>
            </div>
          </div>
          <div style={{ fontSize: '1rem', lineHeight: 1.8, color: 'var(--text-primary)', whiteSpace: 'pre-wrap', minHeight: '80px' }}>
            {result.detected_languages?.length ? <p style={{ fontSize: '0.85rem' }}>Detected: {result.detected_languages.map(code => LANGUAGES.find(l => l.code === code)?.label ?? code).join(', ')}</p> : null}
            {result.warnings?.length ? <div role="status" style={{ color: '#fbbf24' }}>Some text was retained unchanged. Try selecting its source language or translating a complete sentence separately.
              <ul>{result.warnings.map((warning, i) => <li key={i}>Segment {warning.segment + 1}: {warning.message}</li>)}</ul>
            </div> : null}
            {result.translated_text}
          </div>
        </div>
      )}
    </div>
  );
}
