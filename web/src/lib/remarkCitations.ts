import type { Source } from "@/lib/api";
import { splitCitations } from "@/lib/citations";

/** The few mdast fields this plugin touches. */
interface MdNode {
  type: string;
  value?: string;
  children?: MdNode[];
  data?: Record<string, unknown>;
}

// Text inside these is literal; a "(2.47, Shankara)" there is not the model citing.
const LITERAL = new Set(["code", "inlineCode", "link", "linkReference", "definition", "html"]);

/**
 * remark plugin: replace each resolvable citation in the text with a `<cite data-source="N">`
 * element whose child is the label. `N` is the index into `sources`.
 */
export default function remarkCitations(options: { sources: Source[] }) {
  return (tree: MdNode) => rewrite(tree, options.sources);
}

function rewrite(node: MdNode, sources: Source[]): void {
  if (!node.children || LITERAL.has(node.type)) return;

  const next: MdNode[] = [];
  for (const child of node.children) {
    if (child.type !== "text" || !child.value) {
      rewrite(child, sources);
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
