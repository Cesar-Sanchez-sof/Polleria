import { NextRequest, NextResponse } from "next/server";
import { authorize, hasPermission, permissionsForUser } from "@/lib/auth/permissions";
import { DEVELOPER_SETTINGS, isDeveloperSettingKey } from "@/lib/developer-settings/catalog";
import { requestIp } from "@/lib/services/security/audit.service";
import {
  listDeveloperSettings,
  setDeveloperSetting,
  setDeveloperSettingValue,
} from "@/lib/services/settings/developer-settings.service";

export const dynamic = "force-dynamic";

/** Interruptores de desarrollador con su estado; `canEdit` indica si el usuario puede cambiarlos. */
export async function GET() {
  const auth = await authorize("desarrollador.ver");
  if (!auth.ok) return auth.response;
  try {
    const [data, access] = await Promise.all([
      listDeveloperSettings(),
      permissionsForUser(auth.session.userId),
    ]);
    return NextResponse.json({ data, canEdit: hasPermission(access, "desarrollador.editar") });
  } catch {
    return NextResponse.json(
      { error: "No se pudieron cargar los interruptores." },
      { status: 500 },
    );
  }
}

/** Enciende o apaga un interruptor: `{ key, enabled }`. */
export async function PUT(request: NextRequest) {
  const auth = await authorize("desarrollador.editar");
  if (!auth.ok) return auth.response;
  const body = (await request.json().catch(() => null)) as {
    key?: unknown;
    enabled?: unknown;
    value?: unknown;
  } | null;
  if (!body || !isDeveloperSettingKey(body.key)) {
    return NextResponse.json({ error: "Datos de entrada inválidos." }, { status: 400 });
  }
  const definition = DEVELOPER_SETTINGS.find((setting) => setting.key === body.key);
  const isModelSetting = definition !== undefined && "options" in definition;
  if (isModelSetting) {
    if (
      typeof body.value !== "string" ||
      body.enabled !== undefined ||
      !definition.options.some((option) => option.value === body.value)
    ) {
      return NextResponse.json(
        { error: "El modelo seleccionado no está permitido." },
        { status: 400 },
      );
    }
  } else if (typeof body.enabled !== "boolean" || body.value !== undefined) {
    return NextResponse.json({ error: "Datos de entrada inválidos." }, { status: 400 });
  }
  try {
    const actor = {
      actor: { userId: auth.session.userId, username: auth.session.username },
      ipAddress: requestIp(request),
    };
    if (isModelSetting && typeof body.value === "string") {
      const data = await setDeveloperSettingValue(body.key, body.value, actor);
      return NextResponse.json({ data });
    }
    if (typeof body.enabled !== "boolean")
      return NextResponse.json({ error: "Datos de entrada inválidos." }, { status: 400 });
    const data = await setDeveloperSetting(body.key, body.enabled, {
      ...actor,
    });
    return NextResponse.json({ data });
  } catch {
    return NextResponse.json({ error: "No se pudo guardar el interruptor." }, { status: 500 });
  }
}
