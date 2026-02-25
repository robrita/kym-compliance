import { useCases } from "../../../hooks/use-cases";
import { WorkflowStatusBoard } from "../components/workflow-status-board";

export function ReKymDashboardPage() {
  const { data: cases, isLoading, error } = useCases();

  if (isLoading) return <div className="p-6">Loading cases...</div>;
  if (error) return <div className="p-6 text-red-600">Error loading cases: {error.message}</div>;

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">Re-KYM Dashboard</h1>
      <WorkflowStatusBoard cases={cases ?? []} />
    </div>
  );
}
