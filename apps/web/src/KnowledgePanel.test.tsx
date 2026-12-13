import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { KnowledgePanel } from "./KnowledgePanel";

const item = { id: "claim-a", format: "knowledge-statement-v1", interpretation: true,
  statement: { kind: "preference", subject_id: "person-a", predicate: "drink", value: "tea",
    object_entity_id: null, certainty: "tentative", valid_from: null, valid_until: null },
  spans: [{ evidence_id: "evidence-a", start: 0, end: 12, quote: "<script>untrusted</script>" }], predecessor_id: null };
const response = (items: unknown[]) => new Response(JSON.stringify({ items }), { status: 200 });

it("shows tentative evidence safely and sends CSRF when rejecting, then clears dependent results", async () => {
  let rejected = false;
  const fetch = vi.fn((url: string, options: RequestInit = {}) => {
    if (options.method === "POST") {
      expect((options.headers as Record<string, string>)["X-LI-CSRF"]).toBe("synthetic-csrf");
      expect(url).toContain("account_id=account-a"); rejected = true;
      return Promise.resolve(new Response(JSON.stringify({ status: "rejected" })));
    }
    return Promise.resolve(response(rejected ? [] : [item]));
  });
  vi.stubGlobal("fetch", fetch);
  const open = vi.fn(); const user = userEvent.setup();
  render(<KnowledgePanel accountId="account-a" csrf="synthetic-csrf" onExpired={vi.fn()} onOpenEvidence={open} />);
  await user.click(screen.getByRole("button", { name: "Browse knowledge" }));
  expect(await screen.findByText("preference · Interpretation · tentative")).toBeVisible();
  expect(screen.getByText(item.spans[0].quote)).toBeVisible();
  expect(document.querySelector("script")).toBeNull();
  await user.click(screen.getByRole("button", { name: "Open supporting evidence" }));
  expect(open).toHaveBeenCalledWith("evidence-a", false);
  await user.click(screen.getByRole("button", { name: "Reject interpretation" }));
  expect(await screen.findByText(/No current knowledge records/)).toBeVisible();
  expect(screen.queryByText(item.spans[0].quote)).toBeNull();
});

it("drops late source responses after the account changes", async () => {
  let resolve!: (value: Response) => void;
  vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(done => { resolve = done; })));
  const user = userEvent.setup(); const callbacks = { csrf: "csrf", onExpired: vi.fn(), onOpenEvidence: vi.fn() };
  const view = render(<KnowledgePanel key="a" accountId="account-a" {...callbacks} />);
  await user.click(screen.getByRole("button", { name: "Browse knowledge" }));
  view.rerender(<KnowledgePanel key="b" accountId="account-b" {...callbacks} />);
  await act(async () => resolve(response([item])));
  expect(screen.queryByText(item.spans[0].quote)).toBeNull();
});

it("filters on the server and clears the owner session on expiry", async () => {
  const expired = vi.fn();
  const fetch = vi.fn((_url: string, _options?: RequestInit) => Promise.resolve(new Response("{}", { status: 401 })));
  vi.stubGlobal("fetch", fetch);
  render(<KnowledgePanel accountId="account-a" csrf="csrf" onExpired={expired} onOpenEvidence={vi.fn()} />);
  await userEvent.setup().selectOptions(screen.getByLabelText("Knowledge type"), "goal");
  await waitFor(() => expect(expired).toHaveBeenCalledOnce());
  expect(fetch.mock.calls[0][0]).toContain("kind=goal");
});

it("opens earlier analysis only after explicit selection and requests historical support", async () => {
  const old = { ...item, analysis_state: "historical", id: "old-claim" };
  const fetch = vi.fn((_url: string, _options?: RequestInit) => Promise.resolve(response([old])));
  vi.stubGlobal("fetch", fetch); const open = vi.fn();
  render(<KnowledgePanel accountId="account-a" csrf="csrf" onExpired={vi.fn()} onOpenEvidence={open} />);
  await userEvent.setup().click(screen.getByLabelText("Include earlier analysis"));
  expect(await screen.findByText("Earlier analysis")).toBeVisible();
  expect(fetch.mock.calls[0][0]).toContain("history=true");
  await userEvent.setup().click(screen.getByRole("button", { name: "Open supporting evidence" }));
  expect(open).toHaveBeenCalledWith("evidence-a", true);
});
