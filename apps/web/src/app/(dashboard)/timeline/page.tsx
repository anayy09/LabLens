"use client";

import { useEffect, useState, useMemo } from "react";
import { useSearchParams } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ReferenceArea,
} from "recharts";
import {
  Activity,
  Search,
  Calendar,
  AlertTriangle,
  TrendingUp,
  TrendingDown,
  Minus,
  Info,
  ChevronRight,
  Loader2,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { markersApi, aiApi, MarkerInfo, LabResult, AIExplanation } from "@/lib/api";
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

export default function TimelinePage() {
  const { token } = useAuth();
  const searchParams = useSearchParams();
  const initialMarker = searchParams.get("marker") || "";

  const [markers, setMarkers] = useState<MarkerInfo[]>([]);
  const [selectedMarkerId, setSelectedMarkerId] = useState(initialMarker);
  const [timeline, setTimeline] = useState<LabResult[]>([]);
  const [isLoadingMarkers, setIsLoadingMarkers] = useState(true);
  const [isLoadingTimeline, setIsLoadingTimeline] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  
  // AI explanation
  const [explanation, setExplanation] = useState<AIExplanation | null>(null);
  const [isLoadingExplanation, setIsLoadingExplanation] = useState(false);

  // Load markers list
  useEffect(() => {
    if (!token) return;
    markersApi
      .list(token)
      .then((data) => setMarkers(Array.isArray(data) ? data : []))
      .catch((error) => {
        console.error(error);
        setMarkers([]);
      })
      .finally(() => setIsLoadingMarkers(false));
  }, [token]);

  // Load timeline when marker selected
  useEffect(() => {
    if (!token || !selectedMarkerId) {
      setTimeline([]);
      return;
    }
    setIsLoadingTimeline(true);
    markersApi
      .getTimeline(token, selectedMarkerId, dateFrom || undefined, dateTo || undefined)
      .then((data) => setTimeline(Array.isArray(data) ? data : []))
      .catch((error) => {
        console.error(error);
        setTimeline([]);
      })
      .finally(() => setIsLoadingTimeline(false));
  }, [token, selectedMarkerId, dateFrom, dateTo]);

  // Reset explanation when marker changes
  useEffect(() => {
    setExplanation(null);
  }, [selectedMarkerId]);

  const filteredMarkers = useMemo(() => {
    if (!searchQuery) return markers;
    const q = searchQuery.toLowerCase();
    return markers.filter(
      (m) =>
        m.display_name.toLowerCase().includes(q) ||
        m.marker_id.toLowerCase().includes(q)
    );
  }, [markers, searchQuery]);

  const selectedMarker = markers.find((m) => m.marker_id === selectedMarkerId);

  const chartData = useMemo(() => {
    return timeline
      .slice()
      .sort((a, b) => new Date(a.collected_date).getTime() - new Date(b.collected_date).getTime())
      .map((r) => ({
        date: r.collected_date,
        value: r.value,
        refLow: r.ref_low,
        refHigh: r.ref_high,
      }));
  }, [timeline]);

  const latestResult = timeline.length > 0 ? timeline[timeline.length - 1] : null;
  const refLow = latestResult?.ref_low ?? chartData[0]?.refLow;
  const refHigh = latestResult?.ref_high ?? chartData[0]?.refHigh;

  const handleExplain = async () => {
    if (!token || !selectedMarkerId || timeline.length === 0) return;
    setIsLoadingExplanation(true);
    try {
      const recentValues = timeline.slice(-5).map((r) => r.value);
      const result = await aiApi.explainMarker(token, {
        marker_id: selectedMarkerId,
        recent_values: recentValues,
        ref_low: refLow ?? undefined,
        ref_high: refHigh ?? undefined,
        units: latestResult?.units ?? "",
      });
      setExplanation(result);
    } catch (error) {
      console.error("Failed to get explanation:", error);
    } finally {
      setIsLoadingExplanation(false);
    }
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
        <h1 className="text-3xl font-bold tracking-tight">Timeline</h1>
        <p className="text-muted-foreground">
          Track your lab markers over time
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[300px,1fr]">
        {/* Marker Selector Sidebar */}
        <Card className="h-fit">
          <CardHeader>
            <CardTitle>Select Marker</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search markers..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9"
              />
            </div>

            {isLoadingMarkers ? (
              <div className="space-y-2">
                {[1, 2, 3, 4, 5].map((i) => (
                  <Skeleton key={i} className="h-10 w-full" />
                ))}
              </div>
            ) : filteredMarkers.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <Activity className="h-8 w-8 mx-auto mb-2 opacity-50" />
                <p className="text-sm">No markers found</p>
              </div>
            ) : (
              <motion.div
                variants={container}
                initial="hidden"
                animate="show"
                className="space-y-1 max-h-[400px] overflow-y-auto"
              >
                {filteredMarkers.map((marker) => (
                  <motion.button
                    key={marker.marker_id}
                    variants={item}
                    onClick={() => setSelectedMarkerId(marker.marker_id)}
                    className={cn(
                      "w-full flex items-center justify-between p-2.5 rounded-lg text-left transition-colors",
                      selectedMarkerId === marker.marker_id
                        ? "bg-primary text-primary-foreground"
                        : "hover:bg-accent"
                    )}
                  >
                    <span className="truncate">{marker.display_name}</span>
                    <ChevronRight className="h-4 w-4 shrink-0 opacity-50" />
                  </motion.button>
                ))}
              </motion.div>
            )}
          </CardContent>
        </Card>

        {/* Main Content */}
        <div className="space-y-6">
          {/* Date Filters */}
          {selectedMarkerId && (
            <Card>
              <CardContent className="pt-6">
                <div className="flex flex-wrap gap-4 items-end">
                  <div className="space-y-1.5">
                    <Label>From</Label>
                    <Input
                      type="date"
                      value={dateFrom}
                      onChange={(e) => setDateFrom(e.target.value)}
                      className="w-40"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label>To</Label>
                    <Input
                      type="date"
                      value={dateTo}
                      onChange={(e) => setDateTo(e.target.value)}
                      className="w-40"
                    />
                  </div>
                  {(dateFrom || dateTo) && (
                    <Button
                      variant="ghost"
                      onClick={() => {
                        setDateFrom("");
                        setDateTo("");
                      }}
                    >
                      Clear
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Chart */}
          {!selectedMarkerId ? (
            <Card>
              <CardContent className="py-16 text-center">
                <Activity className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
                <h3 className="text-lg font-medium mb-1">Select a marker</h3>
                <p className="text-muted-foreground">
                  Choose a marker from the list to view its timeline
                </p>
              </CardContent>
            </Card>
          ) : isLoadingTimeline ? (
            <Card>
              <CardHeader>
                <Skeleton className="h-6 w-48" />
              </CardHeader>
              <CardContent>
                <Skeleton className="h-[300px] w-full" />
              </CardContent>
            </Card>
          ) : timeline.length === 0 ? (
            <Card>
              <CardContent className="py-16 text-center">
                <Calendar className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
                <h3 className="text-lg font-medium mb-1">No data available</h3>
                <p className="text-muted-foreground">
                  No results found for this marker in the selected date range
                </p>
              </CardContent>
            </Card>
          ) : (
            <>
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>{selectedMarker?.display_name}</CardTitle>
                      <CardDescription>
                        {timeline.length} result{timeline.length !== 1 ? "s" : ""}
                        {refLow !== null && refHigh !== null && (
                          <> · Reference: {refLow}–{refHigh} {latestResult?.units}</>
                        )}
                      </CardDescription>
                    </div>
                    <Button
                      variant="outline"
                      onClick={handleExplain}
                      disabled={isLoadingExplanation}
                    >
                      {isLoadingExplanation ? (
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      ) : (
                        <Sparkles className="mr-2 h-4 w-4" />
                      )}
                      Explain
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={chartData} margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                        <XAxis
                          dataKey="date"
                          tickFormatter={(v) => formatDate(v)}
                          className="text-xs"
                        />
                        <YAxis className="text-xs" />
                        <Tooltip
                          content={({ active, payload }) => {
                            if (!active || !payload?.length) return null;
                            const data = payload[0].payload;
                            return (
                              <div className="bg-popover border rounded-lg p-3 shadow-lg">
                                <p className="font-medium">{formatDate(data.date)}</p>
                                <p className="text-sm">
                                  Value: <span className="font-mono">{data.value}</span>
                                </p>
                                {data.refLow !== null && data.refHigh !== null && (
                                  <p className="text-xs text-muted-foreground">
                                    Ref: {data.refLow}–{data.refHigh}
                                  </p>
                                )}
                              </div>
                            );
                          }}
                        />
                        {refLow !== null && refHigh !== null && (
                          <ReferenceArea
                            y1={refLow}
                            y2={refHigh}
                            fill="hsl(var(--success))"
                            fillOpacity={0.1}
                          />
                        )}
                        {refLow !== null && (
                          <ReferenceLine
                            y={refLow}
                            stroke="hsl(var(--success))"
                            strokeDasharray="3 3"
                            label={{ value: "Low", position: "left", className: "text-xs fill-success" }}
                          />
                        )}
                        {refHigh !== null && (
                          <ReferenceLine
                            y={refHigh}
                            stroke="hsl(var(--success))"
                            strokeDasharray="3 3"
                            label={{ value: "High", position: "left", className: "text-xs fill-success" }}
                          />
                        )}
                        <Line
                          type="monotone"
                          dataKey="value"
                          stroke="hsl(var(--primary))"
                          strokeWidth={2}
                          dot={{ fill: "hsl(var(--primary))", strokeWidth: 2 }}
                          activeDot={{ r: 6 }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </CardContent>
              </Card>

              {/* AI Explanation */}
              <AnimatePresence>
                {explanation && (
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -20 }}
                  >
                    <Card className="border-primary/20 bg-primary/5">
                      <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                          <Sparkles className="h-5 w-5 text-primary" />
                          AI Explanation
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <div>
                          <h4 className="font-medium mb-1">What is this marker?</h4>
                          <p className="text-sm text-muted-foreground">
                            {explanation.explanation}
                          </p>
                        </div>
                        <div>
                          <h4 className="font-medium mb-1">What does this generally mean?</h4>
                          <p className="text-sm text-muted-foreground">
                            {explanation.what_it_means}
                          </p>
                        </div>
                        <div>
                          <h4 className="font-medium mb-1">When to ask your doctor</h4>
                          <p className="text-sm text-muted-foreground">
                            {explanation.when_to_ask_doctor}
                          </p>
                        </div>
                        <div className="pt-2 border-t">
                          <p className="text-xs text-muted-foreground italic">
                            {explanation.disclaimer}
                          </p>
                        </div>
                      </CardContent>
                    </Card>
                  </motion.div>
                )}
              </AnimatePresence>

              {/* Results Table */}
              <Card>
                <CardHeader>
                  <CardTitle>All Results</CardTitle>
                </CardHeader>
                <CardContent>
                  <motion.div
                    variants={container}
                    initial="hidden"
                    animate="show"
                    className="space-y-2"
                  >
                    {timeline
                      .slice()
                      .sort((a, b) => new Date(b.collected_date).getTime() - new Date(a.collected_date).getTime())
                      .map((result, idx) => {
                        const prev = timeline[idx + 1];
                        const delta = prev ? ((result.value - prev.value) / prev.value) * 100 : null;
                        const isOutOfRange =
                          (result.ref_low !== null && result.value < result.ref_low) ||
                          (result.ref_high !== null && result.value > result.ref_high);

                        return (
                          <motion.div
                            key={result.id}
                            variants={item}
                            className={cn(
                              "flex items-center justify-between p-4 rounded-lg border",
                              isOutOfRange && "border-warning bg-warning/5"
                            )}
                          >
                            <div>
                              <p className="font-medium">{formatDate(result.collected_date)}</p>
                              <p className="text-sm text-muted-foreground">
                                Reference: {result.ref_low ?? "—"}–{result.ref_high ?? "—"} {result.units}
                              </p>
                            </div>
                            <div className="flex items-center gap-4">
                              {delta !== null && (
                                <span
                                  className={cn(
                                    "text-sm font-medium flex items-center gap-1",
                                    delta > 0 ? "text-destructive" : delta < 0 ? "text-success" : "text-muted-foreground"
                                  )}
                                >
                                  {delta > 0 ? (
                                    <TrendingUp className="h-4 w-4" />
                                  ) : delta < 0 ? (
                                    <TrendingDown className="h-4 w-4" />
                                  ) : (
                                    <Minus className="h-4 w-4" />
                                  )}
                                  {delta > 0 ? "+" : ""}
                                  {delta.toFixed(1)}%
                                </span>
                              )}
                              <span className="font-mono text-lg">
                                {result.value} {result.units}
                              </span>
                              {isOutOfRange && (
                                <AlertTriangle className="h-5 w-5 text-warning" />
                              )}
                            </div>
                          </motion.div>
                        );
                      })}
                  </motion.div>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
