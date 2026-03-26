import type { AuditEvent } from "../../../types";
import { actionColors } from "../../../theme/tokens";
import { Card, CardBody } from "../../../components";

interface Props {
  events: AuditEvent[];
}

function getActionColor(action: string): string {
  for (const [key, color] of Object.entries(actionColors)) {
    if (action.startsWith(key)) return color;
  }
  return "bg-navy-100 text-navy-800 dark:bg-navy-800 dark:text-navy-200";
}

export function WorkflowHistoryTimeline({ events }: Props) {
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold dark:text-[var(--color-text)]">
        Activity History ({events.length} events)
      </h2>

      <div className="relative border-l-2 border-navy-200 dark:border-[var(--color-border)] ml-4">
        {events.map((event) => (
          <div key={event.auditEventId} className="mb-4 ml-6 relative">
            <div className="absolute -left-[1.65rem] top-1 w-3 h-3 rounded-full bg-navy-600 border-2 border-white dark:bg-primary-400 dark:border-[var(--color-surface-card)]" />

            <Card>
              <CardBody>
                <div className="flex items-center justify-between mb-2">
                  <span
                    className={`text-xs px-2 py-0.5 rounded font-medium ${getActionColor(event.action)}`}
                  >
                    {event.action}
                  </span>
                  <span className="text-xs text-navy-600 dark:text-[var(--color-text-tertiary)]">
                    {new Date(event.occurredAt).toLocaleString()}
                  </span>
                </div>

                <div className="text-sm space-y-1">
                  <p>
                    <span className="text-navy-600 dark:text-[var(--color-text-tertiary)]">
                      Actor:
                    </span>{" "}
                    {event.actorId} ({event.actorType})
                  </p>

                  {event.fromState && event.toState && (
                    <p>
                      <span className="text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        Transition:
                      </span>{" "}
                      {event.fromState} → {event.toState}
                    </p>
                  )}

                  {event.reason && (
                    <p>
                      <span className="text-navy-600 dark:text-[var(--color-text-tertiary)]">
                        Reason:
                      </span>{" "}
                      {event.reason}
                    </p>
                  )}
                </div>
              </CardBody>
            </Card>
          </div>
        ))}
      </div>
    </div>
  );
}
