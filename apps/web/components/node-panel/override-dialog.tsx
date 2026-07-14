"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { overrideNodePolicy } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

export function OverrideDialog({ runId, nodeId }: { runId: string; nodeId: string }) {
  const [reason, setReason] = useState("");
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();
  const override = useMutation({
    mutationFn: () => overrideNodePolicy(runId, nodeId, { recovery_policy: "requires_approval", reason }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["node", runId, nodeId] });
      queryClient.invalidateQueries({ queryKey: ["run-dag", runId] });
      setOpen(false);
    },
  });
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">Override policy</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Override recovery policy</DialogTitle>
        </DialogHeader>
        <div className="space-y-2">
          <Label htmlFor="override-reason">Reason</Label>
          <Textarea id="override-reason" value={reason} onChange={(event) => setReason(event.target.value)} />
        </div>
        {override.isError && (
          <p className="text-sm text-red-600">{(override.error as Error).message}</p>
        )}
        <DialogFooter>
          <Button disabled={override.isPending} onClick={() => override.mutate()}>Require approval</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
