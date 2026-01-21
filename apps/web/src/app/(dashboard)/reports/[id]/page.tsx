"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  FileText,
  Calendar,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Minus,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { reportsApi, LabResult } from "@/lib/api";
import { formatDate, cn } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

export default function ReportDetailPage() {
  const { token } = useAuth();
  const router = useRouter();
  const params = useParams();
  const reportId = params.id as string;

  const [results, setResults] = useState<LabResult[]>([]);
  const [reportName, setReportName] = useState("");
  const [reportDate, setReportDate] = useState("");
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      if (!token) return;
      try {
        const [reportData, resultsData] = await Promise.all([
          reportsApi.get(token, reportId),
          reportsApi.getResults(token, reportId),
        ]);
        setReportName(reportData.original_filename);
        setReportDate(reportData.uploaded_at);
        setResults(resultsData);
      } catch (error) {
        console.error("Failed to fetch report:", error);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [token, reportId]);

  const isOutOfRange = (result: LabResult) => {
    if (result.ref_low !== null && result.value < result.ref_low) return true;
    if (result.ref_high !== null && result.value > result.ref_high) return true;
    return false;
  };

  const outOfRangeCount = results.filter(isOutOfRange).length;

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.03 },
    },
  };

  const item = {
    hidden: { opacity: 0, y: 10 },
    show: { opacity: 1, y: 0 },
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 md:grid-cols-3">
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
        </div>
        <Card>
          <CardHeader>
            <Skeleton className="h-6 w-48" />
          </CardHeader>
          <CardContent className="space-y-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-14 w-full" />
            ))}
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => router.back()}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div>
          <h1 className="text-3xl font-bold tracking-tight">{reportName}</h1>
          <p className="text-muted-foreground">Uploaded {formatDate(reportDate)}</p>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Markers</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{results.length}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Out of Range</CardTitle>
            <AlertTriangle className="h-4 w-4 text-warning" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{outOfRangeCount}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Collection Date</CardTitle>
            <Calendar className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {results.length > 0 ? formatDate(results[0].collected_date) : "—"}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Results Table */}
      <Card>
        <CardHeader>
          <CardTitle>Lab Results</CardTitle>
          <CardDescription>
            All markers from this report
          </CardDescription>
        </CardHeader>
        <CardContent>
          <motion.div
            variants={container}
            initial="hidden"
            animate="show"
            className="space-y-2"
          >
            {/* Header */}
            <div className="hidden md:grid md:grid-cols-[2fr,1fr,1.5fr,1fr] gap-4 px-4 py-2 text-sm font-medium text-muted-foreground border-b">
              <div>Marker</div>
              <div>Value</div>
              <div>Reference Range</div>
              <div>Status</div>
            </div>

            {results.map((result) => {
              const outOfRange = isOutOfRange(result);
              return (
                <motion.div key={result.id} variants={item}>
                  <Link
                    href={`/timeline?marker=${result.marker_id}`}
                    className={cn(
                      "block p-4 rounded-lg border hover:bg-accent/50 transition-colors",
                      outOfRange && "border-warning bg-warning/5"
                    )}
                  >
                    <div className="grid gap-2 md:grid-cols-[2fr,1fr,1.5fr,1fr] md:gap-4 items-center">
                      <div>
                        <p className="font-medium">{result.marker_display}</p>
                        <p className="text-xs text-muted-foreground md:hidden">
                          {result.value} {result.units}
                        </p>
                      </div>
                      <div className="hidden md:block">
                        <span className="font-mono">
                          {result.value} {result.units}
                        </span>
                      </div>
                      <div className="text-sm text-muted-foreground">
                        {result.ref_low !== null || result.ref_high !== null ? (
                          <>
                            {result.ref_low ?? "—"} – {result.ref_high ?? "—"} {result.units}
                          </>
                        ) : (
                          "No reference range"
                        )}
                      </div>
                      <div>
                        {outOfRange ? (
                          <span className="inline-flex items-center gap-1.5 text-warning text-sm font-medium">
                            <AlertTriangle className="h-4 w-4" />
                            Out of range
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 text-success text-sm font-medium">
                            <Minus className="h-4 w-4" />
                            Normal
                          </span>
                        )}
                      </div>
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </motion.div>
        </CardContent>
      </Card>
    </div>
  );
}
