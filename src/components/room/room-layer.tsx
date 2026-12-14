"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import styles from "./room-layer.module.css";

const RoomCanvas = dynamic(
  () => import("./room-canvas").then((module) => module.RoomCanvas),
  { ssr: false },
);

function whenIdle(callback: () => void) {
  if (typeof window.requestIdleCallback === "function") {
    const handle = window.requestIdleCallback(callback, { timeout: 2000 });
    return () => window.cancelIdleCallback(handle);
  }

  const handle = setTimeout(callback, 200);
  return () => clearTimeout(handle);
}

export function RoomLayer() {
  const [ready, setReady] = useState(false);

  useEffect(() => whenIdle(() => setReady(true)), []);

  return (
    <div className={styles.layer} aria-hidden="true">
      {ready && <RoomCanvas />}
    </div>
  );
}
