import { caseStateColors } from "../theme";

interface Props {
  state: string;
}

export function StatusBadge({ state }: Props) {
  const color = caseStateColors[state] ?? "bg-navy-100 text-navy-800 dark:bg-navy-800 dark:text-navy-200";
  return (
    <span className={`badge ${color}`}>
      {state}
    </span>
  );
}
