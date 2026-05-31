import { Bot, LayoutDashboard, LogOut, Plus, Settings } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { logout } from "../lib/api";
import { useAuthStore } from "../store/auth";
import { ThemeToggle } from "./ThemeToggle";
import { SecondaryButton } from "./ui";

const nav = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/agents/create", label: "Create Agent", icon: Plus },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Layout() {
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const setUser = useAuthStore((state) => state.setUser);

  async function onLogout() {
    await logout();
    setUser(null);
    navigate("/login");
  }

  return (
    <div className="min-h-screen bg-background">
      <aside className="fixed inset-y-0 left-0 hidden w-64 border-r border-border bg-card px-4 py-5 lg:block">
        <div className="flex items-center gap-3 px-2">
          <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Bot size={21} />
          </div>
          <div>
            <div className="text-sm font-semibold">Agentic AI</div>
            <div className="text-xs text-muted-foreground">Tenant workspace</div>
          </div>
        </div>
        <nav className="mt-8 grid gap-1">
          {nav.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              className={({ isActive }) =>
                `flex h-10 items-center gap-3 rounded-md px-3 text-sm transition ${isActive ? "bg-muted font-medium" : "text-muted-foreground hover:bg-muted"}`
              }
            >
              <item.icon size={17} />
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="lg:pl-64">
        <header className="sticky top-0 z-10 flex h-16 items-center justify-between border-b border-border bg-background/95 px-4 backdrop-blur md:px-8">
          <div>
            <div className="text-sm font-medium">{user?.name ?? "Workspace"}</div>
            <div className="text-xs text-muted-foreground">{user?.email}</div>
          </div>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <SecondaryButton onClick={onLogout} title="Logout">
              <LogOut size={17} />
              <span className="hidden sm:inline">Logout</span>
            </SecondaryButton>
          </div>
        </header>
        <div className="mx-auto w-full max-w-7xl px-4 py-6 md:px-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
