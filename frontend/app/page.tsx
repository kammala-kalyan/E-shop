import Link from "next/link";
import { api, ApiError } from "@/lib/api";
import { price, words } from "@/lib/render";
import type { ProductCard } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function Home() {
  let products: ProductCard[] = [];
  let problem = "";
  try {
    products = await api<ProductCard[]>("/products");
  } catch (e) {
    problem = (e as ApiError).message;
  }

  return (
    <>
      <h1>Products</h1>
      {problem && <p className="notice bad">{problem}</p>}
      {!problem && products.length === 0 && (
        <p className="muted">Nothing is published yet. Sign in as an admin to add the first product.</p>
      )}
      {products.length > 0 && (
        <ul className="catalogue">
          {products.map((p) => (
            <li key={p.id}>
              <Link href={`/products/${p.id}`} className="card">
                <span className="muted">{p.brand} · {words(p.category)}</span>
                <h2>{p.title}</h2>
                <dl>
                  {p.specs.map((s) => <div key={s.label}><dt>{s.label}</dt><dd>{s.value}</dd></div>)}
                </dl>
                <strong className="price">{price(p.cost)}</strong>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
