import { EssayPage } from "@/components/essay-page";
import { getEssayMetadata } from "@/lib/essay-metadata";
import { homeEssay } from "@/lib/essays";

export function generateMetadata() {
  return getEssayMetadata(homeEssay, "/");
}

export default function Home() {
  return <EssayPage essay={homeEssay} />;
}
