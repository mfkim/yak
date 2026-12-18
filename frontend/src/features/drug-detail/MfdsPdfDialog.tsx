import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { createPortal } from "react-dom";
import { Download, ExternalLink, FileText, X } from "lucide-react";
import { cn } from "@/lib/cn";

export interface MfdsPdfDocItem {
  key: string;
  label: string;
  description: string;
  viewUrl: string;
  downloadUrl: string;
  filename: string;
}

interface MfdsPdfDialogProps {
  itemName: string;
  docs: MfdsPdfDocItem[];
  initialKey: string;
  onClose: () => void;
}

export function MfdsPdfDialog({
  itemName,
  docs,
  initialKey,
  onClose,
}: MfdsPdfDialogProps) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const [activeKey, setActiveKey] = useState(initialKey);

  const activeDoc = docs.find((d) => d.key === activeKey) ?? docs[0];

  useEffect(() => {
    const previousFocus =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeButtonRef.current?.focus();

    return () => {
      document.body.style.overflow = previousOverflow;
      previousFocus?.focus();
    };
  }, []);

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
    }
  }

  if (!activeDoc) return null;

  return createPortal(
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/75 p-2 backdrop-blur-sm sm:p-5"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="mfds-pdf-dialog-title"
        onKeyDown={handleKeyDown}
        className="flex h-[90dvh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border border-line bg-white text-slate-900 shadow-2xl"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-3 sm:px-5">
          <div className="flex min-w-0 items-center gap-2">
            <FileText className="h-4 w-4 shrink-0 text-brand-600" />
            <div className="min-w-0">
              <h2
                id="mfds-pdf-dialog-title"
                className="truncate text-sm font-bold text-slate-900"
              >
                {activeDoc.label} · {itemName}
              </h2>
              <p className="text-[11px] text-slate-400">
                식품의약품안전처 의약품안전나라 공식 PDF 원문
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <a
              href={activeDoc.viewUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              <ExternalLink className="h-3.5 w-3.5 text-slate-400" />
              새 탭
            </a>
            <a
              href={activeDoc.downloadUrl}
              download={activeDoc.filename}
              className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5 text-slate-400" />
              저장
            </a>
            <button
              ref={closeButtonRef}
              type="button"
              onClick={onClose}
              aria-label="PDF 미리보기 닫기"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-line text-slate-500 transition hover:bg-slate-50 hover:text-slate-900"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {docs.length > 1 && (
          <div className="flex items-center gap-1 overflow-x-auto border-b border-line bg-slate-50/80 px-4 py-2 sm:px-5">
            {docs.map((doc) => {
              const active = doc.key === activeDoc.key;
              return (
                <button
                  key={doc.key}
                  type="button"
                  onClick={() => setActiveKey(doc.key)}
                  className={cn(
                    "shrink-0 rounded-lg px-2.5 py-1 text-xs font-semibold transition",
                    active
                      ? "bg-brand-600 text-white"
                      : "text-slate-600 hover:bg-slate-200/70",
                  )}
                >
                  {doc.label}
                </button>
              );
            })}
          </div>
        )}

        <iframe
          key={activeDoc.viewUrl}
          src={activeDoc.viewUrl}
          title={`${itemName} ${activeDoc.label}`}
          className="min-h-0 w-full flex-1 bg-slate-100"
        />
      </div>
    </div>,
    document.body,
  );
}
