import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, MessageSquare, Plus, RefreshCw, Trash2, UploadCloud, Waypoints } from "lucide-react";
import { deleteAgent, getAgents, getStats, reprocessAgent } from "../lib/api";
import { Button, Card, SecondaryButton } from "../components/ui";

export function DashboardPage() {
  const queryClient = useQueryClient();
  const stats = useQuery({ queryKey: ["stats"], queryFn: getStats });
  const agents = useQuery({ queryKey: ["agents"], queryFn: getAgents });
  const remove = useMutation({
    mutationFn: deleteAgent,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      queryClient.invalidateQueries({ queryKey: ["stats"] });
    },
  });
  const reprocess = useMutation({
    mutationFn: reprocessAgent,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      queryClient.invalidateQueries({ queryKey: ["stats"] });
    },
  });

  const statCards = [
    { label: "Total Agents", value: stats.data?.totalAgents ?? 0, icon: Bot },
    { label: "Total PDFs", value: stats.data?.totalPdfs ?? 0, icon: UploadCloud },
    { label: "Total Chats", value: stats.data?.totalChats ?? 0, icon: MessageSquare },
    { label: "Total Widgets", value: stats.data?.totalWidgets ?? 0, icon: Waypoints },
  ];

  return (
    <div className="grid gap-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-sm text-muted-foreground">Manage tenant-isolated agents, PDFs, widgets, and chat activity.</p>
        </div>
        <Button type="button" onClick={() => location.assign("/agents/create")}>
          <Plus size={17} />
          Create Agent
        </Button>
      </div>
      <div className="grid gap-4 md:grid-cols-4">
        {statCards.map((item) => (
          <Card key={item.label} className="p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">{item.label}</span>
              <item.icon size={18} className="text-primary" />
            </div>
            <div className="mt-3 text-3xl font-semibold">{item.value}</div>
          </Card>
        ))}
      </div>
      <Card className="overflow-hidden">
        <div className="border-b border-border p-4">
          <h2 className="font-semibold">Agents</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left text-sm">
            <thead className="bg-muted text-xs uppercase text-muted-foreground">
              <tr>
                <th className="px-4 py-3">Agent Name</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3">Knowledge Base</th>
                <th className="px-4 py-3">Created Date</th>
                <th className="px-4 py-3">Widget</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {agents.data?.map((agent) => (
                <tr key={agent.id} className="border-t border-border">
                  <td className="px-4 py-3 font-medium">{agent.name}</td>
                  <td className="max-w-xs truncate px-4 py-3 text-muted-foreground">{agent.description}</td>
                  <td className="px-4 py-3 capitalize">{agent.status}</td>
                  <td className="px-4 py-3">{new Date(agent.createdAt).toLocaleDateString()}</td>
                  <td className="px-4 py-3">{agent.widgetId ? "Active" : "Pending"}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <SecondaryButton onClick={() => location.assign(`/agents/${agent.id}`)}>View</SecondaryButton>
                      {(agent.status === "processing" || agent.status === "failed") && (
                        <SecondaryButton
                          onClick={() => reprocess.mutate(agent.id)}
                          title="Reprocess knowledge base"
                          disabled={reprocess.isPending}
                        >
                          <RefreshCw size={16} />
                        </SecondaryButton>
                      )}
                      <SecondaryButton onClick={() => remove.mutate(agent.id)} title="Delete agent">
                        <Trash2 size={16} />
                      </SecondaryButton>
                    </div>
                  </td>
                </tr>
              ))}
              {!agents.isLoading && agents.data?.length === 0 && (
                <tr>
                  <td className="px-4 py-8 text-center text-muted-foreground" colSpan={6}>
                    No agents yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
