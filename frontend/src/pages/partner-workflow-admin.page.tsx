import { useState } from "react";
import { Button, Card, CardBody } from "../components";
import {
  useAccountManagers,
  useAccessMatrix,
  useCreateAccountManager,
  useDeleteAccountManager,
  useEffectiveAccess,
  usePartnerWorkflowConfig,
  useSetPartnersPageLock,
  useUpdatePartnerWorkflowConfig,
} from "../hooks/use-partners";

export function ConfigurationPage() {
  const { data: managers, isLoading } = useAccountManagers(false);
  const { data: config } = usePartnerWorkflowConfig();
  const createManager = useCreateAccountManager();
  const deleteManager = useDeleteAccountManager();
  const updateConfig = useUpdatePartnerWorkflowConfig();
  const { data: accessMatrix } = useAccessMatrix();
  const lockMutation = useSetPartnersPageLock();
  const { data: effectiveAccess } = useEffectiveAccess();
  const canToggleLock = effectiveAccess?.capabilities?.includes("partners:lock") ?? false;

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [team, setTeam] = useState("");
  const [isActive, setIsActive] = useState(true);

  const [distributionList, setDistributionList] = useState("");
  const [defaultDueDays, setDefaultDueDays] = useState(7);
  const [nudgeIntervalDays, setNudgeIntervalDays] = useState(1);

  async function handleCreateManager() {
    if (!name || !email || !team) {
      return;
    }
    await createManager.mutateAsync({ name, email, team, isActive });
    setName("");
    setEmail("");
    setTeam("");
    setIsActive(true);
  }

  async function handleSaveConfig() {
    const emails = distributionList
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    await updateConfig.mutateAsync({
      complianceDistributionList: emails,
      defaultDueDays,
      nudgeIntervalDays,
      partnersPageLocked: config?.partnersPageLocked ?? false,
    });
  }

  const currentMatrixJson = JSON.stringify(accessMatrix?.payload ?? { roles: [] }, null, 2);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="page-title">Configuration</h2>
        <p className="page-subtitle">Configure account managers and workflow defaults</p>
      </div>

      {canToggleLock && (
        <Card>
          <CardBody className="space-y-3">
            <h3 className="text-base font-semibold text-navy-900 dark:text-[var(--color-text)]">
              Partners Page Lock
            </h3>
            <p className="text-xs text-navy-500 dark:text-white/60">
              When locked, users cannot nominate or select partners for confirmation workflow.
            </p>
            <div className="flex items-center gap-4">
              <button
                type="button"
                role="switch"
                aria-checked={config?.partnersPageLocked ?? false}
                disabled={lockMutation.isPending}
                onClick={() => lockMutation.mutate(!config?.partnersPageLocked)}
                className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 ${
                  config?.partnersPageLocked ? "bg-primary-600" : "bg-navy-300 dark:bg-white/20"
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 rounded-full bg-white shadow-sm transition-transform duration-200 ${
                    config?.partnersPageLocked ? "translate-x-6" : "translate-x-1"
                  }`}
                />
              </button>
              <span className="text-sm text-navy-700 dark:text-[var(--color-text-secondary)]">
                {config?.partnersPageLocked ? "Locked" : "Unlocked"}
              </span>
            </div>
            {lockMutation.error && <div className="alert-danger">{lockMutation.error.message}</div>}
          </CardBody>
        </Card>
      )}

      <Card>
        <CardBody className="space-y-4">
          <h3 className="text-base font-semibold text-navy-900 dark:text-[var(--color-text)]">
            Workflow Settings
          </h3>

          <div className="grid gap-3 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                Compliance distribution list (comma-separated)
              </label>
              <input
                type="text"
                defaultValue={(config?.complianceDistributionList ?? []).join(", ")}
                onChange={(e) => setDistributionList(e.target.value)}
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                Default due days
              </label>
              <input
                type="number"
                min={1}
                max={60}
                defaultValue={config?.defaultDueDays ?? 7}
                onChange={(e) => setDefaultDueDays(Number(e.target.value))}
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy-500 dark:text-white/60">
                Nudge interval days
              </label>
              <input
                type="number"
                min={1}
                max={30}
                defaultValue={config?.nudgeIntervalDays ?? 1}
                onChange={(e) => setNudgeIntervalDays(Number(e.target.value))}
                className="w-full rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
              />
            </div>
          </div>

          <Button onClick={handleSaveConfig} loading={updateConfig.isPending}>
            Save workflow settings
          </Button>

          {updateConfig.error && <div className="alert-danger">{updateConfig.error.message}</div>}
        </CardBody>
      </Card>

      <Card>
        <CardBody className="space-y-4">
          <h3 className="text-base font-semibold text-navy-900 dark:text-[var(--color-text)]">
            Account Manager Directory
          </h3>

          <div className="grid gap-3 md:grid-cols-4">
            <input
              type="text"
              placeholder="Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
            />
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
            />
            <input
              type="text"
              placeholder="Team"
              value={team}
              onChange={(e) => setTeam(e.target.value)}
              className="rounded-lg border border-navy-200 bg-white px-3 py-2 text-sm text-navy-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white"
            />
            <label className="flex items-center gap-2 text-sm text-navy-700 dark:text-[var(--color-text-secondary)]">
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
              />
              Active
            </label>
          </div>

          <Button onClick={handleCreateManager} loading={createManager.isPending}>
            Add account manager
          </Button>

          {createManager.error && <div className="alert-danger">{createManager.error.message}</div>}

          {isLoading ? (
            <div className="spinner" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm dark:text-[var(--color-text)]">
                <thead>
                  <tr className="border-b dark:border-[var(--color-border)]">
                    <th className="table-header">Name</th>
                    <th className="table-header">Email</th>
                    <th className="table-header">Team</th>
                    <th className="table-header">Status</th>
                    <th className="table-header">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {(managers ?? []).map((manager) => (
                    <tr
                      key={manager.id}
                      className="border-b last:border-0 dark:border-[var(--color-border)]"
                    >
                      <td className="px-4 py-3">{manager.name}</td>
                      <td className="px-4 py-3">{manager.email}</td>
                      <td className="px-4 py-3">{manager.team}</td>
                      <td className="px-4 py-3">
                        {manager.isActive ? (
                          <span className="badge-success">Active</span>
                        ) : (
                          <span className="badge-warning">Inactive</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <Button
                          variant="danger"
                          size="sm"
                          onClick={() => deleteManager.mutate(manager.id)}
                          loading={deleteManager.isPending}
                        >
                          Delete
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {deleteManager.error && <div className="alert-danger">{deleteManager.error.message}</div>}
        </CardBody>
      </Card>

      <Card>
        <CardBody className="space-y-4">
          <h3 className="text-base font-semibold text-navy-900 dark:text-[var(--color-text)]">
            Role Access Matrix
          </h3>
          <p className="text-xs text-navy-500 dark:text-white/60">
            Role capabilities are defined in code and cannot be edited here. Contact a developer to
            modify access rules.
          </p>

          <textarea
            value={currentMatrixJson}
            readOnly
            className="min-h-56 w-full cursor-not-allowed rounded-lg border border-navy-200 bg-navy-50 px-3 py-2 text-sm text-navy-900 dark:border-white/10 dark:bg-[var(--color-surface-alt)] dark:text-white/60"
          />
        </CardBody>
      </Card>
    </div>
  );
}
