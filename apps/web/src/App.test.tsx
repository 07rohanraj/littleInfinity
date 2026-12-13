import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

const accounts = { items: [
  { id: "synthetic-account-a", provider: "notion", display_name: "Project notes" },
  { id: "synthetic-account-b", provider: "notion", display_name: "Other notes" },
] };
const hit = (id = "evidence-a", title = "Watercolor project") => ({ id: `record-${id}`, evidence_id: id, title, excerpt: "A synthetic note excerpt", corpus_epoch: 1 });
const evidence = (id = "evidence-a", text = "# Original\n<script>never execute</script>\nA synthetic note") => ({
  id: `record-${id}`, evidence_id: id, title: "Watercolor project", text,
  selector: "synthetic/page.md", checksum: "a".repeat(64), revision: 1, author_role: "unknown",
});
const response = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });

function mockApi(handler: (url: string, options: RequestInit) => Promise<Response> | Response) {
  const fetch = vi.fn((url: string, options: RequestInit = {}) => Promise.resolve(handler(url, options)));
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

function authenticated(handler: (url: string, options: RequestInit) => Promise<Response> | Response) {
  return mockApi((url, options) => {
    if (url === "/api/v1/session" && !options.method) return response({ csrf_token: "synthetic-csrf" });
    if (url === "/api/v1/accounts") return response(accounts);
    return handler(url, options);
  });
}

async function startSearch(user: ReturnType<typeof userEvent.setup>, phrase = "watercolor") {
  await screen.findByRole("combobox", { name: "Source account" });
  await user.selectOptions(screen.getByRole("combobox", { name: "Source account" }), accounts.items[0].id);
  await user.type(screen.getByRole("textbox", { name: "Words or phrase" }), phrase);
  await user.click(screen.getByRole("button", { name: "Search" }));
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => { resolve = done; });
  return { promise, resolve };
}

