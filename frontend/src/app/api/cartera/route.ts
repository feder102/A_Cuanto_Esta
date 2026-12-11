import { NextResponse } from "next/server";

// Proxy server-side hacia /portfolio: el token vive solo en el servidor y la
// ruta está detrás del Basic Auth del middleware.
export const dynamic = "force-dynamic";

export async function GET() {
  const token = process.env.PORTFOLIO_TOKEN;
  const base = process.env.PORTFOLIO_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
  if (!token) return new NextResponse("Not Found", { status: 404 });

  try {
    const res = await fetch(`${base}/portfolio`, {
      headers: { "X-Portfolio-Token": token },
      cache: "no-store",
    });
    const body = await res.text();
    return new NextResponse(body, {
      status: res.status,
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  } catch {
    return NextResponse.json({ detail: "Backend no disponible" }, { status: 502 });
  }
}
