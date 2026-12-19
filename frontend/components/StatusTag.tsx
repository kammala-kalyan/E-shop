import type { Status } from "@/lib/types";

const LABELS: Record<Status, string> = {
  generating: "Generating", needs_review: "Needs review", published: "Published", rejected: "Rejected", failed: "Failed",
};

export default function StatusTag({ status }: { status: Status }) {
  return <span className={`tag ${status}`}>{LABELS[status]}</span>;
}
