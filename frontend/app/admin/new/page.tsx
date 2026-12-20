"use client";

import { useRouter } from "next/navigation";
import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { token } from "@/lib/firebase";
import type { FieldError, FormField, FormSchema } from "@/lib/types";

type Group = [string, string, (f: FormField) => boolean];
const REQUIRED: Group = ["Required", "Any category works, such as running shoes or sofas.", (f) => f.required];
const OPTIONAL: Group[] = [
  ["Optional", "Leave out anything you don't know.", (f) => !f.required && f.kind !== "internal"],
  ["Internal, never shown", "Notes only help decide what to lead with.", (f) => f.kind === "internal"],
];
const EXAMPLE = `{
  "product": {
    "category": "running shoes", "name": "Stride 2", "brand": "Orrin", "cost": 3499,
    "sole": "rubber", "weight": "240 g", "machine_washable": true
  },
  "settings": { "tone": "playful", "temperature": 0.5 }
}`;

type Values = Record<string, string>;
type Detail = { name: string; value: string };
const BLANK: Detail = { name: "", value: "" };

/** Lists and nested objects are shown in the form as JSON text. */
const toText = (v: unknown) => (typeof v === "object" ? JSON.stringify(v) : String(v));
function fromText(text: string): unknown {
  if (!/^[[{]/.test(text)) return text;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

/** Form inputs hold text. Convert to JSON types and drop blanks. */
function toProduct(values: Values, details: Detail[], fields: FormField[]) {
  const out: Record<string, unknown> = {};
  for (const f of fields) {
    const v = values[f.name]?.trim();
    if (v) out[f.name] = f.type === "string" ? v : Number(v);
  }
  for (const d of details) {
    const name = d.name.trim();
    const value = d.value.trim();
    if (!name && !value) continue;
    if (!name || !value) throw new Error(`Fill in both boxes for "${name || value}", or clear it.`);
    if (name in out) throw new Error(`"${name}" is listed twice.`);
    out[name] = fromText(value);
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
  const [schema, setSchema] = useState<FormSchema | null>(null);
  const [values, setValues] = useState<Values>({});
  const [details, setDetails] = useState<Detail[]>([BLANK, BLANK, BLANK]);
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
        setSchema(await api<FormSchema>("/admin/schema", { token: await token() }));
      } catch (e) {
        setMessage((e as ApiError).message);
      }
    })();
  }, []);

  const errorFor = (name: string) => errors.find((e) => e.field === name)?.message;

  function switchMode(next: "json" | "form") {
    setMessage("");
    setErrors([]);
    try {
      if (next === "json" && schema) {
        setJson(JSON.stringify({ product: toProduct(values, details, schema.fields), settings: { tone, temperature } }, null, 2));
      } else if (json.trim() && schema) {
        const { product, settings } = parseJson(json);
        const common: Values = {};
        const rest: Detail[] = [];
        for (const [key, value] of Object.entries(product)) {
          if (value === null) continue;
          const alias = schema.aliases[key];
          const name = alias && !(alias in product) ? alias : key;
          if (schema.fields.some((f) => f.name === name)) common[name] = toText(value);
          else rest.push({ name: key, value: toText(value) });
        }
        setValues(common);
        setDetails([...rest, BLANK]);
        if (typeof settings.tone === "string") setTone(settings.tone);
        if (typeof settings.temperature === "number") setTemperature(settings.temperature);
      }
    } catch (e) {
      setMessage((e as Error).message);
      return;
    }
    setMode(next);
  }

  function setDetail(index: number, change: Partial<Detail>) {
    setDetails((all) => all.map((d, i) => (i === index ? { ...d, ...change } : d)));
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
      const body = mode === "json" ? parseJson(json) : { product: toProduct(values, details, schema.fields), settings: { tone, temperature } };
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

  function group([title, hint, match]: Group) {
    return (
      <fieldset key={title}>
        <legend>{title}</legend>
        <p className="muted">{hint}</p>
        <div className="grid">
          {schema?.fields.filter(match).map((f) => (
            <div className="field" key={f.name}>
              <label htmlFor={f.name}>{f.label}{f.unit && ` (${f.unit})`}</label>
              <input id={f.name} value={values[f.name] ?? ""} aria-invalid={!!errorFor(f.name)} maxLength={f.max_length ?? undefined}
                type={f.type === "string" ? "text" : "number"} step="any"
                onChange={(e) => setValues((v) => ({ ...v, [f.name]: e.target.value }))} />
              {errorFor(f.name) && <span className="field-error">{errorFor(f.name)}</span>}
            </div>
          ))}
        </div>
      </fieldset>
    );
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
          <p className="muted" id="json-hint">
            Any category works. Only category, name, brand and cost are required. Every other field becomes a product detail, so
            include the unit, such as &quot;240 g&quot;. The tone can be anything too.
          </p>
          <textarea id="json" aria-describedby="json-hint" rows={20} spellCheck={false} value={json} placeholder={EXAMPLE} onChange={(e) => setJson(e.target.value)} />
          <label className="file">Or choose a file<input type="file" accept=".json,application/json" onChange={upload} /></label>
        </>
      )}

      {mode === "form" && schema && (
        <>
          {group(REQUIRED)}
          <fieldset>
            <legend>Product details</legend>
            <p className="muted">
              Add anything about the product, most important first. Include the unit, such as 240 g. For features, write yes or no.
            </p>
            {details.map((d, i) => (
              <div className="detail" key={i}>
                <input aria-label={`Detail ${i + 1}: name`} placeholder={i ? undefined : "Sole"} value={d.name}
                  onChange={(e) => setDetail(i, { name: e.target.value })} />
                <input aria-label={`Detail ${i + 1}: value`} placeholder={i ? undefined : "Rubber"} value={d.value}
                  onChange={(e) => setDetail(i, { value: e.target.value })} />
                <button type="button" className="quiet" aria-label={`Remove detail ${i + 1}`}
                  onClick={() => setDetails((all) => all.filter((_, n) => n !== i))}>×</button>
              </div>
            ))}
            <button type="button" className="quiet" onClick={() => setDetails((all) => [...all, BLANK])}>Add another detail</button>
          </fieldset>
          {OPTIONAL.map(group)}
          <fieldset>
            <legend>Writing style</legend>
            <p className="muted">Any tone works, such as friendly, funny or poetic.</p>
            <div className="grid">
              <label className="field">Tone
                <input list="tones" value={tone} maxLength={100} onChange={(e) => setTone(e.target.value)} />
                <datalist id="tones">{schema.tones.map((t) => <option key={t} value={t} />)}</datalist>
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
