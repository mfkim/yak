import { Link } from "react-router-dom";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

interface PlaceholderPageProps {
  title: string;
  milestone: string;
  description: string;
}

export function PlaceholderPage({
  title,
  milestone,
  description,
}: PlaceholderPageProps) {
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <Card className="text-center py-12">
        <p className="text-xs font-semibold text-brand-600">{milestone}</p>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">{title}</h1>
        <p className="mt-2 text-sm text-slate-500">{description}</p>
        <div className="mt-6">
          <Link to="/">
            <Button variant="secondary" size="sm">
              홈으로 돌아가기
            </Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
