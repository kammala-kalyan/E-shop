"use client";

import { doc, onSnapshot } from "firebase/firestore";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import StatusTag from "@/components/StatusTag";
import { api, ApiError } from "@/lib/api";
import { db, token } from "@/lib/firebase";
import { render, words } from "@/lib/render";
import type { ProductDoc, SectionName } from "@/lib/types";

const SECTIONS: [SectionName, string][] = [["seo", "SEO"], ["title", "Title"], ["bullets", "About this item"], ["body", "Description"]];
const STATES = {
  todo: "Waiting for writer", draft: "Written, not checked", code_ok: "Passed code checks",
  verified: "All claims proven", exhausted: "Still failing after 4 rewrites",
};

export default function AdminProduct() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<ProductDoc | null | undefined>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Firestore pushes every workflow step here as it happens.
  useEffect(() => onSnapshot(doc(db, "products", id),
    (snap) => setData((snap.data() as ProductDoc) ?? null),
    () => setError("Couldn't load this product. Sign out and in again.")), [id]);

  async function act(path: string, body: unknown) {
    setBusy(true);
    setError("");
    try {
      await api(`/admin/products/${id}/${path}`, { body, token: await token() });
    } catch (e) {
      setError((e as ApiError).message);
    }
    setBusy(false);
  }

  if (data === undefined) return error ? <p className="notice bad">{error}</p> : <p className="muted">Loading…</p>;
  if (data === null) return <p>This product doesn&apos;t exist. <Link href="/admin">See all products</Link></p>;

  const { facts, sections, usage, review } = data;
  const seconds = usage.reduce((n, u) => n + u.seconds, 0);
  const tokens = usage.reduce((n, u) => n + u.input_tokens + u.output_tokens, 0);

  return (
    <>
      <div className="title-row">
        <h1>{data.product.brand} {data.product.name}</h1>
        <StatusTag status={data.status} />
        {data.status === "published" && <Link href={`/products/${id}`}>View in shop</Link>}
      </div>
      {error && <p className="notice bad" role="alert">{error}</p>}

      {data.status === "failed" && (
        <div className="notice bad">
          <p>Generation stopped. {data.error}</p>
          <button disabled={busy} onClick={() => act("retry", {})}>Continue from the last step</button>
        </div>
      )}
      {review && data.status === "needs_review" && (
        <div className="notice warn">
          <h2>Your decision is needed</h2>
          <p>The agents couldn&apos;t fix these after 4 rewrites:</p>
          <ul>
            {Object.entries(review.mistakes).flatMap(([s, list]) => list.map((m, i) => (
              <li key={s + i}><strong>{words(s)}</strong>: {m.text && `“${render(m.text, facts)}” `}{m.reason}</li>
            )))}
            {review.missing.map((f) => <li key={f}><strong>Missing</strong>: {words(f)}</li>)}
          </ul>
          <button disabled={busy} onClick={() => act("review", { decision: "approve" })}>Publish anyway</button>
          <button className="quiet" disabled={busy} onClick={() => act("review", { decision: "reject" })}>Reject</button>
        </div>
      )}

      <div className="run">
        <div>
          {SECTIONS.map(([name, label]) => {
            const s = sections[name];
            return (
              <section key={name} className="section">
                <div className="section-head">
                  <h2>{label}</h2>
                  <span className={`state ${s?.state ?? ""}`}>{s ? STATES[s.state] : "Not started"}</span>
                  {!!s?.rewrites && <span className="muted">{s.rewrites} {s.rewrites === 1 ? "rewrite" : "rewrites"}</span>}
                </div>
                {s?.items.map((i, n) => (
                  <p key={n}>{name === "seo" && <span className="muted">{words(i.part)}: </span>}{render(i.text, facts)}</p>
                ))}
                {!!s?.history.length && (
                  <details open>
                    <summary>{s.history.length} {s.history.length === 1 ? "mistake" : "mistakes"} caught</summary>
                    <ul className="mistakes">
                      {s.history.map((m, n) => (
                        <li key={n}>{m.text && <q>{render(m.text, facts)}</q>}<span>{words(m.kind)}: {m.reason}</span></li>
                      ))}
                    </ul>
                  </details>
                )}
              </section>
            );
          })}
        </div>
        <aside>
          <h2>Workflow</h2>
          <ol className="steps">
            {data.progress.map((p, i) => <li key={i}>{p}</li>)}
            {data.status === "generating" && <li className="muted">Working…</li>}
          </ol>
          <h2>Run details</h2>
          <dl>
            <dt>Tone</dt><dd>{data.settings.tone}</dd>
            <dt>Temperature</dt><dd>{data.settings.temperature}</dd>
            <dt>LLM calls</dt><dd>{usage.length}</dd>
            <dt>LLM time</dt><dd>{seconds.toFixed(1)} s</dd>
            <dt>Tokens</dt><dd>{tokens.toLocaleString("en-IN")}</dd>
          </dl>
          {data.injection_log.length > 0 && (
            <>
              <h2>Removed from your input</h2>
              <ul className="mistakes">
                {data.injection_log.map((r, i) => (
                  <li key={i}><q>{r.removed}</q><span>Looked like an instruction to the AI, in {words(r.field)}</span></li>
                ))}
              </ul>
            </>
          )}
        </aside>
      </div>
    </>
  );
}
