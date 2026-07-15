import { useQuery } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Button, Card, Col, Empty, Flex, List, Row, Space, Statistic, Typography } from 'antd';
import {
  ArrowRightOutlined,
  CheckCircleOutlined,
  ContainerOutlined,
  DashboardOutlined,
  ShoppingCartOutlined,
  SyncOutlined,
  WarningOutlined,
  BuildOutlined,
} from '@ant-design/icons';
import { salesOrdersApi } from '@/features/sales/api';
import { manufacturingOrdersApi } from '@/features/manufacturing/api';
import { componentsApi, purchaseRequisitionsApi } from '@/features/inventory/api';
import { useAuthStore } from '@/features/auth/store/authStore';
import { MetricCard } from '@/shared/components/MetricCard';
import { PageHeader } from '@/shared/components/PageHeader';
import { StatusBadge } from '@/shared/components/StatusBadge';
import { formatDate } from '@/shared/lib/utils';
import styles from './DashboardPage.module.css';

type Persona = 'Executive' | 'Sales' | 'Planner' | 'Operator' | 'Quality';

export default function DashboardPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const user = useAuthStore((state) => state.user);
  const permissions = user?.permissions ?? [];
  const can = (prefix: string) => Boolean(user?.is_superuser || permissions.includes('*') || permissions.some((code) => code.startsWith(prefix)));
  const roles = (user?.roles ?? []).join(' ').toLowerCase();
  const persona: Persona = roles.includes('quality') ? 'Quality' : roles.includes('operator') ? 'Operator' : roles.includes('planner') || roles.includes('production') ? 'Planner' : roles.includes('sales') ? 'Sales' : 'Executive';
  const sales = useQuery({ queryKey: ['dashboard', 'sales'], queryFn: () => salesOrdersApi.list({ limit: 12 }), enabled: can('sales.') });
  const manufacturing = useQuery({ queryKey: ['dashboard', 'manufacturing'], queryFn: () => manufacturingOrdersApi.list({ limit: 12 }), enabled: can('mfg.') });
  const components = useQuery({ queryKey: ['dashboard', 'components'], queryFn: () => componentsApi.list({ limit: 30 }), enabled: can('inv.') });
  const requisitions = useQuery({ queryKey: ['dashboard', 'requisitions'], queryFn: () => purchaseRequisitionsApi.list({ limit: 20 }), enabled: can('inv.') || can('proc.') });
  const orders = sales.data ?? [];
  const mos = manufacturing.data ?? [];
  const stock = components.data ?? [];
  const prs = requisitions.data ?? [];
  const metrics = {
    activeOrders: orders.filter((item) => !['delivered', 'cancelled'].includes(item.status)).length,
    delayedOrders: orders.filter((item) => item.status === 'production_delayed').length,
    production: mos.filter((item) => String(item.status).toLowerCase().includes('progress') || String(item.status).toLowerCase().includes('production')).length,
    shortages: stock.filter((item) => item.quantity <= item.reorder_level).length,
    pendingPrs: prs.filter((item) => String(item.status).toLowerCase() === 'pending').length,
  };
  const focus = {
    Executive: { title: 'Cross-module exceptions', description: 'Revenue commitments at risk, material shortages, and active production.', items: orders.filter((order) => ['production_delayed', 'processing'].includes(order.status)).slice(0, 5) },
    Sales: { title: 'Customer commitments', description: 'Orders needing commercial follow-up or production visibility.', items: orders.filter((order) => !['delivered', 'cancelled'].includes(order.status)).slice(0, 5) },
    Planner: { title: 'Planning queue', description: 'Confirmed orders awaiting a clean production handoff.', items: orders.filter((order) => ['confirmed', 'processing', 'production_delayed'].includes(order.status)).slice(0, 5) },
    Operator: { title: 'Current operations', description: 'Manufacturing work in progress and ready for execution.', items: orders.filter((order) => ['production_scheduled', 'in_production'].includes(order.status)).slice(0, 5) },
    Quality: { title: 'Quality watchlist', description: 'Orders in production where inspection traceability matters most.', items: orders.filter((order) => ['in_production', 'production_delayed', 'ready_to_ship'].includes(order.status)).slice(0, 5) },
  }[persona];
  const journey = searchParams.get('journey') === 'mto';

  return (
    <Space direction="vertical" size="large" className={styles.page}>
      <PageHeader
        eyebrow={`${persona} view`}
        title={`Good day, ${user?.username ?? 'team'}`}
        description="Here is what needs attention across the make-to-order lifecycle."
        actions={journey ? <Button icon={<DashboardOutlined />} onClick={() => navigate('/sales/rfqs')}>Start guided MTO journey</Button> : undefined}
      />
      {journey && <Alert showIcon type="info" message="Guided MTO journey is active" description="Begin with the seeded RFQ, convert it to a quotation, release the sales order, then follow production and quality evidence in the Order Workspace." />}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} xl={6}><MetricCard label="Active sales orders" value={metrics.activeOrders} hint="customer commitments" icon={ShoppingCartOutlined} /></Col>
        <Col xs={24} sm={12} xl={6}><MetricCard label="In production" value={metrics.production} hint="manufacturing orders" icon={BuildOutlined} accent="success" /></Col>
        <Col xs={24} sm={12} xl={6}><MetricCard label="Material shortages" value={metrics.shortages} hint="at or below reorder point" icon={ContainerOutlined} accent={metrics.shortages ? 'warning' : 'success'} /></Col>
        <Col xs={24} sm={12} xl={6}><MetricCard label="Orders at risk" value={metrics.delayedOrders} hint="production delayed" icon={WarningOutlined} accent={metrics.delayedOrders ? 'destructive' : 'success'} /></Col>
      </Row>
      <Row gutter={[20, 20]}>
        <Col xs={24} xl={16}>
          <Card title={focus.title} extra={<Button type="link" onClick={() => navigate('/sales/orders')}>View all <ArrowRightOutlined /></Button>}>
            <Typography.Paragraph type="secondary">{focus.description}</Typography.Paragraph>
            <List
              dataSource={focus.items}
              locale={{ emptyText: <Empty image={<CheckCircleOutlined />} description="Queue is clear — no matching order exceptions." /> }}
              renderItem={(order) => (
                <List.Item className={styles.order} onClick={() => navigate(`/sales/orders/${order.id}`)} tabIndex={0} role="button" onKeyDown={(event) => event.key === 'Enter' && navigate(`/sales/orders/${order.id}`)}>
                  <List.Item.Meta title={`SO-${String(order.id).padStart(5, '0')} · ${order.customer_name || `Customer ${order.customer_id}`}`} description={`Due ${formatDate(order.delivery_date)}`} />
                  <StatusBadge status={order.status} />
                  <ArrowRightOutlined />
                </List.Item>
              )}
            />
          </Card>
        </Col>
        <Col xs={24} xl={8}>
          <Card title="Operational pulse">
            <Space direction="vertical" className={styles.page}>
              <Button block className={styles.pulse} icon={<ContainerOutlined />} onClick={() => navigate('/inventory/components')}>
                <Flex vertical align="flex-start"><Statistic value={metrics.shortages} /><Typography.Text type="secondary">Low-stock components</Typography.Text></Flex>
              </Button>
              <Button block className={styles.pulse} icon={<SyncOutlined />} onClick={() => navigate('/inventory/purchase-requisitions')}>
                <Flex vertical align="flex-start"><Statistic value={metrics.pendingPrs} /><Typography.Text type="secondary">Pending requisitions</Typography.Text></Flex>
              </Button>
            </Space>
          </Card>
        </Col>
      </Row>
    </Space>
  );
}
