"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter, useParams } from "next/navigation";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  Check,
  X,
  AlertTriangle,
  Save,
  Loader2,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { reportsApi, resultsApi, markersApi, LabResult, MarkerInfo } from "@/lib/api";
import { formatDate, cn } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface EditableResult extends LabResult {
  isEdited?: boolean;
}

export default function ReviewReportPage() {
  const { token } = useAuth();
  const router = useRouter();
  const params = useParams();
  const reportId = params.id as string;

  const [results, setResults] = useState<EditableResult[]>([]);
  const [markers, setMarkers] = useState<MarkerInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const [reportName, setReportName] = useState("");

  useEffect(() => {
    const fetchData = async () => {
      if (!token) return;
      try {
        const [reportData, resultsData, markersData] = await Promise.all([
          reportsApi.get(token, reportId),
          reportsApi.getResults(token, reportId),
          markersApi.list(token),
        ]);
        setReportName(reportData.original_filename);
        setResults(resultsData.map((r) => ({ ...r, isEdited: false })));
        setMarkers(markersData);
      } catch (error) {
        console.error("Failed to fetch data:", error);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [token, reportId]);

  const updateResult = useCallback((index: number, field: string, value: string | number | null) => {
    setResults((prev) => {
      const updated = [...prev];
      updated[index] = {
        ...updated[index],
        [field]: value,
        isEdited: true,
      };
      return updated;
    });
  }, []);

  const handleSave = async () => {
    if (!token) return;
    setIsSaving(true);
    try {
      const editedResults = results.filter((r) => r.isEdited);
      await Promise.all(
        editedResults.map((r) =>
          resultsApi.update(token, r.id, {
            marker_id: r.marker_id,
            marker_display: r.marker_display,
            value: r.value,
            units: r.units,
            ref_low: r.ref_low,
            ref_high: r.ref_high,
            collected_date: r.collected_date,
          })
        )
      );
      setResults((prev) => prev.map((r) => ({ ...r, isEdited: false })));
    } catch (error) {
      console.error("Failed to save:", error);
    } finally {
      setIsSaving(false);
    }
  };

  const handleApprove = async () => {
    if (!token) return;
    const hasEdited = results.some((r) => r.isEdited);
    if (hasEdited) {
      await handleSave();
    }
    setIsApproving(true);
    try {
      await reportsApi.approve(token, reportId);
      router.push("/reports");
    } catch (error) {
      console.error("Failed to approve:", error);
      setIsApproving(false);
    }
  };

  const isOutOfRange = (result: LabResult) => {
    if (result.ref_low !== null && result.value < result.ref_low) return true;
    if (result.ref_high !== null && result.value > result.ref_high) return true;
    return false;
  };

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.03 },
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
        <Card>
          <CardHeader>
            <Skeleton className="h-6 w-48" />
            <Skeleton className="h-4 w-72" />
          </CardHeader>
          <CardContent className="space-y-4">
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-16 w-full" />
            ))}
          </CardContent>
        </Card>
      </div>
    );
  }

  const hasUnsavedChanges = results.some((r) => r.isEdited);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => router.back()}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div className="flex-1">
          <h1 className="text-3xl font-bold tracking-tight">Review Report</h1>
          <p className="text-muted-foreground">{reportName}</p>
        </div>
        <div className="flex items-center gap-2">
          {hasUnsavedChanges && (
            <Button variant="outline" onClick={handleSave} disabled={isSaving}>
              {isSaving ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <Save className="mr-2 h-4 w-4" />
              )}
              Save Changes
            </Button>
          )}
          <Button onClick={handleApprove} disabled={isApproving}>
            {isApproving ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Check className="mr-2 h-4 w-4" />
            )}
            Approve & Import
          </Button>
        </div>
      </div>

      {/* Results Table */}
      <Card>
        <CardHeader>
          <CardTitle>Extracted Results</CardTitle>
          <CardDescription>
            Review and edit extracted lab values before importing. {results.length} marker
            {results.length !== 1 ? "s" : ""} found.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {results.length === 0 ? (
            <div className="text-center py-12">
              <AlertTriangle className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
              <h3 className="text-lg font-medium mb-1">No results extracted</h3>
              <p className="text-muted-foreground">
                The extraction process did not find any lab values in this report.
              </p>
            </div>
          ) : (
            <motion.div
              variants={container}
              initial="hidden"
              animate="show"
              className="space-y-4"
            >
              {/* Header Row */}
              <div className="hidden md:grid md:grid-cols-[2fr,1fr,1fr,1fr,1fr,1fr] gap-4 px-4 py-2 text-sm font-medium text-muted-foreground border-b">
                <div>Marker</div>
                <div>Value</div>
                <div>Units</div>
                <div>Ref Low</div>
                <div>Ref High</div>
                <div>Date</div>
              </div>

              {results.map((result, index) => (
                <motion.div
                  key={result.id}
                  variants={item}
                  className={cn(
                    "p-4 rounded-lg border transition-colors",
                    result.isEdited && "border-primary bg-primary/5",
                    isOutOfRange(result) && !result.isEdited && "border-warning bg-warning/5"
                  )}
                >
                  <div className="grid gap-4 md:grid-cols-[2fr,1fr,1fr,1fr,1fr,1fr] items-center">
                    {/* Marker Select */}
                    <div className="space-y-1.5">
                      <Label className="md:hidden text-xs text-muted-foreground">
                        Marker
                      </Label>
                      <Select
                        value={result.marker_id}
                        onValueChange={(v) => {
                          const marker = markers.find((m) => m.marker_id === v);
                          updateResult(index, "marker_id", v);
                          if (marker) {
                            updateResult(index, "marker_display", marker.display_name);
                          }
                        }}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select marker" />
                        </SelectTrigger>
                        <SelectContent>
                          {markers.map((m) => (
                            <SelectItem key={m.marker_id} value={m.marker_id}>
                              {m.display_name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>

                    {/* Value */}
                    <div className="space-y-1.5">
                      <Label className="md:hidden text-xs text-muted-foreground">
                        Value
                      </Label>
                      <div className="relative">
                        <Input
                          type="number"
                          step="0.01"
                          value={result.value}
                          onChange={(e) =>
                            updateResult(index, "value", parseFloat(e.target.value) || 0)
                          }
                          className={cn(
                            isOutOfRange(result) && "border-warning pr-8"
                          )}
                        />
                        {isOutOfRange(result) && (
                          <AlertTriangle className="absolute right-2 top-1/2 -translate-y-1/2 h-4 w-4 text-warning" />
                        )}
                      </div>
                    </div>

                    {/* Units */}
                    <div className="space-y-1.5">
                      <Label className="md:hidden text-xs text-muted-foreground">
                        Units
                      </Label>
                      <Input
                        value={result.units}
                        onChange={(e) => updateResult(index, "units", e.target.value)}
                      />
                    </div>

                    {/* Ref Low */}
                    <div className="space-y-1.5">
                      <Label className="md:hidden text-xs text-muted-foreground">
                        Ref Low
                      </Label>
                      <Input
                        type="number"
                        step="0.01"
                        value={result.ref_low ?? ""}
                        placeholder="—"
                        onChange={(e) =>
                          updateResult(
                            index,
                            "ref_low",
                            e.target.value ? parseFloat(e.target.value) : null
                          )
                        }
                      />
                    </div>

                    {/* Ref High */}
                    <div className="space-y-1.5">
                      <Label className="md:hidden text-xs text-muted-foreground">
                        Ref High
                      </Label>
                      <Input
                        type="number"
                        step="0.01"
                        value={result.ref_high ?? ""}
                        placeholder="—"
                        onChange={(e) =>
                          updateResult(
                            index,
                            "ref_high",
                            e.target.value ? parseFloat(e.target.value) : null
                          )
                        }
                      />
                    </div>

                    {/* Date */}
                    <div className="space-y-1.5">
                      <Label className="md:hidden text-xs text-muted-foreground">
                        Date
                      </Label>
                      <Input
                        type="date"
                        value={result.collected_date.split("T")[0]}
                        onChange={(e) =>
                          updateResult(index, "collected_date", e.target.value)
                        }
                      />
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
