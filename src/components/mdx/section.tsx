import type { ReactNode } from "react";

type SectionProps = {
  light: string;
  children: ReactNode;
};

export function Section({ light, children }: SectionProps) {
  return (
    <section className="flow bleed" data-light={light}>
      {children}
    </section>
  );
}
