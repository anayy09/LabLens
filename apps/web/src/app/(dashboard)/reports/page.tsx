"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  FileText,
  Upload,
  Clock,
  CheckCircle,
  AlertCircle,
  Loader2,
  MoreHorizontal,
  Eye,
  Trash2,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { reportsApi, Report } from "@/lib/api";
import { formatDate, cn } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

const statusConfig = {
  pending: {
    icon: Clock,
    label: "Pending",
    className: "text-yellow-600 bg-yellow-100 dark:bg-yellow-900/30",
  },
  processing: {
    icon: Loader2,
    label: "Processing",
    className: "text-blue-600 bg-blue-100 dark:bg-blue-900/30",
  },
  extracted: {
    icon: AlertCircle,
    label: "Ready for Review",
    className: "text-orange-600 bg-orange-100 dark:bg-orange-900/30",
  },
  ready_for_review: {
    icon: AlertCircle,
    label: "Ready for Review",
    className: "text-orange-600 bg-orange-100 dark:bg-orange-900/30",
  },
  approved: {
    icon: CheckCircle,
    label: "Approved",
    className: "text-green-600 bg-green-100 dark:bg-green-900/30",
  },
  failed: {
    icon: AlertCircle,
    label: "Failed",
    className: "text-red-600 bg-red-100 dark:bg-red-900/30",
  },
};

function ReportStatusBadge({ status }: { status: string }) {
  const config = statusConfig[status as keyof typeof statusConfig] || statusConfig.pending;
  const Icon = config.icon;
  const isAnimated = status === "processing";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium",
        config.className
      )}
    >
      <Icon className={cn("h-3.5 w-3.5", isAnimated && "animate-spin")} />
      {config.label}
    </span>
  );
}

export default function ReportsPage() {
  const { token } = useAuth();
  const [reports, setReports] = useState<Report[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const fetchReports = async () => {
    if (!token) return;
    try {
      const data = await reportsApi.list(token);
      setReports(Array.isArray(data) ? data : []);
    } catch (error) {
      console.error("Failed to fetch reports:", error);
      setReports([]);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
    // Polling for status updates
    const interval = setInterval(() => {
      const hasProcessing = reports.some(
        (r) => r.status === "pending" || r.status === "processing"
      );
      if (hasProcessing) {
        fetchReports();
      }
    }, 3000);
    return () => clearInterval(interval);
  }, [token, reports.length]);

  const handleDelete = async (reportId: string) => {
    if (!token) return;
    if (!confirm("Are you sure you want to delete this report?")) return;
    try {
      await reportsApi.delete(token, reportId);
      setReports((prev) => prev.filter((r) => r.id !== reportId));
    } catch (error) {
      console.error("Failed to delete report:", error);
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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Reports</h1>
          <p className="text-muted-foreground">
            Manage your uploaded lab reports
          </p>
        </div>
        <Button asChild>
          <Link href="/upload">
            <Upload className="mr-2 h-4 w-4" />
            Upload Report
          </Link>
        </Button>
      </div>

      {/* Reports List */}
      <Card>
        <CardHeader>
          <CardTitle>All Reports</CardTitle>
          <CardDescription>
            {reports.length} report{reports.length !== 1 ? "s" : ""} uploaded
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-4">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-20 w-full" />
              ))}
            </div>
          ) : reports.length === 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-12"
            >
              <FileText className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
              <h3 className="text-lg font-medium mb-1">No reports yet</h3>
              <p className="text-muted-foreground mb-4">
                Upload your first lab report to get started
              </p>
              <Button asChild>
                <Link href="/upload">
                  <Upload className="mr-2 h-4 w-4" />
                  Upload Report
                </Link>
              </Button>
            </motion.div>
          ) : (
            <motion.div
              variants={container}
              initial="hidden"
              animate="show"
              className="space-y-3"
            >
              {reports.map((report) => (
                <motion.div
                  key={report.id}
                  variants={item}
                  whileHover={{ scale: 1.005 }}
                  className="flex items-center justify-between p-4 rounded-lg border bg-card hover:bg-accent/30 transition-colors"
                >
                  <div className="flex items-center gap-4">
                    <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                      <FileText className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <p className="font-medium">{report.original_filename}</p>
                      <p className="text-sm text-muted-foreground">
                        Uploaded {formatDate(report.uploaded_at)}
                        {report.result_count !== undefined && (
                          <> · {report.result_count} marker{report.result_count !== 1 ? "s" : ""}</>
                        )}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <ReportStatusBadge status={report.status} />

                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon">
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        {(report.status === "extracted" || report.status === "ready_for_review") && (
                          <DropdownMenuItem asChild>
                            <Link href={`/reports/${report.id}/review`}>
                              <Eye className="mr-2 h-4 w-4" />
                              Review & Approve
                            </Link>
                          </DropdownMenuItem>
                        )}
                        {report.status === "approved" && (
                          <DropdownMenuItem asChild>
                            <Link href={`/reports/${report.id}`}>
                              <Eye className="mr-2 h-4 w-4" />
                              View Results
                            </Link>
                          </DropdownMenuItem>
                        )}
                        <DropdownMenuItem
                          onClick={() => handleDelete(report.id)}
                          className="text-destructive focus:text-destructive"
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          Delete
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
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
