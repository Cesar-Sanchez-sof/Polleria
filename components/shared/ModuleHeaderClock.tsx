"use client";

import { useEffect, useState } from "react";
import { Clock } from "lucide-react";

function getCurrentTime() {
  return new Date().toLocaleTimeString("es-PE", {
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
}

export function ModuleHeaderClock() {
  const [now, setNow] = useState<Date | null>(null);

  useEffect(() => {
    const updateTime = () => setNow(new Date());
    updateTime();
    const interval = window.setInterval(updateTime, 10_000);
    return () => window.clearInterval(interval);
  }, []);

  const label = now ? getCurrentTime() : "--:--";

  return (
    <time
      dateTime={now?.toISOString()}
      aria-label={`Hora actual ${label}`}
      className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-border bg-card px-2.5 text-xs font-semibold tabular-nums text-muted-foreground shadow-2xs"
    >
      <Clock aria-hidden="true" className="h-3.5 w-3.5" />
      <span>{label}</span>
    </time>
  );
}
