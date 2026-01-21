"use client";

import { useEffect, useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileText,
  Calendar,
  Sparkles,
  Download,
  Loader2,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Minus,
  Check,
  Printer,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { markersApi, aiApi, MarkerInfo, VisitBrief } from "@/lib/api";
import { formatDate, cn } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

export default function VisitBriefPage() {
  const { token, user } = useAuth();
  const [markers, setMarkers] = useState<MarkerInfo[]>([]);
  const [selectedMarkerIds, setSelectedMarkerIds] = useState<string[]>([]);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [brief, setBrief] = useState<VisitBrief | null>(null);
  const [isLoadingMarkers, setIsLoadingMarkers] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const briefRef = useRef<HTMLDivElement>(null);

  // Set default date range (last 6 months)
  useEffect(() => {
    const now = new Date();
    const sixMonthsAgo = new Date();
    sixMonthsAgo.setMonth(sixMonthsAgo.getMonth() - 6);
    setDateTo(now.toISOString().split("T")[0]);
    setDateFrom(sixMonthsAgo.toISOString().split("T")[0]);
  }, []);

  // Load markers
  useEffect(() => {
    if (!token) return;
    markersApi
      .list(token)
      .then((data) => {
        const markersArray = Array.isArray(data) ? data : [];
        setMarkers(markersArray);
        // Pre-select first 5 markers
        setSelectedMarkerIds(markersArray.slice(0, 5).map((m) => m.marker_id));
      })
      .catch((error) => {
        console.error(error);
        setMarkers([]);
        setSelectedMarkerIds([]);
      })
      .finally(() => setIsLoadingMarkers(false));
  }, [token]);

  const toggleMarker = (markerId: string) => {
    setSelectedMarkerIds((prev) =>
      prev.includes(markerId)
        ? prev.filter((id) => id !== markerId)
        : [...prev, markerId]
    );
  };

  const generateBrief = async () => {
    if (!token || selectedMarkerIds.length === 0) return;
    setIsGenerating(true);
    setBrief(null);
    try {
      const result = await aiApi.generateBrief(token, {
        marker_ids: selectedMarkerIds,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      });
      setBrief(result);
    } catch (error) {
      console.error("Failed to generate brief:", error);
    } finally {
      setIsGenerating(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const handleExportPDF = () => {
    // Print-to-PDF using browser's built-in print
    window.print();
  };

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.05 },
    },
  };

  const item = {
    hidden: { opacity: 0, y: 10 },
    show: { opacity: 1, y: 0 },
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Visit Brief</h1>
        <p className="text-muted-foreground">
          Generate a summary of your lab results and questions for your clinician
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[350px,1fr]">
        {/* Configuration Panel */}
        <div className="space-y-6 print:hidden">
          {/* Date Range */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Date Range</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1.5">
                <Label>From</Label>
                <Input
                  type="date"
                  value={dateFrom}
                  onChange={(e) => setDateFrom(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label>To</Label>
                <Input
                  type="date"
                  value={dateTo}
                  onChange={(e) => setDateTo(e.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          {/* Marker Selection */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Select Markers</CardTitle>
              <CardDescription>
                {selectedMarkerIds.length} marker{selectedMarkerIds.length !== 1 ? "s" : ""} selected
              </CardDescription>
            </CardHeader>
            <CardContent>
              {isLoadingMarkers ? (
                <div className="space-y-2">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <Skeleton key={i} className="h-8 w-full" />
                  ))}
                </div>
              ) : markers.length === 0 ? (
                <div className="text-center py-6 text-muted-foreground">
                  <FileText className="h-8 w-8 mx-auto mb-2 opacity-50" />
                  <p className="text-sm">No markers available</p>
                </div>
              ) : (
                <motion.div
                  variants={container}
                  initial="hidden"
                  animate="show"
                  className="space-y-1 max-h-[300px] overflow-y-auto"
                >
                  {markers.map((marker) => {
                    const isSelected = selectedMarkerIds.includes(marker.marker_id);
                    return (
                      <motion.button
                        key={marker.marker_id}
                        variants={item}
                        onClick={() => toggleMarker(marker.marker_id)}
                        className={cn(
                          "w-full flex items-center gap-3 p-2.5 rounded-lg text-left transition-colors",
                          isSelected
                            ? "bg-primary text-primary-foreground"
                            : "hover:bg-accent"
                        )}
                      >
                        <div
                          className={cn(
                            "h-5 w-5 rounded border flex items-center justify-center shrink-0",
                            isSelected
                              ? "bg-primary-foreground border-primary-foreground"
                              : "border-input"
                          )}
                        >
                          {isSelected && <Check className="h-3 w-3 text-primary" />}
                        </div>
                        <span className="truncate">{marker.display_name}</span>
                      </motion.button>
                    );
                  })}
                </motion.div>
              )}
            </CardContent>
          </Card>

          {/* Generate Button */}
          <Button
            className="w-full"
            size="lg"
            onClick={generateBrief}
            disabled={isGenerating || selectedMarkerIds.length === 0}
          >
            {isGenerating ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Sparkles className="mr-2 h-4 w-4" />
                Generate Brief
              </>
            )}
          </Button>
        </div>

        {/* Brief Content */}
        <div className="space-y-6">
          {!brief && !isGenerating && (
            <Card>
              <CardContent className="py-16 text-center">
                <FileText className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
                <h3 className="text-lg font-medium mb-1">No brief generated</h3>
                <p className="text-muted-foreground">
                  Select markers and click &quot;Generate Brief&quot; to create a visit summary
                </p>
              </CardContent>
            </Card>
          )}

          {isGenerating && (
            <Card>
              <CardContent className="py-16 text-center">
                <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
                <h3 className="text-lg font-medium mb-1">Generating your brief...</h3>
                <p className="text-muted-foreground">
                  This may take a moment
                </p>
              </CardContent>
            </Card>
          )}

          <AnimatePresence>
            {brief && !isGenerating && (
              <motion.div
                ref={briefRef}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-6"
              >
                {/* Export Actions */}
                <div className="flex gap-2 print:hidden">
                  <Button variant="outline" onClick={handlePrint}>
                    <Printer className="mr-2 h-4 w-4" />
                    Print
                  </Button>
                  <Button variant="outline" onClick={handleExportPDF}>
                    <Download className="mr-2 h-4 w-4" />
                    Export PDF
                  </Button>
                </div>

                {/* Brief Header */}
                <Card className="print:shadow-none print:border-0">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <FileText className="h-5 w-5" />
                      Visit Brief
                    </CardTitle>
                    <CardDescription>
                      Generated on {formatDate(new Date().toISOString())}
                      {user?.full_name && <> for {user.full_name}</>}
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex gap-4 text-sm text-muted-foreground">
                      <div className="flex items-center gap-1">
                        <Calendar className="h-4 w-4" />
                        {dateFrom && dateTo
                          ? `${formatDate(dateFrom)} - ${formatDate(dateTo)}`
                          : "All time"}
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Summary */}
                <Card className="print:shadow-none print:border-0">
                  <CardHeader>
                    <CardTitle>Summary of Notable Changes</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ul className="space-y-2">
                      {brief.summary.map((point, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span className="mt-1">•</span>
                          <span>{point}</span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>

                {/* Marker Details */}
                {brief.marker_summaries && brief.marker_summaries.length > 0 && (
                  <Card className="print:shadow-none print:border-0">
                    <CardHeader>
                      <CardTitle>Marker Details</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-4">
                        {brief.marker_summaries.map((marker) => (
                          <div
                            key={marker.marker_id}
                            className={cn(
                              "p-4 rounded-lg border",
                              marker.status === "high" && "border-destructive/50 bg-destructive/5",
                              marker.status === "low" && "border-warning/50 bg-warning/5",
                              marker.status === "normal" && "border-success/50 bg-success/5"
                            )}
                          >
                            <div className="flex items-center justify-between mb-2">
                              <h4 className="font-medium">{marker.marker_display}</h4>
                              <div className="flex items-center gap-2">
                                {marker.trend === "increasing" && (
                                  <TrendingUp className="h-4 w-4 text-destructive" />
                                )}
                                {marker.trend === "decreasing" && (
                                  <TrendingDown className="h-4 w-4 text-success" />
                                )}
                                {marker.trend === "stable" && (
                                  <Minus className="h-4 w-4 text-muted-foreground" />
                                )}
                                <span
                                  className={cn(
                                    "text-sm px-2 py-0.5 rounded",
                                    marker.status === "high" && "bg-destructive/10 text-destructive",
                                    marker.status === "low" && "bg-warning/10 text-warning",
                                    marker.status === "normal" && "bg-success/10 text-success"
                                  )}
                                >
                                  {marker.status === "high" ? "Above range" : marker.status === "low" ? "Below range" : "Normal"}
                                </span>
                              </div>
                            </div>
                            <p className="text-sm text-muted-foreground">
                              Latest: <span className="font-mono">{marker.latest_value} {marker.units}</span>
                              {marker.ref_range && (
                                <> (Ref: {marker.ref_range})</>
                              )}
                            </p>
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Questions for Clinician */}
                <Card className="border-primary/20 bg-primary/5 print:shadow-none print:border print:border-gray-200 print:bg-gray-50">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Sparkles className="h-5 w-5 text-primary" />
                      Questions to Ask Your Clinician
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ol className="space-y-3">
                      {brief.questions.map((question, idx) => (
                        <li key={idx} className="flex items-start gap-3">
                          <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary/10 flex items-center justify-center text-sm font-medium text-primary">
                            {idx + 1}
                          </span>
                          <span>{question}</span>
                        </li>
                      ))}
                    </ol>
                  </CardContent>
                </Card>

                {/* Disclaimer */}
                <Card className="border-muted bg-muted/50 print:shadow-none print:border print:border-gray-200">
                  <CardContent className="pt-6">
                    <div className="flex gap-3">
                      <AlertTriangle className="h-5 w-5 text-muted-foreground shrink-0 mt-0.5" />
                      <div>
                        <h4 className="font-medium mb-1">Important Disclaimer</h4>
                        <p className="text-sm text-muted-foreground">
                          {brief.disclaimer}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Print Styles */}
      <style jsx global>{`
        @media print {
          body * {
            visibility: hidden;
          }
          .print\\:hidden {
            display: none !important;
          }
          [class*="space-y-6"] > div:last-child,
          [class*="space-y-6"] > div:last-child * {
            visibility: visible;
          }
          [class*="space-y-6"] > div:last-child {
            position: absolute;
            left: 0;
            top: 0;
            width: 100%;
          }
        }
      `}</style>
    </div>
  );
}
