"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import Chat from "@/components/Chat";

function AskWithSeed() {
  // A stage on the path links here with its opening question pre-asked.
  const seed = useSearchParams().get("q") ?? undefined;
  return <Chat key={seed ?? "blank"} seed={seed} />;
}

export default function AskPage() {
  return (
    <Suspense fallback={null}>
      <AskWithSeed />
    </Suspense>
  );
}
