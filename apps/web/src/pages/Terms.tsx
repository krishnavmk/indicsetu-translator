import { Scale, Activity, Ban, AlertTriangle } from 'lucide-react';

export default function TermsAndConditions() {
  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', padding: '4rem 2rem' }}>
      <h1 style={{ fontSize: '2.5rem', fontWeight: 800, marginBottom: '1rem', color: '#fff' }}>Terms & Conditions</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '3rem', fontSize: '1.1rem' }}>
        Last updated: {new Date().toLocaleDateString('en-IN', { year: 'numeric', month: 'long', day: 'numeric' })}
      </p>

      <div className="glass-card" style={{ padding: '2rem', marginBottom: '3rem', border: '1px solid rgba(139, 92, 246, 0.4)', background: 'rgba(139, 92, 246, 0.05)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
          <div style={{ padding: '0.75rem', background: 'rgba(139, 92, 246, 0.2)', borderRadius: '12px', color: '#a78bfa' }}>
            <Scale size={28} />
          </div>
          <h2 style={{ margin: 0, fontSize: '1.5rem', color: '#fff' }}>Service Agreement</h2>
        </div>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.7, margin: 0 }}>
          By creating an account and generating API keys on IndicSetu, you agree to the following terms. 
          IndicSetu is a B2B API infrastructure service. We provide access to state-of-the-art machine translation models for Indic languages.
        </p>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '2.5rem', color: 'var(--text-secondary)', lineHeight: 1.7 }}>
        <section>
          <h3 style={{ fontSize: '1.25rem', color: '#fff', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Activity size={20} color="var(--accent-primary)" />
            1. API Usage & Rate Limiting
          </h3>
          <p>
            You agree to use our API strictly within the rate limits specified by your billing tier. 
            Automated abuse, reverse engineering of our translation endpoints, or attempts to circumvent billing credits will result in immediate API key revocation and account termination without refund.
          </p>
        </section>

        <section>
          <h3 style={{ fontSize: '1.25rem', color: '#fff', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Ban size={20} color="var(--accent-primary)" />
            2. Acceptable Use Policy
          </h3>
          <p>
            You may not use the IndicSetu API to translate content that is illegal under Indian law. This includes, but is not limited to:
          </p>
          <ul style={{ paddingLeft: '1.5rem', marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <li>Content that promotes terrorism, violence, or hate speech.</li>
            <li>Child sexual abuse material (CSAM).</li>
            <li>Content designed to defraud or deceive users (e.g., phishing).</li>
          </ul>
        </section>

        <section>
          <h3 style={{ fontSize: '1.25rem', color: '#fff', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <AlertTriangle size={20} color="var(--accent-primary)" />
            3. Limitation of Liability
          </h3>
          <p>
            Machine translation is provided "as is" using artificial intelligence models. We do not guarantee 100% accuracy, cultural nuance, or context-perfect translations. 
            <strong> IndicSetu shall not be held liable for any damages, financial losses, or legal repercussions arising from incorrect translations. </strong>
            You are entirely responsible for reviewing the translated output before using it in critical applications (e.g., medical, legal, or financial documents).
          </p>
        </section>

        <section>
          <h3 style={{ fontSize: '1.25rem', color: '#fff', marginBottom: '1rem' }}>
            4. Payments & Refunds
          </h3>
          <p>
            All API credit purchases and subscription payments are non-refundable once the billing cycle begins or credits are added to your wallet. If you believe you were charged in error, please contact support within 7 days of the transaction.
          </p>
        </section>

        <section>
          <h3 style={{ fontSize: '1.25rem', color: '#fff', marginBottom: '1rem' }}>
            5. Governing Law
          </h3>
          <p>
            These Terms & Conditions shall be governed by and construed in accordance with the laws of India. Any disputes arising out of or in connection with these terms shall be subject to the exclusive jurisdiction of the courts located in New Delhi, India.
          </p>
        </section>
      </div>
    </div>
  );
}
