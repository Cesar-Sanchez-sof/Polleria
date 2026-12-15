"use client";

import { usePathname } from "next/navigation";
import React, { Suspense } from "react";
import { PermissionsProvider } from "@/components/personalized/PermissionsProvider";
import { RouteGuard } from "@/components/personalized/RouteGuard";
import Sidebar from "@/components/personalized/Sidebar";

interface AppLayoutShellProps {
  children: React.ReactNode;
}

export function AppLayoutShell({ children }: AppLayoutShellProps) {
  const pathname = usePathname();
  const isLoginPage = pathname === "/login";
  const isSharePage = pathname?.startsWith("/share");

  if (isLoginPage || isSharePage) {
    return (
      <main className="w-full min-w-full min-h-screen flex flex-col bg-background p-0 m-0 overflow-x-hidden">
        {children}
      </main>
    );
  }

  return (
    <PermissionsProvider>
      <div className="w-full min-w-full flex bg-background text-sm text-foreground antialiased min-h-screen overflow-x-hidden">
        <Suspense fallback={null}>
          <Sidebar />
        </Suspense>
        <div className="flex-1 w-full min-w-0">
          <div className="pl-0 md:pl-64 min-h-screen flex flex-col bg-(--color-background) w-full min-w-0 overflow-x-hidden">
            <RouteGuard>{children}</RouteGuard>
          </div>
        </div>
      </div>
    </PermissionsProvider>
  );
}
