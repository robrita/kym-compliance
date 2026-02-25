import { useState } from "react";
import { Button, Card, CardBody } from "../../../components";

export function DocumentSubmissionPage() {
  const [fileName, setFileName] = useState("");
  const [uploading] = useState(false);

  return (
    <div className="page-container max-w-2xl">
      <h1 className="page-title mb-6">Document Submission</h1>

      <Card>
        <CardBody className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-navy-700 dark:text-[var(--color-text-secondary)] mb-1">File Name</label>
            <input
              type="text"
              value={fileName}
              onChange={(e) => setFileName(e.target.value)}
              className="w-full border rounded px-3 py-2 text-sm"
              placeholder="Enter document file name"
            />
          </div>

          <Button disabled={!fileName || uploading}>
            {uploading ? "Generating link..." : "Generate Upload Link"}
          </Button>

          <p className="helper-text">
            Click to generate a secure Google Drive upload link for your Re-KYM documents.
          </p>
        </CardBody>
      </Card>
    </div>
  );
}
