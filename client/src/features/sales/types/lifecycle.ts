export type LifecycleState = 'complete' | 'current' | 'blocked' | 'upcoming';
export interface LifecycleEntity { type: string; id: number; reference: string }
export interface LifecycleStage { key: string; label: string; status: string; state: LifecycleState; timestamp?: string | null; owner?: string | null; entities: LifecycleEntity[]; summary?: string | null }
export interface LifecycleException { kind: 'blocker' | 'material' | 'quality' | 'schedule'; severity: 'info' | 'warning' | 'critical'; message: string; entity?: LifecycleEntity | null }
export interface LifecycleAction { key: string; label: string; permission: string; entity: LifecycleEntity }
export interface SalesOrderLifecycle { sales_order_id: number; customer: string; due_date?: string | null; overall_status: string; stages: LifecycleStage[]; blockers: LifecycleException[]; exceptions: LifecycleException[]; next_actions: LifecycleAction[] }
