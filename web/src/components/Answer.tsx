"use client";

import { memo, useMemo } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import type { Source } from "@/lib/api";
import { closeOpenEmphasis } from "@/lib/markdown";
import remarkCitations, { type CitationOptions } from "@/lib/remarkCitations";

/**
 * The model answers in Markdown. Only the elements it needs are rendered; anything else
 * (links, images, code, tables, raw HTML) falls back to its plain text, so model output can
 * never become arbitrary DOM.
 */
const ALLOWED_ELEMENTS = [
  "p",
  "strong",
  "em",
  "ul",
  "ol",
  "li",
  "blockquote",
  "cite", // a citation that resolved to one of the sources, see remarkCitations
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
];

// `whitespace-pre-line` keeps single line breaks (a quoted verse, say) that Markdown would fold.
const paragraph = "whitespace-pre-line [&:not(:last-child)]:mb-5";

const components: Components = {
  p: ({ children }) => <p className={paragraph}>{children}</p>,
  strong: ({ children }) => <strong className="font-semibold text-ink">{children}</strong>,
  em: ({ children }) => <em className="italic">{children}</em>,
  ul: ({ children }) => <ul className="mb-5 list-disc space-y-2 pl-6 last:mb-0">{children}</ul>,
  ol: ({ children }) => <ol className="mb-5 list-decimal space-y-2 pl-6 last:mb-0">{children}</ol>,
  li: ({ children }) => <li className="pl-1">{children}</li>,
  blockquote: ({ children }) => (
    <blockquote className="mb-5 border-l border-gold-soft pl-5 last:mb-0">{children}</blockquote>
  ),
  // Headings are not part of the answer's design: keep the text on its own line, in bold.
  h1: ({ children }) => <p className="mb-5 font-semibold text-ink">{children}</p>,
  h2: ({ children }) => <p className="mb-5 font-semibold text-ink">{children}</p>,
  h3: ({ children }) => <p className="mb-5 font-semibold text-ink">{children}</p>,
  h4: ({ children }) => <p className="mb-5 font-semibold text-ink">{children}</p>,
  h5: ({ children }) => <p className="mb-5 font-semibold text-ink">{children}</p>,
  h6: ({ children }) => <p className="mb-5 font-semibold text-ink">{children}</p>,
};

/**
 * What happens to `(2.47, Shankara)` in the text:
 * - `hidden`: removed, the answer reads without them
 * - `links`: a button that opens that source (needs `sources` and `onCite`)
 * - `plain`: left exactly as the model wrote it
 */
export type CitationMode = "hidden" | "links" | "plain";

interface Props {
  text: string;
  /** True while tokens are still arriving: an unfinished `**` is closed so it never shows as asterisks. */
  streaming?: boolean;
  citations?: CitationMode;
  sources?: Source[];
  onCite?: (index: number) => void;
}

function Answer({ text, streaming = false, citations = "plain", sources, onCite }: Props) {
  const linked = citations === "links" && sources !== undefined && onCite !== undefined;

  const remarkPlugins = useMemo(() => {
    if (linked) return [[remarkCitations, { mode: "links", sources }]];
    if (citations === "hidden") return [[remarkCitations, { mode: "hidden", streaming }]];
    return [];
  }, [linked, citations, sources, streaming]) as [typeof remarkCitations, CitationOptions][];

  const withCitations = useMemo<Components>(
    () => ({
      ...components,
      cite: ({ children, ...props }) => {
        const index = Number((props as Record<string, unknown>)["data-source"]);
        if (!onCite || !Number.isInteger(index)) return <>{children}</>;
        return (
          <button
            type="button"
            onClick={() => onCite(index)}
            aria-label={typeof children === "string" ? `Show source ${children}` : undefined}
            className="-my-1 whitespace-nowrap border-b border-gold-soft px-0.5 py-1 text-[0.82em] font-medium text-gold-ink transition-colors hover:border-gold hover:text-ink"
          >
            {children}
          </button>
        );
      },
    }),
    [onCite],
  );

  return (
    <div className="text-[17px] leading-[1.95] text-ink-soft sm:text-lg">
      <ReactMarkdown
        allowedElements={ALLOWED_ELEMENTS}
        unwrapDisallowed
        skipHtml
        remarkPlugins={remarkPlugins}
        components={withCitations}
      >
        {streaming ? closeOpenEmphasis(text) : text}
      </ReactMarkdown>
    </div>
  );
}

// Earlier turns keep the same string, so only the answer being written re-parses per frame.
export default memo(Answer);
