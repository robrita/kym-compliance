interface DocumentVersion {
  submissionId: string;
  versionNumber: number;
  fileName: string;
  completenessStatus: string;
  submittedAt: string;
}

interface DocumentVersionHistoryProps {
  versions: DocumentVersion[];
}

export function DocumentVersionHistory({ versions }: DocumentVersionHistoryProps) {
  if (versions.length === 0) {
    return <p className="text-sm text-navy-600 dark:text-[var(--color-text-secondary)]">No documents submitted yet.</p>;
  }

  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-navy-700 dark:text-[var(--color-text-secondary)]">Document Version History</h3>
      <table className="w-full text-sm border dark:border-[var(--color-border)] dark:text-[var(--color-text)]">
        <thead>
          <tr>
            <th className="table-header">Version</th>
            <th className="table-header">File</th>
            <th className="table-header">Status</th>
            <th className="table-header">Submitted</th>
          </tr>
        </thead>
        <tbody>
          {versions.map((v) => (
            <tr key={v.submissionId} className="border-t dark:border-[var(--color-border)]">
              <td className="px-3 py-2">v{v.versionNumber}</td>
              <td className="px-3 py-2 truncate max-w-[200px]">{v.fileName}</td>
              <td className="px-3 py-2">
                <span
                  className={`px-2 py-0.5 rounded text-xs ${
                    v.completenessStatus === "complete"
                      ? "bg-green-100 text-green-800"
                      : v.completenessStatus === "invalid"
                        ? "bg-red-100 text-red-800"
                        : "bg-yellow-100 text-yellow-800"
                  }`}
                >
                  {v.completenessStatus}
                </span>
              </td>
              <td className="px-3 py-2">{new Date(v.submittedAt).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
