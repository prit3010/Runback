import { describe, expect, it, vi } from "vitest";
import type { components } from "@/lib/api-types";

const layoutMock = vi.hoisted(() =>
  vi.fn(async (graph: any) => ({
    children: graph.children.map((child: any, index: number) => ({ ...child, x: 0, y: index * 140 })),
  })),
);

vi.mock("elkjs/lib/elk.bundled.js", () => ({
  default: class MockElk {
    layout = layoutMock;
  },
}));

import { layoutDag } from "@/components/dag/layout";

type NodeSummary = components["schemas"]["NodeSummary"];
type Edge = components["schemas"]["Edge"];

const nodes: NodeSummary[] = [
  {
    id: "node_1",
    run_id: "run_1",
    branch_id: "branch_1",
    type: "prompt",
    label: "UserPromptSubmit",
    status: "success",
    recovery_policy: "rerun",
  },
  {
    id: "node_2",
    run_id: "run_1",
    branch_id: "branch_1",
    type: "tool",
    label: "Bash",
    status: "failed",
    recovery_policy: "rerun",
  },
];

const edges: Edge[] = [
  {
    id: "edge_1",
    run_id: "run_1",
    branch_id: "branch_1",
    source_node_id: "node_1",
    target_node_id: "node_2",
    edge_type: "sequence",
  },
];

describe("layoutDag", () => {
  it("requests a top-to-bottom layered DAG layout", async () => {
    await layoutDag(nodes, edges);

    expect(layoutMock).toHaveBeenCalledWith(
      expect.objectContaining({
        layoutOptions: expect.objectContaining({
          "elk.direction": "DOWN",
        }),
      }),
    );
  });
});
