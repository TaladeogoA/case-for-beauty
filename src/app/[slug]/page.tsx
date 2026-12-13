import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { EssayPage } from "@/components/essay-page";
import { getEssayMetadata } from "@/lib/essay-metadata";
import { essaySlugs, getEssay, homeEssay } from "@/lib/essays";

export const instant = false;

export function generateStaticParams() {
  return essaySlugs.map((slug) => ({ slug }));
}

export async function generateMetadata({
  params,
}: PageProps<"/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const essay = getEssay(slug);

  if (!essay) {
    return {};
  }

  return getEssayMetadata(essay, essay === homeEssay ? "/" : `/${slug}`);
}

export default async function Page({ params }: PageProps<"/[slug]">) {
  const { slug } = await params;
  const essay = getEssay(slug);

  if (!essay) {
    notFound();
  }

  return <EssayPage essay={essay} />;
}
