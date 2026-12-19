"use client";

import { onIdTokenChanged, signInWithEmailAndPassword, signOut, User } from "firebase/auth";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { auth } from "@/lib/firebase";

type Session = { user: User | null; isAdmin: boolean } | null;

export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  const [session, setSession] = useState<Session>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => onIdTokenChanged(auth, async (user) => {
    const claims = user ? (await user.getIdTokenResult()).claims : {};
    setSession({ user, isAdmin: claims.admin === true });
  }), []);

  async function signIn(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError("");
    try {
      await signInWithEmailAndPassword(auth, String(form.get("email")), String(form.get("password")));
    } catch (err) {
      const code = (err as { code?: string }).code ?? "";
      setError(code === "auth/network-request-failed" ? "Can't reach the sign-in service. Check your connection."
        : code === "auth/too-many-requests" ? "Too many attempts. Wait a few minutes and try again."
        : "That email and password don't match an account.");
    }
    setBusy(false);
  }

  if (!session) return <p className="muted">Checking your sign-in…</p>;

  if (!session.user) {
    return (
      <form className="sign-in" onSubmit={signIn}>
        <h1>Admin sign-in</h1>
        <label>Email<input name="email" type="email" autoComplete="username" required /></label>
        <label>Password<input name="password" type="password" autoComplete="current-password" required /></label>
        {error && <p className="notice bad" role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
    );
  }

  return (
    <>
      <div className="admin-bar">
        <nav>{session.isAdmin && <><Link href="/admin">All products</Link><Link href="/admin/new">Add product</Link></>}</nav>
        <span className="muted">{session.user.email}</span>
        <button className="quiet" onClick={() => signOut(auth)}>Sign out</button>
      </div>
      {session.isAdmin ? children : <p className="notice bad">This account isn&apos;t an admin, so it can&apos;t manage products.</p>}
    </>
  );
}
