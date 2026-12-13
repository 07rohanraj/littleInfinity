import { useEffect, useRef, useState } from "react";
import { ApiError, request } from "./api";
import type { components } from "./generated/api-schema";
import styles from "./App.module.css";

type Item = components["schemas"]["KnowledgeItem"];
type Kind = Item["statement"]["kind"];
type Props = { accountId: string; csrf: string; onExpired: () => void; onOpenEvidence: (id: string, history?: boolean) => void };

export function KnowledgePanel({ accountId, csrf, onExpired, onOpenEvidence }: Props) {
  const [items, setItems] = useState<Item[]>([]);
  const [kind, setKind] = useState<Kind | "">("");
  const [includeHistory, setIncludeHistory] = useState(false);
  const [status, setStatus] = useState<"idle" | "loading" | "ready" | "rejecting">("idle");
  const [error, setError] = useState("");
  const active = useRef<AbortController | null>(null);
  const run = useRef(0);
  useEffect(() => () => { active.current?.abort(); run.current += 1; }, []);

  async function refresh(filter = kind, history = includeHistory) {
    active.current?.abort();
    const controller = new AbortController(); active.current = controller;
    const current = ++run.current;
    setItems([]); setError(""); setStatus("loading");
    const params = new URLSearchParams({ account_id: accountId, limit: "20", history: String(history) });
    if (filter) params.set("kind", filter);
    try {
      const result = await request<components["schemas"]["KnowledgeList"]>(`/api/v1/knowledge?${params}`, { signal: controller.signal });
      if (run.current === current) { setItems(result.items); setStatus("ready"); }
    } catch (failure) {
      if (run.current !== current || controller.signal.aborted) return;
      if (failure instanceof ApiError && failure.status === 401) onExpired();
      else { setError("Knowledge is unavailable. Try refreshing."); setStatus("idle"); }
    }
  }

  async function reject(id: string) {
    active.current?.abort();
    const controller = new AbortController(); active.current = controller;
    const current = ++run.current;
    setStatus("rejecting"); setError("");
    try {
      await request(`/api/v1/knowledge/${encodeURIComponent(id)}/reject?${new URLSearchParams({ account_id: accountId })}`,
        { method: "POST", headers: { "X-LI-CSRF": csrf }, signal: controller.signal });
      if (run.current === current) await refresh();
    } catch (failure) {
      if (run.current !== current || controller.signal.aborted) return;
      if (failure instanceof ApiError && failure.status === 401) onExpired();
      else { setItems([]); setError("The interpretation could not be rejected. Refresh and try again."); setStatus("idle"); }
    }
  }

  const busy = status === "loading" || status === "rejecting";
  return <section className={styles.knowledge} aria-labelledby="knowledge-heading" aria-busy={busy}>
    <div className={styles.sectionHeading}><h2 id="knowledge-heading">Knowledge</h2>
      <button type="button" className={styles.secondary} onClick={() => refresh()} disabled={busy}>Browse knowledge</button></div>
    <p className={styles.notice}>Interpretations stay linked to original evidence. Tentative items can be used and corrected. Rejecting an interpretation also withdraws dependent knowledge until it is refreshed.</p>
    <label htmlFor="knowledge-kind">Knowledge type</label>{" "}
    <select id="knowledge-kind" value={kind} disabled={busy} onChange={(event) => { const value = event.target.value as Kind | ""; setKind(value); void refresh(value); }}>
      <option value="">All types</option>{(["preference", "belief", "goal", "interest", "decision", "event", "relationship"] as Kind[]).map(value => <option key={value} value={value}>{value}</option>)}
    </select>
    <label className={styles.historyToggle}><input type="checkbox" checked={includeHistory} disabled={busy} onChange={(event) => { setIncludeHistory(event.target.checked); void refresh(kind, event.target.checked); }} /> Include earlier analysis</label>
    {busy && <p role="status" className={styles.notice}>{status === "rejecting" ? "Updating knowledge…" : "Loading knowledge…"}</p>}
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {status === "ready" && items.length === 0 && <p className={styles.notice}>No current knowledge records for this selection. Original evidence remains searchable.</p>}
    <ul className={styles.knowledgeList}>{items.map(item => <li key={item.id}>
      <article><h3>{item.statement.predicate}: {item.statement.value}</h3>
        <p>{item.statement.kind} · Interpretation · {item.statement.certainty.replaceAll("_", " ")}</p>
        <p>{item.analysis_state === "historical" ? "Earlier analysis" : "Current analysis"}</p>
        {(item.statement.valid_from || item.statement.valid_until) && <p>Applies: {item.statement.valid_from || "unknown start"} to {item.statement.valid_until || "unknown end"}</p>}
        <ul>{item.spans.map((span, index) => <li key={`${span.evidence_id}-${span.start}-${index}`}>
          <blockquote>{span.quote}</blockquote><button type="button" className={styles.textButton} disabled={busy} onClick={() => onOpenEvidence(span.evidence_id, item.analysis_state === "historical")}>Open supporting evidence</button>
        </li>)}</ul>
        <button type="button" className={styles.secondary} disabled={busy} onClick={() => reject(item.id)}>Reject interpretation</button>
      </article></li>)}</ul>
    {items.length === 20 && <p className={styles.notice}>Showing up to 20 records. Select a type to narrow the list.</p>}
  </section>;
}
