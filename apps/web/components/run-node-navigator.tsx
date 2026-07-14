"use client";

import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import type { components } from "@/lib/api-types";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { PolicyBadge } from "@/components/policy-badge";
import { StatusPill } from "@/components/status-pill";

type NodeSummary = components["schemas"]["NodeSummary"];
type RunGroup = components["schemas"]["RunGroup"];

const STATUS_OPTIONS = ["all", "failed", "running", "success"] as const;
const POLICY_OPTIONS = ["all", "rerun", "restore_checkpoint", "requires_approval", "reuse_cached", "unsafe"] as const;
const STATUS_PRIORITY: Record<string, number> = {
  failed: 0,
  running: 1,
  paused: 2,
  pending_approval: 3,
  success: 4,
};

function policyLabel(policy: string) {
  return policy.replaceAll("_", " ");
}

function nodeSearchText(node: NodeSummary, group?: RunGroup) {
  return [node.label, node.tool_name, node.type, node.status, node.recovery_policy, group?.label].filter(Boolean).join(" ").toLowerCase();
}

export function RunNodeNavigator({
  nodes,
  groups = [],
  selectedNodeId,
  onSelectNode,
}: {
  nodes: NodeSummary[];
  groups?: RunGroup[];
  selectedNodeId?: string | null;
  onSelectNode: (nodeId: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<(typeof STATUS_OPTIONS)[number]>("all");
  const [policyFilter, setPolicyFilter] = useState<(typeof POLICY_OPTIONS)[number]>("all");
  const groupById = useMemo(() => new Map(groups.map((group) => [group.id, group])), [groups]);

  const filteredNodes = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    return [...nodes]
      .sort((a, b) => {
        const statusDelta = (STATUS_PRIORITY[a.status] ?? 10) - (STATUS_PRIORITY[b.status] ?? 10);
        if (statusDelta !== 0) return statusDelta;
        return (a.started_at ?? "").localeCompare(b.started_at ?? "");
      })
      .filter((node) => {
        if (statusFilter !== "all" && node.status !== statusFilter) return false;
        if (policyFilter !== "all" && node.recovery_policy !== policyFilter) return false;
        if (!normalizedQuery) return true;
        return nodeSearchText(node, node.group_id ? groupById.get(node.group_id) : undefined).includes(normalizedQuery);
      });
  }, [groupById, nodes, policyFilter, query, statusFilter]);

  return (
    <section className="rounded-lg border bg-card">
      <div className="space-y-3 border-b p-3">
        <div>
          <h2 className="text-sm font-medium">Node navigator</h2>
          <p className="text-xs text-muted-foreground">{nodes.length} nodes</p>
        </div>
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" aria-hidden="true" />
          <Input
            aria-label="Search nodes"
            role="searchbox"
            className="pl-8"
            placeholder="Search label or tool"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <div className="grid grid-cols-2 gap-2">
          <label className="space-y-1 text-xs font-medium text-muted-foreground">
            Status filter
            <select
              className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm text-foreground shadow-sm"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as (typeof STATUS_OPTIONS)[number])}
            >
              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
          </label>
          <label className="space-y-1 text-xs font-medium text-muted-foreground">
            Policy filter
            <select
              className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm text-foreground shadow-sm"
              value={policyFilter}
              onChange={(event) => setPolicyFilter(event.target.value as (typeof POLICY_OPTIONS)[number])}
            >
              {POLICY_OPTIONS.map((policy) => (
                <option key={policy} value={policy}>
                  {policyLabel(policy)}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
      <ul role="list" aria-label="Run nodes" className="max-h-[620px] space-y-1 overflow-y-auto p-2">
        {filteredNodes.map((node) => {
          const group = node.group_id ? groupById.get(node.group_id) : undefined;
          const selected = node.id === selectedNodeId;
          return (
            <li key={node.id}>
              <button
                type="button"
                aria-current={selected ? "true" : undefined}
                className={cn(
                  "w-full rounded-md border px-3 py-2 text-left transition-colors hover:bg-accent focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring",
                  selected ? "border-primary bg-primary/10" : "border-transparent",
                )}
                onClick={() => onSelectNode(node.id)}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium" title={node.label}>
                      {node.label}
                    </div>
                    <div className="mt-0.5 flex min-w-0 items-center gap-1 text-xs text-muted-foreground">
                      <span className="truncate">{node.tool_name || node.type}</span>
                      {group ? (
                        <>
                          <span aria-hidden="true">/</span>
                          <span className="truncate">{group.label}</span>
                        </>
                      ) : null}
                    </div>
                  </div>
                  <StatusPill status={node.status} className="shrink-0" />
                </div>
                <div className="mt-2 flex flex-wrap gap-1">
                  <PolicyBadge policy={node.recovery_policy} />
                </div>
              </button>
            </li>
          );
        })}
        {filteredNodes.length === 0 ? <div className="px-3 py-8 text-center text-sm text-muted-foreground">No nodes match the current filters.</div> : null}
      </ul>
    </section>
  );
}
