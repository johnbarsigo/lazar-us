import { NextResponse, type NextRequest } from "next/server";
import { createClient } from "@/lib/supabase/server";

export async function GET(request: NextRequest) {
  const supabase = await createClient();
  const { searchParams } = request.nextUrl;
  const code = searchParams.get("code");
  const tokenHash = searchParams.get("token_hash");
  let hasError = false;

  if (code) {
    const { error } = await supabase.auth.exchangeCodeForSession(code);
    hasError = Boolean(error);
  } else if (tokenHash && searchParams.get("type") === "recovery") {
    const { error } = await supabase.auth.verifyOtp({
      type: "recovery",
      token_hash: tokenHash,
    });
    hasError = Boolean(error);
  } else {
    hasError = true;
  }

  const destination = request.nextUrl.clone();
  destination.pathname = "/update-password";
  destination.search = hasError ? "?error=invalid-link" : "";
  destination.hash = "";

  return NextResponse.redirect(destination);
}
