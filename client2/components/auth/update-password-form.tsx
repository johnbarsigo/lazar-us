"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { createClient } from "@/lib/supabase/client";

export function UpdatePasswordForm() {
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isComplete, setIsComplete] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage("");

    if (password.length < 8) {
      setErrorMessage("Choose a password with at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setErrorMessage("The passwords don’t match.");
      return;
    }

    setIsSubmitting(true);

    try {
      const supabase = createClient();
      if (!supabase) {
        setErrorMessage("Password updates are unavailable because authentication is not configured.");
        return;
      }

      const { error } = await supabase.auth.updateUser({ password });

      if (error) {
        setErrorMessage(
          error.status === 429
            ? "Too many attempts. Please wait a little while and try again."
            : error.code === "weak_password"
              ? "Choose a stronger password that meets your account’s password requirements."
              : "We couldn’t update your password. Request a fresh reset link and try again."
        );
        return;
      }

      setIsComplete(true);
    } catch {
      setErrorMessage("We couldn’t update your password. Request a fresh reset link and try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isComplete) {
    return (
      <div className="flex flex-col gap-5 text-center" role="status">
        <div className="flex flex-col gap-2">
          <h2 className="font-medium">Password updated</h2>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Your new password is ready to use. Sign in with it to continue.
          </p>
        </div>
        <Link href="/login" className={buttonVariants({ className: "w-full" })}>
          Return to sign in
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-5">
      <p className="text-sm leading-relaxed text-muted-foreground">
        Use at least 8 characters, then enter the same password again to confirm.
      </p>

      {errorMessage ? (
        <p role="alert" className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
          {errorMessage}
        </p>
      ) : null}

      <div className="flex flex-col gap-2">
        <Label htmlFor="new-password">New password</Label>
        <Input
          id="new-password"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="new-password"
          minLength={8}
          required
        />
      </div>

      <div className="flex flex-col gap-2">
        <Label htmlFor="confirm-password">Confirm new password</Label>
        <Input
          id="confirm-password"
          type="password"
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
          autoComplete="new-password"
          minLength={8}
          required
        />
      </div>

      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {isSubmitting ? <Loader2 data-icon="inline-start" className="animate-spin" /> : null}
        {isSubmitting ? "Updating password…" : "Update password"}
      </Button>
    </form>
  );
}
