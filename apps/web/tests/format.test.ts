import { describe, expect, it } from "vitest";
import { parseUtcDate, timeAgo } from "@/lib/format";

describe("parseUtcDate", () => {
  it("treats backend timestamps without a timezone as UTC", () => {
    const naive = parseUtcDate("2026-06-10T12:00:00.000000");
    const explicit = parseUtcDate("2026-06-10T12:00:00.000000Z");
    expect(naive.getTime()).toBe(explicit.getTime());
  });

  it("respects an explicit offset when present", () => {
    const offset = parseUtcDate("2026-06-10T12:00:00+02:00");
    const utc = parseUtcDate("2026-06-10T10:00:00Z");
    expect(offset.getTime()).toBe(utc.getTime());
  });
});

describe("timeAgo", () => {
  it("reports a just-now naive UTC timestamp in seconds, not hours", () => {
    const now = new Date(Date.now() - 5_000).toISOString().replace("Z", "");
    expect(timeAgo(now)).toMatch(/^\d+s ago$/);
  });
});
