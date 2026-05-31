import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Copy, ExternalLink, RefreshCcw, Send } from "lucide-react";
import { useParams } from "react-router-dom";
import { Button, Card, Input, SecondaryButton, Textarea } from "../components/ui";
import { getAgent, sendChatMessage } from "../lib/api";
import type { ChatMessage } from "../types";

const apiBase = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export function AgentDetailPage() {
  const { id } = useParams();
  const agentQuery = useQuery({ queryKey: ["agent", id], queryFn: () => getAgent(id!), enabled: Boolean(id) });
  const [message, setMessage] = useState("");
  const [visitorId] = useState(() => localStorage.getItem("agentic_ai_visitor") ?? crypto.randomUUID());
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [widgetPreviewOpen, setWidgetPreviewOpen] = useState(false);
  const [widgetLabel, setWidgetLabel] = useState("AI");
  const [widgetStyle, setWidgetStyle] = useState("classic");

  useEffect(() => {
    localStorage.setItem("agentic_ai_visitor", visitorId);
  }, [visitorId]);

  const sendMutation = useMutation({
    mutationFn: (payload: { widgetId: string; visitorId: string; message: string }) => sendChatMessage(payload),
    onSuccess: (data) => {
      setChatHistory((history) => history.concat({ role: "assistant", text: data.answer }));
    },
  });

  const widgetId = useMemo(() => agentQuery.data?.widget?.widgetKey ?? agentQuery.data?.widgetId ?? "", [agentQuery.data]);
  const hasWidget = Boolean(widgetId && agentQuery.data?.status === "ready");

  useEffect(() => {
    if (!widgetPreviewOpen || !hasWidget) return;
    const existing = document.getElementById("agentic-ai-widget");
    if (existing) existing.remove();
    const script = document.createElement("script");
    script.src = `${apiBase}/v1/api/widget.js`;
    script.setAttribute("data-widget-id", widgetId);
    script.setAttribute("data-widget-label", widgetLabel);
    script.setAttribute("data-widget-style", widgetStyle);
    script.async = true;
    document.body.appendChild(script);
    return () => {
      script.remove();
      const existingWidget = document.getElementById("agentic-ai-widget");
      if (existingWidget) existingWidget.remove();
    };
  }, [widgetPreviewOpen, widgetId, hasWidget, widgetLabel, widgetStyle]);

  if (agentQuery.isLoading) return <div className="text-sm text-muted-foreground">Loading agent...</div>;
  if (!agentQuery.data) return <div className="text-sm text-destructive">Agent not found.</div>;

  const agent = agentQuery.data;
  const isPending = agent.status !== "ready";

  return (
    <div className="grid gap-6">
      <div>
        <h1 className="text-2xl font-semibold">{agent.name}</h1>
        <p className="mt-1 max-w-3xl text-sm text-muted-foreground">{agent.description}</p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card className="p-4">
          <div className="text-sm text-muted-foreground">Knowledge Base Status</div>
          <div className="mt-2 text-xl font-semibold capitalize">{agent.status}</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-muted-foreground">Vector Namespace</div>
          <div className="mt-2 break-all text-sm font-medium">{agent.vectorNamespace}</div>
        </Card>
        <Card className="p-4">
          <div className="text-sm text-muted-foreground">Widget Status</div>
          <div className="mt-2 text-xl font-semibold">{agent.widgetId ? "Active" : "Pending"}</div>
        </Card>
      </div>

      <section className="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        <Card className="p-4">
          <div className="flex flex-col gap-4">
            <div className="flex items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Live Chat Test</h2>
                <p className="text-sm text-muted-foreground">Try a query against the agent knowledge base and verify the widget flow.</p>
              </div>
              <button
                type="button"
                className="inline-flex items-center gap-2 rounded-md border border-border bg-card px-3 py-2 text-sm font-medium transition hover:bg-muted"
                onClick={() => {
                  setChatHistory([]);
                  setMessage("");
                  sendMutation.reset();
                }}
              >
                <RefreshCcw size={16} />
                Clear
              </button>
            </div>

            <div className="grid gap-3">
              <div className="rounded-lg border border-border bg-background p-4">
                {chatHistory.length === 0 ? (
                  <p className="text-sm text-muted-foreground">Start a conversation to see answers from the agent.</p>
                ) : (
                  <div className="grid gap-3">
                    {chatHistory.map((message, index) => (
                      <div
                        key={index}
                        className={
                          message.role === "user"
                            ? "rounded-2xl bg-primary px-4 py-3 text-sm text-primary-foreground self-end"
                            : "rounded-2xl bg-muted px-4 py-3 text-sm"
                        }
                      >
                        {message.text}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="grid gap-2">
                <Textarea
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  placeholder={isPending ? "Agent is still processing knowledge base..." : "Type your question for the agent"}
                  disabled={isPending}
                />
                <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                  <span className="text-xs text-muted-foreground">Using widget: {widgetId || "not available yet"}</span>
                  <Button
                    type="button"
                    disabled={!message.trim() || isPending || sendMutation.isPending || !hasWidget}
                    onClick={async () => {
                      if (!message.trim() || !hasWidget) return;
                      const input = message.trim();
                      setChatHistory((history) => history.concat({ role: "user", text: input }));
                      setMessage("");
                      await sendMutation.mutateAsync({ widgetId, visitorId, message: input });
                    }}
                  >
                    <Send size={16} />
                    Send
                  </Button>
                </div>
                {sendMutation.isError && <p className="text-sm text-destructive">Unable to send message. Make sure the agent is ready and the widget ID is active.</p>}
              </div>
            </div>
          </div>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold">Widget Preview</h2>
              <p className="text-sm text-muted-foreground">View the actual embeddable widget and adjust the preview experience.</p>
            </div>
            <Button type="button" onClick={() => setWidgetPreviewOpen((open) => !open)} disabled={!hasWidget}>
              {widgetPreviewOpen ? "Hide preview" : "Show preview"}
            </Button>
          </div>

          <div className="mt-4 grid gap-3">
            <div className="grid gap-2">
              <label className="text-sm font-medium">Widget button label</label>
              <Input value={widgetLabel} onChange={(event) => setWidgetLabel(event.target.value)} placeholder="AI" />
              <p className="text-xs text-muted-foreground">Preview settings stay in this pane only.</p>
            </div>
            <div className="grid gap-2">
              <label className="text-sm font-medium">Widget style</label>
              <select
                className="h-10 w-full rounded-md border border-border bg-background px-3 text-sm outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
                value={widgetStyle}
                onChange={(event) => setWidgetStyle(event.target.value)}
              >
                <option value="classic">Classic</option>
                <option value="modern">Modern</option>
              </select>
            </div>
            <div className="rounded-lg border border-border bg-background p-4">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">Widget preview</span>
                <span className="text-xs text-muted-foreground">{widgetStyle}</span>
              </div>
              <div className="mt-3 min-h-[120px] rounded-xl border border-dashed border-border bg-muted p-4 text-sm text-muted-foreground">
                {hasWidget ? (
                  <p>Open the preview to see the live widget from the backend. Use the embedded button in the bottom-right of the page.</p>
                ) : (
                  <p>Widget preview is unavailable until the agent is ready and the widget is active.</p>
                )}
              </div>
            </div>
          </div>

          <div className="mt-6 rounded-lg border border-border bg-muted p-4 text-sm">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="font-semibold">Embed snippet</p>
                <p className="text-muted-foreground">Copy this into your website or CMS.</p>
              </div>
              <SecondaryButton onClick={() => navigator.clipboard.writeText(agent.widget?.embedCode ?? "")}>Copy</SecondaryButton>
            </div>
            <pre className="mt-3 overflow-x-auto rounded-md bg-background p-4 text-xs text-muted-foreground">{agent.widget?.embedCode ?? "Generating widget embed code..."}</pre>
            <div className="mt-3 text-xs text-muted-foreground">Widget key: {widgetId || "pending"}</div>
          </div>
        </Card>
      </section>

      <Card className="p-4">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <ExternalLink size={16} />
          Widget ID: {agent.widgetId}
        </div>
      </Card>
    </div>
  );
}
