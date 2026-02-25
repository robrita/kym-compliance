import type { ReKymCase, CaseState } from "../../../types";
import { caseStateColors } from "../../../theme/tokens";

interface WorkflowStatusBoardProps {
  cases: ReKymCase[];
}

export function WorkflowStatusBoard({ cases }: WorkflowStatusBoardProps) {
  const groupedByState = cases.reduce(
    (acc, c) => {
      const state = c.currentState;
      if (!acc[state]) acc[state] = [];
      acc[state].push(c);
      return acc;
    },
    {} as Record<string, ReKymCase[]>,
  );

  const states: CaseState[] = [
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
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
      {states.map((state) => {
        const stateCases = groupedByState[state] ?? [];
        return (
          <div key={state} className="border rounded-lg p-4 dark:border-[var(--color-border)] dark:bg-[var(--color-surface-card)]">
            <div className="flex items-center justify-between mb-3">
              <span
                className={`px-2 py-1 rounded text-xs font-medium ${caseStateColors[state] ?? "bg-navy-100 dark:bg-navy-800"}`}
              >
                {state}
              </span>
              <span className="text-sm font-semibold text-navy-600 dark:text-[var(--color-text-secondary)]">{stateCases.length}</span>
            </div>
            <ul className="space-y-2">
              {stateCases.slice(0, 5).map((c) => (
                <li key={c.caseId} className="text-xs text-navy-700 dark:text-[var(--color-text-secondary)] truncate">
                  {c.merchantId} — {new Date(c.dueAt).toLocaleDateString()}
                </li>
              ))}
              {stateCases.length > 5 && (
                <li className="text-xs text-navy-600 dark:text-[var(--color-text-tertiary)]">+{stateCases.length - 5} more</li>
              )}
            </ul>
          </div>
        );
      })}
    </div>
  );
}
