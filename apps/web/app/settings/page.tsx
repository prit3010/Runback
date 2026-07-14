export default function SettingsPage() {
  const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8000";
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold">Settings</h1>
        <p className="text-sm text-muted-foreground">Runback environment configuration.</p>
      </div>
      <dl className="space-y-3 text-sm">
        <div>
          <dt className="font-medium">Backend URL</dt>
          <dd className="font-mono text-muted-foreground">{backendUrl}</dd>
        </div>
        <div>
          <dt className="font-medium">Configuration</dt>
          <dd className="text-muted-foreground">
            Set <code className="font-mono">NEXT_PUBLIC_BACKEND_URL</code>,{" "}
            <code className="font-mono">RUNBACK_SERVER_PORT</code>, and{" "}
            <code className="font-mono">RUNBACK_WEB_PORT</code> in the environment before running{" "}
            <code className="font-mono">runback dev</code>.
          </dd>
        </div>
      </dl>
    </div>
  );
}
