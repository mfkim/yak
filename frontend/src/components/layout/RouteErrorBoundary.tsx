import { Component, type ErrorInfo, type ReactNode } from "react";
import { AlertTriangle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/Button";

interface RouteErrorBoundaryProps {
  resetKey: string;
  children: ReactNode;
}

interface RouteErrorBoundaryState {
  error: Error | null;
}

export class RouteErrorBoundary extends Component<
  RouteErrorBoundaryProps,
  RouteErrorBoundaryState
> {
  state: RouteErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): RouteErrorBoundaryState {
    return { error };
  }

  componentDidUpdate(prevProps: RouteErrorBoundaryProps) {
    if (prevProps.resetKey !== this.props.resetKey && this.state.error) {
      this.setState({ error: null });
    }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("[RouteErrorBoundary]", error, info.componentStack);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="mx-auto max-w-2xl px-4 py-12">
          <div className="rounded-2xl border border-rose-300/70 bg-rose-500/8 p-6 text-xs">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-500" />
              <div className="min-w-0 flex-1 space-y-2">
                <h2 className="text-base font-extrabold text-slate-900">
                  화면 모듈을 불러오는 중 오류가 발생했습니다
                </h2>
                <p className="leading-relaxed text-slate-600">
                  개발 서버 업데이트 직후 이전 스크립트 캐시가 남아 있을 때 발생할 수 있습니다. 페이지를 새로고침하면 정상 반영됩니다.
                </p>
                <p className="break-all rounded-lg bg-slate-900/5 px-3 py-2 font-mono text-[11px] text-rose-600">
                  {this.state.error.message}
                </p>
                <div className="pt-1">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => window.location.reload()}
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    페이지 새로고침
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
