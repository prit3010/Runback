import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatusPill } from "@/components/status-pill";

describe("StatusPill", () => {
  it("renders a running status with an accessible label", () => {
    render(<StatusPill status="running" />);
    expect(screen.getByText("running")).toBeInTheDocument();
  });

  it("renders side-effect ledger statuses instead of falling back to pending", () => {
    render(<StatusPill status="executed" />);
    expect(screen.getByText("executed")).toBeInTheDocument();
    render(<StatusPill status="blocked" />);
    expect(screen.getByText("blocked")).toBeInTheDocument();
    render(<StatusPill status="pending_approval" />);
    expect(screen.getByText("pending approval")).toBeInTheDocument();
  });
});
