export type Fact = { field: string; label: string; value: string; kind: string; is_flag: boolean };
export type Mistake = { kind: string; text: string; reason: string };
export type Item = { part: string; text: string; fields: string[] };
export type SectionName = "seo" | "title" | "bullets" | "body";
export type Section = {
  state: "todo" | "draft" | "code_ok" | "verified" | "exhausted";
  rewrites: number;
  items: Item[];
  history: Mistake[];
};
export type Status = "generating" | "needs_review" | "published" | "rejected" | "failed";

export type ProductDoc = {
  id: string;
  created_at: string;
  status: Status;
  product: Record<string, unknown> & { name: string; brand: string; category: string };
  facts: Record<string, Fact>;
  settings: { tone: string; temperature: number };
  injection_log: { field: string; removed: string }[];
  sections: Partial<Record<SectionName, Section>>;
  progress: string[];
  usage: { role: string; model: string; seconds: number; input_tokens: number; output_tokens: number }[];
  review: { mistakes: Record<string, Mistake[]>; missing: string[] } | null;
  error: string | null;
};

type ProductBase = { id: string; name: string; brand: string; category: string; cost: string };
export type ProductCard = ProductBase & { title: string; specs: { label: string; value: string }[] };
export type ProductPage = ProductBase & {
  content: {
    title: string;
    bullets: string[];
    description: string;
    seo: { title: string; description: string; keywords: string[] };
  };
  specs: { label: string; value: string }[];
};

export type FormField = {
  name: string;
  label: string;
  kind: "must" | "table" | "internal";
  unit: string;
  type: "string" | "integer" | "number" | "boolean";
  required: boolean;
  options: string[] | null;
  max_length: number | null;
};
export type CategorySchema = { category: string; label: string; fields: FormField[] };
export type FieldError = { field: string; message: string };
