import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Check, ChevronsUpDown, Plus } from "lucide-react";
import { toast } from "sonner";
import { apiGet, apiPost } from "@/lib/api";
import type { Workspace, WorkspaceList } from "@/lib/types";
import { getActiveWorkspaceId, setActiveWorkspaceId } from "@/lib/workspace";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

// Multi-tenant switcher: every workspace-scoped query refetches on switch.
export default function WorkspaceSwitcher() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");

  const q = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => apiGet<WorkspaceList>("/workspaces"),
  });

  const storedId = getActiveWorkspaceId();
  const activeId = storedId ?? q.data?.active_id ?? null;
  const active =
    q.data?.workspaces.find((w) => w.id === activeId) ?? q.data?.workspaces[0] ?? null;

  const create = useMutation({
    mutationFn: (name: string) => apiPost<Workspace>("/workspaces", { name }),
    onSuccess: (ws) => {
      setActiveWorkspaceId(ws.id);
      void qc.invalidateQueries();
      setOpen(false);
      setName("");
      toast.success(`Workspace "${ws.name}" created`);
    },
    onError: () => toast.error("Could not create workspace"),
  });

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger
          render={
            <Button
              variant="outline"
              data-testid="workspace-select"
              aria-label="Switch workspace"
              className="max-w-56 gap-2"
            >
              <Building2 className="size-4 shrink-0 text-slate-500" />
              <span className="truncate">{active ? active.name : "Workspace"}</span>
              <ChevronsUpDown className="size-3.5 shrink-0 text-slate-400" />
            </Button>
          }
        />
        <DropdownMenuContent align="start" className="w-64">
          <DropdownMenuLabel>Workspaces</DropdownMenuLabel>
          <DropdownMenuSeparator />
          {(q.data?.workspaces ?? []).map((w) => (
            <DropdownMenuItem
              key={w.id}
              data-testid={`workspace-option-${w.id}`}
              onClick={() => {
                if (w.id !== activeId) {
                  setActiveWorkspaceId(w.id);
                  void qc.invalidateQueries();
                }
              }}
            >
              <Building2 className="size-4 text-slate-400" />
              <span className="flex-1 truncate">{w.name}</span>
              {w.id === active?.id && <Check className="size-4 text-blue-600" />}
            </DropdownMenuItem>
          ))}
          <DropdownMenuSeparator />
          <DropdownMenuItem data-testid="workspace-create-item" onClick={() => setOpen(true)}>
            <Plus className="size-4" />
            New workspace
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent data-testid="workspace-create-dialog">
          <DialogHeader>
            <DialogTitle>New workspace</DialogTitle>
            <DialogDescription>
              Each workspace keeps its own costs, budgets and unit economics — fully isolated.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-2 py-2">
            <Label htmlFor="workspace-name">Workspace name</Label>
            <Input
              id="workspace-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Acme Corp — Production"
              data-testid="workspace-name-input"
            />
          </div>
          <DialogFooter>
            <Button
              data-testid="workspace-create-submit"
              disabled={!name.trim() || create.isPending}
              onClick={() => create.mutate(name.trim())}
            >
              {create.isPending ? "Creating…" : "Create workspace"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
