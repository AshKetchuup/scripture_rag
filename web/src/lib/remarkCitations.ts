import type { Source } from "@/lib/api";
import { splitCitations, stripCitations } from "@/lib/citations";

/** The few mdast fields this plugin touches. */
interface MdNode {
  type: string;
  value?: string;
  children?: MdNode[];
  data?: Record<string, unknown>;
}

// Text inside these is literal; a "(2.47, Shankara)" there is not the model citing.
const LITERAL = new Set(["code", "inlineCode", "link", "linkReference", "definition", "html"]);

export type CitationOptions =
  /** Replace each citation that matches a source with a `<cite data-source="N">` element. */
  | { mode: "links"; sources: Source[] }
  /** Remove citations from the prose. `streaming`: also hold back one that is still being written. */
  | { mode: "hidden"; streaming: boolean };

export default function remarkCitations(options: CitationOptions) {
  return (tree: MdNode) => {
    if (options.mode === "links") link(tree, options.sources);
    else hide(tree, options.streaming);
  };
}

function link(node: MdNode, sources: Source[]): void {
  if (!node.children || LITERAL.has(node.type)) return;

  const next: MdNode[] = [];
  for (const child of node.children) {
    if (child.type !== "text" || !child.value) {
      link(child, sources);
      next.push(child);
      continue;
    }
    for (const segment of splitCitations(child.value, sources)) {
      if (segment.type === "text") {
        next.push({ type: "text", value: segment.value });
      } else {
        next.push({
          type: "citation",
          data: { hName: "cite", hProperties: { dataSource: String(segment.source) } },
          children: [{ type: "text", value: segment.label }],
        });
      }
    }
  }
  node.children = next;
}

function collectText(node: MdNode, out: MdNode[]): void {
  if (!node.children || LITERAL.has(node.type)) return;
  for (const child of node.children) {
    if (child.type === "text") out.push(child);
    else collectText(child, out);
  }
}

function hide(tree: MdNode, streaming: boolean): void {
  const texts: MdNode[] = [];
  collectText(tree, texts);
  texts.forEach((node, index) => {
    // Only the last piece of text can end in a citation that is still arriving.
    node.value = stripCitations(node.value ?? "", { unfinished: streaming && index === texts.length - 1 });
  });
}
