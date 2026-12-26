import { describe, expect, it } from "vitest";
import type { Article, Feed } from "@playfeed/contracts";
import { formatDate, freshness, mergePages, queryString } from "../lib/feed";

const example: Article = { id: "a", title: "Test title", url: "https://example.com/a", source_id: "example",
  source_name: "Example", language: "en", published_at: "2026-12-26T12:00:00+00:00", image_url: null };
const feed: Feed = { items: [example], total: 2, offset: 0, limit: 24, revision: 1,
  last_checked_at: "2026-12-26T12:00:00Z", last_success_at: "2026-12-26T12:00:00Z", sources: [] };

describe("PF-03 filters & pagination", () => {
  it("encodes query and source", () => expect(new URLSearchParams(queryString(" a & b ", "xbox", 24)).get("q")).toBe("a & b"));
  it("merges same-revision pages without duplicate ids", () => {
    expect(mergePages(feed, { ...feed, items: [example, { ...example, id: "b" }] }).items.map((item) => item.id)).toEqual(["a", "b"]);
  });
  it("does not mix revisions", () => expect(mergePages(feed, { ...feed, revision: 2, items: [] }).items).toEqual([]));
});

describe("PF-06 date and freshness", () => {
  it("handles missing and invalid dates", () => {
    expect(formatDate(null)).toBe("Ainda não sincronizado");
    expect(formatDate("nonsense")).toBe("Data indisponível");
  });
  it("formats publication dates in São Paulo time", () => {
    expect(formatDate("2026-12-26T01:00:00Z")).toContain("25");
  });
  it("signals stale data, pending, or partial success", () => {
    const now = Date.parse("2026-12-26T12:02:00Z");
    expect(freshness(feed, now)).toBe("fresh");
    expect(freshness(feed, now + 3600000)).toBe("stale");
    expect(freshness(null, now)).toBe("pending");
    expect(freshness({ ...feed, sources: [{ id: "a", name: "Demo", language: "en", homepage: "https://example.com", enabled: true, last_success_at: null, last_error: "HTTP 503" }] }, now)).toBe("partial");
  });
});
