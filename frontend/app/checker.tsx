"use client";

import { useState, useSyncExternalStore, type FormEvent } from "react";
import styles from "./checker.module.css";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Category = "ecommerce" | "upi_p2p" | "upi_merchant" | "card_online";

const CATEGORIES: { value: Category; label: string }[] = [
  { value: "ecommerce", label: "An online shopping refund hasn't arrived" },
  { value: "upi_p2p", label: "UPI transfer to a person: money left my account but never arrived" },
  { value: "upi_merchant", label: "UPI payment to a shop or app failed, but the money was taken" },
  { value: "card_online", label: "Online card payment failed, but the money was taken" },
];

type Deadline = {
  name: string;
  due: string;
  passed: boolean;
  source: { citation: string; verified_on: string; caveat: string };
};

type Result = {
  deadlines: Deadline[];
  days_late: number | null;
  compensation_owed: number | null;
  next_steps: string[];
  disclaimer: string;
};

// Dates arrive as YYYY-MM-DD. Format in UTC so the browser's timezone can't shift the day.
const dateFormat = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
const formatDate = (iso: string) => dateFormat.format(new Date(`${iso}T00:00:00Z`));

const noSubscribe = () => () => {};

const todayInIndia = () =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date());

function errorMessage(body: unknown): string {
  const detail = (body as { detail?: unknown })?.detail;
  if (typeof detail === "string") return detail;
  return "Some of those dates don't look right. Check them and try again.";
}

export default function Checker() {
  const [category, setCategory] = useState<Category>("ecommerce");
  const [status, setStatus] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const isPayment = category !== "ecommerce";
  // Browser-only value: reading the clock during prerender breaks the static build.
  // It only limits the date pickers; the API validates dates anyway.
  const today = useSyncExternalStore(noSubscribe, todayInIndia, () => undefined);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body: Record<string, string> = { category };
    for (const field of ["complained_on", "transaction_date", "reversed_on"]) {
      const value = form.get(field);
      if (typeof value === "string" && value) body[field] = value;
    }

    setStatus("loading");
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(errorMessage(data));
        setStatus("error");
        return;
      }
      setResult(data as Result);
      setStatus("done");
    } catch {
      setError("Couldn't reach the checker. Wait a minute and try again.");
      setStatus("error");
    }
  }

  return (
    <div className={styles.checker}>
      <form onSubmit={onSubmit} className={styles.form}>
        <fieldset className={styles.choices}>
          <legend>What happened?</legend>
          {CATEGORIES.map((c) => (
            <label key={c.value} className={styles.choice}>
              <input
                type="radio"
                name="category"
                value={c.value}
                checked={category === c.value}
                onChange={() => {
                  setCategory(c.value);
                  setStatus("idle");
                  setResult(null);
                }}
              />
              <span>{c.label}</span>
            </label>
          ))}
        </fieldset>

        {isPayment ? (
          <>
            <DateField
              name="transaction_date"
              label="Date of the payment"
              max={today}
              required
            />
            <DateField
              name="reversed_on"
              label="Date the money came back"
              hint="Leave empty if it hasn't."
              max={today}
            />
            <DateField
              name="complained_on"
              label="Date you complained to your bank"
              hint="Leave empty if you haven't."
              max={today}
            />
          </>
        ) : (
          <DateField
            name="complained_on"
            label="Date you complained to the platform's grievance officer"
            hint="Leave empty if you haven't complained yet."
            max={today}
          />
        )}

        <button type="submit" className={styles.submit} disabled={status === "loading"}>
          {status === "loading" ? "Checking…" : "Check my deadlines"}
        </button>
        {status === "loading" ? (
          <p className={styles.note} role="status">
            The first check can take up to a minute while our server wakes up.
          </p>
        ) : null}
      </form>

      <div aria-live="polite">
        {status === "error" ? (
          <p className={styles.error} role="alert">
            {error}
          </p>
        ) : null}
        {status === "done" && result ? <ResultView result={result} /> : null}
      </div>
    </div>
  );
}

function DateField(props: {
  name: string;
  label: string;
  hint?: string;
  max?: string;
  required?: boolean;
}) {
  const hintId = props.hint ? `${props.name}-hint` : undefined;
  return (
    <div className={styles.field}>
      <label htmlFor={props.name}>{props.label}</label>
      {props.hint ? (
        <span id={hintId} className={styles.hint}>
          {props.hint}
        </span>
      ) : null}
      <input
        id={props.name}
        name={props.name}
        type="date"
        max={props.max}
        required={props.required}
        aria-describedby={hintId}
      />
    </div>
  );
}

function ResultView({ result }: { result: Result }) {
  const owed = result.compensation_owed ?? 0;
  return (
    <section className={styles.result} aria-label="Your result">
      {owed > 0 ? (
        <p className={styles.owed}>
          <span className={styles.owedAmount}>₹{owed.toLocaleString("en-IN")}</span> compensation
          owed so far ({result.days_late} day{result.days_late === 1 ? "" : "s"} late)
        </p>
      ) : null}

      <h3>What to do next</h3>
      <ol className={styles.steps}>
        {result.next_steps.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>

      {result.deadlines.length > 0 ? (
        <>
          <h3>Deadlines</h3>
          <ul className={styles.deadlines}>
            {result.deadlines.map((d) => (
              <li key={d.name}>
                <div className={styles.deadlineRow}>
                  <span>{d.name}</span>
                  <span className={d.passed ? styles.passed : styles.upcoming}>
                    {formatDate(d.due)} · {d.passed ? "passed" : "upcoming"}
                  </span>
                </div>
                <p className={styles.source}>
                  {d.source.citation}. Last checked {formatDate(d.source.verified_on)}.
                  {d.source.caveat ? ` ${d.source.caveat}` : ""}
                </p>
              </li>
            ))}
          </ul>
        </>
      ) : null}

      <p className={styles.disclaimer}>{result.disclaimer}</p>
    </section>
  );
}
