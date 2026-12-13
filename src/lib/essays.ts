import type { MDXContent } from "mdx/types";
import * as theCaseForBeauty from "../../content/essays/the-case-for-beauty.mdx";

export type EssayMeta = {
  title: string;
  byline: string;
  date: string;
  description: string;
};

export type Essay = {
  default: MDXContent;
  meta: EssayMeta;
};

const essays = new Map<string, Essay>([
  ["the-case-for-beauty", theCaseForBeauty],
]);

export const homeEssay: Essay = theCaseForBeauty;

export const essaySlugs = [...essays.keys()];

export function getEssay(slug: string): Essay | undefined {
  return essays.get(slug);
}
