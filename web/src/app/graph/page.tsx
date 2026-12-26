import type { Metadata } from "next";
import { Suspense } from "react";
import GraphExplorer from "@/components/graph/GraphExplorer";

export const metadata: Metadata = {
  title: "Graph | Jnana",
  description: "How the ideas of the Bhagavad Gita meet, how five commentators name them, and how its verses link.",
};

export default function GraphPage() {
  return (
    <main className="mx-auto w-full max-w-[86rem] px-5 pb-20 pt-10 sm:px-8 sm:pt-14">
      <h1 className="font-display text-4xl font-light text-ink sm:text-5xl">How the Gita connects</h1>
      <Suspense fallback={null}>
        <GraphExplorer />
      </Suspense>
    </main>
  );
}