describe("retained document journey", () => {
  it("signs in, searches, safely renders original evidence, and clears it on CSRF sign-out", async () => {
    const local = vi.spyOn(Storage.prototype, "setItem");
    let signedIn = false;
    const fetch = mockApi((url, options) => {
      if (url === "/api/v1/session" && options.method === "POST") { signedIn = true; return response({ csrf_token: "synthetic-csrf" }); }
      if (url === "/api/v1/session" && options.method === "DELETE") return response({ status: "logged_out" });
      if (url === "/api/v1/session") return signedIn ? response({ csrf_token: "synthetic-csrf" }) : response({}, 401);
      if (url === "/api/v1/accounts") return response(accounts);
      if (url.startsWith("/api/v1/documents/search?")) return response({ items: [hit()], mode: "literal" });
      if (url.startsWith("/api/v1/documents/evidence-a?")) return response(evidence());
      return response({}, 500);
    });
    const user = userEvent.setup(); render(<App />);
    await user.type(await screen.findByLabelText("Owner passphrase"), "synthetic passphrase");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await startSearch(user);
    await user.click(await screen.findByRole("button", { name: /Watercolor project/ }));
    const panel = screen.getByRole("region", { name: "Original evidence" });
    await waitFor(() => expect(within(panel).getByText(/never execute/)).toBeInTheDocument());
    expect(panel.querySelector("script")).toBeNull();
    expect(within(panel).getByText("Not established")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    await screen.findByLabelText("Owner passphrase");
    expect(screen.queryByText(/never execute/)).not.toBeInTheDocument();
    expect(local).not.toHaveBeenCalled();
    const logout = fetch.mock.calls.find(([, options]) => options?.method === "DELETE");
    expect(logout?.[1]?.headers).toMatchObject({ "X-LI-CSRF": "synthetic-csrf" });
    expect(fetch.mock.calls.every(([, options]) => options?.cache === "no-store" && options.credentials === "same-origin")).toBe(true);
  });

  it("clears all private results and account names when a later request reports an expired session", async () => {
    let expired = false;
    authenticated((url) => {
      if (url.startsWith("/api/v1/documents/search?")) return response({ items: [hit()], mode: "literal" });
      if (url.startsWith("/api/v1/documents/evidence-a?")) return expired ? response({}, 401) : response(evidence());
      return response({}, 500);
    });
    const user = userEvent.setup(); render(<App />); await startSearch(user);
    await user.click(await screen.findByRole("button", { name: /Watercolor project/ }));
    await screen.findByText(/never execute/); expired = true;
    await user.click(screen.getByRole("button", { name: "Refresh" }));
    await screen.findByLabelText("Owner passphrase");
    expect(screen.queryByText(/never execute/)).not.toBeInTheDocument();
    expect(screen.queryByText("Project notes", { exact: false })).not.toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("Your session ended");
  });

  it("ignores an old search response after the source account changes", async () => {
    const pending = deferred<Response>();
    authenticated((url) => url.startsWith("/api/v1/documents/search?") ? pending.promise : response({}, 500));
    const user = userEvent.setup(); render(<App />); await startSearch(user);
    await user.selectOptions(screen.getByRole("combobox", { name: "Source account" }), accounts.items[1].id);
    await act(async () => { pending.resolve(response({ items: [hit()], mode: "literal" })); await pending.promise; });
    expect(screen.queryByRole("button", { name: /Watercolor project/ })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Words or phrase")).toHaveValue("");
  });

  it("keeps the newer document selected when an earlier evidence response arrives late", async () => {
    const old = deferred<Response>();
    authenticated((url) => {
      if (url.startsWith("/api/v1/documents/search?")) return response({ items: [hit("old", "Old result"), hit("new", "New result")], mode: "literal" });
      if (url.startsWith("/api/v1/documents/old?")) return old.promise;
      if (url.startsWith("/api/v1/documents/new?")) return response(evidence("new", "Newer retained evidence"));
      return response({}, 500);
    });
    const user = userEvent.setup(); render(<App />); await startSearch(user);
    await user.click(await screen.findByRole("button", { name: /Old result/ }));
    await user.click(screen.getByRole("button", { name: /New result/ }));
    await screen.findByText("Newer retained evidence");
    await act(async () => { old.resolve(response(evidence("old", "Stale private evidence"))); await old.promise; });
    expect(screen.queryByText("Stale private evidence")).not.toBeInTheDocument();
    expect(screen.getByText("Newer retained evidence")).toBeInTheDocument();
  });

  it("removes retained text and its result after a refresh reports exclusion", async () => {
    let excluded = false;
    authenticated((url) => {
      if (url.startsWith("/api/v1/documents/search?")) return response({ items: [hit()], mode: "literal" });
      if (url.startsWith("/api/v1/documents/evidence-a?")) return excluded ? response({}, 404) : response(evidence());
      return response({}, 500);
    });
    const user = userEvent.setup(); render(<App />); await startSearch(user);
    await user.click(await screen.findByRole("button", { name: /Watercolor project/ }));
    await screen.findByText(/never execute/); excluded = true;
    await user.click(screen.getByRole("button", { name: "Refresh" }));
    await screen.findByText(/This evidence is no longer available/);
    expect(screen.queryByText(/never execute/)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Watercolor project/ })).not.toBeInTheDocument();
  });

  it("shows empty and failure states without rendering server error content", async () => {
    let fail = false;
    authenticated((url) => {
      if (url.startsWith("/api/v1/documents/search?")) return fail ? response({ detail: "SYNTHETIC_PRIVATE_ERROR" }, 500) : response({ items: [], mode: "literal" });
      return response({}, 500);
    });
    const user = userEvent.setup(); render(<App />); await startSearch(user);
    await screen.findByText(/No matching retained documents/); fail = true;
    await user.click(screen.getByRole("button", { name: "Search" }));
    await screen.findByText("Search is unavailable. Please try again.");
    expect(screen.queryByText("SYNTHETIC_PRIVATE_ERROR")).not.toBeInTheDocument();
  });
});
