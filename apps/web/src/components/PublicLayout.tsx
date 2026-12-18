import { Link, Outlet } from 'react-router-dom';
import { useAuth } from '../contexts/auth';
import { ArrowRight } from 'lucide-react';

export default function PublicLayout() {
  const { user } = useAuth();

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', background: 'var(--bg-primary)' }}>
      {/* Header */}
      <header style={{
        position: 'sticky', top: 0, zIndex: 50,
        background: 'rgba(9, 14, 23, 0.8)',
        backdropFilter: 'blur(12px)',
        borderBottom: '1px solid var(--border-glass)'
      }}>
        <div className="public-header-inner" style={{ maxWidth: '1200px', margin: '0 auto', padding: '1rem 2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', textDecoration: 'none' }}>
            <img src="/favicon.png" alt="IndicSetu Icon" style={{ width: '32px', height: '32px', borderRadius: '8px', boxShadow: '0 0 15px rgba(59, 130, 246, 0.5)' }} />
            <span style={{ fontSize: '1.25rem', fontWeight: 800, color: '#fff', letterSpacing: '-0.5px' }}>
              Indic<span style={{ color: 'var(--accent-primary)' }}>Setu</span>
            </span>
          </Link>

          <nav className="public-nav">
            <Link to="/pricing" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500, transition: 'color 0.2s' }} onMouseEnter={e => e.currentTarget.style.color = '#fff'} onMouseLeave={e => e.currentTarget.style.color = 'var(--text-secondary)'}>
              Pricing
            </Link>
            <a href={`${import.meta.env.VITE_API_BASE || 'https://api.indicsetu.krishiora.com'}/docs`} target="_blank" rel="noreferrer" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500, transition: 'color 0.2s' }} onMouseEnter={e => e.currentTarget.style.color = '#fff'} onMouseLeave={e => e.currentTarget.style.color = 'var(--text-secondary)'}>
              API Docs
            </a>

            <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginLeft: '1rem' }}>
              {user ? (
                <Link to="/dashboard" className="btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', textDecoration: 'none' }}>
                  Dashboard <ArrowRight size={16} />
                </Link>
              ) : (
                <>
                  <Link to="/login" style={{ color: '#fff', textDecoration: 'none', fontWeight: 600 }}>Log in</Link>
                  <Link to="/register" className="btn-primary" style={{ textDecoration: 'none' }}>Start Free</Link>
                </>
              )}
            </div>
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main style={{ flex: 1 }}>
        <Outlet />
      </main>

      {/* Footer */}
      <footer style={{ borderTop: '1px solid var(--border-glass)', padding: '4rem 2rem', background: 'rgba(0,0,0,0.2)' }}>
        <div className="public-footer-layout" style={{ maxWidth: '1200px', margin: '0 auto' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
              <img src="/favicon.png" alt="IndicSetu Icon" style={{ width: '20px', height: '20px', borderRadius: '4px' }} />
              <span style={{ fontSize: '1.25rem', fontWeight: 800, color: '#fff' }}>IndicSetu</span>
            </div>
            <p style={{ color: 'var(--text-secondary)', maxWidth: '300px', fontSize: '0.9rem', lineHeight: 1.6 }}>
              Bridging the language gap in India with enterprise-grade AI translation for 22 regional languages.
            </p>
          </div>

          <div className="public-footer-links">
            <div>
              <h4 style={{ color: '#fff', fontWeight: 600, marginBottom: '1rem' }}>Product</h4>
              <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                <li><Link to="/pricing" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontSize: '0.9rem' }}>Pricing</Link></li>
                <li><a href={`${import.meta.env.VITE_API_BASE || 'https://api.indicsetu.krishiora.com'}/docs`} style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontSize: '0.9rem' }}>API Documentation</a></li>
              </ul>
            </div>
            <div>
              <h4 style={{ color: '#fff', fontWeight: 600, marginBottom: '1rem' }}>Company</h4>
              <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                <li><Link to="/privacy" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontSize: '0.9rem' }}>Privacy Policy</Link></li>
                <li><Link to="/terms" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontSize: '0.9rem' }}>Terms & Conditions</Link></li>
                <li><a href="mailto:support@indicsetu.com" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontSize: '0.9rem' }}>Contact Sales</a></li>
              </ul>
            </div>
          </div>
        </div>
        <div style={{ maxWidth: '1200px', margin: '3rem auto 0', paddingTop: '1.5rem', borderTop: '1px solid var(--border-glass)', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
          © {new Date().getFullYear()} IndicSetu. All rights reserved. Powered by AI4Bharat IndicTrans2.
        </div>
      </footer>
    </div>
  );
}
