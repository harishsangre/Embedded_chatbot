import { useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

export function AuthCallbackPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();

  useEffect(() => {
    const accessToken = params.get("accessToken");
    if (accessToken) {
      localStorage.setItem("accessToken", accessToken);
      navigate("/dashboard", { replace: true });
      return;
    }
    navigate("/login", { replace: true });
  }, [navigate, params]);

  return <div className="flex min-h-screen items-center justify-center text-sm text-muted-foreground">Completing sign in...</div>;
}
