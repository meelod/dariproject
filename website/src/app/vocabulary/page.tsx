import type { Metadata } from "next";
import { Vocabulary } from "@/components/Vocabulary";

export const metadata: Metadata = { title: "Vocabulary" };

export default function Page() {
  return <Vocabulary />;
}
