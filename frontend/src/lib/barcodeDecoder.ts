export interface DetectedBarcodeResult {
  rawValue: string;
  format: string;
}

interface NativeDetectedBarcode {
  rawValue?: string;
  format?: string;
}

interface NativeBarcodeDetector {
  detect(source: ImageBitmapSource): Promise<NativeDetectedBarcode[]>;
}

interface NativeBarcodeDetectorConstructor {
  new (options?: { formats?: string[] }): NativeBarcodeDetector;
  getSupportedFormats?: () => Promise<string[]>;
}

const TARGET_FORMATS = [
  "ean_13",
  "code_128",
  "data_matrix",
  "ean_8",
  "upc_a",
  "qr_code",
];

// EAN-13 L-코드 4구간 폭(W, B, W, B / 합계 7모듈). R-코드는 동일 폭(B, W, B, W), G-코드는 역순 폭.
const L_PATTERNS: ReadonlyArray<readonly [number, number, number, number]> = [
  [3, 2, 1, 1], // 0
  [2, 2, 2, 1], // 1
  [2, 1, 2, 2], // 2
  [1, 4, 1, 1], // 3
  [1, 1, 3, 2], // 4
  [1, 2, 3, 1], // 5
  [1, 1, 1, 4], // 6
  [1, 3, 1, 2], // 7
  [1, 2, 1, 3], // 8
  [3, 1, 1, 2], // 9
];

const G_PATTERNS: ReadonlyArray<readonly [number, number, number, number]> =
  L_PATTERNS.map((p) => [p[3], p[2], p[1], p[0]] as const);

const PARITY_TO_FIRST_DIGIT: Record<string, number> = {
  LLLLLL: 0,
  LLGLGG: 1,
  LLGGLG: 2,
  LLGGGL: 3,
  LGLLGG: 4,
  LGGLLG: 5,
  LGGGLL: 6,
  LGLGLG: 7,
  LGLGGL: 8,
  LGGLGL: 9,
};

export function isValidEan13(code: string): boolean {
  if (!/^\d{13}$/.test(code)) return false;
  let sum = 0;
  for (let i = 0; i < 12; i++) {
    sum += Number(code[i]) * (i % 2 === 0 ? 1 : 3);
  }
  const check = (10 - (sum % 10)) % 10;
  return check === Number(code[12]);
}

function matchDigitPattern(
  r0: number,
  r1: number,
  r2: number,
  r3: number,
  table: ReadonlyArray<readonly [number, number, number, number]>,
): { digit: number; error: number } {
  const sum = r0 + r1 + r2 + r3;
  if (sum <= 0) return { digit: -1, error: 999 };
  const scale = 7 / sum;
  const n0 = r0 * scale;
  const n1 = r1 * scale;
  const n2 = r2 * scale;
  const n3 = r3 * scale;

  let bestDigit = -1;
  let bestErr = 999;
  for (let d = 0; d < 10; d++) {
    const p = table[d];
    const err =
      Math.abs(n0 - p[0]) +
      Math.abs(n1 - p[1]) +
      Math.abs(n2 - p[2]) +
      Math.abs(n3 - p[3]);
    if (err < bestErr) {
      bestErr = err;
      bestDigit = d;
    }
  }
  return { digit: bestDigit, error: bestErr };
}

