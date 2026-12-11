import { NextResponse, type NextRequest } from "next/server";

/**
 * Protege /cartera y /api/cartera con Basic Auth (el navegador pide usuario y clave).
 * Credenciales en CARTERA_USER / CARTERA_PASSWORD. Sin configurar:
 * en producción las rutas no existen (404); en desarrollo quedan abiertas.
 */
export function middleware(req: NextRequest) {
  const user = process.env.CARTERA_USER;
  const pass = process.env.CARTERA_PASSWORD;

  if (!user || !pass) {
    if (process.env.NODE_ENV === "production") {
      return new NextResponse("Not Found", { status: 404 });
    }
    return NextResponse.next();
  }

  const header = req.headers.get("authorization") ?? "";
  if (header.startsWith("Basic ")) {
    try {
      const [u = "", ...rest] = atob(header.slice(6)).split(":");
      if (safeEqual(u, user) && safeEqual(rest.join(":"), pass)) {
        return NextResponse.next();
      }
    } catch {
      // credenciales mal formadas: caen al 401
    }
  }
  return new NextResponse("Autenticación requerida", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="Cartera", charset="UTF-8"' },
  });
}

// Comparación sin cortocircuito (el runtime edge no tiene timingSafeEqual)
function safeEqual(a: string, b: string): boolean {
  let diff = a.length ^ b.length;
  const len = Math.max(a.length, b.length);
  for (let i = 0; i < len; i++) diff |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return diff === 0;
}

export const config = { matcher: ["/cartera/:path*", "/api/cartera/:path*"] };
