interface Props {
  children: React.ReactNode;
  className?: string;
}

export function Card({ children, className = "" }: Props) {
  return <div className={`card ${className}`}>{children}</div>;
}

export function CardHeader({ children, className = "" }: Props) {
  return (
    <div
      className={`px-6 py-4 border-b border-navy-100 dark:border-[var(--color-border)] ${className}`}
    >
      {children}
    </div>
  );
}

export function CardBody({ children, className = "" }: Props) {
  return <div className={`px-6 py-4 ${className}`}>{children}</div>;
}
