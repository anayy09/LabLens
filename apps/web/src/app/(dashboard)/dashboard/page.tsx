"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Activity,
  Upload,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Minus,
  FileText,
  ArrowRight,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { dashboardApi, DashboardSummary } from "@/lib/api";
import { formatDate, formatDelta } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

export default function DashboardPage() {
  const { token, user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (token) {
      dashboardApi.getSummary(token)
        .then((data) => {
          // Ensure biggest_deltas is always an array
          if (data && !Array.isArray(data.biggest_deltas)) {
            data.biggest_deltas = [];
          }
          setSummary(data);
        })
        .catch((error) => {
          console.error(error);
          setSummary(null);
        })
        .finally(() => setIsLoading(false));
    }
  }, [token]);

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.1 },
    },
  };

  const item = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0 },
  };

  return (
    <motion.div
      variants={container}
      initial="hidden"
      animate="show"
      className="space-y-6"
    >
      {/* Header */}
      <motion.div variants={item}>
        <h1 className="text-3xl font-bold tracking-tight">
          Welcome back{user?.full_name ? `, ${user.full_name.split(" ")[0]}` : ""}
        </h1>
        <p className="text-muted-foreground">
          Here&apos;s an overview of your lab results
        </p>
      </motion.div>

      {/* Summary Cards */}
      <motion.div variants={item} className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Markers</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <div className="text-2xl font-bold">{summary?.total_markers_tracked || 0}</div>
            )}
            <p className="text-xs text-muted-foreground">Unique markers tracked</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Out of Range</CardTitle>
            <AlertTriangle className="h-4 w-4 text-warning" />
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <Skeleton className="h-8 w-16" />
            ) : (
              <div className="text-2xl font-bold">{summary?.out_of_range_count || 0}</div>
            )}
            <p className="text-xs text-muted-foreground">Markers outside typical range</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Latest Upload</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <Skeleton className="h-8 w-32" />
            ) : summary?.latest_upload ? (
              <>
                <div className="text-2xl font-bold truncate">
                  {summary.latest_upload.original_filename}
                </div>
                <p className="text-xs text-muted-foreground">
                  {formatDate(summary.latest_upload.uploaded_at)}
                </p>
              </>
            ) : (
              <>
                <div className="text-2xl font-bold">None</div>
                <p className="text-xs text-muted-foreground">No reports uploaded yet</p>
              </>
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* Quick Actions */}
      <motion.div variants={item}>
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>Get started with your lab data</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Button asChild>
              <Link href="/upload">
                <Upload className="mr-2 h-4 w-4" />
                Upload Report
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/timeline">
                <Activity className="mr-2 h-4 w-4" />
                View Timeline
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/visit-brief">
                <FileText className="mr-2 h-4 w-4" />
                Generate Visit Brief
              </Link>
            </Button>
          </CardContent>
        </Card>
      </motion.div>

      {/* Biggest Changes */}
      <motion.div variants={item}>
        <Card>
          <CardHeader>
            <CardTitle>Notable Changes</CardTitle>
            <CardDescription>
              Markers with the biggest changes since last report
            </CardDescription>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => (
                  <Skeleton key={i} className="h-16 w-full" />
                ))}
              </div>
            ) : summary?.biggest_deltas && summary.biggest_deltas.length > 0 ? (
              <div className="space-y-3">
                {summary.biggest_deltas.map((delta) => (
                  <motion.div
                    key={delta.marker_id}
                    whileHover={{ scale: 1.01 }}
                    className="flex items-center justify-between p-3 rounded-lg border bg-card hover:bg-accent/50 transition-colors cursor-pointer"
                  >
                    <Link
                      href={`/timeline?marker=${delta.marker_id}`}
                      className="flex items-center justify-between w-full"
                    >
                      <div className="flex items-center gap-3">
                        {delta.delta_percent > 0 ? (
                          <TrendingUp className="h-5 w-5 text-destructive" />
                        ) : delta.delta_percent < 0 ? (
                          <TrendingDown className="h-5 w-5 text-success" />
                        ) : (
                          <Minus className="h-5 w-5 text-muted-foreground" />
                        )}
                        <div>
                          <p className="font-medium">{delta.marker_display}</p>
                          <p className="text-sm text-muted-foreground">
                            {delta.previous_value} → {delta.latest_value} {delta.units}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <span
                          className={`font-medium ${
                            delta.delta_percent > 0
                              ? "text-destructive"
                              : delta.delta_percent < 0
                              ? "text-success"
                              : "text-muted-foreground"
                          }`}
                        >
                          {formatDelta(delta.delta_percent)}
                        </span>
                        <ArrowRight className="h-4 w-4 text-muted-foreground" />
                      </div>
                    </Link>
                  </motion.div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                <Activity className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>No changes to display yet</p>
                <p className="text-sm">Upload at least two reports to see trends</p>
              </div>
            )}
          </CardContent>
        </Card>
      </motion.div>

      {/* Safety Disclaimer */}
      <motion.div variants={item}>
        <Card className="border-muted bg-muted/50">
          <CardContent className="pt-6">
            <p className="text-sm text-muted-foreground">
              <strong>Important:</strong> LabLens is for educational purposes only and does not provide
              medical advice, diagnosis, or treatment recommendations. Always consult with a qualified
              healthcare provider for interpretation of your lab results and any medical decisions.
            </p>
          </CardContent>
        </Card>
      </motion.div>
    </motion.div>
  );
}
