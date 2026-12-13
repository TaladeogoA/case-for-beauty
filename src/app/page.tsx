import { EssayPage } from "@/components/essay-page";
import { homeEssay } from "@/lib/essays";

export default function Home() {
  return <EssayPage essay={homeEssay} />;
}
