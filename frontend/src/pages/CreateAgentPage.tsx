import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { UploadCloud } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button, Card, Input, Textarea } from "../components/ui";
import { createAgent } from "../lib/api";

const allowedTypes = [
  "application/pdf",
  "text/csv",
  "application/csv",
  "application/vnd.ms-excel",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
];

function hasAllowedExtension(file?: File) {
  return Boolean(file?.name.toLowerCase().match(/\.(pdf|csv|xlsx)$/));
}

const schema = z.object({
  name: z.string().min(1, "Name is required"),
  description: z.string().min(1, "Description is required"),
  pdf: z
    .custom<FileList>()
    .refine((files) => files?.length === 1, "Knowledge file is required")
    .refine((files) => allowedTypes.includes(files?.[0]?.type ?? "") && hasAllowedExtension(files?.[0]), "Only PDF, CSV, and XLSX files are accepted")
    .refine((files) => files?.[0]?.size <= 50 * 1024 * 1024, "Maximum file size is 50MB"),
});

type FormValues = z.infer<typeof schema>;

export function CreateAgentPage() {
  const navigate = useNavigate();
  const form = useForm<FormValues>({ resolver: zodResolver(schema) });
  const selectedFile = form.watch("pdf");
  const mutation = useMutation({
    mutationFn: (values: FormValues) => createAgent({ name: values.name, description: values.description, pdf: values.pdf[0] }),
    onSuccess: (agent) => navigate(`/agents/${agent.id}`),
  });

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold">Create Agent</h1>
        <p className="text-sm text-muted-foreground">Upload a private PDF, CSV, or Excel knowledge base and generate an embeddable widget.</p>
      </div>
      <Card className="p-5">
        <form className="grid gap-5" onSubmit={form.handleSubmit((values) => mutation.mutate(values))}>
          <label className="grid gap-2">
            <span className="text-sm font-medium">Agent Name</span>
            <Input {...form.register("name")} />
            {form.formState.errors.name && <span className="text-sm text-destructive">{form.formState.errors.name.message}</span>}
          </label>
          <label className="grid gap-2">
            <span className="text-sm font-medium">Description</span>
            <Textarea {...form.register("description")} />
            {form.formState.errors.description && <span className="text-sm text-destructive">{form.formState.errors.description.message}</span>}
          </label>
          <Controller
            name="pdf"
            control={form.control}
            render={({ field: { onChange, ref } }) => (
              <label className="grid cursor-pointer gap-2 rounded-lg border border-dashed border-border p-6 text-center">
                <UploadCloud className="mx-auto text-primary" />
                <span className="text-sm font-medium">Knowledge Base File</span>
                <span className="text-xs text-muted-foreground">PDF, CSV, or XLSX, up to 50MB</span>
                <input
                  ref={ref}
                  className="sr-only"
                  type="file"
                  accept=".pdf,.csv,.xlsx,application/pdf,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                  onChange={(event) => onChange(event.target.files)}
                />
              </label>
            )}
          />
          {selectedFile?.length > 0 && (
            <span className="text-sm text-muted-foreground">Selected file: {selectedFile[0]?.name}</span>
          )}
          {form.formState.errors.pdf && <span className="text-sm text-destructive">{form.formState.errors.pdf.message}</span>}
          {mutation.isError && <span className="text-sm text-destructive">Agent creation failed. Check backend logs for processing details.</span>}
          <Button disabled={mutation.isPending}>{mutation.isPending ? "Creating..." : "Create Agent"}</Button>
        </form>
      </Card>
    </div>
  );
}
