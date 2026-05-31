import { Bot, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { devLogin, googleLoginUrl } from "../lib/api";
import { useAuthStore } from "../store/auth";
import { Button, Card, SecondaryButton } from "../components/ui";

export function LoginPage() {
  const navigate = useNavigate();
  const setUser = useAuthStore((state) => state.setUser);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function startDevLogin() {
    setLoading(true);
    setError("");
    try {
      const result = await devLogin();
      setUser(result.user);
      navigate("/dashboard");
    } catch {
      setError("Development login failed. Make sure the backend is running.");
    } finally {
      setLoading(false);
    }
  }

  function startGoogleLogin() {
    window.location.assign(googleLoginUrl());
  }

  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-[1.1fr_0.9fr]">
      <section className="flex items-center px-6 py-12 md:px-14">
        <div className="max-w-2xl">
          <div className="mb-8 flex h-12 w-12 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Bot size={24} />
          </div>
          <h1 className="max-w-xl text-4xl font-semibold leading-tight md:text-6xl">Agentic AI</h1>
          <p className="mt-5 max-w-xl text-base leading-7 text-muted-foreground md:text-lg">
            Multi-tenant AI agents with private PDF knowledge bases, embeddable widgets, and tenant-scoped chat infrastructure.
          </p>
        </div>
      </section>
      <section className="flex items-center justify-center border-l border-border bg-card px-6 py-12">
        <Card className="w-full max-w-md p-6">
          <div className="flex items-center gap-3">
            <ShieldCheck className="text-primary" size={24} />
            <div>
              <h2 className="text-xl font-semibold">Sign in</h2>
              <p className="text-sm text-muted-foreground">Development bypass enabled</p>
            </div>
          </div>
          <div className="mt-6 grid gap-3">
            <Button disabled={loading} onClick={startDevLogin}>
              Enter Dashboard
            </Button>
            <SecondaryButton disabled={loading} onClick={startGoogleLogin}>
              Continue with Google
            </SecondaryButton>
            {error && <p className="text-sm text-destructive">{error}</p>}
          </div>
        </Card>
      </section>
    </div>
  );
}
