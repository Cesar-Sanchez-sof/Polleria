'use client';

import {
  Background, Controls, Handle, MiniMap, Position, ReactFlow,
  ReactFlowProvider, type Edge, type Node, type NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { ModuleHeader } from '@/components/shared/ModuleHeader';
import { Workflow } from 'lucide-react';

type UseCaseData = { label: string; color: string; planned?: boolean };
type UseCaseNode = Node<UseCaseData, 'useCase'>;
const modules = [
  { id: 'sales', title: 'Ventas y salón', color: '#3975cf', x: 80, y: 70, cases: ['Listar productos', 'Ver mesas', 'Tomar pedido', 'Ver lista de pedidos', 'Editar pedido', 'Despachar bebidas', 'Cancelar pedido', 'Avanzar estado (cocina)'] },
  { id: 'cash', title: 'Caja, cobros y comprobantes', color: '#4b9f35', x: 80, y: 470, cases: ['Gestionar jornada de caja', 'Registrar salida de emergencia', 'Pagar con Mercado Pago', 'Mostrar pedidos por cobrar', 'Cerrar pedido y cobrar', 'Consultar facturas', 'Emitir comprobante', 'Consultar DNI / RUC'] },
  { id: 'accounting', title: 'Contabilidad', color: '#d9a000', x: 780, y: 70, cases: ['Registrar cuentas contables', 'Registrar asiento manual', 'Consultar libro mayor', 'Gestionar periodos', 'Balance de comprobación', 'Estado de resultados', 'Flujo de efectivo', 'Reportes contables', 'Resumen ejecutivo', 'Dashboard contable', 'Libros SUNAT (PLE)'] },
  { id: 'purchases', title: 'Compras e inventario', color: '#e77a16', x: 1510, y: 70, cases: ['Consultar comprobantes SUNAT', 'Registrar comprobante', 'Listar compras', 'Registrar compra unificada', 'Cuentas por pagar', 'Kardex y movimientos', 'Registrar mermas', 'Ajustes de inventario', 'Gestionar proveedores', 'Configurar insumos'] },
  { id: 'security', title: 'Seguridad y auditoría', color: '#8b50af', x: 2240, y: 70, cases: ['Gestionar usuarios', 'Registrar logs de auditoría', 'Gestionar roles', 'Asignar roles y permisos', 'Consultar logs de auditoría', 'Iniciar sesión'] },
  { id: 'hr', title: 'RRHH y BI (planificado)', color: '#248f89', x: 1510, y: 600, cases: ['Dashboard de RRHH', 'Gestionar horarios laborales', 'Registrar empleado', 'Registrar asistencia', 'Consultar y editar empleados', 'Gestionar vacaciones', 'Calcular remuneraciones', 'BI conectado a ventas', 'BI conectado a compras'], planned: true },
  { id: 'settings', title: 'Configuración y catálogo', color: '#777777', x: 2240, y: 600, cases: ['Registrar mesas', 'Gestionar salones y áreas', 'Actualizar platos en carta', 'Configurar comprobantes', 'Configurar datos del restaurante', 'Configurar impresoras'] },
  { id: 'ai', title: 'Asistente de IA', color: '#d83228', x: 2240, y: 1080, cases: ['Generar consultas SQL', 'Consultar en lenguaje natural', 'Conversar con el asistente', 'Interpretar consultas contables', 'Seleccionar modelo'] },
];
const actors = [
  { id: 'waiter', label: 'Mesero', x: 0, y: 190, modules: ['sales'] },
  { id: 'cook', label: 'Cocinero', x: 0, y: 410, modules: ['sales', 'purchases'] },
  { id: 'cashier', label: 'Cajero', x: 0, y: 630, modules: ['cash'] },
  { id: 'accountant', label: 'Contador', x: 690, y: 410, modules: ['accounting', 'purchases'] },
  { id: 'sunat', label: 'SUNAT', x: 1430, y: 130, modules: ['purchases'] },
  { id: 'admin', label: 'Administrador', x: 2930, y: 340, modules: ['security', 'settings', 'ai', 'hr'] },
  { id: 'mp', label: 'Mercado Pago', x: 0, y: 870, modules: ['cash'] },
];
function CaseNode({ data }: NodeProps<UseCaseNode>) {
  return <div className="flex h-[76px] w-[250px] items-center justify-center rounded-[50%] border-2 bg-background px-8 py-3 text-center text-xs shadow-sm" style={{ borderColor: data.color, backgroundColor: `${data.color}28` }}>
    <Handle type="target" position={Position.Left} className="!size-1 !border-0 !bg-transparent" />{data.label}<Handle type="source" position={Position.Right} className="!size-1 !border-0 !bg-transparent" />
  </div>;
}
function ActorNode({ data }: NodeProps<Node<{label:string}, 'actor'>>) {
  return <div className="flex w-28 flex-col items-center gap-1 text-center text-xs font-semibold"><span className="text-4xl leading-none">♙</span>{data.label}<Handle type="source" position={Position.Right} className="!size-1 !border-0 !bg-transparent" /></div>;
}
const nodeTypes = { useCase: CaseNode, actor: ActorNode };
function buildGraph() {
  const nodes: Node[] = [];
  const edges: Edge[] = [];
  for (const domain of modules) {
    const rows = Math.ceil(domain.cases.length / 2);
    nodes.push({ id: `group-${domain.id}`, type: 'default', position: { x: domain.x, y: domain.y }, draggable: false, selectable: false, style: { width: 680, height: Math.max(175, 78 + rows * 84), border: `2px ${domain.planned ? 'dashed' : 'solid'} ${domain.color}`, borderRadius: 20, background: `${domain.color}0c`, color: domain.color, fontWeight: 700, padding: '14px 18px', zIndex: -1 }, data: { label: domain.title } });
    domain.cases.forEach((label, index) => {
      const id = `${domain.id}-${index}`;
      nodes.push({ id, type: 'useCase', parentId: `group-${domain.id}`, extent: 'parent', position: { x: 18 + (index % 2) * 326, y: 55 + Math.floor(index / 2) * 84 }, data: { label, color: domain.color } });
    });
  }
  for (const actor of actors) {
    nodes.push({ id: actor.id, type: 'actor', position: { x: actor.x, y: actor.y }, data: { label: actor.label } });
    actor.modules.forEach((moduleId) => edges.push({ id: `${actor.id}-${moduleId}`, source: actor.id, target: `${moduleId}-0`, type: 'smoothstep', style: { stroke: '#888', strokeWidth: 1.4 } }));
  }
  return { nodes, edges };
}
export default function UseCasesPage() {
  const graph = buildGraph();
  return <main className="flex min-h-0 flex-1 flex-col">
    <ModuleHeader title="Diagrama de Casos de Uso" subtitle="Actores y funcionalidades del sistema integral de gestión gastronómica." icon={Workflow} iconClassName="bg-blue-100 text-blue-700" />
    <div className="flex-1 p-4"><div className="relative h-[calc(100vh-160px)] min-h-[650px] w-full overflow-hidden rounded-xl border border-border bg-background">
      <ReactFlowProvider><ReactFlow nodes={graph.nodes} edges={graph.edges} nodeTypes={nodeTypes} fitView fitViewOptions={{ padding: 0.12 }} minZoom={0.08} maxZoom={1.5} nodesDraggable nodesConnectable={false} defaultEdgeOptions={{ zIndex: 1 }} proOptions={{ hideAttribution: true }} aria-label="Diagrama de casos de uso">
        <Background gap={24} color="var(--color-border)" /><Controls /><MiniMap pannable zoomable nodeColor={(node) => typeof node.data?.color === 'string' ? node.data.color : '#999'} />
      </ReactFlow></ReactFlowProvider>
    </div></div>
  </main>;
}
