import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { RunNodeNavigator } from "@/components/run-node-navigator";
import type { components } from "@/lib/api-types";

type NodeSummary = components["schemas"]["NodeSummary"];
type RunGroup = components["schemas"]["RunGroup"];

function node(overrides: Partial<NodeSummary> & Pick<NodeSummary, "id" | "label" | "status" | "recovery_policy">): NodeSummary {
  return {
    run_id: "run_1",
    branch_id: "branch_1",
    type: "tool",
    tool_name: "Bash",
    ...overrides,
  };
}

const groups: RunGroup[] = [
  {
    id: "group_ticket_4",
    run_id: "run_1",
    parent_group_id: null,
    label: "Ticket #4",
    kind: "ticket",
    status: "failed",
  },
];

describe("RunNodeNavigator", () => {
  it("keeps the run node list bounded, searchable, filterable, and selectable", async () => {
    const onSelectNode = vi.fn();
    const nodes: NodeSummary[] = [
      node({ id: "node_read", label: "Read BACKLOG.md", status: "success", recovery_policy: "reuse_cached", tool_name: "Read" }),
      node({ id: "node_test", label: "Run email tests", status: "failed", recovery_policy: "rerun", group_id: "group_ticket_4" }),
      node({ id: "node_edit", label: "Edit src/email.js", status: "success", recovery_policy: "restore_checkpoint", group_id: "group_ticket_4", tool_name: "Edit" }),
      node({ id: "node_slack", label: "Post digest to Slack", status: "running", recovery_policy: "requires_approval", tool_name: "Bash" }),
    ];

    render(<RunNodeNavigator nodes={nodes} groups={groups} selectedNodeId="node_test" onSelectNode={onSelectNode} />);

    const list = screen.getByRole("list", { name: /run nodes/i });
    expect(list).toHaveClass("max-h-[620px]", "overflow-y-auto");
    expect(screen.getByRole("button", { name: /Run email tests/i })).toHaveAttribute("aria-current", "true");
    expect(screen.getAllByText("Ticket #4").length).toBeGreaterThan(0);

    await userEvent.type(screen.getByRole("searchbox", { name: /search nodes/i }), "slack");
    expect(screen.getByText("Post digest to Slack")).toBeInTheDocument();
    expect(screen.queryByText("Run email tests")).not.toBeInTheDocument();

    await userEvent.clear(screen.getByRole("searchbox", { name: /search nodes/i }));
    await userEvent.selectOptions(screen.getByLabelText(/status filter/i), "failed");
    expect(screen.getByText("Run email tests")).toBeInTheDocument();
    expect(screen.queryByText("Post digest to Slack")).not.toBeInTheDocument();

    await userEvent.selectOptions(screen.getByLabelText(/policy filter/i), "requires_approval");
    expect(screen.getByText(/No nodes match/i)).toBeInTheDocument();

    await userEvent.selectOptions(screen.getByLabelText(/status filter/i), "all");
    await userEvent.selectOptions(screen.getByLabelText(/policy filter/i), "requires_approval");
    const slackButton = screen.getByRole("button", { name: /Post digest to Slack/i });
    expect(within(slackButton).getByText("requires approval")).toBeInTheDocument();
    await userEvent.click(slackButton);
    expect(onSelectNode).toHaveBeenCalledWith("node_slack");
  });
});
