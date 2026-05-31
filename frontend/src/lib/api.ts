import axios from "axios";
import type { Agent, DashboardStats, User, Widget } from "../types";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "http://localhost:8000",
  withCredentials: true,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("accessToken");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("accessToken");
    }
    return Promise.reject(error);
  },
);

export async function me() {
  const { data } = await api.get<User>("/auth/me");
  return data;
}

export async function exchangeGoogleToken(credential: string) {
  const { data } = await api.post<{ accessToken: string; user: User }>("/auth/google", { credential });
  localStorage.setItem("accessToken", data.accessToken);
  return data;
}

export function googleLoginUrl() {
  return `${api.defaults.baseURL}/auth/google/login`;
}

export async function devLogin() {
  const { data } = await api.post<{ accessToken: string; user: User }>("/auth/dev-login");
  localStorage.setItem("accessToken", data.accessToken);
  return data;
}

export async function logout() {
  await api.post("/auth/logout");
  localStorage.removeItem("accessToken");
}

export async function getStats() {
  const { data } = await api.get<DashboardStats>("/dashboard/stats");
  return data;
}

export async function getAgents() {
  const { data } = await api.get<Agent[]>("/agents");
  return data;
}

export async function createAgent(input: { name: string; description: string; pdf: File }) {
  const form = new FormData();
  form.append("name", input.name);
  form.append("description", input.description);
  form.append("pdf", input.pdf);
  const { data } = await api.post<Agent>("/agents", form);
  return data;
}

export async function getAgent(id: string) {
  const { data } = await api.get<Agent & { widget?: Widget }>(`/agents/${id}`);
  return data;
}

export async function sendChatMessage(payload: { widgetId: string; visitorId: string; message: string }) {
  const { data } = await api.post<{ answer: string }>(`/chat/message`, payload);
  return data;
}

export async function deleteAgent(id: string) {
  await api.delete(`/agents/${id}`);
}

export async function reprocessAgent(id: string) {
  const { data } = await api.post<Agent>(`/agents/${id}/reprocess`);
  return data;
}
