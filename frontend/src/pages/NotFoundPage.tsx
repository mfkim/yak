import { Link } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
      <EmptyState
        title="페이지를 찾을 수 없습니다 (404)"
        description="요청하신 주소가 변경되었거나 존재하지 않습니다. 홈에서 의약품 정보를 다시 검색해 보세요."
        action={
          <Link to="/">
            <Button variant="primary" size="sm">
              홈으로 돌아가기
            </Button>
          </Link>
        }
      />
    </div>
  );
}
