import type { CaseState, ReKymCase } from "../types";
import { caseStateColors } from "../theme/tokens";
import { Card, CardBody, StatusBadge } from "../components";

/** Static demo data so the dashboard renders content even without a backend. */
const demoCases: ReKymCase[] = [
  {
    caseId: "CASE-001",
    merchantId: "MCH-1001",
    currentState: "Due",
    triggerType: "schedule",
    ownerUserId: "maker-01",
    dueAt: "2026-03-01T00:00:00Z",
    priority: "normal",
    createdAt: "2026-02-15T08:00:00Z",
  },
  {
    caseId: "CASE-002",
    merchantId: "MCH-1002",
    currentState: "UnderMakerReview",
    triggerType: "data_change",
    ownerUserId: "maker-02",
    dueAt: "2026-02-28T00:00:00Z",
    priority: "elevated",
    createdAt: "2026-02-10T10:30:00Z",
  },
  {
    caseId: "CASE-003",
    merchantId: "MCH-1003",
    currentState: "PendingCheckerReview",
    triggerType: "schedule",
    ownerUserId: "maker-01",
    dueAt: "2026-03-05T00:00:00Z",
    priority: "normal",
    createdAt: "2026-02-12T09:00:00Z",
  },
  {
    caseId: "CASE-004",
    merchantId: "MCH-1004",
    currentState: "Approved",
    triggerType: "schedule",
    ownerUserId: "maker-03",
    dueAt: "2026-02-20T00:00:00Z",
    priority: "normal",
    createdAt: "2026-02-01T07:00:00Z",
  },
  {
    caseId: "CASE-005",
    merchantId: "MCH-1005",
    currentState: "Completed",
    triggerType: "data_change",
    ownerUserId: "maker-02",
    dueAt: "2026-02-18T00:00:00Z",
    priority: "critical",
    createdAt: "2026-01-28T11:00:00Z",
    completedAt: "2026-02-17T14:00:00Z",
  },
  {
    caseId: "CASE-006",
    merchantId: "MCH-1006",
    currentState: "NeedsCorrection",
    triggerType: "schedule",
    ownerUserId: "maker-01",
    dueAt: "2026-03-10T00:00:00Z",
    priority: "elevated",
    createdAt: "2026-02-14T08:30:00Z",
  },
  {
    caseId: "CASE-007",
    merchantId: "MCH-1007",
    currentState: "Exception",
    triggerType: "data_change",
    ownerUserId: "maker-03",
    dueAt: "2026-02-25T00:00:00Z",
    priority: "critical",
    createdAt: "2026-02-05T13:00:00Z",
  },
  {
    caseId: "CASE-008",
    merchantId: "MCH-1008",
    currentState: "AwaitingSubmission",
    triggerType: "schedule",
    ownerUserId: "maker-02",
    dueAt: "2026-03-08T00:00:00Z",
    priority: "normal",
    createdAt: "2026-02-16T07:30:00Z",
  },
];

const priorityBadge: Record<string, string> = {
  normal: "bg-navy-100 text-navy-700 dark:bg-navy-800 dark:text-navy-300",
  elevated: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-200",
  critical: "bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200",
};

interface StatCardProps {
  label: string;
  value: number;
  color: string;
}

function StatCard({ label, value, color }: StatCardProps) {
  return (
    <Card className={`border-l-4 ${color}`}>
      <CardBody>
        <p className="text-sm font-medium text-navy-600 dark:text-[var(--color-text-secondary)]">{label}</p>
        <p className="text-2xl font-bold text-navy-900 dark:text-[var(--color-text)]">{value}</p>
      </CardBody>
    </Card>
  );
}

export function DashboardPage() {
  const cases = demoCases;

  const countByState = (states: CaseState[]) =>
    cases.filter((c) => states.includes(c.currentState)).length;

  const stats = [
    {
      label: "Total Active",
      value: countByState([
        "Due",
        "Notified",
        "AwaitingSubmission",
        "UnderMakerReview",
        "PendingCheckerReview",
        "NeedsCorrection",
      ]),
      color: "border-primary-500",
    },
    {
      label: "Pending Review",
      value: countByState(["UnderMakerReview", "PendingCheckerReview"]),
      color: "border-purple-500",
    },
    {
      label: "Completed",
      value: countByState(["Completed", "Approved"]),
      color: "border-green-500",
    },
    {
      label: "Exceptions",
      value: countByState(["Exception"]),
      color: "border-red-500",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Page heading */}
      <div>
        <h2 className="page-title">Dashboard</h2>
        <p className="page-subtitle">Overview of Re-KYM compliance cases</p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s) => (
          <StatCard key={s.label} {...s} />
        ))}
      </div>

      {/* Workflow status summary */}
      <Card>
        <CardBody>
          <h3 className="mb-4 text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">Cases by State</h3>
          <div className="flex flex-wrap gap-3">
            {(
              [
                "Due",
                "Notified",
                "AwaitingSubmission",
                "UnderMakerReview",
                "PendingCheckerReview",
                "NeedsCorrection",
                "Approved",
                "Rejected",
                "Completed",
                "Exception",
              ] as CaseState[]
            ).map((state) => {
              const count = cases.filter((c) => c.currentState === state).length;
              return (
                <span
                  key={state}
                  className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${caseStateColors[state]}`}
                >
                  {state}
                  <span className="font-bold">{count}</span>
                </span>
              );
            })}
          </div>
        </CardBody>
      </Card>

      {/* Recent cases table */}
      <Card>
        <CardBody>
          <h3 className="mb-4 text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">Recent Cases</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm dark:text-[var(--color-text)]">
              <thead>
                <tr className="border-b dark:border-[var(--color-border)]">
                  <th className="table-header">Case ID</th>
                  <th className="table-header">Merchant</th>
                  <th className="table-header">State</th>
                  <th className="table-header">Priority</th>
                  <th className="table-header">Due Date</th>
                  <th className="table-header">Owner</th>
                </tr>
              </thead>
              <tbody>
                {cases.map((c) => (
                  <tr key={c.caseId} className="table-row-hover border-b last:border-0 dark:border-[var(--color-border)]">
                    <td className="px-4 py-3 font-medium text-primary-600 dark:text-primary-300">{c.caseId}</td>
                    <td className="px-4 py-3 text-navy-700 dark:text-[var(--color-text-secondary)]">{c.merchantId}</td>
                    <td className="px-4 py-3">
                      <StatusBadge state={c.currentState} />
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-medium ${priorityBadge[c.priority]}`}
                      >
                        {c.priority}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                      {new Date(c.dueAt).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">{c.ownerUserId}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardBody>
      </Card>
    </div>
  );
}
