import { Link } from 'react-router-dom';
import { ArrowRight, Globe2, Zap, ShieldCheck, Code2, Sparkles, Building2, Lock, CheckCircle2, ArrowRightLeft } from 'lucide-react';
import { useState, useEffect } from 'react';

// A mock translation playground for the hero section
function PlaygroundMock() {
  const [typedText, setTypedText] = useState('');
  const fullText = "Hey! Let's build a truly inclusive internet for India. This API supports automatic language detection.";
  const translatedText = "नमस्ते! आइए भारत के लिए वास्तव में एक समावेशी इंटरनेट का निर्माण करें। यह एपीआई स्वचालित भाषा पहचान का समर्थन करता है।";
  
  useEffect(() => {
    let i = 0;
    const interval = setInterval(() => {
      if (i <= fullText.length) {
        setTypedText(fullText.slice(0, i));
        i++;
      } else {
        clearInterval(interval);
      }
    }, 40);
    return () => clearInterval(interval);
  }, []);

  const isComplete = typedText === fullText;

  return (
    <div style={{ 
      background: 'rgba(15, 23, 42, 0.6)', 
      backdropFilter: 'blur(12px)',
      border: '1px solid var(--border-glass)', 
      borderRadius: '24px',
      overflow: 'hidden',
      marginTop: '3rem',
      boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.5)',
      textAlign: 'left'
    }}>
      {/* Playground Header */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', borderBottom: '1px solid var(--border-glass)' }}>
        <div style={{ padding: '1rem 1.5rem', borderRight: '1px solid var(--border-glass)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-secondary)' }}>DETECT LANGUAGE</span>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#fff', background: 'rgba(255,255,255,0.1)', padding: '2px 8px', borderRadius: '4px' }}>Auto</span>
        </div>
        <div style={{ padding: '1rem 1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-secondary)' }}>TARGET</span>
          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: '#10b981', background: 'rgba(16,185,129,0.1)', padding: '2px 8px', borderRadius: '4px' }}>Hindi</span>
        </div>
      </div>
      
      {/* Playground Body */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', minHeight: '200px' }}>
        <div style={{ padding: '1.5rem', borderRight: '1px solid var(--border-glass)', color: '#fff', fontSize: '1.1rem', lineHeight: 1.6 }}>
          {typedText}
          <span className="cursor-blink" style={{ borderRight: '2px solid #3b82f6', marginLeft: '2px', animation: 'blink 1s step-end infinite' }}></span>
        </div>
        <div style={{ padding: '1.5rem', color: isComplete ? '#fff' : 'var(--text-tertiary)', fontSize: '1.1rem', lineHeight: 1.6, background: 'rgba(0,0,0,0.2)' }}>
          {isComplete ? translatedText : 'Translation will appear here...'}
        </div>
      </div>
      
      {/* Playground Footer */}
      <div style={{ padding: '1rem 1.5rem', borderTop: '1px solid var(--border-glass)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(0,0,0,0.3)' }}>
        <div style={{ display: 'flex', gap: '1rem' }}>
           <span style={{ fontSize: '0.8rem', color: 'var(--text-tertiary)' }}>~200ms latency</span>
           <span style={{ fontSize: '0.8rem', color: 'var(--text-tertiary)' }}>AI4Bharat IndicTrans2</span>
        </div>
        <Link to="/register" style={{ fontSize: '0.9rem', color: '#10b981', textDecoration: 'none', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
          Get your API Key <ArrowRight size={14} />
        </Link>
      </div>
    </div>
  );
}

export default function Landing() {
  return (
    <div style={{ paddingBottom: '4rem' }}>
      {/* Hero Section */}
      <section style={{ 
        padding: '6rem 2rem 2rem', 
        textAlign: 'center',
        background: 'linear-gradient(180deg, rgba(59, 130, 246, 0.1) 0%, transparent 100%)',
        position: 'relative',
        overflow: 'hidden'
      }}>
        <div style={{ maxWidth: '1000px', margin: '0 auto', position: 'relative', zIndex: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'center', flexWrap: 'wrap', gap: '1rem', marginBottom: '2rem' }}>
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(59,130,246,0.1)', border: '1px solid rgba(59,130,246,0.3)', padding: '0.4rem 1rem', borderRadius: '99px', color: 'var(--accent-primary)', fontSize: '0.85rem', fontWeight: 600 }}>
              <Sparkles size={14} /> Powered by AI4Bharat
            </div>
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.3)', padding: '0.4rem 1rem', borderRadius: '99px', color: '#10b981', fontSize: '0.85rem', fontWeight: 600 }}>
              🎁 Get 1,000 free credits on sign up
            </div>
          </div>
          
          <h1 className="public-hero-title" style={{ fontWeight: 800, lineHeight: 1.1, marginBottom: '1.5rem', color: '#fff', letterSpacing: '-1.5px', fontSize: 'clamp(2.5rem, 6vw, 4.5rem)' }}>
            Translation that feels native <br/> across <span style={{ background: 'linear-gradient(135deg, #3b82f6 0%, #10b981 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>India's languages</span>
          </h1>
          
          <p className="public-hero-subtitle" style={{ color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '3rem', maxWidth: '700px', margin: '0 auto 3rem', fontSize: '1.15rem' }}>
            Translate between English and 22 scheduled Indian languages, or directly between Indic languages, with output designed to preserve meaning, tone, and cultural context.
          </p>
          
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
            <Link to="/register" className="btn-primary" style={{ padding: '1rem 2rem', fontSize: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', textDecoration: 'none' }}>
              Try It for Free <ArrowRight size={18} />
            </Link>
            <a href={`${import.meta.env.VITE_API_BASE || 'https://api.indicsetu.krishiora.com'}/docs`} target="_blank" rel="noreferrer" style={{ padding: '1rem 2rem', fontSize: '1.1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(255,255,255,0.05)', color: '#fff', border: '1px solid var(--border-glass)', borderRadius: '8px', textDecoration: 'none', fontWeight: 600, transition: 'all 0.2s' }}>
              <Code2 size={18} /> Read Docs
            </a>
          </div>

          <PlaygroundMock />
        </div>
        
        {/* Decorative blur elements */}
        <div style={{ position: 'absolute', top: '10%', left: '0%', width: '400px', height: '400px', background: 'rgba(59,130,246,0.15)', filter: 'blur(120px)', borderRadius: '50%', pointerEvents: 'none' }}></div>
        <div style={{ position: 'absolute', top: '30%', right: '0%', width: '400px', height: '400px', background: 'rgba(16,185,129,0.1)', filter: 'blur(120px)', borderRadius: '50%', pointerEvents: 'none' }}></div>
      </section>

      {/* Features: Why translate with IndicSetu */}
      <section style={{ maxWidth: '1200px', margin: '6rem auto 5rem', padding: '0 2rem' }}>
        <h2 style={{ textAlign: 'center', fontSize: '2.5rem', fontWeight: 700, marginBottom: '3rem', color: '#fff', letterSpacing: '-1px' }}>Why translate with IndicSetu</h2>
        
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem' }}>
          {[
            { icon: <Globe2 size={24} color="#3b82f6" />, title: 'English ↔ Indic, and Indic ↔ Indic', desc: 'Translate in both directions between English and 22 Indic languages, or directly between supported Indic-language pairs using dedicated translation models.' },
            { icon: <Zap size={24} color="#f59e0b" />, title: 'Automatic language detection', desc: 'Don\'t know the source language? Set source_lang to "auto" and let our API figure it out instantly using robust language detection.' },
            { icon: <ArrowRightLeft size={24} color="#8b5cf6" />, title: 'Long-context understanding', desc: 'Translate up to 5,000 characters per request. Perfect for paragraph-level and document-level translation that maintains consistency.' },
            { icon: <CheckCircle2 size={24} color="#10b981" />, title: 'Preserve specific entities', desc: 'Need to keep brand names or specific terms in English? Pass a preserve_entities list to ensure critical words remain untouched.' }
          ].map((feature, i) => (
            <div key={i} className="glass-card" style={{ padding: '2rem', transition: 'transform 0.3s', cursor: 'default' }} onMouseEnter={e => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={e => e.currentTarget.style.transform = 'none'}>
              <div style={{ width: '50px', height: '50px', borderRadius: '12px', background: 'rgba(255,255,255,0.05)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.5rem', border: '1px solid var(--border-glass)' }}>
                {feature.icon}
              </div>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 600, color: '#fff', marginBottom: '0.75rem' }}>{feature.title}</h3>
              <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6 }}>{feature.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How to translate (Timeline) */}
      <section style={{ maxWidth: '1000px', margin: '0 auto 6rem', padding: '0 2rem' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginBottom: '4rem', textAlign: 'center' }}>
          <h2 style={{ fontSize: '2.5rem', fontWeight: 700, color: '#fff', letterSpacing: '-1px' }}>How to translate with IndicSetu</h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '1.15rem' }}>From plain text to fluent output in four simple steps.</p>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
          {[
            { step: '1', title: 'Send your source text', desc: 'POST plain text in English or any of the 22 supported scheduled Indian languages.' },
            { step: '2', title: 'Set languages', desc: 'Choose a supported target language. Use source_lang: "auto" when you want the API to detect the source language.' },
            { step: '3', title: 'Preserve entities (Optional)', desc: 'Provide a list of words or brand names that should not be translated.' },
            { step: '4', title: 'Receive translated text', desc: 'Get fluent, formatted output via our REST API, ready to display to your users.' },
          ].map((item, i) => (
            <div key={i} style={{ display: 'flex', gap: '2rem', alignItems: 'flex-start' }}>
              <div style={{ width: '60px', height: '60px', borderRadius: '16px', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-glass)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.5rem', fontWeight: 700, color: '#fff', flexShrink: 0 }}>
                {item.step}.
              </div>
              <div style={{ paddingTop: '0.5rem' }}>
                <h3 style={{ fontSize: '1.3rem', fontWeight: 600, color: '#fff', marginBottom: '0.5rem' }}>{item.title}</h3>
                <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', lineHeight: 1.6 }}>{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Zero Data Retention */}
      <section style={{ padding: '5rem 2rem', background: 'linear-gradient(180deg, transparent 0%, rgba(16, 185, 129, 0.05) 50%, transparent 100%)', borderTop: '1px solid rgba(16, 185, 129, 0.1)', borderBottom: '1px solid rgba(16, 185, 129, 0.1)', marginBottom: '6rem' }}>
        <div style={{ maxWidth: '900px', margin: '0 auto', textAlign: 'center' }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: '64px', height: '64px', borderRadius: '16px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.2)', marginBottom: '1.5rem', boxShadow: '0 0 20px rgba(16, 185, 129, 0.2)' }}>
            <Lock size={32} color="#10b981" />
          </div>
          <h2 style={{ fontSize: '2.5rem', fontWeight: 800, color: '#fff', marginBottom: '1.5rem', letterSpacing: '-0.5px' }}>
            Metadata-only history. <br />
            <span style={{ color: '#10b981' }}>Privacy controls built in.</span>
          </h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '1.15rem', lineHeight: 1.7, marginBottom: '2.5rem', maxWidth: '700px', margin: '0 auto 2.5rem' }}>
            Translation history stores usage metadata rather than your translation text. Account, billing and security records have separate retention requirements. Review the privacy notice and manage your rights from your dashboard.
          </p>
          <Link to="/privacy" style={{ color: '#10b981', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: '0.4rem', textDecoration: 'none' }}>
            Read our Privacy Policy <ArrowRight size={16} />
          </Link>
        </div>
      </section>

      {/* Split: Personal vs Business */}
      <section style={{ maxWidth: '1200px', margin: '0 auto', padding: '4rem 2rem', background: 'rgba(0,0,0,0.2)', borderRadius: '24px', border: '1px solid var(--border-glass)' }}>
        <div className="public-grid-split" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '4rem', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#10b981', fontWeight: 600, marginBottom: '1rem' }}>
              <Building2 size={20} /> For Businesses
            </div>
            <h2 style={{ fontSize: '2.5rem', fontWeight: 700, color: '#fff', marginBottom: '1.5rem', lineHeight: 1.2, letterSpacing: '-1px' }}>Scale your app for a billion users.</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', lineHeight: 1.6, marginBottom: '2rem' }}>
              Our business plans are designed for teams that need high-volume, highly reliable translation APIs. Invite your team, manage shared API keys, and monitor usage from a single org dashboard.
            </p>
            <ul style={{ listStyle: 'none', padding: 0, margin: '0 0 2rem 0', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {['Privacy request controls', 'Shared team wallets', 'Higher rate limits', 'Priority email & chat support'].map((item, i) => (
                <li key={i} style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: 'var(--text-primary)' }}>
                  <div style={{ width: '24px', height: '24px', borderRadius: '50%', background: 'rgba(16,185,129,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <ShieldCheck size={14} color="#10b981" />
                  </div>
                  {item}
                </li>
              ))}
            </ul>
            <Link to="/pricing" className="btn-primary" style={{ background: '#10b981', color: '#fff', textDecoration: 'none', padding: '0.8rem 1.5rem', borderRadius: '8px', fontWeight: 600, display: 'inline-block' }}>
              View Business Plans
            </Link>
          </div>
          
          <div style={{ position: 'relative' }}>
            <div style={{ position: 'absolute', top: '-20px', left: '-20px', width: '100%', height: '100%', background: 'linear-gradient(135deg, #10b981 0%, #3b82f6 100%)', opacity: 0.15, filter: 'blur(40px)', borderRadius: '24px' }}></div>
            <div className="glass-card" style={{ padding: '2rem', position: 'relative', zIndex: 10, background: 'rgba(15, 23, 42, 0.8)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem', borderBottom: '1px solid var(--border-glass)', paddingBottom: '1rem' }}>
                <span style={{ color: '#fff', fontWeight: 600 }}>Org API Keys</span>
                <span style={{ background: 'rgba(16,185,129,0.1)', color: '#10b981', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 600 }}>Business Pro</span>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {[
                  { name: 'Production Mobile App', usage: '2.4M', limit: '5M' },
                  { name: 'Marketing Website', usage: '800K', limit: '1M' },
                  { name: 'Customer Support Bot', usage: '1.2M', limit: '2M' }
                ].map((key, i) => (
                  <div key={i} style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid var(--border-glass)', borderRadius: '8px', padding: '1rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                      <span style={{ color: '#fff', fontWeight: 500 }}>{key.name}</span>
                      <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{key.usage} / {key.limit} chars</span>
                    </div>
                    <div style={{ width: '100%', height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                      <div style={{ width: '60%', height: '100%', background: '#10b981', borderRadius: '3px' }}></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section style={{ textAlign: 'center', padding: '6rem 2rem' }}>
        <h2 style={{ fontSize: '2.5rem', fontWeight: 700, color: '#fff', marginBottom: '1.5rem', letterSpacing: '-1px' }}>Ready to start translating?</h2>
        <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', marginBottom: '1rem' }}>Join hundreds of developers building the next generation of local apps.</p>
        <p style={{ color: '#10b981', fontSize: '1.1rem', fontWeight: 600, marginBottom: '2rem' }}>🎁 Get 1,000 free API credits when you create your account today.</p>
        <Link to="/register" className="btn-primary" style={{ padding: '1rem 3rem', fontSize: '1.1rem', textDecoration: 'none', display: 'inline-block' }}>
          Create an Account
        </Link>
      </section>
    </div>
  );
}
