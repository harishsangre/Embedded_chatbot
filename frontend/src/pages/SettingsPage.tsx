import { Card } from "../components/ui";
import { useAuthStore } from "../store/auth";

export function SettingsPage() {
  const user = useAuthStore((state) => state.user);
  return (
    <div className="grid max-w-3xl gap-6">
      <div>
        <h1 className="text-2xl font-semibold">Settings</h1>
        <p className="text-sm text-muted-foreground">Tenant and account metadata.</p>
      </div>
      <Card className="p-4">
        <dl className="grid gap-3 text-sm">
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Tenant ID</dt>
            <dd className="break-all font-medium">{user?.tenantId}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Role</dt>
            <dd className="font-medium">{user?.role}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Email</dt>
            <dd className="font-medium">{user?.email}</dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
