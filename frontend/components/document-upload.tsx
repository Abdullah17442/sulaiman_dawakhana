"use client";

import { useRef, useState } from "react";

const ACCEPTED_DOCUMENT_TYPES = [
  "application/pdf",
  "image/jpeg",
  "image/png",
  "image/webp",
];
const MAX_DOCUMENT_BYTES = 15 * 1024 * 1024;

export function DocumentUpload({
  disabled,
  onUpload,
}: {
  disabled?: boolean;
  onUpload: (file: File) => Promise<void>;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [fileName, setFileName] = useState("");
  const [issue, setIssue] = useState("");

  async function selectFile(file?: File) {
    setIssue("");
    if (!file) return;
    if (!ACCEPTED_DOCUMENT_TYPES.includes(file.type)) {
      setIssue("Choose a PDF, JPEG, PNG or WebP test report.");
      return;
    }
    if (file.size > MAX_DOCUMENT_BYTES) {
      setIssue("Choose a test report smaller than 15 MB.");
      return;
    }
    setFileName(file.name);
    await onUpload(file);
  }

  return (
    <div className="upload-row">
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_DOCUMENT_TYPES.join(",")}
        aria-label="Choose a test report"
        disabled={disabled}
        onChange={(event) => {
          void selectFile(event.target.files?.[0]);
          event.target.value = "";
        }}
      />
      <button type="button" disabled={disabled} onClick={() => inputRef.current?.click()}>
        + Add test report
      </button>
      {issue
        ? <span className="upload-issue" role="alert">{issue}</span>
        : <span>{fileName || "PDF, JPEG, PNG or WebP"}</span>}
    </div>
  );
}
