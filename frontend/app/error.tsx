"use client";

export default function ErrorPage() {
  return (
    <div className="notice bad">
      <p>This page couldn&apos;t load. The server may be starting up.</p>
      <button onClick={() => window.location.reload()}>Try again</button>
    </div>
  );
}
