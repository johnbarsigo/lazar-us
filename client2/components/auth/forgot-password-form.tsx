"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { Loader2, MailCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { createClient } from "@/lib/supabase/client";

export function ForgotPasswordForm() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [hasSentLink, setHasSentLink] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage("");
    setIsSubmitting(true);

    try {
      const supabase = createClient();
      if (!supabase) {
        setErrorMessage("Password reset is unavailable because authentication is not configured.");
        return;
      }

      const redirectTo =
        process.env.NEXT_PUBLIC_DEV_SUPABASE_REDIRECT_URL ??
        `${window.location.origin}/auth/callback`;
      const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
        redirectTo,
      });

      if (error) {
        setErrorMessage(
          error.status === 429
            ? "Too many reset attempts. Please wait a little while and try again."
            : "We couldn’t send a reset link right now. Please try again."
        );
        return;
      }

      setHasSentLink(true);
    } catch {
      setErrorMessage("We couldn’t send a reset link right now. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  if (hasSentLink) {
    return (
      <div className="flex flex-col gap-5 text-center">
        <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary">
          <MailCheck aria-hidden="true" />
        </div>
        <div className="flex flex-col gap-2">
          <h2 className="font-medium">Check your email</h2>
          <p className="text-sm leading-relaxed text-muted-foreground">
            If an account matches that address, a reset link is on its way. Use the link to return here and choose a new password.
          </p>
        </div>
        <Link href="/login" className="text-sm text-primary hover:underline">
          Back to sign in
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-5">
      <p className="text-sm leading-relaxed text-muted-foreground">
        Enter the email address associated with your account. We’ll send a secure link to reset your password.
      </p>

      {errorMessage ? (
        <p role="alert" className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
          {errorMessage}
        </p>
      ) : null}

      <div className="flex flex-col gap-2">
        <Label htmlFor="recovery-email">Email</Label>
        <Input
          id="recovery-email"
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="email"
          required
        />
      </div>

      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {isSubmitting ? <Loader2 data-icon="inline-start" className="animate-spin" /> : null}
        {isSubmitting ? "Sending link…" : "Send reset link"}
      </Button>

      <Link href="/login" className="text-center text-sm text-muted-foreground hover:text-foreground">
        Back to sign in
      </Link>
    </form>
  );
}
