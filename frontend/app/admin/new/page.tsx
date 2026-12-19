"use client";

import { useRouter } from "next/navigation";
import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { token } from "@/lib/firebase";
import type { CategorySchema, FieldError, FormField } from "@/lib/types";

const TONES = ["professional", "friendly", "premium"];
const GROUPS: [string, string, (f: FormField) => boolean][] = [
  ["Required", "", (f) => f.required],
  ["Used in the description", "Leave out anything you don't know.", (f) => !f.required && f.kind === "must"],
  ["Shown in the specs table only", "", (f) => !f.required && f.kind === "table"],
  ["Internal, never shown", "Notes only help decide what to lead with.", (f) => !f.required && f.kind === "internal"],
];
const EXAMPLE = `{
  "product": { "category": "smartphone", "name": "…" },
  "settings": { "tone": "friendly", "temperature": 0.5 }
}`;

type Values = Record<string, string>;

/** Form inputs hold text. Convert to JSON types and drop blanks. */
function toProduct(values: Values, schema: CategorySchema) {
  const out: Record<string, unknown> = { category: schema.category };
  for (const f of schema.fields) {
    const v = values[f.name]?.trim();
    if (!v) continue;
    out[f.name] = f.type === "boolean" ? v === "true" : f.type === "string" ? v : Number(v);
  }
  return out;
}

/** Accepts {product, settings} or just the product. */
function parseJson(text: string) {
  let data;
  try {
    data = JSON.parse(text);
  } catch (e) {
    throw new Error(`This isn't valid JSON. ${(e as Error).message}`);
  }
  if (typeof data !== "object" || data === null || Array.isArray(data)) throw new Error("The JSON must be one product object.");
  const wrapped = typeof data.product === "object" && data.product !== null;
  return { product: wrapped ? data.product : data, settings: wrapped ? data.settings ?? {} : {} };
}

export default function NewProduct() {
  const router = useRouter();
  const [schemas, setSchemas] = useState<CategorySchema[]>([]);
  const [category, setCategory] = useState("");
  const [values, setValues] = useState<Values>({});
  const [tone, setTone] = useState("professional");
  const [temperature, setTemperature] = useState(0.5);
  const [mode, setMode] = useState<"json" | "form">("json");
  const [json, setJson] = useState("");
  const [errors, setErrors] = useState<FieldError[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const s = await api<CategorySchema[]>("/admin/schema", { token: await token() });
        setSchemas(s);
        setCategory(s[0].category);
      } catch (e) {
        setMessage((e as ApiError).message);
      }
    })();
  }, []);

  const schema = schemas.find((s) => s.category === category);
  const errorFor = (name: string) => errors.find((e) => e.field === name)?.message;

  function switchMode(next: "json" | "form") {
    setMessage("");
    setErrors([]);
    if (next === "json" && schema) {
      setJson(JSON.stringify({ product: toProduct(values, schema), settings: { tone, temperature } }, null, 2));
    } else if (json.trim()) {
      try {
        const { product, settings } = parseJson(json);
        if (schemas.some((s) => s.category === product.category)) setCategory(product.category);
        setValues(Object.fromEntries(Object.entries(product).filter(([, v]) => v !== null).map(([k, v]) => [k, String(v)])));
        if (TONES.includes(settings.tone)) setTone(settings.tone);
        if (typeof settings.temperature === "number") setTemperature(settings.temperature);
      } catch (e) {
        setMessage((e as Error).message);
        return;
      }
    }
    setMode(next);
  }

  async function upload(e: ChangeEvent<HTMLInputElement>) {
    const input = e.target;
    const file = input.files?.[0];
    if (file) setJson(await file.text());
    input.value = "";
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!schema) return;
    setBusy(true);
    setErrors([]);
    setMessage("");
    try {
      const body = mode === "json" ? parseJson(json) : { product: toProduct(values, schema), settings: { tone, temperature } };
      const { id } = await api<{ id: string }>("/admin/products", { body, token: await token() });
      router.push(`/admin/products/${id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors(err.fields);
        const removed = err.removed.map((r) => `"${r.removed}" was removed from ${r.field} because it looks like an instruction to the AI.`);
        setMessage([err.message, ...removed].join(" "));
      } else {
        setMessage((err as Error).message);
      }
      setBusy(false);
    }
  }

  function input(f: FormField) {
    const common = {
      id: f.name,
      value: values[f.name] ?? "",
      "aria-invalid": !!errorFor(f.name),
      onChange: (e: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setValues((v) => ({ ...v, [f.name]: e.target.value })),
    };
    if (f.type === "boolean" || f.options) {
      const options = f.options?.map((o) => [o, o]) ?? [["true", "Yes"], ["false", "No"]];
      return (
        <select {...common}>
          <option value="">Not specified</option>
          {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      );
    }
    return f.type === "string"
      ? <input {...common} maxLength={f.max_length ?? undefined} />
      : <input {...common} type="number" step={f.type === "integer" ? 1 : "any"} />;
  }

  return (
    <form className="new-product" onSubmit={submit} noValidate>
      <h1>Add product</h1>
      <div className="tabs" role="group" aria-label="Input method">
        <button type="button" aria-pressed={mode === "json"} onClick={() => mode !== "json" && switchMode("json")}>JSON</button>
        <button type="button" aria-pressed={mode === "form"} onClick={() => mode !== "form" && switchMode("form")}>Form</button>
      </div>

      {mode === "json" && (
        <>
          <label htmlFor="json">Product JSON</label>
          <textarea id="json" rows={20} spellCheck={false} value={json} placeholder={EXAMPLE} onChange={(e) => setJson(e.target.value)} />
          <label className="file">Or choose a file<input type="file" accept=".json,application/json" onChange={upload} /></label>
        </>
      )}

      {mode === "form" && schema && (
        <>
          <label className="field">Category
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              {schemas.map((s) => <option key={s.category} value={s.category}>{s.label}</option>)}
            </select>
          </label>
          {GROUPS.map(([title, hint, match]) => (
            <fieldset key={title}>
              <legend>{title}</legend>
              {hint && <p className="muted">{hint}</p>}
              <div className="grid">
                {schema.fields.filter(match).map((f) => (
                  <div className="field" key={f.name}>
                    <label htmlFor={f.name}>{f.label}{f.unit && ` (${f.unit})`}</label>
                    {input(f)}
                    {errorFor(f.name) && <span className="field-error">{errorFor(f.name)}</span>}
                  </div>
                ))}
              </div>
            </fieldset>
          ))}
          <fieldset>
            <legend>Writing style</legend>
            <div className="grid">
              <label className="field">Tone
                <select value={tone} onChange={(e) => setTone(e.target.value)}>{TONES.map((t) => <option key={t}>{t}</option>)}</select>
              </label>
              <label className="field">Temperature: {temperature}
                <input type="range" min={0} max={1} step={0.1} value={temperature} onChange={(e) => setTemperature(Number(e.target.value))} />
              </label>
            </div>
          </fieldset>
        </>
      )}

      {message && (
        <div className="notice bad" role="alert">
          <p>{message}</p>
          {errors.length > 0 && <ul>{errors.map((e, i) => <li key={i}><strong>{e.field}</strong>: {e.message}</li>)}</ul>}
        </div>
      )}
      <button disabled={busy || !schema || (mode === "json" && !json.trim())}>{busy ? "Checking…" : "Generate content"}</button>
    </form>
  );
}