function decodeEan13FromLuminanceLine(lum: Uint8Array): string | null {
  const width = lum.length;
  if (width < 110) return null;

  const pref = new Int32Array(width + 1);
  for (let i = 0; i < width; i++) {
    pref[i + 1] = pref[i] + lum[i];
  }

  const rad = Math.max(12, Math.floor(width / 24));
  const runs: number[] = [];
  let firstIsBlack = false;
  let prevBlack = false;
  let runLen = 0;

  for (let x = 0; x < width; x++) {
    const lo = Math.max(0, x - rad);
    const hi = Math.min(width, x + rad + 1);
    const localMean = (pref[hi] - pref[lo]) / (hi - lo);
    const isBlack = lum[x] < localMean * 0.93;
    if (x === 0) {
      firstIsBlack = isBlack;
      prevBlack = isBlack;
      runLen = 1;
    } else if (isBlack === prevBlack) {
      runLen += 1;
    } else {
      runs.push(runLen);
      prevBlack = isBlack;
      runLen = 1;
    }
  }
  if (runLen > 0) runs.push(runLen);

  // EAN-13은 시작가드(3) + 좌6자리(24) + 중앙가드(5) + 우6자리(24) + 끝가드(3) = 59개 교차 런
  for (let s = firstIsBlack ? 0 : 1; s + 58 < runs.length; s += 2) {
    let totalPx = 0;
    for (let k = s; k <= s + 58; k++) totalPx += runs[k];
    if (totalPx < 95) continue;

    const mod = totalPx / 95;
    const minGuard = mod * 0.35;
    const maxGuard = mod * 1.95;

    if (
      runs[s] < minGuard ||
      runs[s] > maxGuard ||
      runs[s + 1] < minGuard ||
      runs[s + 1] > maxGuard ||
      runs[s + 2] < minGuard ||
      runs[s + 2] > maxGuard ||
      runs[s + 27] < minGuard ||
      runs[s + 27] > maxGuard ||
      runs[s + 28] < minGuard ||
      runs[s + 28] > maxGuard ||
      runs[s + 29] < minGuard ||
      runs[s + 29] > maxGuard ||
      runs[s + 30] < minGuard ||
      runs[s + 30] > maxGuard ||
      runs[s + 31] < minGuard ||
      runs[s + 31] > maxGuard ||
      runs[s + 56] < minGuard ||
      runs[s + 56] > maxGuard ||
      runs[s + 57] < minGuard ||
      runs[s + 57] > maxGuard ||
      runs[s + 58] < minGuard ||
      runs[s + 58] > maxGuard
    ) {
      continue;
    }

    let parity = "";
    let leftDigits = "";
    let valid = true;

    for (let i = 0; i < 6; i++) {
      const o = s + 3 + i * 4;
      const dSum = runs[o] + runs[o + 1] + runs[o + 2] + runs[o + 3];
      if (dSum < mod * 4.2 || dSum > mod * 9.8) {
        valid = false;
        break;
      }
      const mL = matchDigitPattern(
        runs[o],
        runs[o + 1],
        runs[o + 2],
        runs[o + 3],
        L_PATTERNS,
      );
      const mG = matchDigitPattern(
        runs[o],
        runs[o + 1],
        runs[o + 2],
        runs[o + 3],
        G_PATTERNS,
      );
      if (Math.min(mL.error, mG.error) > 1.85) {
        valid = false;
        break;
      }
      if (mL.error <= mG.error) {
        parity += "L";
        leftDigits += String(mL.digit);
      } else {
        parity += "G";
        leftDigits += String(mG.digit);
      }
    }
    if (!valid) continue;

    const firstDigit = PARITY_TO_FIRST_DIGIT[parity];
    if (firstDigit === undefined) continue;

    let rightDigits = "";
    for (let i = 0; i < 6; i++) {
      const o = s + 32 + i * 4;
      const dSum = runs[o] + runs[o + 1] + runs[o + 2] + runs[o + 3];
      if (dSum < mod * 4.2 || dSum > mod * 9.8) {
        valid = false;
        break;
      }
      const mR = matchDigitPattern(
        runs[o],
        runs[o + 1],
        runs[o + 2],
        runs[o + 3],
        L_PATTERNS,
      );
      if (mR.error > 1.85) {
        valid = false;
        break;
      }
      rightDigits += String(mR.digit);
    }
    if (!valid) continue;

    const candidate = `${firstDigit}${leftDigits}${rightDigits}`;
    if (isValidEan13(candidate)) {
      return candidate;
    }
  }
  return null;
}

export function decodeEan13FromImageData(imageData: ImageData): string | null {
  const { width, height, data } = imageData;
  if (width < 110 || height < 20) return null;

  const yRatios = [0.5, 0.44, 0.56, 0.38, 0.62, 0.32, 0.68, 0.26, 0.74];
  const votes = new Map<string, number>();
  const forward = new Uint8Array(width);
  const reverse = new Uint8Array(width);

  for (const ratio of yRatios) {
    const y = Math.min(height - 1, Math.max(0, Math.floor(height * ratio)));
    const rowOffset = y * width * 4;
    for (let x = 0; x < width; x++) {
      const idx = rowOffset + x * 4;
      const lum =
        (data[idx] * 77 + data[idx + 1] * 150 + data[idx + 2] * 29) >> 8;
      forward[x] = lum;
      reverse[width - 1 - x] = lum;
    }

    const hitFwd = decodeEan13FromLuminanceLine(forward);
    if (hitFwd) {
      const cnt = (votes.get(hitFwd) ?? 0) + 1;
      if (cnt >= 2) return hitFwd;
      votes.set(hitFwd, cnt);
    }

    const hitRev = decodeEan13FromLuminanceLine(reverse);
    if (hitRev) {
      const cnt = (votes.get(hitRev) ?? 0) + 1;
      if (cnt >= 2) return hitRev;
      votes.set(hitRev, cnt);
    }
  }
  return null;
}

export async function createNativeBarcodeDetector(): Promise<NativeBarcodeDetector | null> {
  const ctor = (
    window as Window & { BarcodeDetector?: NativeBarcodeDetectorConstructor }
  ).BarcodeDetector;
  if (!ctor) return null;

  try {
    if (typeof ctor.getSupportedFormats === "function") {
      const supported = await ctor.getSupportedFormats();
      const usable = TARGET_FORMATS.filter((f) => supported.includes(f));
      if (usable.length === 0) return null;
      return new ctor({ formats: usable });
    }
    return new ctor({ formats: TARGET_FORMATS });
  } catch {
    return null;
  }
}

export async function detectBarcodeFromCanvas(
  canvas: HTMLCanvasElement,
  ctx: CanvasRenderingContext2D,
  nativeDetector: NativeBarcodeDetector | null,
): Promise<DetectedBarcodeResult | null> {
  if (nativeDetector) {
    try {
      const hits = await nativeDetector.detect(canvas);
      const validHit = hits.find((h) => Boolean(h.rawValue?.trim()));
      if (validHit?.rawValue) {
        return {
          rawValue: validHit.rawValue.trim(),
          format: validHit.format ?? "barcode",
        };
      }
    } catch {
      // 브라우저 내장 엔진 미지원 환경에서는 캔버스 스캔라인 디코더로 즉시 폴백
    }
  }

  const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const ean13 = decodeEan13FromImageData(imageData);
  if (ean13) {
    return { rawValue: ean13, format: "ean_13" };
  }
  return null;
}
