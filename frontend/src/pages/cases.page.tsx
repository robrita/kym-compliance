import { useCases } from "../hooks/use-cases";
import { WorkflowStatusBoard } from "../features/admin-dashboard/components/workflow-status-board";

export function CasesPage() {
  const { data: cases, isLoading, error } = useCases();

  if (isLoading) return <div className="flex items-center justify-center p-12"><div className="spinner" /></div>;
  if (error) return <div className="alert-danger">Error loading cases: {error.message}</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="page-title">All Cases</h2>
        <p className="page-subtitle">Workflow status board grouped by state</p>
      </div>
      <WorkflowStatusBoard cases={cases ?? []} />
    </div>
  );
}
