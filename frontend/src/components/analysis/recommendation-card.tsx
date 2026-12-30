import React from "react";
import { AlertTriangle, CheckCircle2, Clock, HelpCircle } from "lucide-react";
import type {
  ProductResolveResponse,
  RecommendationDecision,
} from "@/lib/marketplaces";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";

function decisionStyles(decision: RecommendationDecision): {
  badgeVariant: "live" | "warning" | "danger" | "muted";
  panelClass: string;
  icon: React.ComponentType<{ className?: string }>;
} {
  switch (decision) {
    case "BUY":
    case "BUY NOW":
      return {
        badgeVariant: "live",
        panelClass: "border-[#C7E3D2] bg-[#EAF4EE]",
        icon: CheckCircle2,
      };
    case "WAIT":
    case "WAIT FOR BETTER PRICE":
      return {
        badgeVariant: "warning",
        panelClass: "border-[#EBD8B5] bg-[#FBF7EE]",
        icon: Clock,
      };
    case "AVOID":
      return {
        badgeVariant: "danger",
        panelClass: "border-[#EBC8C8] bg-[#FDF3F3]",
        icon: AlertTriangle,
      };
    default:
      return {
        badgeVariant: "muted",
        panelClass: "border-[#E8ECE9] bg-[#F7F8F7]",
        icon: HelpCircle,
      };
  }
}

export function RecommendationCard({
  result,
}: {
  result: ProductResolveResponse;
}) {
  const backendRec = result.recommendation;

  // Never fabricate a buying recommendation in the frontend.
  const decision: RecommendationDecision =
    backendRec?.decision ?? "INSUFFICIENT DATA";

  const explanation =
    backendRec?.explanation ??
    (result.resolved
      ? "Catalog metadata was retrieved, but historical price trends, authorized reviews, and video transcripts are not yet connected to support a buy/wait decision."
      : "No authorized catalog, pricing, or review evidence is available for this listing yet.");

  const coverage = backendRec?.evidence_coverage ?? [
    {
      source: "Catalog metadata",
      available: result.resolved,
      detail: result.resolved ? result.provenance.provider_name : result.status_code,
    },
    {
      source: "Historical pricing",
      available: Boolean(result.price_history && result.price_history.length > 0),
      detail: "Not connected",
    },
    {
      source: "Customer reviews",
      available: Boolean(result.review_insights),
      detail: "Not connected",
    },
    {
      source: "Video transcripts",
      available: Boolean(result.video_insights && result.video_insights.length > 0),
      detail: "Not connected",
    },
  ];

  const limitations = backendRec?.limitations ?? [
    "BuySure never guesses a recommendation without sufficient authorized evidence.",
    "Product analysis is informational and does not guarantee product quality or seller fulfillment.",
  ];

  const hasCalibratedConfidence =
    backendRec?.confidence_calibrated === true &&
    typeof backendRec.confidence === "number" &&
    !Number.isNaN(backendRec.confidence);

  const style = decisionStyles(decision);
  const Icon = style.icon;

  return (
    <Card className="flex flex-col justify-between">
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-[#17231F]">
            Recommendation
          </h2>
          <Badge variant={style.badgeVariant}>{decision}</Badge>
        </div>
      </CardHeader>

      <CardContent className="flex flex-1 flex-col justify-between space-y-5">
        <div className={`rounded-[12px] border p-4 ${style.panelClass}`}>
          <div className="flex items-start gap-2.5">
            <Icon className="mt-0.5 h-4 w-4 shrink-0 text-[#17231F]" />
            <div className="space-y-1.5">
              <p className="text-sm font-semibold text-[#17231F]">{decision}</p>
              <p className="text-sm leading-relaxed text-[#68736E]">
                {explanation}
              </p>
              {backendRec?.reasons && backendRec.reasons.length > 0 && (
                <ul className="space-y-1 pt-1 text-xs text-[#17231F]">
                  {backendRec.reasons.map((reason) => (
                    <li key={reason}>• {reason}</li>
                  ))}
                </ul>
              )}
              {hasCalibratedConfidence && (
                <p className="pt-1 font-mono text-xs text-[#173D32]">
                  Calibrated confidence: {Math.round((backendRec.confidence ?? 0) * 100)}%
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
            Evidence coverage
          </p>
          <ul className="space-y-1.5 text-xs">
            {coverage.map((item) => (
              <li
                key={item.source}
                className="flex items-center justify-between gap-2 rounded-lg border border-[#E8ECE9] bg-[#F7F8F7] px-3 py-2"
              >
                <span className="font-medium text-[#17231F]">{item.source}</span>
                <span
                  className={
                    item.available ? "font-medium text-[#25845C]" : "text-[#68736E]"
                  }
                >
                  {item.available ? "Available" : item.detail || "Unavailable"}
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div className="space-y-1.5 border-t border-[#E8ECE9] pt-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
            Important limitations
          </p>
          <ul className="space-y-1 text-xs leading-relaxed text-[#68736E]">
            {limitations.map((note) => (
              <li key={note}>• {note}</li>
            ))}
          </ul>
        </div>
      </CardContent>
    </Card>
  );
}
