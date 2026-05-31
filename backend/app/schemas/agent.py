from datetime import datetime
from pydantic import BaseModel


class AgentOut(BaseModel):
    id: str
    tenantId: str
    name: str
    description: str
    widgetId: str | None = None
    vectorNamespace: str
    status: str
    createdAt: datetime
    updatedAt: datetime


class WidgetOut(BaseModel):
    id: str
    agentId: str
    widgetKey: str
    embedCode: str
    createdAt: datetime


class AgentDetailOut(AgentOut):
    widget: WidgetOut | None = None


class DashboardStatsOut(BaseModel):
    totalAgents: int
    totalPdfs: int
    totalChats: int
    totalWidgets: int
