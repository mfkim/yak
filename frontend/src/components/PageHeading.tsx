import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";

interface PageHeadingProps {
  icon: LucideIcon;
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}

export function PageHeading({ icon: Icon, eyebrow, title, description, action }: PageHeadingProps) {
  return (
    <div className="page-heading">
      <div className="page-heading-copy">
        <span className="page-heading-icon">
          <Icon aria-hidden="true" />
        </span>
        <div>
          <p className="page-eyebrow">{eyebrow}</p>
          <h1 className="page-title">{title}</h1>
          <p className="page-description">{description}</p>
        </div>
      </div>
      {action && <div className="page-heading-action">{action}</div>}
    </div>
  );
}
