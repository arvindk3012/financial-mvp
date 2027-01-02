"use client";
import { Brand } from "../common";
import { useLanguage } from "../language";
export default function Policies() {
  const t = useLanguage();
  return (
    <main className="workspace policies">
      <Brand />
      <h1>{t("Pilot policies", "परीक्षण नीतियाँ")}</h1>
      <article id="privacy">
        <p>
          {t(
            "Optional Google sign-in uses your verified email and Google account identifier. We save onboarding preferences and referral attribution. Inviting accounts see aggregate signups and simulated rewards. No affiliate payouts are made.",
            "वैकल्पिक Google प्रवेश में सत्यापित ईमेल और खाता पहचान उपयोग होती है। सेटअप और रेफरल संबंध सहेजे जाते हैं। आमंत्रक कुल पंजीकरण और परीक्षण पुरस्कार देखते हैं। वास्तविक कमीशन भुगतान नहीं होता।",
          )}
        </p>
        <p>
          {t(
            "The local assistant uses saved totals. If enabled and selected, OpenAI receives your question and aggregate report figures for one request. Avoid personal data. The portal stores usage counts, model, token totals and estimated costs, without saving loan scenarios. Chat text is saved only when you choose Save this exchange in the AI Centre. Delete saved answers from AI history.",
            "स्थानीय सहायक सहेजे गए आँकड़े उपयोग करता है। अनुमति देने पर OpenAI को एक बार प्रश्न और कुल आँकड़े भेजे जाते हैं। व्यक्तिगत जानकारी न दें। पोर्टल उपयोग, मॉडल, टोकन और अनुमानित लागत सहेजता है। ऋण गणना सहेजी नहीं जाती। एआई केंद्र में आपकी अनुमति पर ही संवाद सहेजा जाता है। इसे एआई इतिहास में हटा सकते हैं।",
          )}
        </p>
        <h2>{t("Privacy", "गोपनीयता")}</h2>
        <p>
          {t(
            "Use synthetic files only. The portal processes uploads in memory and saves account details, file fingerprints, report titles, summaries and product labels. Billing profiles, payment references and support messages stay in the database until removed by the operator. Backups may retain copies.",
            "केवल काल्पनिक फ़ाइलें इस्तेमाल करें। पोर्टल फ़ाइलों को मेमोरी में पढ़ता है और खाते का विवरण, फ़ाइल पहचान, रिपोर्ट शीर्षक, सारांश और उत्पाद नाम सहेजता है। बिलिंग, भुगतान संदर्भ और सहायता संदेश संचालक द्वारा हटाए जाने तक रहते हैं। बैकअप में प्रतियाँ हो सकती हैं।",
          )}
        </p>
        <p>
          {t(
            "We use a session cookie and save your language in this browser. Administrators can review customers, support and billing records. Configured mail services handle account messages. Razorpay handles test checkout. To request access, correction or deletion, open a ticket in Support & trials.",
            "हम सत्र कुकी और इस ब्राउज़र में भाषा सेटिंग रखते हैं। प्रशासक ग्राहक, सहायता और बिलिंग रिकॉर्ड देख सकते हैं। ईमेल सेवा खाते के संदेश और Razorpay परीक्षण भुगतान संभालते हैं। डेटा देखने, सुधारने या हटाने के लिए सहायता अनुरोध खोलें।",
          )}
        </p>
      </article>
      <article id="terms">
        <h2>{t("Terms of use", "उपयोग की शर्तें")}</h2>
        <p>
          {t(
            "Use only data you are authorised to process. Protect your login. Review column mappings and check calculations against your own records before relying on a report. Estimates and draft worksheets are for evaluation only.",
            "केवल अधिकृत डेटा इस्तेमाल करें। लॉगिन सुरक्षित रखें। रिपोर्ट का उपयोग करने से पहले कॉलम और गणना अपने रिकॉर्ड से जाँचें। अनुमान और प्रारूप केवल परीक्षण के लिए हैं।",
          )}
        </p>
      </article>
      <article id="refunds">
        <h2>
          {t("Trials, cancellation and refunds", "परीक्षण, रद्द करना और वापसी")}
        </h2>
        <p>
          {t(
            "Live payments are disabled. Trials expire without automatic charges. Stop test renewals in Subscription. For a full test refund, select the payment in Support & trials and provide a reason. An administrator reviews the request. Refunds do not cancel renewals.",
            "वास्तविक भुगतान बंद हैं। परीक्षण समाप्त होने पर स्वतः शुल्क नहीं लगता। सदस्यता में नवीनीकरण रोकें। पूरी परीक्षण राशि की वापसी के लिए सहायता और परीक्षण में भुगतान चुनकर कारण दें। प्रशासक अनुरोध जाँचेंगे। वापसी से नवीनीकरण बंद नहीं होता।",
          )}
        </p>
      </article>
      <a href="/">{t("Return home", "मुखपृष्ठ")}</a>
    </main>
  );
}
