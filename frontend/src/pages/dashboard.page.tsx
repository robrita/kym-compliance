import { Card, CardBody } from "../components";
import { useDashboardStats, usePartners } from "../hooks/use-partners";

const trackerStatusBadge: Record<string, string> = {
  pendingCheckerReview: "badge-warning",
  returnedForMaker: "badge-danger",
  reviewed: "badge-success",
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
        <p className="text-sm font-medium text-navy-600 dark:text-[var(--color-text-secondary)]">
          {label}
        </p>
        <p className="text-2xl font-bold text-navy-900 dark:text-[var(--color-text)]">{value}</p>
      </CardBody>
    </Card>
  );
}

export function DashboardPage() {
  const { data: stats, isLoading: statsLoading } = useDashboardStats();
  const { data: partnerData, isLoading: partnersLoading } = usePartners({}, 0, 10);
  const partners = partnerData?.items ?? [];

  const isLoading = statsLoading || partnersLoading;

  const statCards = [
    { label: "Open", value: stats?.open ?? 0, color: "border-gray-400" },
    {
      label: "Awaiting Account Manager",
      value: stats?.awaitingAccountManager ?? 0,
      color: "border-yellow-500",
    },
    {
      label: "Feedback Submitted",
      value: stats?.feedbackSubmitted ?? 0,
      color: "border-primary-500",
    },
    {
      label: "Returned for Clarification",
      value: stats?.returnedForClarification ?? 0,
      color: "border-red-500",
    },
    { label: "Confirmed", value: stats?.confirmed ?? 0, color: "border-green-500" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="page-title">Dashboard</h2>
        <p className="page-subtitle">Overview of partner POC confirmation status</p>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center p-12">
          <div className="spinner" />
        </div>
      ) : (
        <>
          <div>
            <h3 className="mb-3 text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">
              POC Confirmation Status
            </h3>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {statCards.map((s) => (
                <StatCard key={s.label} {...s} />
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-3 text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">
              Tracker Status Breakdown
            </h3>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: "Open", value: stats?.trackerOpen ?? 0, color: "border-gray-400" },
                {
                  label: "Pending Checker Review",
                  value: stats?.trackerPendingReview ?? 0,
                  color: "border-yellow-500",
                },
                {
                  label: "Returned for Maker",
                  value: stats?.trackerReturnedForMaker ?? 0,
                  color: "border-red-500",
                },
                {
                  label: "Approved",
                  value: stats?.trackerApproved ?? 0,
                  color: "border-green-500",
                },
              ].map((s) => (
                <StatCard key={s.label} {...s} />
              ))}
            </div>
          </div>

          <Card>
            <CardBody>
              <h3 className="mb-4 text-lg font-semibold text-navy-900 dark:text-[var(--color-text)]">
                Recent Partners
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm dark:text-[var(--color-text)]">
                  <thead>
                    <tr className="border-b dark:border-[var(--color-border)]">
                      <th className="table-header">Name</th>
                      <th className="table-header">Business Name</th>
                      <th className="table-header">Product</th>
                      <th className="table-header">Industry</th>
                      <th className="table-header">Tracker Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {partners.slice(0, 10).map((p) => (
                      <tr
                        key={`${p.id}:${p.yearCreated}`}
                        className="table-row-hover border-b last:border-0 dark:border-[var(--color-border)]"
                      >
                        <td className="px-4 py-3 font-medium text-primary-600 dark:text-primary-300">
                          {p.name}
                        </td>
                        <td className="px-4 py-3 text-navy-700 dark:text-[var(--color-text-secondary)]">
                          {p.businessRegisteredName}
                        </td>
                        <td className="px-4 py-3">
                          <span className="rounded-full bg-primary-50 px-2 py-0.5 text-xs font-medium text-primary-700 dark:bg-primary-900/40 dark:text-primary-200">
                            {p.product}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-navy-600 dark:text-[var(--color-text-tertiary)]">
                          {p.companyIndustry}
                        </td>
                        <td className="px-4 py-3">
                          {p.trackerStatus ? (
                            <span
                              className={trackerStatusBadge[p.trackerStatus] ?? "badge-neutral"}
                            >
                              {p.trackerStatus}
                            </span>
                          ) : (
                            <span className="badge-neutral">open</span>
                          )}
                        </td>
                      </tr>
                    ))}
                    {partners.length === 0 && (
                      <tr>
                        <td
                          colSpan={5}
                          className="px-4 py-8 text-center text-navy-400 dark:text-[var(--color-text-tertiary)]"
                        >
                          No partners found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </CardBody>
          </Card>
        </>
      )}
    </div>
  );
}
