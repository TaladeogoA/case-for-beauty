import type { MDXContent } from "mdx/types";
import type { StaticImageData } from "next/image";
import * as theCaseForBeauty from "../../content/essays/the-case-for-beauty.mdx";

export type Reference = {
  text: string;
  href?: string;
};

export type Credit = {
  role: string;
  name: string;
};

export type SocialImage = {
  src: StaticImageData;
  alt: string;
};

export type EssayMeta = {
  title: string;
  byline: string;
  date: string;
  description: string;
  socialImage: SocialImage;
  references: Reference[];
  credits: Credit[];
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
