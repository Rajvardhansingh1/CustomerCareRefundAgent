import Checker from "./checker";
import styles from "./page.module.css";

export default function Home() {
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <span className={styles.wordmark}>Wapas</span>
      </header>

      <main>
        <section className={styles.intro}>
          <h1>Your refund is late. The law says by when.</h1>
          <p className={styles.lede}>
            Online shops in India must acknowledge your complaint within 48 hours and resolve it
            within a month. Banks must reverse a failed UPI transfer by the next day, or pay you
            ₹100 for every day they&rsquo;re late. Check where your case stands.
          </p>
        </section>

        <section id="check" aria-labelledby="check-title" className={styles.checkerSection}>
          <h2 id="check-title" className={styles.visuallyHidden}>
            Check your deadlines
          </h2>
          <Checker />
        </section>

        <section aria-labelledby="ladder-title" className={styles.ladder}>
          <h2 id="ladder-title">If they still don&rsquo;t pay</h2>
          <div className={styles.paths}>
            <div>
              <h3>Online shopping refund</h3>
              <ol>
                <li>Complain to the platform&rsquo;s grievance officer, in writing.</li>
                <li>
                  After a month with no fix, go to the National Consumer Helpline: call 1915 or
                  file at consumerhelpline.gov.in.
                </li>
                <li>Still stuck: file with the consumer commission online at e-daakhil.nic.in.</li>
              </ol>
            </div>
            <div>
              <h3>Failed UPI or card payment</h3>
              <ol>
                <li>Complain to your bank, in writing.</li>
                <li>
                  After 30 days, or a rejection, go to the RBI ombudsman at cms.rbi.org.in.
                  You have 90 days from then.
                </li>
                <li>Still stuck: the consumer commission, as above.</li>
              </ol>
            </div>
          </div>
        </section>

        <section aria-labelledby="next-title" className={styles.coming}>
          <h2 id="next-title">An agent that does this for you</h2>
          <p>
            We&rsquo;re building Wapas as a WhatsApp agent: forward the screenshot, and it writes
            each complaint, tracks these deadlines and escalates until you&rsquo;re paid. You
            approve every message before it goes out. It isn&rsquo;t live yet; the checker above
            is.
          </p>
        </section>
      </main>

      <footer className={styles.footer}>
        <p>
          General information about Indian consumer rules, not legal advice. Each deadline shows
          the rule it comes from and when we last checked it.
        </p>
        <p>The checker doesn&rsquo;t ask for your name, number or order details, and stores nothing.</p>
      </footer>
    </div>
  );
}
