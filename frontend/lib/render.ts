import type { Fact } from "./types";

/** Replace {{product.field}} with the real value from the product data. */
export function render(text: string, facts: Record<string, Fact>): string {
  // Same a/an rule as checks.py: "an 8 GB", "an AMOLED", "a 6.5 inch".
  const fixed = text.replace(/\b([Aa])n? (\{\{\s*product\.([a-z0-9_]+)\s*\}\})/g, (whole, a, holder, field) => {
    const value = facts[field]?.value;
    if (!value) return whole;
    const vowel = /^(8|1[18](?!\d)|[aeioAEIO]|[FHLMNRSX][A-Z]{1,3}\b)/.test(value);
    return `${a}${vowel ? "n" : ""} ${holder}`;
  });
  return fixed.replace(/\{\{\s*product\.([a-z0-9_]+)\s*\}\}/g, (whole, field) => facts[field]?.value ?? whole);
}

/** "18999 INR" becomes "₹18,999". */
export function price(cost: string): string {
  const [amount, currency] = cost.split(" ");
  return new Intl.NumberFormat("en-IN", {
    style: "currency", currency, minimumFractionDigits: 0, maximumFractionDigits: 2,
  }).format(Number(amount));
}

export const words = (s: string) => s.replace(/_/g, " ");
