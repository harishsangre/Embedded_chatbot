export type User = {
  id: string;
  googleId: string;
  tenantId: string;
  name: string;
  email: string;
  avatar?: string;
  role: "Owner" | "Admin" | "Member";
  createdAt: string;
  updatedAt: string;
};

export type Agent = {
  id: string;
  tenantId: string;
  name: string;
  description: string;
  widgetId: string;
  vectorNamespace: string;
  status: "processing" | "ready" | "failed";
  createdAt: string;
  updatedAt: string;
};

export type DashboardStats = {
  totalAgents: number;
  totalPdfs: number;
  totalChats: number;
  totalWidgets: number;
};

export type Widget = {
  id: string;
  widgetKey: string;
  embedCode: string;
  agentId: string;
  createdAt: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  text: string;
};
