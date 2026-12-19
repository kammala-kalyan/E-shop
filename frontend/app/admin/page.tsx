"use client";

import { collection, onSnapshot } from "firebase/firestore";
import Link from "next/link";
import { useEffect, useState } from "react";
import StatusTag from "@/components/StatusTag";
import { db } from "@/lib/firebase";
import { words } from "@/lib/render";
import type { ProductDoc } from "@/lib/types";

export default function AdminHome() {
  const [docs, setDocs] = useState<ProductDoc[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => onSnapshot(collection(db, "products"),
    (snap) => setDocs(snap.docs.map((d) => d.data() as ProductDoc).sort((a, b) => b.created_at.localeCompare(a.created_at))),
    () => setError("Couldn't load products. Sign out and in again.")), []);

  return (
    <>
      <h1>All products</h1>
      {error && <p className="notice bad">{error}</p>}
      {!docs && !error && <p className="muted">Loading…</p>}
      {docs?.length === 0 && <p>No products yet. <Link href="/admin/new">Add the first one</Link></p>}
      {!!docs?.length && (
        <div className="scroll">
          <table className="list">
            <thead>
              <tr><th>Product</th><th>Category</th><th>Status</th><th className="num">Mistakes caught</th><th className="num">Rewrites</th></tr>
            </thead>
            <tbody>
              {docs.map((d) => {
                const sections = Object.values(d.sections);
                return (
                  <tr key={d.id}>
                    <td><Link href={`/admin/products/${d.id}`}>{d.product.brand} {d.product.name}</Link></td>
                    <td>{words(d.product.category)}</td>
                    <td><StatusTag status={d.status} /></td>
                    <td className="num">{sections.reduce((n, s) => n + s.history.length, 0)}</td>
                    <td className="num">{sections.reduce((n, s) => n + s.rewrites, 0)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
