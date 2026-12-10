import type { NextRequest } from "next/server";
import { NextResponse } from "next/server";
import { COOKIE_OPTIONS, SESSION_COOKIE, verifySession } from "@/lib/auth/session";

/**
 * ISO/IEC 27001:2022 - Controles A.5.15, A.8.3, A.8.20
 * Control de acceso perimetral con principio de mínimo privilegio y denegación por defecto (Deny by Default).
 * Endurecimiento de cabeceras HTTP de seguridad (Defense in Depth).
 */
function applySecurityHeaders(response: NextResponse): NextResponse {
  response.headers.set("X-Frame-Options", "DENY");
  response.headers.set("X-Content-Type-Options", "nosniff");
  response.headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  response.headers.set("X-XSS-Protection", "1; mode=block");
  // El micrófono solo para este mismo sitio (dictado del asistente); cámara y ubicación siguen bloqueadas.
  response.headers.set("Permissions-Policy", "camera=(), microphone=(self), geolocation=()");
  return response;
}

/**
 * Sanitiza la callbackUrl para evitar open-redirect:
 * - Debe empezar con `/`
 * - NO puede empezar con `//`
 * - NO puede contener `:` (evita esquemas externos como `https:` o `//evil.com`)
 * Si falla, devuelve `/share` como fallback.
 */
function sanitizeCallbackUrl(url: string): string {
  if (url.startsWith("/") && !url.startsWith("//") && !url.includes(":")) {
    return url;
  }
  return "/share";
}

export async function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const rawCookie = request.cookies.get(SESSION_COOKIE)?.value;
  const session = await verifySession(rawCookie);

  // Los archivos antiguos de comprobantes estaban en public/. Nunca servirlos
  // directamente: el PDF autenticado se obtiene mediante /api/sales/voucher/{token}.
  let storagePath = pathname;
  try {
    storagePath = decodeURIComponent(decodeURIComponent(pathname));
  } catch {
    // Una ruta mal codificada tampoco debe abrir archivos estáticos.
  }
  if (
    /^\/(?:storage\/comprobantes|api\/storage)\/(?:boletas|facturas|tickets)(?:\/|$)/i.test(
      storagePath,
    )
  ) {
    return applySecurityHeaders(NextResponse.json({ error: "No encontrado" }, { status: 404 }));
  }

  // Las imágenes públicas de storage conservan su ruta existente.
  if (pathname.startsWith("/api/storage/")) {
    return applySecurityHeaders(NextResponse.next());
  }

  // Recursos estáticos públicos e imágenes de marca
  if (pathname.match(/\.(png|jpg|jpeg|svg|webp|ico|css|js)$/i) || pathname.startsWith("/images/")) {
    return NextResponse.next();
  }

  // Rutas públicas de autenticación
  if (pathname === "/login") {
    if (session) {
      return applySecurityHeaders(NextResponse.redirect(new URL("/", request.url)));
    }
    return applySecurityHeaders(NextResponse.next());
  }

  // Si tiene sesión con firma criptográfica válida, permite el flujo
  if (session) {
    return applySecurityHeaders(NextResponse.next());
  }

  // Denegación por defecto para llamadas de API sin token válido
  if (pathname.startsWith("/api/")) {
    const errorResponse = NextResponse.json(
      { error: "No autenticado", code: "UNAUTHORIZED_ACCESS" },
      { status: 401 },
    );
    return applySecurityHeaders(errorResponse);
  }

  // Redirección perimetral a /login para cualquier página protegida
  const loginUrl = new URL("/login", request.url);
  if (pathname.startsWith("/share")) {
    loginUrl.searchParams.set("callbackUrl", sanitizeCallbackUrl(pathname));
  }
  const redirectResponse = NextResponse.redirect(loginUrl);

  // Si traía una cookie inválida o expirada, se purga del navegador
  if (rawCookie) {
    redirectResponse.cookies.set(SESSION_COOKIE, "", {
      ...COOKIE_OPTIONS,
      maxAge: 0,
      expires: new Date(0),
    });
  }

  return applySecurityHeaders(redirectResponse);
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|images|Los_Betos_Logo.jpg|balance.png|estado_resultados.png|libro_mayor.png|restauranteCaja.html|restauranteCocina.html|api/auth/login|api/auth/recuperar|api/branding|api/webhooks).*)",
  ],
};
