import Link from "next/link";
import { AuthShell } from "@/components/auth/auth-shell";
import { UpdatePasswordForm } from "@/components/auth/update-password-form";
import { createClient } from "@/lib/supabase/server";

export default async function UpdatePasswordPage() {
  const supabase = await createClient();
  const { data, error } = await supabase.auth.getUser();
  const hasVerifiedUser = Boolean(data.user) && !error;

  return (
    <AuthShell
      title={hasVerifiedUser ? "Choose a new password" : "This link needs refreshing"}
      description={
        hasVerifiedUser
          ? "Set a new password for your Boardwalk account."
          : "For your security, password changes need a valid reset link."
      }
    >
      {hasVerifiedUser ? (
        <UpdatePasswordForm />
      ) : (
        <div className="flex flex-col gap-4 text-center">
          <p role="status" className="text-sm leading-relaxed text-muted-foreground">
            This password reset link is invalid, expired, or already used. Request a new one to continue.
          </p>
          <Link href="/forgot-password" className="text-sm font-medium text-primary hover:underline">
            Request another reset link
          </Link>
          <Link href="/login" className="text-sm text-muted-foreground hover:text-foreground">
            Back to sign in
          </Link>
        </div>
      )}
    </AuthShell>
  );
}
