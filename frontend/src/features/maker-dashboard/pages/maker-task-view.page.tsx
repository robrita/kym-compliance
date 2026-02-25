import { useState } from "react";
import { useCase } from "../../../hooks/use-cases";
import { useSubmitMakerReview } from "../../../hooks/use-reviews";
import { Button, Card, CardBody } from "../../../components";

export function MakerTaskViewPage() {
  const caseId = ""; // Would come from route params
  const { data: caseData, isLoading } = useCase(caseId || undefined);
  const submitReview = useSubmitMakerReview(caseId);

  const [riskTags, setRiskTags] = useState("");
  const [remarks, setRemarks] = useState("");

  if (isLoading) return <div className="page-container"><div className="spinner" /></div>;

  const handleSubmit = () => {
    submitReview.mutate({
      riskTags: riskTags
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean),
      remarks,
    });
  };

  return (
    <div className="page-container max-w-2xl">
      <h1 className="page-title mb-6">Maker Review</h1>

      {caseData && (
        <Card className="mb-6">
          <CardBody>
            <p className="text-sm text-navy-600 dark:text-[var(--color-text-secondary)]">
              Case: {caseData.caseId} | State: {caseData.currentState}
            </p>
          </CardBody>
        </Card>
      )}

      <Card>
        <CardBody className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-navy-700 dark:text-[var(--color-text-secondary)] mb-1">Risk Tags</label>
            <input
              type="text"
              value={riskTags}
              onChange={(e) => setRiskTags(e.target.value)}
              className="w-full border rounded px-3 py-2 text-sm"
              placeholder="high_risk, incomplete_docs (comma-separated)"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-navy-700 dark:text-[var(--color-text-secondary)] mb-1">Remarks</label>
            <textarea
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              className="w-full border rounded px-3 py-2 text-sm"
              rows={4}
              placeholder="Enter review remarks..."
            />
          </div>
          <Button
            onClick={handleSubmit}
            disabled={!remarks || submitReview.isPending}
            loading={submitReview.isPending}
          >
            Submit for Checker Review
          </Button>
        </CardBody>
      </Card>
    </div>
  );
}
