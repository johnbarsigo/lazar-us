import { NextResponse } from "next/server";

const fallbackBackendUrl = "https://lazar-us.onrender.com";
const allowedApiRoots = new Set([
  "auth",
  "users",
  "rooms",
  "tenants",
  "occupancies",
  "billings",
  "payments",
  "reports",
]);

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

async function proxyBackend(request: Request, { params }: RouteContext) {
  const { path } = await params;

  if (
    path.length < 2 ||
    path[0] !== "api" ||
    !allowedApiRoots.has(path[1]) ||
    path.some((segment) => !/^[a-zA-Z0-9_-]+$/.test(segment))
  ) {
    return NextResponse.json({ error: "Not found" }, { status: 404 });
  }

  let backendUrl: URL;

  try {
    backendUrl = new URL(
      process.env.NEXT_PUBLIC_API_URL?.trim() || fallbackBackendUrl,
    );
  } catch {
    return NextResponse.json(
      { error: "The backend service is not configured." },
      { status: 503 },
    );
  }

  if (backendUrl.protocol !== "https:" && backendUrl.protocol !== "http:") {
    return NextResponse.json(
      { error: "The backend service is not configured." },
      { status: 503 },
    );
  }

  const backendPath = backendUrl.pathname.replace(/\/+$/, "");
  const upstreamUrl = new URL(
    `${backendPath}/${path.map(encodeURIComponent).join("/")}`,
    backendUrl.origin,
  );
  upstreamUrl.search = new URL(request.url).search;

  const headers = new Headers();
  for (const name of ["authorization", "content-type", "accept"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }

  const hasBody = request.method !== "GET" && request.method !== "HEAD";

  try {
    const upstream = await fetch(upstreamUrl, {
      method: request.method,
      headers,
      body: hasBody ? await request.arrayBuffer() : undefined,
      cache: "no-store",
      redirect: "manual",
    });

    const responseHeaders = new Headers({ "cache-control": "no-store" });
    const contentType = upstream.headers.get("content-type");
    if (contentType) responseHeaders.set("content-type", contentType);

    return new Response(upstream.body, {
      status: upstream.status,
      headers: responseHeaders,
    });
  } catch {
    return NextResponse.json(
      { error: "The backend service is temporarily unavailable." },
      { status: 502 },
    );
  }
}

export const GET = proxyBackend;
export const HEAD = proxyBackend;
export const POST = proxyBackend;
export const PUT = proxyBackend;
export const PATCH = proxyBackend;
export const DELETE = proxyBackend;
