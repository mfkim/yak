import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { createPortal } from "react-dom";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  ImageUp,
  Loader2,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import {
  createNativeBarcodeDetector,
  detectBarcodeFromCanvas,
} from "@/lib/barcodeDecoder";

export interface CameraScanOutcome {
  ok: boolean;
  message: string;
}

interface CameraBarcodeDialogProps {
  maxItems: number;
  currentCount: number;
  onDetectedCode: (rawCode: string) => Promise<CameraScanOutcome>;
  onClose: () => void;
}

export function CameraBarcodeDialog({
  maxItems,
  currentCount,
  onDetectedCode,
  onClose,
}: CameraBarcodeDialogProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const countRef = useRef(currentCount);
  const handlerRef = useRef(onDetectedCode);

  const [cameraState, setCameraState] = useState<
    "starting" | "active" | "unavailable"
  >("starting");
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [continuous, setContinuous] = useState(true);
  const [processingPhoto, setProcessingPhoto] = useState(false);
  const [scanToast, setScanToast] = useState<{
    ok: boolean;
    message: string;
  } | null>(null);

  useEffect(() => {
    countRef.current = currentCount;
    handlerRef.current = onDetectedCode;
  });

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onClose();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  useEffect(() => {
    let cancelled = false;
    let stream: MediaStream | null = null;
    let timerId: number | null = null;
    let busy = false;
    const recentHits = new Map<string, number>();

    async function startCamera() {
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraState("unavailable");
        setCameraError(
          "현재 브라우저 환경(비보안 HTTP 등)에서는 실시간 카메라 접근이 제한됩니다. 아래 '바코드 사진 선택'으로 스캔할 수 있습니다.",
        );
        return;
      }

      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: "environment" },
            width: { ideal: 1280 },
            height: { ideal: 720 },
          },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }

        const video = videoRef.current;
        if (video) {
          video.srcObject = stream;
          await video.play();
        }
        setCameraState("active");

        const detector = await createNativeBarcodeDetector();
        const canvas = document.createElement("canvas");
        const ctx = canvas.getContext("2d", { willReadFrequently: true });

        const tick = async () => {
          if (cancelled) return;
          const v = videoRef.current;
          if (
            !busy &&
            ctx &&
            v &&
            v.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
            v.videoWidth > 0 &&
            countRef.current < maxItems
          ) {
            busy = true;
            try {
              const targetW = Math.min(960, v.videoWidth);
              const scale = targetW / v.videoWidth;
              const targetH = Math.max(80, Math.floor(v.videoHeight * scale));
              if (canvas.width !== targetW || canvas.height !== targetH) {
                canvas.width = targetW;
                canvas.height = targetH;
              }
              ctx.drawImage(v, 0, 0, targetW, targetH);
              const hit = await detectBarcodeFromCanvas(canvas, ctx, detector);
              if (hit && !cancelled) {
                const now = Date.now();
                const prevAt = recentHits.get(hit.rawValue) ?? 0;
                if (now - prevAt > 2200) {
                  recentHits.set(hit.rawValue, now);
                  navigator.vibrate?.(35);
                  const res = await handlerRef.current(hit.rawValue);
                  if (!cancelled) {
                    setScanToast(res);
                  }
                }
              }
            } finally {
              busy = false;
            }
          }
          if (!cancelled) {
            timerId = window.setTimeout(() => void tick(), 180);
          }
        };

        timerId = window.setTimeout(() => void tick(), 250);
      } catch {
        if (!cancelled) {
          setCameraState("unavailable");
          setCameraError(
            "카메라 권한이 거부되었거나 연결된 카메라가 없습니다. 아래 '바코드 사진으로 인식'을 이용해 보세요.",
          );
        }
      }
    }

    void startCamera();

    return () => {
      cancelled = true;
      if (timerId !== null) window.clearTimeout(timerId);
      if (stream) {
        stream.getTracks().forEach((t) => t.stop());
      }
    };
  }, [maxItems]);

  async function handlePhotoUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;

    setProcessingPhoto(true);
    setScanToast(null);
    try {
      const bitmap = await createImageBitmap(file);
      const detector = await createNativeBarcodeDetector();
      const canvas = document.createElement("canvas");
      const maxDim = 1280;
      const ratio = Math.min(1, maxDim / Math.max(bitmap.width, bitmap.height));
      canvas.width = Math.max(120, Math.floor(bitmap.width * ratio));
      canvas.height = Math.max(80, Math.floor(bitmap.height * ratio));
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (!ctx) {
        setScanToast({ ok: false, message: "이미지 캔버스를 초기화할 수 없습니다." });
        return;
      }
      ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      bitmap.close();

      const hit = await detectBarcodeFromCanvas(canvas, ctx, detector);
      if (!hit) {
        setScanToast({
          ok: false,
          message:
            "사진에서 바코드를 찾지 못했습니다. 바코드가 수평으로 선명하게 보이도록 다시 촬영해 주세요.",
        });
        return;
      }

      const res = await onDetectedCode(hit.rawValue);
      setScanToast(res);
      if (res.ok && !continuous) {
        window.setTimeout(onClose, 450);
      }
    } catch {
      setScanToast({
        ok: false,
        message: "이미지 파일을 읽는 중 오류가 발생했습니다.",
      });
    } finally {
      setProcessingPhoto(false);
    }
  }

  const isFull = currentCount >= maxItems;

  return createPortal(
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/75 p-3 backdrop-blur-xs sm:p-6"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="camera-barcode-title"
        className="w-full max-w-lg overflow-hidden rounded-3xl bg-white text-slate-900 shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2">
            <Camera className="h-4 w-4 text-brand-600" />
            <h2 id="camera-barcode-title" className="text-sm font-extrabold">
              카메라 바코드 스캔{" "}
              <span className="font-semibold text-brand-600">
                ({currentCount}/{maxItems})
              </span>
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="카메라 스캔 닫기"
            className="flex h-8 w-8 items-center justify-center rounded-full text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-5">
          <div className="relative aspect-[16/10] w-full overflow-hidden rounded-2xl bg-slate-900">
            <video
              ref={videoRef}
              playsInline
              muted
              className="h-full w-full object-cover"
            />

            {cameraState === "active" && !isFull && (
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                <div className="h-28 w-3/4 rounded-2xl border-2 border-brand-400/90 shadow-[0_0_0_9999px_rgba(15,23,42,0.38)]">
                  <div className="mt-13 h-0.5 w-full bg-rose-400/85" />
                </div>
                <p className="mt-2.5 rounded-full bg-slate-950/70 px-3 py-1 text-[11px] font-medium text-white">
                  약통·포장 박스의 13자리 표준바코드 또는 GS1 바코드를 사각형 안에 맞춰 주세요
                </p>
              </div>
            )}

            {cameraState === "starting" && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 text-xs text-slate-300">
                <Loader2 className="h-6 w-6 animate-spin text-brand-400" />
                <span>카메라를 시작하는 중...</span>
              </div>
            )}

            {cameraState === "unavailable" && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 px-6 text-center text-xs text-slate-300">
                <AlertTriangle className="h-6 w-6 text-amber-400" />
                <p className="leading-relaxed">{cameraError}</p>
              </div>
            )}

            {isFull && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-slate-950/75 px-6 text-center text-xs text-white">
                <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                <p className="font-bold">
                  최대 {maxItems}개 품목이 모두 담겼습니다.
                </p>
              </div>
            )}
          </div>

          {scanToast && (
            <div
              role="status"
              className={`mt-3 flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-xs font-semibold ${
                scanToast.ok
                  ? "bg-emerald-50 text-emerald-800"
                  : "bg-amber-50 text-amber-900"
              }`}
            >
              {scanToast.ok ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
              ) : (
                <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
              )}
              <span>{scanToast.message}</span>
            </div>
          )}

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600">
              <input
                type="checkbox"
                checked={continuous}
                onChange={(e) => setContinuous(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
              />
              연속 스캔 유지
            </label>

            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                capture="environment"
                onChange={(e) => void handlePhotoUpload(e)}
                className="hidden"
              />
              <Button
                variant="secondary"
                size="sm"
                disabled={processingPhoto || isFull}
                onClick={() => fileInputRef.current?.click()}
              >
                {processingPhoto ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <ImageUp className="h-3.5 w-3.5" />
                )}
                바코드 사진으로 인식
              </Button>
              <Button variant="primary" size="sm" onClick={onClose}>
                완료
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
}
