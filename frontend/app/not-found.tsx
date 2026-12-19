import Link from "next/link";

export default function NotFound() {
  return (
    <>
      <h1>Page not found</h1>
      <p>This product may have been removed or isn&apos;t published yet. <Link href="/">See all products</Link></p>
    </>
  );
}
