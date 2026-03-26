import React from "react";
import { captureClientError } from "../services/telemetry-client";

type GlobalErrorBoundaryProps = {
  children: React.ReactNode;
};

type GlobalErrorBoundaryState = {
  hasError: boolean;
};

export class GlobalErrorBoundary extends React.Component<
  GlobalErrorBoundaryProps,
  GlobalErrorBoundaryState
> {
  override state: GlobalErrorBoundaryState = {
    hasError: false,
  };

  static getDerivedStateFromError(): GlobalErrorBoundaryState {
    return { hasError: true };
  }

  override componentDidCatch(error: Error, info: React.ErrorInfo): void {
    captureClientError({
      kind: "runtime",
      message: error.message,
      stack: error.stack,
      component: "GlobalErrorBoundary",
      metadata: {
        componentStack: info.componentStack,
      },
    });
  }

  override render(): React.ReactNode {
    if (this.state.hasError) {
      return (
        <div className="page-container py-8">
          <div className="alert-danger">
            Something went wrong. The incident has been captured for investigation.
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
