"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

// Supabase client for authentication
import { createClient } from "@/lib/supabase/client";

import Link from "next/link";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Building2, Eye, EyeOff, Loader2 } from "lucide-react";
import { ThemeToggle } from "@/components/theme-toggle";

export default function LoginPage() {

  const router = useRouter();
  const { login } = useAuth();
  // const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const supabase = createClient();

  const handleSubmit = async ( e: React.FormEvent<HTMLFormElement> ) => {

    e.preventDefault();

    setError("");

    if (!supabase) {
      setError("Sign-in is currently unavailable because authentication is not configured.");
      return;
    }

    setLoading(true);

    try {
      
      // Authenticate through Supabase
      const { data, error: authError } = await supabase.auth.signInWithPassword({
        email,
        password,
      });

      if (authError) {
        if (authError.code === "invalid_credentials") {
          throw new Error("Invalid email or password.");
        }

        throw authError;
      }

      if (!data.session) {

        throw new Error("Unable to establish a session.");

      }

      // Obtain the access token from the Supabase session
      const accessToken = data.session.access_token;

      // Obtain the authenticated user's access token
      const response = await fetch(

        "/api/backend/api/auth/me",

        {

          method: "GET",
          cache: "no-store",
          headers: {

            Authorization: `Bearer ${accessToken}`,
            "Content-Type": "application/json"

          },

        }
      );

      const profile = await response.json();

      if (!response.ok) {

        throw new Error(
          profile.error || "Unable to retrieve user profile"
        );

      }

      // Redirect according to the Boardwalk role
      if (!["admin", "manager"].includes(profile.role)) {
        
        throw new Error("You do not have permission to access Boardwalk.");

      }

      login(profile, accessToken);
      router.push("/dashboard");
    
    } catch (err) {

      // Remove the session if the Boardwalk profile is invalid.
      if (supabase) {
        await supabase.auth.signOut();
      }

      setError (

        err instanceof Error

          ? err.message
          : "Login failed."

      );
    
    } finally {

      setLoading(false);

    }

  };





  return (
    <div className="min-h-screen flex flex-col">
      <header className="flex items-center justify-between p-4">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary">
            <Building2 className="h-5 w-5 text-primary-foreground" />
          </div>
          <span className="text-lg font-semibold">Boardwalk</span>
        </div>
        <ThemeToggle />
      </header>

      <main className="flex-1 flex items-center justify-center p-4">
        <Card className="w-full max-w-md">
          <CardHeader className="text-center">
            <CardTitle className="text-2xl">Welcome back</CardTitle>
            <CardDescription>Sign in to your account to continue</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">

              {!supabase && (
                <div role="status" className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">
                  Sign-in is currently unavailable because authentication is not configured.
                </div>
              )}

              {error && (
                <div role="alert" className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                  {error}
                </div>
              )}

              <div className="space-y-2">

                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="Enter your email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                />
              
              </div>

              <div className="space-y-2">


                <Label htmlFor="password">Password</Label>

                <div className="relative">
                  <Input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    autoComplete="current-password"
                    className="pr-10"
                  />

                  <button

                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}

                  </button>

                </div>

              </div>

              <div className="flex justify-end">
                <Link href="/forgot-password" className="text-sm text-primary hover:underline">
                  Forgot password?
                </Link>
              </div>

              <Button type="submit" className="w-full" disabled={loading || !supabase}>
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Signing in...
                  </>
                ) : (
                  "Sign in"
                )}
              </Button>
            </form>

            <div className="mt-6 text-center text-sm text-muted-foreground">
              {"Don't have an account? "}
              <Link href="/signup" className="text-primary hover:underline">
                Contact your administrator
              </Link>
            </div>
          </CardContent>
        </Card>
      </main>

      <footer className="p-4 text-center text-sm text-muted-foreground">
        Boardwalk Management System by Barsigo
      </footer>
    </div>
  );
}
