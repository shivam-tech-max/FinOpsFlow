import { useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FileUp, Loader2, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import { apiUpload } from "@/lib/api";
import type { ImportResult } from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

// CSV bill import: accepts the canonical headers (date, provider, service,
// region, amount) plus common AWS/GCP/Azure export spellings.
export default function CsvUploadModal() {
  const qc = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const upload = useMutation({
    mutationFn: (f: File) => {
      const fd = new FormData();
      fd.append("file", f);
      return apiUpload<ImportResult>("/costs/import", fd);
    },
    onSuccess: (res) => {
      void qc.invalidateQueries();
      toast.success(
        `Imported ${res.imported} rows${res.failed > 0 ? `, ${res.failed} skipped` : ""}`,
      );
      setFile(null);
      if (inputRef.current) inputRef.current.value = "";
    },
    onError: () => toast.error("Import failed — check the CSV and try again"),
  });

  return (
    <Dialog
      onOpenChange={(o) => {
        if (!o) {
          setFile(null);
          if (inputRef.current) inputRef.current.value = "";
        }
      }}
    >
      <DialogTrigger
        render={
          <Button variant="outline" data-testid="upload-csv-button">
            <FileUp className="size-4" />
            Import CSV
          </Button>
        }
      />
      <DialogContent data-testid="csv-upload-dialog" className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Import a cloud bill</DialogTitle>
          <DialogDescription>
            Upload a CSV export from AWS, GCP or Azure. Expected headers:{" "}
            <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">
              date, provider, service, region, amount
            </code>{" "}
            — common aliases like <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">unblended_cost</code>{" "}
            or <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">product_name</code> are mapped automatically.
          </DialogDescription>
        </DialogHeader>

        <label
          htmlFor="csv-file-input"
          className="mt-2 flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-6 py-10 text-center transition-colors hover:border-blue-400 hover:bg-blue-50/50"
          data-testid="csv-dropzone"
        >
          <UploadCloud className="size-8 text-slate-400" />
          <span className="text-sm font-medium text-slate-700">
            {file ? file.name : "Choose a CSV file"}
          </span>
          <span className="text-xs text-slate-500">Up to 10 MB</span>
          <input
            id="csv-file-input"
            ref={inputRef}
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            data-testid="csv-file-input"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </label>

        {upload.isError && (
          <p className="text-sm text-red-600" data-testid="csv-upload-error">
            {(upload.error as Error).message}
          </p>
        )}

        <DialogFooter>
          <Button
            data-testid="csv-upload-submit"
            disabled={!file || upload.isPending}
            onClick={() => file && upload.mutate(file)}
          >
            {upload.isPending ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Importing…
              </>
            ) : (
              "Import rows"
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
