"use client";

import { useEffect, useState, useMemo } from "react";
import { motion } from "framer-motion";
import {
  GitCompare,
  ArrowRight,
  TrendingUp,
  TrendingDown,
  Minus,
  AlertTriangle,
  Calendar,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { reportsApi, Report, LabResult } from "@/lib/api";
import { formatDate, cn, formatDelta } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface ComparisonRow {
  marker_id: string;
  marker_display: string;
  units: string;
  left_value: number | null;
  left_ref_low: number | null;
  left_ref_high: number | null;
  right_value: number | null;
  right_ref_low: number | null;
  right_ref_high: number | null;
  delta_percent: number | null;
  status: "increased" | "decreased" | "unchanged" | "new" | "removed";
}

export default function ComparePage() {
  const { token } = useAuth();
  const [reports, setReports] = useState<Report[]>([]);
  const [leftReportId, setLeftReportId] = useState<string>("");
  const [rightReportId, setRightReportId] = useState<string>("");
  const [leftResults, setLeftResults] = useState<LabResult[]>([]);
  const [rightResults, setRightResults] = useState<LabResult[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingResults, setIsLoadingResults] = useState(false);

  // Load approved reports
  useEffect(() => {
    if (!token) return;
    reportsApi
      .list(token)
      .then((data) => {
        const approved = data.filter((r) => r.status === "approved");
        setReports(approved);
        // Auto-select last two reports
        if (approved.length >= 2) {
          setLeftReportId(approved[1].id);
          setRightReportId(approved[0].id);
        } else if (approved.length === 1) {
          setRightReportId(approved[0].id);
        }
      })
      .catch(console.error)
      .finally(() => setIsLoading(false));
  }, [token]);

  // Load results when reports selected
  useEffect(() => {
    const loadResults = async () => {
      if (!token) return;
      setIsLoadingResults(true);
      try {
        const [left, right] = await Promise.all([
          leftReportId ? reportsApi.getResults(token, leftReportId) : Promise.resolve([]),
          rightReportId ? reportsApi.getResults(token, rightReportId) : Promise.resolve([]),
        ]);
        setLeftResults(left);
        setRightResults(right);
      } catch (error) {
        console.error("Failed to load results:", error);
      } finally {
        setIsLoadingResults(false);
      }
    };
    loadResults();
  }, [token, leftReportId, rightReportId]);

  const comparison = useMemo(() => {
    const rows: ComparisonRow[] = [];
    const allMarkers = new Set([
      ...leftResults.map((r) => r.marker_id),
      ...rightResults.map((r) => r.marker_id),
    ]);

    allMarkers.forEach((markerId) => {
      const left = leftResults.find((r) => r.marker_id === markerId);
      const right = rightResults.find((r) => r.marker_id === markerId);
      
      let status: ComparisonRow["status"] = "unchanged";
      let deltaPercent: number | null = null;

      if (left && right) {
        deltaPercent = ((right.value - left.value) / left.value) * 100;
        if (deltaPercent > 1) status = "increased";
        else if (deltaPercent < -1) status = "decreased";
        else status = "unchanged";
      } else if (right && !left) {
        status = "new";
      } else if (left && !right) {
        status = "removed";
      }

      rows.push({
        marker_id: markerId,
        marker_display: left?.marker_display || right?.marker_display || markerId,
        units: left?.units || right?.units || "",
        left_value: left?.value ?? null,
        left_ref_low: left?.ref_low ?? null,
        left_ref_high: left?.ref_high ?? null,
        right_value: right?.value ?? null,
        right_ref_low: right?.ref_low ?? null,
        right_ref_high: right?.ref_high ?? null,
        delta_percent: deltaPercent,
        status,
      });
    });

    // Sort: changes first, then by name
    return rows.sort((a, b) => {
      const statusOrder = { increased: 0, decreased: 1, new: 2, removed: 3, unchanged: 4 };
      const orderDiff = statusOrder[a.status] - statusOrder[b.status];
      if (orderDiff !== 0) return orderDiff;
      return a.marker_display.localeCompare(b.marker_display);
    });
  }, [leftResults, rightResults]);

  const leftReport = reports.find((r) => r.id === leftReportId);
  const rightReport = reports.find((r) => r.id === rightReportId);

  const changedCount = comparison.filter(
    (r) => r.status !== "unchanged"
  ).length;

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.02 },
    },
  };

  const item = {
    hidden: { opacity: 0, x: -10 },
    show: { opacity: 1, x: 0 },
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Compare Reports</h1>
        <p className="text-muted-foreground">
          Compare lab results between two reports
        </p>
      </div>

      {/* Report Selectors */}
      <div className="grid gap-4 md:grid-cols-[1fr,auto,1fr] items-center">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Previous Report
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Select value={leftReportId} onValueChange={setLeftReportId}>
              <SelectTrigger>
                <SelectValue placeholder="Select report" />
              </SelectTrigger>
              <SelectContent>
                {reports
                  .filter((r) => r.id !== rightReportId)
                  .map((r) => (
                    <SelectItem key={r.id} value={r.id}>
                      <div className="flex items-center gap-2">
                        <Calendar className="h-4 w-4" />
                        <span className="truncate">{r.original_filename}</span>
                        <span className="text-xs text-muted-foreground">
                          {formatDate(r.uploaded_at)}
                        </span>
                      </div>
                    </SelectItem>
                  ))}
              </SelectContent>
            </Select>
          </CardContent>
        </Card>

        <div className="hidden md:flex items-center justify-center">
          <ArrowRight className="h-6 w-6 text-muted-foreground" />
        </div>

        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              Latest Report
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Select value={rightReportId} onValueChange={setRightReportId}>
              <SelectTrigger>
                <SelectValue placeholder="Select report" />
              </SelectTrigger>
              <SelectContent>
                {reports
                  .filter((r) => r.id !== leftReportId)
                  .map((r) => (
                    <SelectItem key={r.id} value={r.id}>
                      <div className="flex items-center gap-2">
                        <Calendar className="h-4 w-4" />
                        <span className="truncate">{r.original_filename}</span>
                        <span className="text-xs text-muted-foreground">
                          {formatDate(r.uploaded_at)}
                        </span>
                      </div>
                    </SelectItem>
                  ))}
              </SelectContent>
            </Select>
          </CardContent>
        </Card>
      </div>

      {/* Comparison Table */}
      {!leftReportId || !rightReportId ? (
        <Card>
          <CardContent className="py-16 text-center">
            <GitCompare className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
            <h3 className="text-lg font-medium mb-1">Select two reports</h3>
            <p className="text-muted-foreground">
              Choose reports from the dropdowns above to compare
            </p>
          </CardContent>
        </Card>
      ) : isLoadingResults ? (
        <Card>
          <CardContent className="space-y-3 pt-6">
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-16 w-full" />
            ))}
          </CardContent>
        </Card>
      ) : comparison.length === 0 ? (
        <Card>
          <CardContent className="py-16 text-center">
            <AlertTriangle className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
            <h3 className="text-lg font-medium mb-1">No results to compare</h3>
            <p className="text-muted-foreground">
              The selected reports don&apos;t have any lab results
            </p>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Comparison Results</CardTitle>
            <CardDescription>
              {changedCount} marker{changedCount !== 1 ? "s" : ""} changed
            </CardDescription>
          </CardHeader>
          <CardContent>
            {/* Header Row */}
            <div className="hidden md:grid md:grid-cols-[2fr,1fr,1fr,1fr] gap-4 px-4 py-2 text-sm font-medium text-muted-foreground border-b mb-2">
              <div>Marker</div>
              <div className="text-center">
                Previous
                {leftReport && (
                  <span className="block text-xs truncate">
                    {formatDate(leftReport.uploaded_at)}
                  </span>
                )}
              </div>
              <div className="text-center">
                Latest
                {rightReport && (
                  <span className="block text-xs truncate">
                    {formatDate(rightReport.uploaded_at)}
                  </span>
                )}
              </div>
              <div className="text-right">Change</div>
            </div>

            <motion.div
              variants={container}
              initial="hidden"
              animate="show"
              className="space-y-2"
            >
              {comparison.map((row) => (
                <motion.div
                  key={row.marker_id}
                  variants={item}
                  className={cn(
                    "grid md:grid-cols-[2fr,1fr,1fr,1fr] gap-4 p-4 rounded-lg border items-center",
                    row.status === "increased" && "border-destructive/50 bg-destructive/5",
                    row.status === "decreased" && "border-success/50 bg-success/5",
                    row.status === "new" && "border-primary/50 bg-primary/5",
                    row.status === "removed" && "border-muted"
                  )}
                >
                  <div>
                    <p className="font-medium">{row.marker_display}</p>
                    {row.status === "new" && (
                      <span className="text-xs text-primary">New marker</span>
                    )}
                    {row.status === "removed" && (
                      <span className="text-xs text-muted-foreground">Not in latest</span>
                    )}
                  </div>
                  
                  <div className="text-center">
                    {row.left_value !== null ? (
                      <span className="font-mono">
                        {row.left_value} {row.units}
                      </span>
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </div>

                  <div className="text-center">
                    {row.right_value !== null ? (
                      <span className="font-mono">
                        {row.right_value} {row.units}
                      </span>
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </div>

                  <div className="flex items-center justify-end gap-2">
                    {row.status === "increased" && (
                      <>
                        <TrendingUp className="h-4 w-4 text-destructive" />
                        <span className="text-destructive font-medium">
                          {formatDelta(row.delta_percent!)}
                        </span>
                      </>
                    )}
                    {row.status === "decreased" && (
                      <>
                        <TrendingDown className="h-4 w-4 text-success" />
                        <span className="text-success font-medium">
                          {formatDelta(row.delta_percent!)}
                        </span>
                      </>
                    )}
                    {row.status === "unchanged" && (
                      <>
                        <Minus className="h-4 w-4 text-muted-foreground" />
                        <span className="text-muted-foreground">No change</span>
                      </>
                    )}
                    {row.status === "new" && (
                      <span className="text-primary text-sm">Added</span>
                    )}
                    {row.status === "removed" && (
                      <span className="text-muted-foreground text-sm">Removed</span>
                    )}
                  </div>
                </motion.div>
              ))}
            </motion.div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
