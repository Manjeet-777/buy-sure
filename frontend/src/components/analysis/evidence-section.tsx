import React from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";

export interface EvidenceSectionProps {
  title: string;
  subtitle?: string;
  sourceLabel?: string;
  retrievedAt?: string;
  children: React.ReactNode;
}

export function EvidenceSection({
  title,
  subtitle,
  sourceLabel,
  retrievedAt,
  children,
}: EvidenceSectionProps) {
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            <h2 className="text-base font-semibold text-[#0F172A]">{title}</h2>
            {subtitle && (
              <p className="mt-0.5 text-xs text-[#475569]">{subtitle}</p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {sourceLabel && <Badge variant="muted">{sourceLabel}</Badge>}
            {retrievedAt && (
              <span className="font-mono text-[11px] text-[#64748B]">
                {retrievedAt}
              </span>
            )}
          </div>
        </div>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}
