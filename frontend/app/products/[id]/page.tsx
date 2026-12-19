import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { cache } from "react";
import Chat from "@/components/Chat";
import { api, ApiError } from "@/lib/api";
import { price, words } from "@/lib/render";
import type { ProductPage } from "@/lib/types";

const load = cache(async (id: string) => {
  try {
    return await api<ProductPage>(`/products/${encodeURIComponent(id)}`);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
});

// The SEO agent's output becomes the page's real search metadata.
export async function generateMetadata({ params }: PageProps<"/products/[id]">): Promise<Metadata> {
  const { seo } = (await load((await params).id)).content;
  return { title: { absolute: seo.title }, description: seo.description, keywords: seo.keywords };
}

export default async function Product({ params }: PageProps<"/products/[id]">) {
  const p = await load((await params).id);
  return (
    <div className="product">
      <article>
        <p className="muted">{p.brand} · {words(p.category)}</p>
        <h1>{p.content.title}</h1>
        <p className="price">{price(p.cost)}</p>

        <h2>About this item</h2>
        <ul className="bullets">
          {p.content.bullets.map((b) => <li key={b}>{b}</li>)}
        </ul>

        <h2>Description</h2>
        <p className="prose">{p.content.description}</p>

        <h2>Specifications</h2>
        <table>
          <tbody>
            {p.specs.map((s) => (
              <tr key={s.label}><th scope="row">{s.label}</th><td>{s.value}</td></tr>
            ))}
          </tbody>
        </table>
      </article>
      <Chat productId={p.id} name={p.name} />
    </div>
  );
}
