import { notFound } from "next/navigation";
import { EssayPage } from "@/components/essay-page";
import { essaySlugs, getEssay } from "@/lib/essays";

export const instant = false;

export function generateStaticParams() {
  return essaySlugs.map((slug) => ({ slug }));
}

export default async function Page({ params }: PageProps<"/[slug]">) {
  const { slug } = await params;
  const essay = getEssay(slug);

  if (!essay) {
    notFound();
  }

  return <EssayPage essay={essay} />;
}
