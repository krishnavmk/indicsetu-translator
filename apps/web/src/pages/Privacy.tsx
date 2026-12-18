import { useEffect, useState } from 'react';
import { api } from '../api/client';
import { Link } from 'react-router-dom';
export default function PrivacyPolicy() {
  const [language, setLanguage] = useState('en');
  const [contact, setContact] = useState<{operator_name:string;contact_email:string} | null>(null);
  useEffect(() => { api.v1.privacy.notice().then(setContact).catch(() => {}); }, []);
  if (language === 'hi') return <div lang="hi" style={{ maxWidth: 800, margin: '0 auto', padding: '3rem 2rem', lineHeight: 1.7 }}>
    <label htmlFor="privacy-language-hi">भाषा / Language </label><select id="privacy-language-hi" value={language} onChange={e => setLanguage(e.target.value)}><option value="en">English</option><option value="hi">हिन्दी</option></select>
    <h1>गोपनीयता सूचना</h1><p>संस्करण: 2026-10-16 · 16 अक्टूबर 2026</p>
    <p>IndicSetu, Krishiora का व्यक्तिगत रूप से संचालित उत्पाद है। उत्पाद के लिए krishiora.com का उपडोमेन प्रस्तावित है।</p>
    {contact?.operator_name && <p>संचालक: {contact.operator_name}</p>}{contact?.contact_email && <p>गोपनीयता संपर्क: <a href={`mailto:${contact.contact_email}`}>{contact.contact_email}</a></p>}
    <h2>डेटा और उद्देश्य</h2><p>खाता और प्रवेश के लिए ईमेल, पासवर्ड का हैश, वैकल्पिक नाम और संस्था की जानकारी संसाधित होती है। अनुवाद के लिए पाठ और अपलोड किए दस्तावेज संसाधित होते हैं। उपयोग और बिल के लिए भाषा, अक्षर संख्या, समय, मॉडल और प्रसंस्करण अवधि दर्ज होती है। भुगतान पहचान, वॉलेट लेनदेन और सदस्यता भुगतान मिलान के लिए रखे जाते हैं। अधिकारों के अनुरोध और उत्तर भी दर्ज होते हैं।</p>
    <h2>इतिहास और संग्रहण</h2><p>वर्तमान अनुवाद इतिहास में मूल पाठ या अनुवाद के बजाय उपयोग की जानकारी रखी जाती है। इसका अर्थ सभी व्यक्तिगत डेटा का शून्य संग्रहण नहीं है। फ़ाइलें सर्वर पर अस्थायी रूप से संग्रहित हो सकती हैं। स्मृति, फ़ाइलों, लॉग और बैकअप के तत्काल सुरक्षित विनाश की गारंटी नहीं है।</p>
    <h2>आपके अधिकार</h2><p><Link to="/dashboard/privacy">गोपनीयता और अधिकार</Link> में अपना डेटा डाउनलोड करें, नाम सुधारें, या पहुँच, प्राप्तकर्ताओं की जानकारी, सुधार, मिटाने, शिकायत, नामांकन और सहमति वापसी का अनुरोध करें। वापसी से आपके खाते और आपके स्वामित्व वाली संस्थाओं के नए प्रमाणित अनुवाद रुकते हैं। चल रहा कार्य पूरा हो सकता है। वापसी से सदस्यता अपने आप रद्द नहीं होती; बिलिंग में रद्द करें। अधिकारों के लिए प्रवेश उपलब्ध रहता है।</p>
    <p>हमारा आंतरिक उत्तर लक्ष्य 30 दिन है। अनुरोध जमा करना कार्य पूर्ण होना नहीं है। कानूनी संग्रहण, तीसरे पक्ष और बैकअप की समीक्षा आवश्यक है। शिकायत का समाधान असंतोषजनक हो तो लागू प्रावधानों और आधिकारिक प्रक्रिया के अनुसार डेटा संरक्षण बोर्ड से संपर्क किया जा सकता है।</p>
    <h2>प्राप्तकर्ता, सुरक्षा और मिटाना</h2><p>बैकएंड PostgreSQL और स्थानीय अनुवाद मॉडल उपयोग करता है; कॉन्फ़िगर भुगतान सेवाओं में Razorpay और Stripe शामिल हैं। होस्टिंग, डेटाबेस, भुगतान और बैकअप प्रदाता डेटा संसाधित कर सकते हैं। उनकी वास्तविक पहचान, स्थान, सुरक्षा और अनुबंध संचालक को सत्यापित करने हैं।</p>
    <p>स्वीकृत नीति दर्ज होने के बाद ही संग्रहण सफाई चलती है। समर्थित उपयोग और सुरक्षा अवधि कम से कम 365 दिन है; अधिक कानूनी अवधि और रोक लागू रहती हैं। खाता बंद होने पर प्रवेश तुरंत रुकता है। मिटाने से पहले संग्रहण, प्रदाता और बैकअप की समीक्षा होती है। वित्तीय रिकॉर्ड और बंद खाते का सीमित रिकॉर्ड अलग अवधि तक रह सकते हैं; इन्हें गुमनाम नहीं कहा जाता।</p>
    <h2>बच्चे और दूसरों का डेटा</h2><p>सेवा केवल 18 वर्ष या अधिक के वयस्कों के लिए है। वयस्क होने की घोषणा आयु का सत्यापन नहीं है। सत्यापित अभिभावक सहमति उपलब्ध नहीं है; बच्चे के लिए खाता न बनाएँ। उचित कानूनी आधार के बिना किसी दूसरे व्यक्ति का डेटा न भेजें।</p>
    <h2>संपर्क और बदलाव</h2><p>पंजीकृत उपयोगकर्ता गोपनीयता अनुरोध पृष्ठ से संपर्क कर सकते हैं। सार्वजनिक आरंभ से पहले संचालक की पहचान और नियमित देखी जाने वाली गोपनीयता ईमेल प्रकाशित करना आवश्यक है। महत्वपूर्ण बदलाव की सूचना पुराने उपयोगकर्ताओं को दी जानी चाहिए। यह कार्यान्वयन की जानकारी है, DPDP अनुपालन का प्रमाणपत्र नहीं।</p>
  </div>;
  return <div style={{ maxWidth: 800, margin: '0 auto', padding: '3rem 2rem', lineHeight: 1.7 }}>
    <label htmlFor="privacy-language">Language / भाषा </label><select id="privacy-language" value={language} onChange={e => setLanguage(e.target.value)}><option value="en">English</option><option value="hi">हिन्दी</option></select>
    <h1>Privacy notice</h1>
    <p>IndicSetu is a Krishiora product, personally operated. The planned product site is a subdomain of krishiora.com.</p>
    {contact?.operator_name && <p>Operator: {contact.operator_name}</p>}
    {contact?.contact_email && <p>Privacy contact: <a href={`mailto:${contact.contact_email}`}>{contact.contact_email}</a></p>}
    <p>Version: 2026-10-16 · Updated 16 October 2026</p>
    <h2>Data and purposes</h2>
    <p>IndicSetu processes your email, password hash, optional profile and organisation information to manage accounts and access. It processes translation text and uploaded documents to produce translations. Language pairs, character counts, timestamps, model and processing time are recorded for usage history and billing. Payment identifiers, wallet transactions and subscription information support payments and reconciliation. Privacy requests and responses are stored to handle your rights.</p>
    <h2>Translation history</h2>
    <p>The current translation history writer stores usage metadata rather than source or translated text. This does not mean zero personal data retention: account, payment, document metadata, usage and support records may identify you. Uploaded files may be temporarily spooled by the server. We do not promise immediate secure destruction of memory, temporary files, logs or backups.</p>
    <h2>Your choices and rights</h2>
    <p>Use <Link to="/dashboard/privacy">Privacy &amp; rights</Link> to request access and a summary of recipients, correction, erasure, grievance review, nomination, or withdrawal. Withdrawal blocks new authenticated translations for your account and organisations you own. In-flight work may complete. Subscriptions are not automatically cancelled by withdrawal; use billing controls or include cancellation in your request. You can still sign in to exercise your rights.</p>
    <p>Our internal response target is 30 days. Erasure requests require review of legal retention, third-party records and backups. A request is not completed until the underlying work is done. If grievance redressal is unsatisfactory, you may approach the Data Protection Board through its officially available process, subject to applicable commencement provisions.</p>
    <h2>Recipients, security and retention</h2>
    <p>The backend uses PostgreSQL and local translation models; configured payment services include Razorpay and Stripe. Hosting, database, payment and backup providers may process service data. A retention job runs only after an admin records an approved policy. Supported usage and security retention periods are at least 365 days; longer legal periods and holds take precedence. Closure immediately disables access; erasure requires review of retention, processors and backups. Financial records and a closed account tombstone remain under separate retention. Deployment-specific providers, locations, safeguards and deletion evidence must be confirmed by the operator. They have not been independently verified here. We do not claim that these records are anonymous merely because a user identifier is removed.</p>
    <h2>Children and other people’s data</h2>
    <p>Do not submit another person’s data without an appropriate lawful basis. The service is restricted to adults (18+). Signup and further translation require adult self-declaration. This is not verified age assurance; verifiable parental consent is not implemented. Do not create an account for a child.</p>
    <h2>Contact and changes</h2>
    <p>Registered users can contact the operator through the privacy request workflow. A configured operator identity and monitored privacy email must be published before public launch. Material notice updates require renewed communication to existing users. This notice describes implementation readiness; it is not a certification of DPDP compliance.</p>
  </div>;
}
