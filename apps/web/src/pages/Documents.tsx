import { useState, useRef, useEffect } from 'react';
import { api } from '../api/client';
import { useAuth } from '../contexts/auth';
import { FileText, Download, UploadCloud, AlertCircle, Info, Loader2 } from 'lucide-react';

const INDIC_LANGS = [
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

export default function Documents() {
  const { refreshUser } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [targetLang, setTargetLang] = useState('hin_Deva');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [translatedText, setTranslatedText] = useState<string>('');
  
  const [estimate, setEstimate] = useState<{ total_chars: number; estimated_credits: number; can_translate: boolean } | null>(null);
  const [estimating, setEstimating] = useState(false);
  
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
      setTranslatedText('');
      setError(null);
    }
  };

  useEffect(() => {
    if (!file) {
      setEstimate(null);
      return;
    }
    const fetchEstimate = async () => {
      setEstimating(true);
      setError(null);
      try {
        const res = await api.v1.translate.documentEstimate(file);
        setEstimate(res);
      } catch (e: any) {
        setError(e.message || "Failed to estimate cost");
      } finally {
        setEstimating(false);
      }
    };
    fetchEstimate();
  }, [file]);

  const startTranslation = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setTranslatedText('');

    try {
      const response = await api.v1.translate.documentFile(file, targetLang);
      
      if (!response.ok) {
        let errMessage = `HTTP Error ${response.status}`;
        try {
          const errData = await response.json();
          if (errData.detail) errMessage = errData.detail;
        } catch { /* Keep the HTTP status when the response has no JSON body. */ }
        throw new Error(errMessage);
      }

      const blob = await response.blob();
      
      let outputFilename = `translated_${file.name}`;
      const contentDisposition = response.headers.get('Content-Disposition');
      if (contentDisposition) {
        const match = contentDisposition.match(/filename=([^;]+)/);
        if (match && match[1]) {
          outputFilename = match[1].replace(/['"]/g, '');
        }
      }

      const url = window.URL.createObjectURL(blob);
      const element = document.createElement("a");
      element.href = url;
      element.download = outputFilename;
      document.body.appendChild(element);
      element.click();
      window.URL.revokeObjectURL(url);
      
      setTranslatedText(`Translation complete! File downloaded as ${outputFilename}`);
      refreshUser();
    } catch (err: any) {
      setError(err.message || "Failed to process document");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
          <FileText size={24} style={{ color: 'var(--accent-primary)' }} />
          <h1 style={{ margin: 0, fontSize: '1.5rem', fontWeight: 700 }}>Document Translation</h1>
        </div>
        <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
          Translate .txt, .docx, and .pdf files instantly. (Costs 2x credits per character)
        </p>
      </div>

      <div className="glass-card" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
        {/* Upload Zone */}
        <div 
          style={{
            border: `2px dashed ${file ? 'var(--accent-primary)' : 'var(--border-glass)'}`,
            borderRadius: '12px',
            padding: '3rem 2rem',
            textAlign: 'center',
            cursor: 'pointer',
            transition: 'border 0.2s',
            background: file ? 'rgba(59, 130, 246, 0.05)' : 'rgba(255,255,255,0.02)',
            marginBottom: '1.5rem'
          }}
          onClick={() => fileInputRef.current?.click()}
        >
          <input 
            type="file" 
            ref={fileInputRef} 
            style={{ display: 'none' }}
            accept=".txt,.pdf,.docx"
            onChange={handleFileChange}
          />
          <UploadCloud size={40} style={{ margin: '0 auto 1rem', color: file ? 'var(--accent-primary)' : 'var(--text-secondary)' }} />
          {file ? (
            <p style={{ margin: 0, fontWeight: 600, color: 'var(--text-primary)' }}>{file.name}</p>
          ) : (
            <p style={{ margin: 0, color: 'var(--text-secondary)' }}>Click to upload or drag and drop (.txt, .docx, .pdf)</p>
          )}
        </div>

        {/* Controls */}
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end', marginBottom: '1.5rem' }}>
          <div style={{ flex: 1 }}>
            <label style={{ display: 'block', fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>Target Language</label>
            <select
              value={targetLang}
              onChange={(e) => setTargetLang(e.target.value)}
              disabled={loading}
              style={{
                width: '100%',
                background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)',
                color: 'var(--text-primary)', borderRadius: '8px', padding: '0.6rem 0.75rem',
                fontSize: '0.9rem', cursor: 'pointer'
              }}
            >
              <option value="eng_Latn">English</option>
              <optgroup label="Indic Languages">
                {INDIC_LANGS.map(l => (
                  <option key={l.code} value={l.code}>{l.label}</option>
                ))}
              </optgroup>
            </select>
          </div>
          
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            {estimating && <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}><Loader2 size={14} className="spin" /> Estimating cost...</span>}
            {estimate && !estimating && (
              <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                <Info size={14} />
                ~{estimate.estimated_credits.toLocaleString()} credits
                {!estimate.can_translate && (
                  <span style={{ color: '#ef4444', marginLeft: '0.25rem' }}>· Insufficient balance</span>
                )}
              </span>
            )}
            <button
              onClick={startTranslation}
              disabled={!file || loading || estimating || (estimate ? !estimate.can_translate : false)}
              className="btn-primary"
              style={{ padding: '0.6rem 1.5rem', minWidth: '140px' }}
            >
              {loading ? 'Processing...' : 'Translate'}
            </button>
          </div>
        </div>
        
        {error && (
          <div style={{ padding: '1rem', background: 'rgba(239, 68, 68, 0.1)', color: '#ef4444', borderRadius: '8px', display: 'flex', alignItems: 'flex-start', gap: '0.5rem', marginBottom: '1.5rem' }}>
            <AlertCircle size={18} style={{ marginTop: '2px' }} />
            <p style={{ margin: 0 }}>{error}</p>
          </div>
        )}

        {/* Progress & Output */}
        {(loading || translatedText) && (
          <div style={{ paddingTop: '1.5rem', borderTop: '1px solid var(--border-glass)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1rem' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: '500', color: 'white' }}>Translation Status</h2>
            </div>
            
            {loading && (
              <div style={{ padding: '2rem', textAlign: 'center', background: 'rgba(255,255,255,0.03)', borderRadius: '8px', border: '1px solid var(--border-glass)' }}>
                <div style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>Translating document... this may take a few minutes depending on the file size.</div>
                <div style={{ width: '40px', height: '40px', border: '3px solid rgba(255,255,255,0.1)', borderTopColor: 'var(--accent-primary)', borderRadius: '50%', animation: 'spin 1s linear infinite', margin: '0 auto' }}></div>
              </div>
            )}

            {translatedText && !loading && (
              <div>
                <div style={{ 
                  background: 'rgba(255,255,255,0.03)', padding: '2rem', borderRadius: '8px', 
                  border: '1px solid var(--border-glass)', textAlign: 'center', color: '#10b981',
                  marginBottom: '1rem'
                }}>
                  <Download size={32} style={{ margin: '0 auto 1rem auto' }} />
                  {translatedText}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
