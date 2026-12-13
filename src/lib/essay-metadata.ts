import type { Metadata } from "next";
import type { Essay } from "./essays";

export function getEssayMetadata(
  { meta }: Essay,
  canonicalPath: string,
): Metadata {
  const { title, description, byline, date, socialImage } = meta;
  const image = {
    url: socialImage.src.src,
    width: socialImage.src.width,
    height: socialImage.src.height,
    alt: socialImage.alt,
  };

  return {
    title,
    description,
    authors: [{ name: byline }],
    alternates: { canonical: canonicalPath },
    openGraph: {
      type: "article",
      title,
      description,
      url: canonicalPath,
      publishedTime: date,
      images: [image],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [image],
    },
  };
}
