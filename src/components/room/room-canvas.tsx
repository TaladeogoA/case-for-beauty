"use client";

import { Canvas } from "@react-three/fiber";
import { NeutralToneMapping } from "three";

export function RoomCanvas() {
  const isPhone = window.matchMedia("(max-width: 48rem)").matches;
  const maxDpr = isPhone ? 1.5 : 2;

  return (
    <Canvas
      style={{ pointerEvents: "none" }}
      dpr={[1, maxDpr]}
      gl={{ toneMapping: NeutralToneMapping }}
    ></Canvas>
  );
}
