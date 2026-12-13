import { Card, CardContent } from "@/components/ui/card";

export function LoadingSkeleton() {
  return (
    <div aria-busy="true" aria-label="Loading product analysis" className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardContent className="flex flex-col gap-5 sm:flex-row">
            <div className="h-40 w-full shrink-0 animate-pulse rounded-xl bg-[#F7F8F7] sm:w-40" />
            <div className="flex-1 space-y-3">
              <div className="h-4 w-28 animate-pulse rounded bg-[#F7F8F7]" />
              <div className="h-6 w-3/4 animate-pulse rounded bg-[#F7F8F7]" />
              <div className="h-8 w-36 animate-pulse rounded bg-[#F7F8F7]" />
              <div className="h-4 w-1/2 animate-pulse rounded bg-[#F7F8F7]" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="space-y-3">
            <div className="h-4 w-32 animate-pulse rounded bg-[#F7F8F7]" />
            <div className="h-7 w-44 animate-pulse rounded bg-[#F7F8F7]" />
            <div className="h-14 w-full animate-pulse rounded bg-[#F7F8F7]" />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {Array.from({ length: 4 }).map((_, idx) => (
          <Card key={idx}>
            <CardContent className="space-y-3">
              <div className="h-4 w-40 animate-pulse rounded bg-[#F7F8F7]" />
              <div className="h-20 w-full animate-pulse rounded bg-[#F7F8F7]" />
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
