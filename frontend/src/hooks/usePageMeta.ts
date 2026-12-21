import { useEffect } from "react";

interface PageMetaOptions {
  title: string;
  description?: string;
  canonicalPath?: string;
}

function upsertMeta(
  attr: "name" | "property",
  key: string,
  content: string,
): void {
  let el = document.querySelector<HTMLMetaElement>(`meta[${attr}="${key}"]`);
  if (!el) {
    el = document.createElement("meta");
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.content = content;
}

function upsertCanonical(href: string): void {
  let link = document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (!link) {
    link = document.createElement("link");
    link.rel = "canonical";
    document.head.appendChild(link);
  }
  link.href = href;
}

/**
 * SPA 라우트 전환 시 <title>, description, Open Graph, canonical을 동적으로 동기화.
 */
export function usePageMeta({
  title,
  description,
  canonicalPath,
}: PageMetaOptions): void {
  useEffect(() => {
    document.title = title;
    upsertMeta("property", "og:title", title);
    upsertMeta("name", "twitter:title", title);

    if (description) {
      upsertMeta("name", "description", description);
      upsertMeta("property", "og:description", description);
      upsertMeta("name", "twitter:description", description);
    }

    const path = canonicalPath ?? window.location.pathname;
    const url = `${window.location.origin}${path}`;
    upsertMeta("property", "og:url", url);
    upsertCanonical(url);
  }, [title, description, canonicalPath]);
}
