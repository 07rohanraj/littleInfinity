import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, getDocument, request, searchDocuments, type AccountListResponse, type AccountSummary, type DocumentEvidence, type DocumentHit } from "./api";
import styles from "./App.module.css";
import { KnowledgePanel } from "./KnowledgePanel";

type SessionState = "checking" | "signed_out" | "signed_in";
type SessionInfo = { csrf_token: string };
const isAbort = (error: unknown) => error instanceof Error && error.name === "AbortError";

export default function App() {
  const [session, setSession] = useState<SessionState>("checking");
  const [csrf, setCsrf] = useState("");
  const [passphrase, setPassphrase] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState("");
  const [accounts, setAccounts] = useState<AccountSummary[]>([]);
  const [account, setAccount] = useState("");
  const [query, setQuery] = useState("");
  const [limit, setLimit] = useState(20);
  const [searchMode, setSearchMode] = useState<"literal" | "lexical">("literal");
  const [hits, setHits] = useState<DocumentHit[]>([]);
  const [hasSearched, setHasSearched] = useState(false);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState("");
  const [evidence, setEvidence] = useState<DocumentEvidence | null>(null);
  const [evidenceId, setEvidenceId] = useState("");
  const [evidenceHistory, setEvidenceHistory] = useState(false);
  const [opening, setOpening] = useState(false);
  const [evidenceError, setEvidenceError] = useState("");
  const searchRun = useRef(0), evidenceRun = useRef(0);
  const searchAbort = useRef<AbortController | null>(null), evidenceAbort = useRef<AbortController | null>(null);
  const evidenceHeading = useRef<HTMLHeadingElement>(null);

  const clearPrivateView = useCallback(() => {
    searchAbort.current?.abort(); evidenceAbort.current?.abort();
    searchRun.current += 1; evidenceRun.current += 1;
    setHits([]); setEvidence(null); setEvidenceId(""); setEvidenceHistory(false); setQuery("");
    setHasSearched(false); setSearching(false); setOpening(false); setSearchError(""); setEvidenceError("");
  }, []);

  const expireSession = useCallback(() => {
    clearPrivateView(); setAccounts([]); setAccount(""); setCsrf(""); setSession("signed_out");
    setAuthError("Your session ended. Sign in again to continue.");
  }, [clearPrivateView]);

  useEffect(() => {
    const controller = new AbortController();
    request<SessionInfo>("/api/v1/session", { signal: controller.signal })
      .then((data) => { if (!controller.signal.aborted) { setCsrf(data.csrf_token); setSession("signed_in"); } })
      .catch((error: unknown) => {
        if (isAbort(error)) return;
        setSession("signed_out");
        if (!(error instanceof ApiError && error.status === 401)) setAuthError("Cannot reach your library. Check that the local app is running.");
      });
    return () => { controller.abort(); searchAbort.current?.abort(); evidenceAbort.current?.abort(); };
  }, []);

  useEffect(() => {
    if (session !== "signed_in") return;
    const controller = new AbortController();
    request<AccountListResponse>("/api/v1/accounts", { signal: controller.signal })
      .then((data) => { if (!controller.signal.aborted) { setAccounts(data.items); if (data.items.length === 1) setAccount(data.items[0].id); } })
      .catch((error: unknown) => { if (error instanceof ApiError && error.status === 401) expireSession(); });
    return () => controller.abort();
  }, [session, expireSession]);

  useEffect(() => {
    if (session !== "signed_in") return;
    let active = true;
    const check = () => {
      if (document.visibilityState !== "visible") return;
      request<SessionInfo>("/api/v1/session")
        .then((data) => { if (active) setCsrf(data.csrf_token); })
        .catch((error: unknown) => { if (active && error instanceof ApiError && error.status === 401) expireSession(); });
    };
    window.addEventListener("focus", check); document.addEventListener("visibilitychange", check);
    return () => { active = false; window.removeEventListener("focus", check); document.removeEventListener("visibilitychange", check); };
  }, [session, expireSession]);

  async function signIn(event: FormEvent) {
    event.preventDefault(); setAuthBusy(true); setAuthError("");
    try {
      const data = await request<SessionInfo>("/api/v1/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ passphrase }) });
      setCsrf(data.csrf_token); setSession("signed_in");
    } catch (error) {
      setAuthError(error instanceof ApiError && error.status === 401 ? "The passphrase was not accepted."
        : error instanceof ApiError && error.status === 503 ? "Owner sign-in has not been configured yet."
        : "Cannot sign in. Check that the local app is running and try again.");
    } finally { setPassphrase(""); setAuthBusy(false); }
  }

  async function signOut() {
    clearPrivateView(); setAuthBusy(true); setAuthError("");
    try {
      await request("/api/v1/session", { method: "DELETE", headers: { "X-LI-CSRF": csrf } });
      clearPrivateView();
      setAccounts([]); setAccount(""); setCsrf(""); setSession("signed_out");
    } catch (error) {
      if (error instanceof ApiError && (error.status === 401 || error.status === 403)) expireSession();
      else setAuthError("The screen was cleared, but sign-out failed. Please retry sign out.");
    } finally { setAuthBusy(false); }
  }

  async function search(event: FormEvent) {
    event.preventDefault(); if (authBusy || !account.trim() || !query.trim()) return;
    searchAbort.current?.abort(); evidenceAbort.current?.abort(); evidenceRun.current += 1;
    setEvidence(null); setEvidenceId(""); setEvidenceError(""); setOpening(false);
    const controller = new AbortController(); searchAbort.current = controller;
    const run = ++searchRun.current;
    setSearching(true); setSearchError(""); setHasSearched(true); setHits([]);
    try {
      const data = await searchDocuments(account.trim(), query.trim(), limit, controller.signal, searchMode);
      if (run === searchRun.current) setHits(data.items);
    } catch (error) {
      if (run !== searchRun.current || isAbort(error)) return;
      if (error instanceof ApiError && error.status === 401) expireSession();
      else setSearchError("Search is unavailable. Please try again.");
    } finally { if (run === searchRun.current) setSearching(false); }
  }

  async function openEvidence(id: string, history = false) {
    evidenceAbort.current?.abort();
    const controller = new AbortController(); evidenceAbort.current = controller;
    const run = ++evidenceRun.current;
    setEvidenceId(id); setEvidenceHistory(history); setEvidence(null); setEvidenceError(""); setOpening(true);
    try {
      const data = await getDocument(account.trim(), id, controller.signal, history);
      if (run === evidenceRun.current) { setEvidence(data); window.setTimeout(() => evidenceHeading.current?.focus(), 0); }
    } catch (error) {
      if (run !== evidenceRun.current || isAbort(error)) return;
      if (error instanceof ApiError && error.status === 401) expireSession();
      else if (error instanceof ApiError && error.status === 404) {
        setEvidenceError("This evidence is no longer available. It may have changed or been excluded.");
        setHits((previous) => previous.filter((item) => item.evidence_id !== id));
      } else setEvidenceError("Cannot open the evidence. Please try again.");
    } finally { if (run === evidenceRun.current) setOpening(false); }
  }

  function changeAccount(value: string) { clearPrivateView(); setAccount(value); }

  return <div className={styles.shell}>
    <header className={styles.header}><div><a className={styles.brand} href="#main">littleInfinity<span aria-hidden="true"> ∞</span></a><p>Your private memory library</p></div>
      {session === "signed_in" && <button className={styles.secondary} onClick={signOut} disabled={authBusy}>Sign out</button>}</header>
    <main id="main">
      {session === "checking" ? <p role="status" className={styles.notice}>Opening your library…</p> : session === "signed_out" ?
        <section className={styles.login} aria-labelledby="sign-in-heading"><p className={styles.eyebrow}>Welcome back</p><h1 id="sign-in-heading">Open your library</h1><p>Search your retained notes and inspect the original evidence.</p>
          <form onSubmit={signIn}><label htmlFor="passphrase">Owner passphrase</label><input id="passphrase" type="password" autoComplete="current-password" value={passphrase} onChange={(event) => setPassphrase(event.target.value)} required maxLength={256} disabled={authBusy} /><button type="submit" disabled={authBusy || !passphrase}>{authBusy ? "Signing in…" : "Sign in"}</button></form>
          {authError && <p role="alert" className={styles.error}>{authError}</p>}
        </section> : <>
          <section className={styles.introduction}><p className={styles.eyebrow}>Retained evidence</p><h1>Find the words you kept.</h1><p>Search a source, open a document, and see exactly what it contains.</p></section>
          {authError && <p role="alert" className={styles.error}>{authError}</p>}
          <form className={styles.searchForm} onSubmit={search} aria-label="Search retained documents" autoComplete="off">
            <div className={styles.field}><label htmlFor="account">Source account</label>{accounts.length > 0 ? <select id="account" value={account} onChange={(event) => changeAccount(event.target.value)} required><option value="">Choose a source</option>{accounts.map((item) => <option value={item.id} key={item.id}>{item.display_name || item.provider} · {item.id.slice(0, 8)}</option>)}</select> : <input id="account" value={account} onChange={(event) => changeAccount(event.target.value)} placeholder="Account ID from your import" maxLength={36} required aria-describedby="account-help" />}<small id="account-help">Select the account that owns the retained documents.</small></div>
            <div className={styles.field}><label htmlFor="query">Words or phrase</label><input id="query" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="What do you want to remember?" maxLength={200} required /></div>
            <div className={styles.field}><label htmlFor="limit">Result limit</label><select id="limit" value={limit} onChange={(event) => setLimit(Number(event.target.value))}><option value={10}>10</option><option value={20}>20</option><option value={50}>50</option></select></div>
            <div className={styles.field}><label htmlFor="search-mode">Search mode</label><select id="search-mode" value={searchMode} onChange={(event) => { clearPrivateView(); setQuery(query); setSearchMode(event.target.value as "literal" | "lexical"); }}><option value="literal">Exact phrase</option><option value="lexical">Ranked words</option></select></div>
            <button type="submit" disabled={searching || !account.trim() || !query.trim()}>{searching ? "Searching…" : "Search"}</button>
          </form>
          <p className={styles.searchHint}>{searchMode === "literal" ? "Exact phrase (case sensitive)" : "Ranked words (all words in a passage)"} · Up to {limit} results · Refine your phrase to narrow the results.</p>
          <div className={styles.workspace}>
            <section className={styles.results} aria-labelledby="results-heading" aria-busy={searching}><div className={styles.sectionHeading}><h2 id="results-heading">Documents</h2><span aria-live="polite">{hasSearched && !searching && !searchError ? `${hits.length} found` : ""}</span></div>
              {searching && <p role="status" className={styles.notice}>Searching retained text…</p>}{searchError && <p role="alert" className={styles.error}>{searchError}</p>}
              {!hasSearched && <p className={styles.notice}>Choose a source and enter a phrase to begin.</p>}{hasSearched && !searching && !searchError && hits.length === 0 && <p className={styles.notice}>No matching retained documents. Try a shorter phrase or another source.</p>}
              <ul className={styles.resultList}>{hits.map((hit) => <li key={hit.evidence_id}><button className={`${styles.result} ${evidenceId === hit.evidence_id ? styles.selected : ""}`} onClick={() => openEvidence(hit.evidence_id)} aria-pressed={evidenceId === hit.evidence_id}><strong>{hit.title || "Untitled document"}</strong><span>{hit.excerpt || "No text preview"}</span><small>Open original text <span aria-hidden="true">↗</span></small></button></li>)}</ul>
              {hasSearched && !searching && hits.length === limit && <p className={styles.notice}>The result limit was reached. Narrow your phrase or choose a higher limit.</p>}
            </section>
            <section className={styles.evidence} aria-labelledby="evidence-heading" aria-busy={opening}><div className={styles.sectionHeading}><h2 id="evidence-heading" ref={evidenceHeading} tabIndex={-1}>Original evidence</h2>{evidenceId && <button className={styles.textButton} disabled={opening} onClick={() => openEvidence(evidenceId, evidenceHistory)}>Refresh</button>}</div>
              {evidence?.historical && <p className={styles.notice}>Earlier retained revision. A different version was imported later.</p>}
              {opening && <p role="status" className={styles.notice}>Opening retained evidence…</p>}{evidenceError && <p role="alert" className={styles.error}>{evidenceError}</p>}{!opening && !evidenceError && !evidence && <p className={styles.notice}>Select a document to inspect its retained text and source reference.</p>}
              {evidence && <article><h3>{evidence.title || "Untitled document"}</h3><dl className={styles.metadata}><div><dt>Source reference</dt><dd>{evidence.selector}</dd></div><div><dt>Authorship</dt><dd>{evidence.author_role === "unknown" ? "Not established" : evidence.author_role}</dd></div><div><dt>Retained revision</dt><dd>{evidence.revision}</dd></div><div><dt>SHA-256</dt><dd className={styles.digest}>{evidence.checksum}</dd></div></dl><p className={styles.sourceNote}>Original text is shown below. Source statements may include quotations or other people’s words.</p><pre className={styles.original}>{evidence.text || "This retained document is empty."}</pre></article>}
            </section>
          </div>
          {account.trim() && !authBusy && <KnowledgePanel key={account.trim()} accountId={account.trim()} csrf={csrf} onExpired={expireSession} onOpenEvidence={openEvidence} />}
        </>}
    </main><footer className={styles.footer}>Local library · Search results stay in this screen’s memory.</footer>
  </div>;
}
