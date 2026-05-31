import { useQuery } from "@tanstack/react-query";
import { Navigate, Outlet } from "react-router-dom";
import { me } from "../lib/api";
import { useAuthStore } from "../store/auth";

export function ProtectedRoute() {
  const setUser = useAuthStore((state) => state.setUser);
  const token = localStorage.getItem("accessToken");
  const { isLoading, isError } = useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      const user = await me();
      setUser(user);
      return user;
    },
    enabled: Boolean(token),
  });

  if (!token || isError) return <Navigate to="/login" replace />;
  if (isLoading) return <div className="flex min-h-screen items-center justify-center text-sm text-muted-foreground">Loading workspace...</div>;
  return <Outlet />;
}
