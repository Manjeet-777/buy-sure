import React from "react";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { EmptyState } from "@/components/analysis/empty-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";

export function VideoInsights({ result }: { result: ProductResolveResponse }) {
  const videos = result.video_insights;

  return (
    <EvidenceSection
      title="YouTube videos &amp; transcript insights"
      subtitle="Relevant product demonstrations and authorized creator transcripts"
      sourceLabel={
        videos && videos.length > 0 ? "YouTube Data API v3" : "Not connected"
      }
    >
      {videos && videos.length > 0 ? (
        <div className="space-y-4">
          {videos.map((video) => (
            <div
              key={video.video_id}
              className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4"
            >
              <p className="text-sm font-semibold text-[#17231F]">{video.title}</p>
              {video.channel_title && (
                <p className="mt-0.5 text-xs text-[#68736E]">
                  {video.channel_title}
                </p>
              )}
              {video.key_points && video.key_points.length > 0 && (
                <ul className="mt-2.5 space-y-1 text-xs text-[#68736E]">
                  {video.key_points.map((pt) => (
                    <li key={pt}>• {pt}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      ) : (
        <EmptyState detail="YouTube video discovery and authorized transcript analysis are scheduled for a subsequent milestone." />
      )}
    </EvidenceSection>
  );
}
