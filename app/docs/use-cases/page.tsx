"use client";

import {
  Background,
  Controls,
  type Edge,
  Handle,
  MarkerType,
  MiniMap,
  type Node,
  type NodeProps,
  Position,
  ReactFlow,
  ReactFlowProvider,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Workflow } from "lucide-react";
import { ModuleHeader } from "@/components/shared/ModuleHeader";

type UseCaseData = { label: string; color: string };
type UseCaseNode = Node<UseCaseData, "useCase">;
const modules = [
  {
    id: "sales",
    title: "Ventas y salón",
    color: "#3975cf",
    x: 80,
    y: 70,
    cases: [
      "1. Listar productos",
      "2. Ver mesas",
      "3. Tomar pedido",
      "4. Ver lista de pedidos",
      "5. Editar un pedido",
      "6. Despachar bebidas",
      "7. Cancelar pedido",
      "8. Avanzar estado del pedido (cocina)",
    ],
  },
  {
    id: "cash",
    title: "Caja, cobros y comprobantes",
    color: "#4b9f35",
    x: 80,
    y: 470,
    cases: [
      "9. Gestionar jornada de caja (abrir / cerrar)",
      "10. Registrar salida de emergencia de caja",
      "11. Pagar con Mercado Pago",
      "12. Mostrar pedidos por cobrar (caja)",
      "13. Cerrar pedido (cobro en caja)",
      "14. Consultar facturas de venta",
      "15. Emitir comprobante de venta",
      "16. Consultar DNI / RUC del cliente",
      "17. Enviar comprobante a SUNAT (prueba)",
    ],
  },
  {
    id: "accounting",
    title: "Contabilidad",
    color: "#d9a000",
    x: 940,
    y: 70,
    cases: [
      "18. Registrar cuentas contables",
      "19. Listar cuentas contables",
      "20. Registrar asiento contable manual",
      "21. Consultar y filtrar asientos contables",
      "22. Consultar libro mayor",
      "23. Gestionar periodos contables",
      "24. Generar balance de comprobación",
      "25. Generar estado de resultados",
      "26. Generar flujo de efectivo",
      "27. Generar estado de situación financiera",
      "28. Consultar reportes contables",
      "29. Consultar resumen ejecutivo",
      "30. Ver dashboard contable",
      "31. Generar libros SUNAT (PLE)",
      "32. Generar asientos contables automáticamente",
    ],
  },
  {
    id: "purchases",
    title: "Compras e inventario",
    color: "#e77a16",
    x: 1670,
    y: 70,
    cases: [
      "33. Consultar comprobantes de compras en SUNAT",
      "34. Registrar comprobante de compra",
      "35. Listar compras",
      "36. Registrar compra unificada",
      "37. Consultar cuentas por pagar",
      "38. Registrar pago desde Listar compras",
      "39. Consultar kardex y movimientos de inventario",
      "40. Registrar mermas de inventario",
      "41. Registrar transformación de insumos",
      "42. Realizar ajuste de inventario",
      "43. Registrar proveedores",
      "44. Configurar insumos (registrar, editar)",
      "45. Asignar insumos a un producto",
      "46. Registrar compra sin comprobante (gastos / menor)",
    ],
  },
  {
    id: "security",
    title: "Seguridad y auditoría",
    color: "#8b50af",
    x: 2650,
    y: 70,
    cases: [
      "56. Gestionar usuarios (crear, editar, activar)",
      "57. Registrar logs de cambios para auditoría",
      "58. Gestionar roles (crear, editar, eliminar)",
      "59. Asignar roles y permisos",
      "60. Listar logs de auditoría",
      "61. Iniciar sesión",
    ],
  },
  {
    id: "hr",
    title: "RRHH",
    color: "#248f89",
    x: 1670,
    y: 780,
    cases: [
      "47. Ver dashboard de RRHH",
      "48. Gestionar horarios laborales",
      "49. Registrar empleado",
      "50. Registrar asistencia",
      "51. Consultar y editar info de empleados",
      "52. Gestionar vacaciones y permisos de ausencia",
      "53. Calcular remuneraciones",
    ],
  },
  {
    id: "bi",
    title: "BI",
    color: "#248f89",
    x: 1670,
    y: 1230,
    cases: ["54. Consultar BI conectado a ventas", "55. Consultar BI conectado a compras"],
  },
  {
    id: "settings",
    title: "Configuración y catálogo",
    color: "#777777",
    x: 2400,
    y: 600,
    cases: [
      "67. Registrar mesas",
      "68. Gestionar salones y áreas",
      "69. Registrar y actualizar platos en la carta",
      "70. Configurar comprobantes y series",
      "71. Configurar datos del restaurante y Yape",
      "72. Configurar impresoras",
    ],
  },
  {
    id: "ai",
    title: "Asistente de IA",
    color: "#d83228",
    x: 2400,
    y: 1080,
    cases: [
      "62. Generar consultas SQL con agente GPT",
      "63. Consultar en lenguaje natural",
      "64. Conversar con el asistente inteligente del ERP",
      "65. Interpretar consultas contables con NLP",
      "66. Seleccionar modelo en el panel flotante",
    ],
  },
];
type Actor = {
  id: string;
  label: string;
  x: number;
  y: number;
  modules: string[];
  caseIndexes?: Record<string, number[]>;
};
const actors: Actor[] = [
  {
    id: "waiter",
    label: "Mesero",
    x: 780,
    y: 125,
    modules: ["sales"],
    caseIndexes: { sales: [1, 3, 5] },
  },
  {
    id: "cook",
    label: "Cocinero",
    x: 780,
    y: 360,
    modules: ["sales", "purchases"],
    caseIndexes: { sales: [3, 7], purchases: [6, 8] },
  },
  {
    id: "cashier",
    label: "Cajero",
    x: 0,
    y: 630,
    modules: ["cash"],
    caseIndexes: { cash: [0, 3, 5] },
  },
  {
    id: "accountant",
    label: "Contador",
    x: 1590,
    y: 310,
    modules: ["accounting", "purchases"],
    caseIndexes: { accounting: [1, 3, 5, 10], purchases: [2, 4] },
  },
  {
    id: "admin",
    label: "Administrador",
    x: 2310,
    y: 350,
    modules: ["purchases", "security", "settings", "ai"],
    caseIndexes: { purchases: [3, 5, 7, 9, 10, 11, 12, 13], security: [0, 2, 4, 5] },
  },
  // Repeat actors in the HR section to keep each responsibility legible.
  {
    id: "admin-hr-dashboard",
    label: "Administrador",
    x: 2390,
    y: 800,
    modules: ["hr"],
    caseIndexes: { hr: [0] },
  },
  {
    id: "rrhh-staff",
    label: "RR. HH.",
    x: 2390,
    y: 925,
    modules: ["hr"],
    caseIndexes: { hr: [1, 2, 4] },
  },
  {
    id: "employee-self-service",
    label: "Trabajador",
    x: 2390,
    y: 1040,
    modules: ["hr"],
    caseIndexes: { hr: [3, 5] },
  },
  {
    id: "rrhh-payroll",
    label: "RR. HH.",
    x: 2390,
    y: 1150,
    modules: ["hr"],
    caseIndexes: { hr: [6] },
  },
  {
    id: "admin-hr-bi",
    label: "Administrador",
    x: 1540,
    y: 1280,
    modules: ["bi"],
    caseIndexes: { bi: [0, 1] },
  },
];
function CaseNode({ data }: NodeProps<UseCaseNode>) {
  return (
    <div
      className="flex h-[76px] w-[250px] items-center justify-center rounded-[50%] border-2 bg-background px-8 py-3 text-center text-xs shadow-sm"
      style={{ borderColor: data.color, backgroundColor: `${data.color}28` }}
    >
      <Handle
        id="target-left"
        type="target"
        position={Position.Left}
        className="!size-1 !border-0 !bg-transparent"
      />
      <Handle
        id="target-right"
        type="target"
        position={Position.Right}
        className="!size-1 !border-0 !bg-transparent"
      />
      <Handle
        id="target-top"
        type="target"
        position={Position.Top}
        className="!size-1 !border-0 !bg-transparent"
      />
      {data.label}
      <Handle
        id="source-left"
        type="source"
        position={Position.Left}
        className="!size-1 !border-0 !bg-transparent"
      />
      <Handle
        id="source-right"
        type="source"
        position={Position.Right}
        className="!size-1 !border-0 !bg-transparent"
      />
      <Handle
        id="source-bottom"
        type="source"
        position={Position.Bottom}
        className="!size-1 !border-0 !bg-transparent"
      />
    </div>
  );
}
function ActorNode({ data }: NodeProps<Node<{ label: string }, "actor">>) {
  return (
    <div className="flex w-28 flex-col items-center gap-1 text-center text-xs font-semibold">
      <Handle
        id="source-left"
        type="source"
        position={Position.Left}
        className="!size-1 !border-0 !bg-transparent"
      />
      <span className="text-4xl leading-none">♙</span>
      {data.label}
      <Handle
        id="source-right"
        type="source"
        position={Position.Right}
        className="!size-1 !border-0 !bg-transparent"
      />
    </div>
  );
}
const nodeTypes = { useCase: CaseNode, actor: ActorNode };
function buildGraph() {
  const nodes: Node[] = [];
  const edges: Edge[] = [];
  const cashLastRowGap = 40;
  for (const domain of modules) {
    const rows = domain.id === "accounting" ? 11 : Math.ceil(domain.cases.length / 2);
    nodes.push({
      id: `group-${domain.id}`,
      type: "default",
      position: { x: domain.x, y: domain.y },
      draggable: false,
      selectable: false,
      style: {
        width: 680,
        height: Math.max(175, 78 + rows * 84 + (domain.id === "cash" ? cashLastRowGap : 0)),
        border: "none",
        background: "transparent",
        boxShadow: "none",
        color: domain.color,
        fontWeight: 700,
        padding: "14px 18px",
        zIndex: -1,
      },
      data: { label: domain.title },
    });
    domain.cases.forEach((label, index) => {
      const id = `${domain.id}-${index}`;
      const accountingRows = [0, 0, 1, 1, 2, 2, 3, 4, 5, 6, 6, 7, 8, 9, 10];
      const position =
        domain.id === "accounting"
          ? { x: [1, 3, 5, 10].includes(index) ? 344 : 18, y: 55 + accountingRows[index] * 84 }
          : {
              x: 18 + (index % 2) * 326,
              y:
                55 +
                Math.floor(index / 2) * 84 +
                (domain.id === "cash" && index >= 8 ? cashLastRowGap : 0),
            };
      nodes.push({
        id,
        type: "useCase",
        parentId: `group-${domain.id}`,
        extent: "parent",
        position,
        zIndex: 2,
        data: { label, color: domain.color },
      });
    });
  }
  for (const actor of actors) {
    nodes.push({
      id: actor.id,
      type: "actor",
      position: { x: actor.x, y: actor.y },
      zIndex: 2,
      data: { label: actor.label },
    });
    actor.modules.forEach((moduleId) => {
      const domain = modules.find((item) => item.id === moduleId);
      const actorIsLeft = actor.x < (domain?.x ?? actor.x);
      const caseIndexes =
        actor.caseIndexes?.[moduleId] ?? domain?.cases.map((_, index) => index) ?? [];
      caseIndexes.forEach((index) =>
        edges.push({
          id: `${actor.id}-${moduleId}-${index}`,
          source: actor.id,
          sourceHandle: actorIsLeft ? "source-right" : "source-left",
          target: `${moduleId}-${index}`,
          targetHandle: actorIsLeft ? "target-left" : "target-right",
          type: "bezier",
          style: { stroke: "#777", strokeWidth: 1.2 },
          markerEnd: { type: MarkerType.ArrowClosed, color: "#777" },
        }),
      );
    });
  }
  const relations: Array<[string, string, "includes" | "extends"]> = [
    ["sales-1", "sales-2", "extends"],
    ["sales-3", "sales-4", "extends"],
    ["sales-6", "sales-3", "extends"],
    ["cash-0", "cash-1", "extends"],
    ["cash-3", "cash-4", "extends"],
    ["cash-6", "cash-8", "includes"],
    ["cash-2", "cash-5", "extends"],
    ["cash-4", "accounting-8", "includes"],
    ["accounting-0", "accounting-2", "extends"],
    ["accounting-4", "accounting-10", "extends"],
    ["accounting-6", "accounting-10", "extends"],
    ["accounting-7", "accounting-10", "extends"],
    ["accounting-8", "accounting-10", "extends"],
    ["accounting-9", "accounting-10", "extends"],
    ["accounting-11", "accounting-10", "extends"],
    ["accounting-12", "accounting-10", "extends"],
    ["accounting-13", "accounting-10", "extends"],
    ["purchases-2", "purchases-3", "extends"],
    ["purchases-3", "purchases-4", "extends"],
    ["purchases-6", "purchases-7", "extends"],
    ["security-0", "security-1", "includes"],
    ["security-2", "security-3", "extends"],
    ["ai-0", "ai-1", "includes"],
    ["ai-2", "ai-3", "extends"],
    ["ai-2", "ai-4", "extends"],
  ];
  relations.forEach(([source, target, relation]) => {
    const verticalRelation =
      (source.startsWith("cash-") &&
        target.startsWith("cash-") &&
        Math.floor(Number(source.split("-")[1]) / 2) <
          Math.floor(Number(target.split("-")[1]) / 2)) ||
      (source === "ai-2" && target === "ai-4");
    const twoColumnRelation = ["sales", "cash", "purchases", "security", "ai"].some(
      (section) => source.startsWith(`${section}-`) && target.startsWith(`${section}-`),
    );
    const sourceOnLeft = twoColumnRelation && Number(source.split("-")[1]) % 2 === 0;
    const targetOnLeft = twoColumnRelation && Number(target.split("-")[1]) % 2 === 0;
    edges.push({
      id: `relation-${source}-${target}`,
      source,
      target,
      sourceHandle: verticalRelation
        ? "source-bottom"
        : twoColumnRelation
          ? sourceOnLeft
            ? "source-right"
            : "source-left"
          : source.startsWith("accounting-") && target === "accounting-10"
            ? "source-right"
            : undefined,
      targetHandle: verticalRelation
        ? "target-top"
        : twoColumnRelation
          ? targetOnLeft
            ? "target-right"
            : "target-left"
          : source.startsWith("accounting-") && target === "accounting-10"
            ? "target-left"
            : undefined,
      type: "bezier",
      label: relation,
      labelStyle: { fontSize: 10, fill: "#333" },
      labelShowBg: false,
      style: {
        stroke: "#444",
        strokeWidth: 1.2,
        strokeDasharray: relation === "extends" ? "5 4" : undefined,
      },
      markerEnd: { type: MarkerType.ArrowClosed, color: "#444" },
    });
  });
  return { nodes, edges };
}
export default function UseCasesPage() {
  const graph = buildGraph();
  return (
    <main className="flex min-h-0 flex-1 flex-col">
      <ModuleHeader
        title="Diagrama de Casos de Uso"
        subtitle="Actores y funcionalidades del sistema integral de gestión gastronómica."
        icon={Workflow}
        iconClassName="bg-blue-100 text-blue-700"
      />
      <div className="flex-1 p-4">
        <div
          aria-label="Leyenda del diagrama"
          className="mb-3 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs"
        >
          <span className="font-semibold">Leyenda:</span>
          {modules.map((module) => (
            <span key={module.id} className="inline-flex items-center gap-1.5">
              <span
                className="size-3 rounded-full border"
                style={{ borderColor: module.color, backgroundColor: `${module.color}28` }}
              />
              {module.title}
            </span>
          ))}
          <span className="inline-flex items-center gap-1.5">
            <span className="font-mono">──→</span> includes
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="font-mono">┄┄→</span> extends
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="font-mono">♙ →</span> actor a caso de uso
          </span>
        </div>
        <div className="relative h-[calc(100vh-200px)] min-h-[600px] w-full overflow-hidden rounded-xl border border-border bg-background">
          <ReactFlowProvider>
            <ReactFlow
              nodes={graph.nodes}
              edges={graph.edges}
              nodeTypes={nodeTypes}
              fitView
              fitViewOptions={{ padding: 0.12 }}
              minZoom={0.08}
              maxZoom={1.5}
              nodesDraggable
              nodesConnectable={false}
              defaultEdgeOptions={{ zIndex: 1 }}
              proOptions={{ hideAttribution: true }}
              aria-label="Diagrama de casos de uso"
            >
              <Background gap={24} color="var(--color-border)" />
              <Controls />
              <MiniMap
                pannable
                zoomable
                nodeColor={(node) =>
                  typeof node.data?.color === "string" ? node.data.color : "#999"
                }
              />
            </ReactFlow>
          </ReactFlowProvider>
        </div>
      </div>
    </main>
  );
}
