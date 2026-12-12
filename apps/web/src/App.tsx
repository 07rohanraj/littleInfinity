import { useEffect, useState } from "react";

type Health = { status: string };

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/v1/health")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<Health>;
      })
      .then(setHealth)
      .catch((e: Error) => setError(e.message));
  }, []);

  return (
    <div className="container">
      <h1>littleInfinity</h1>
      <p>Local scaffold (PLAT-001). Loopback dev only.</p>
      <section>
        <h2>API health</h2>
        {error && <p className="error">Error: {error}</p>}
        {!error && !health && <p>Loading…</p>}
        {health && <p>Status: {health.status}</p>}
      </section>
    </div>
  );
}
