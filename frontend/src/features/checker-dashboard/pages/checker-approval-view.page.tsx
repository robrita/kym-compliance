import { useState } from "react";
import { useCase } from "../../../hooks/use-cases";
import { useSubmitCheckerDecision } from "../../../hooks/use-reviews";
import { Button, Card, CardBody } from "../../../components";

type Decision = "approve" | "reject" | "reject_terminal";

export function CheckerApprovalViewPage() {
  const caseId = ""; // Would come from route params
  const { data: caseData, isLoading } = useCase(caseId || undefined);
  const submitDecision = useSubmitCheckerDecision(caseId);

  const [decision, setDecision] = useState<Decision>("approve");
  const [reason, setReason] = useState("");

  if (isLoading) return <div className="page-container"><div className="spinner" /></div>;

  const handleSubmit = () => {
    submitDecision.mutate({ decision, reason });
  };

  return (
    <div className="page-container max-w-2xl">
      <h1 className="page-title mb-6">Checker Decision</h1>

      {caseData && (
        <Card className="mb-6">
          <CardBody>
            <p className="text-sm text-navy-600 dark:text-[var(--color-text-secondary)]">Case: {caseData.caseId}</p>
            {caseData.latestReview && (
              <div className="mt-2 text-sm dark:text-[var(--color-text-secondary)]">
                <p>Maker: {caseData.latestReview.makerUserId}</p>
                <p>Risk Tags: {caseData.latestReview.riskTags.join(", ")}</p>
                <p>Remarks: {caseData.latestReview.remarksSummary}</p>
              </div>
            )}
          </CardBody>
        </Card>
      )}

      <Card>
        <CardBody className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-navy-700 dark:text-[var(--color-text-secondary)] mb-1">Decision</label>
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value as Decision)}
              className="w-full border rounded px-3 py-2 text-sm"
            >
              <option value="approve">Approve</option>
              <option value="reject">Reject (Request Correction)</option>
              <option value="reject_terminal">Reject (Terminal - Permanent)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-navy-700 dark:text-[var(--color-text-secondary)] mb-1">Reason</label>
            <textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full border rounded px-3 py-2 text-sm"
              rows={4}
              placeholder="Enter decision reason..."
            />
          </div>
          <Button
            onClick={handleSubmit}
            disabled={!reason || submitDecision.isPending}
            loading={submitDecision.isPending}
          >
            Submit Decision
          </Button>

          {submitDecision.isError && (
            <p className="alert-danger">Error: {submitDecision.error.message}</p>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
