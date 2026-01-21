"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload,
  FileText,
  X,
  CheckCircle,
  AlertCircle,
  Loader2,
  FileJson,
  FileSpreadsheet,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { reportsApi } from "@/lib/api";
import { cn, formatBytes } from "@/lib/utils";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

type FileStatus = "pending" | "uploading" | "success" | "error";

interface UploadFile {
  id: string;
  file: File;
  status: FileStatus;
  progress: number;
  error?: string;
  reportId?: string;
}

const acceptedTypes = {
  "application/json": [".json"],
  "text/csv": [".csv"],
  "application/pdf": [".pdf"],
  "image/png": [".png"],
  "image/jpeg": [".jpg", ".jpeg"],
};

const acceptString = Object.entries(acceptedTypes)
  .flatMap(([mime, exts]) => [mime, ...exts])
  .join(",");

function getFileIcon(type: string) {
  if (type.includes("json")) return FileJson;
  if (type.includes("csv") || type.includes("spreadsheet")) return FileSpreadsheet;
  return FileText;
}

export default function UploadPage() {
  const { token } = useAuth();
  const router = useRouter();
  const [files, setFiles] = useState<UploadFile[]>([]);
  const [isDragging, setIsDragging] = useState(false);

  const addFiles = useCallback((newFiles: FileList | File[]) => {
    const fileArray = Array.from(newFiles);
    const uploadFiles: UploadFile[] = fileArray.map((file) => ({
      id: `${file.name}-${Date.now()}-${Math.random()}`,
      file,
      status: "pending" as FileStatus,
      progress: 0,
    }));
    setFiles((prev) => [...prev, ...uploadFiles]);
  }, []);

  const removeFile = useCallback((id: string) => {
    setFiles((prev) => prev.filter((f) => f.id !== id));
  }, []);

  const uploadFile = useCallback(
    async (uploadFile: UploadFile) => {
      if (!token) return;

      setFiles((prev) =>
        prev.map((f) =>
          f.id === uploadFile.id ? { ...f, status: "uploading" as FileStatus, progress: 0 } : f
        )
      );

      try {
        const report = await reportsApi.upload(token, uploadFile.file);
        setFiles((prev) =>
          prev.map((f) =>
            f.id === uploadFile.id
              ? { ...f, status: "success" as FileStatus, progress: 100, reportId: report.id }
              : f
          )
        );
      } catch (error) {
        setFiles((prev) =>
          prev.map((f) =>
            f.id === uploadFile.id
              ? {
                  ...f,
                  status: "error" as FileStatus,
                  error: error instanceof Error ? error.message : "Upload failed",
                }
              : f
          )
        );
      }
    },
    [token]
  );

  const uploadAll = useCallback(async () => {
    const pendingFiles = files.filter((f) => f.status === "pending");
    for (const file of pendingFiles) {
      await uploadFile(file);
    }
  }, [files, uploadFile]);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      if (e.dataTransfer.files.length > 0) {
        addFiles(e.dataTransfer.files);
      }
    },
    [addFiles]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleFileInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      if (e.target.files && e.target.files.length > 0) {
        addFiles(e.target.files);
      }
    },
    [addFiles]
  );

  const pendingCount = files.filter((f) => f.status === "pending").length;
  const uploadingCount = files.filter((f) => f.status === "uploading").length;
  const successCount = files.filter((f) => f.status === "success").length;
  const hasReadyForReview = files.some((f) => f.status === "success" && f.reportId);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Upload Report</h1>
        <p className="text-muted-foreground">
          Upload lab reports in JSON, CSV, or PDF format
        </p>
      </div>

      {/* Drop Zone */}
      <Card>
        <CardContent className="pt-6">
          <motion.div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            animate={{
              scale: isDragging ? 1.02 : 1,
              borderColor: isDragging ? "hsl(var(--primary))" : "hsl(var(--border))",
            }}
            className={cn(
              "relative border-2 border-dashed rounded-lg p-12 text-center transition-colors",
              isDragging && "border-primary bg-primary/5"
            )}
          >
            <input
              type="file"
              accept={acceptString}
              multiple
              onChange={handleFileInput}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            />
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="space-y-4"
            >
              <div className="mx-auto h-16 w-16 rounded-full bg-primary/10 flex items-center justify-center">
                <Upload className="h-8 w-8 text-primary" />
              </div>
              <div>
                <p className="text-lg font-medium">
                  {isDragging ? "Drop files here" : "Drag and drop files here"}
                </p>
                <p className="text-sm text-muted-foreground">
                  or click to browse your computer
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 text-xs text-muted-foreground">
                <span className="px-2 py-1 bg-muted rounded">JSON</span>
                <span className="px-2 py-1 bg-muted rounded">CSV</span>
                <span className="px-2 py-1 bg-muted rounded">PDF</span>
                <span className="px-2 py-1 bg-muted rounded">PNG/JPG</span>
              </div>
            </motion.div>
          </motion.div>
        </CardContent>
      </Card>

      {/* File List */}
      {files.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Files</CardTitle>
                <CardDescription>
                  {pendingCount > 0 && `${pendingCount} pending`}
                  {uploadingCount > 0 && ` · ${uploadingCount} uploading`}
                  {successCount > 0 && ` · ${successCount} completed`}
                </CardDescription>
              </div>
              <div className="flex gap-2">
                {pendingCount > 0 && (
                  <Button onClick={uploadAll} disabled={uploadingCount > 0}>
                    {uploadingCount > 0 ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Uploading...
                      </>
                    ) : (
                      <>
                        <Upload className="mr-2 h-4 w-4" />
                        Upload All
                      </>
                    )}
                  </Button>
                )}
                {hasReadyForReview && (
                  <Button variant="outline" onClick={() => router.push("/reports")}>
                    View Reports
                  </Button>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <AnimatePresence mode="popLayout">
              <div className="space-y-3">
                {files.map((file) => {
                  const Icon = getFileIcon(file.file.type);
                  return (
                    <motion.div
                      key={file.id}
                      layout
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, x: -10 }}
                      className={cn(
                        "flex items-center gap-4 p-4 rounded-lg border",
                        file.status === "success" && "border-success bg-success/5",
                        file.status === "error" && "border-destructive bg-destructive/5"
                      )}
                    >
                      <div className="h-10 w-10 rounded-lg bg-muted flex items-center justify-center shrink-0">
                        <Icon className="h-5 w-5 text-muted-foreground" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium truncate">{file.file.name}</p>
                        <p className="text-sm text-muted-foreground">
                          {formatBytes(file.file.size)}
                          {file.error && (
                            <span className="text-destructive ml-2">{file.error}</span>
                          )}
                        </p>
                        {file.status === "uploading" && (
                          <div className="mt-2 h-1.5 w-full bg-muted rounded-full overflow-hidden">
                            <motion.div
                              className="h-full bg-primary"
                              initial={{ width: 0 }}
                              animate={{ width: "100%" }}
                              transition={{ duration: 2, ease: "easeInOut" }}
                            />
                          </div>
                        )}
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {file.status === "pending" && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => uploadFile(file)}
                          >
                            Upload
                          </Button>
                        )}
                        {file.status === "uploading" && (
                          <Loader2 className="h-5 w-5 animate-spin text-primary" />
                        )}
                        {file.status === "success" && (
                          <CheckCircle className="h-5 w-5 text-success" />
                        )}
                        {file.status === "error" && (
                          <AlertCircle className="h-5 w-5 text-destructive" />
                        )}
                        {file.status !== "uploading" && (
                          <Button
                            size="icon"
                            variant="ghost"
                            onClick={() => removeFile(file.id)}
                          >
                            <X className="h-4 w-4" />
                          </Button>
                        )}
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </AnimatePresence>
          </CardContent>
        </Card>
      )}

      {/* Demo Data Info */}
      <Card className="border-muted bg-muted/50">
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
              <FileJson className="h-5 w-5 text-primary" />
            </div>
            <div>
              <h3 className="font-medium mb-1">Demo Data Format</h3>
              <p className="text-sm text-muted-foreground mb-3">
                Upload a JSON file with this structure to test the extraction:
              </p>
              <pre className="text-xs bg-background p-3 rounded-md overflow-x-auto">
{`{
  "collected_date": "2024-01-15",
  "results": [
    {
      "name": "Hemoglobin",
      "value": 14.2,
      "units": "g/dL",
      "ref_low": 12.0,
      "ref_high": 17.5
    }
  ]
}`}
              </pre>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
