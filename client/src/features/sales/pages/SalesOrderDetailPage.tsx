import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Alert, App as AntApp, Button, Card, Col, Descriptions, Empty, Flex, List, Result, Row, Skeleton, Space, Steps, Table, Tabs, Tag, Typography } from 'antd';
import { AlertOutlined, ArrowLeftOutlined, ArrowRightOutlined, BuildOutlined, CheckCircleOutlined, ClockCircleOutlined, WarningOutlined } from '@ant-design/icons';
import { getSalesOrderLifecycle, salesOrdersApi } from '@/features/sales/api';
import type { SalesOrderStatus } from '@/features/sales/types';
import type { LifecycleStage } from '@/features/sales/types/lifecycle';
import { PageHeader } from '@/shared/components/PageHeader';
import { StatusBadge } from '@/shared/components/StatusBadge';
import { formatCurrency, formatDate } from '@/shared/lib/utils';
import styles from './SalesOrderDetailPage.module.css';

const tabs = ['Overview', 'Lifecycle', 'Production', 'Quality', 'Activity'] as const;
type Tab = typeof tabs[number];

function LifecycleRail({ stages }: { stages: LifecycleStage[] }) {
  return (
    <Steps
      current={Math.max(0, stages.findIndex((stage) => stage.state === 'current' || stage.state === 'blocked'))}
      items={stages.map((stage) => ({
        title: stage.label,
        description: stage.summary || stage.status.replaceAll('_', ' '),
        status: stage.state === 'complete' ? 'finish' : stage.state === 'blocked' ? 'error' : stage.state === 'current' ? 'process' : 'wait',
      }))}
      responsive
      size="small"
    />
  );
}

export default function SalesOrderDetailPage() {
  const orderId = Number(useParams<{ id: string }>().id);
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { message } = AntApp.useApp();
  const [tab, setTab] = useState<Tab>('Overview');
  const orderQuery = useQuery({ queryKey: ['sales', 'orders', 'detail', orderId], queryFn: () => salesOrdersApi.retrieve(orderId), enabled: orderId > 0 });
  const lifecycleQuery = useQuery({ queryKey: ['sales', 'orders', orderId, 'lifecycle'], queryFn: () => getSalesOrderLifecycle(orderId), enabled: orderId > 0 });
  const statusMutation = useMutation({
    mutationFn: (status: SalesOrderStatus) => salesOrdersApi.updateStatus(orderId, { status }),
    onSuccess: async () => {
      void message.success('Order status updated');
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sales', 'orders'] }),
        queryClient.invalidateQueries({ queryKey: ['sales', 'orders', orderId, 'lifecycle'] }),
      ]);
    },
    onError: () => void message.error('The order could not be updated'),
  });
  const order = orderQuery.data;
  const lifecycle = lifecycleQuery.data;
  const productionStages = lifecycle?.stages.filter((stage) => ['manufacturing', 'operations'].includes(stage.key)) ?? [];
  const nextAction = lifecycle?.next_actions[0];
  const orderValue = useMemo(() => order?.order_items.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0) ?? 0, [order]);

  const executeNext = () => {
    if (!nextAction) return;
    if (nextAction.key === 'confirm_order') statusMutation.mutate('confirmed');
    else if (nextAction.key === 'complete_order') statusMutation.mutate('ready_to_ship');
    else if (nextAction.key === 'release_to_production') navigate(`/manufacturing/orders?sales_order=${orderId}`);
    else if (nextAction.key === 'schedule_operations') navigate('/manufacturing/scheduler');
    else if (nextAction.key === 'review_quality_hold') { setTab('Quality'); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  };

  if (orderQuery.isLoading || lifecycleQuery.isLoading) return <Space direction="vertical" size="large" className={styles.page}><Skeleton active /><Skeleton active /><Skeleton active /></Space>;
  if (!order || !lifecycle) return <Result status="error" title="This sales order could not be loaded" extra={<Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/sales/orders')}>Back to orders</Button>} />;

  const overview = (
    <Row gutter={[20, 20]}>
      <Col xs={24} xl={17}>
        <Card title="Commercial overview">
          <Descriptions bordered column={{ xs: 1, sm: 2, lg: 4 }} size="small" items={[
            { key: 'customer', label: 'Customer', children: lifecycle.customer },
            { key: 'due', label: 'Due date', children: formatDate(lifecycle.due_date) },
            { key: 'value', label: 'Order value', children: formatCurrency(orderValue || order.total_amount) },
            { key: 'source', label: 'Source', children: order.quotation_reference ? `QUO-${order.quotation_reference.id}` : 'Direct order' },
          ]} />
          <Table
            className={styles.lines}
            dataSource={order.order_items}
            pagination={false}
            rowKey="id"
            scroll={{ x: 620 }}
            columns={[
              { title: 'Product', key: 'product', render: (_, item) => <div><Typography.Text strong>{item.product_name || `Product ${item.product_id}`}</Typography.Text><br /><Typography.Text type="secondary">#{item.product_id}</Typography.Text></div> },
              { title: 'Quantity', dataIndex: 'quantity', align: 'right' },
              { title: 'Unit price', dataIndex: 'price', align: 'right', render: (value) => formatCurrency(value) },
              { title: 'Line total', key: 'total', align: 'right', render: (_, item) => <Typography.Text strong>{formatCurrency(Number(item.price) * item.quantity)}</Typography.Text> },
            ]}
          />
        </Card>
      </Col>
      <Col xs={24} xl={7}>
        <Card title="Next permitted action">
          {nextAction ? <Space direction="vertical" size="middle" className={styles.page}><ArrowRightOutlined className={styles.actionIcon} /><Typography.Text strong>{nextAction.label}</Typography.Text><Typography.Text type="secondary">Advance {nextAction.entity.reference} without leaving the traceable workflow.</Typography.Text><Button block loading={statusMutation.isPending} onClick={executeNext} type="primary">{nextAction.label}</Button></Space> : <Empty image={<CheckCircleOutlined />} description="No action required for your role." />}
        </Card>
      </Col>
    </Row>
  );

  const linkedLifecycle = (
    <Card title={<Typography.Title level={3} className={styles.cardTitle}>Linked lifecycle</Typography.Title>}>
      <List dataSource={lifecycle.stages} renderItem={(stage) => (
        <List.Item extra={<Flex gap="small" wrap><StatusBadge status={stage.status} />{stage.entities.map((entity) => <Tag key={`${entity.type}-${entity.id}`}>{entity.reference}</Tag>)}</Flex>}>
          <List.Item.Meta avatar={stage.state === 'complete' ? <CheckCircleOutlined className={styles.success} /> : stage.state === 'blocked' ? <WarningOutlined className={styles.danger} /> : <ClockCircleOutlined />} title={stage.label} description={stage.summary || formatDate(stage.timestamp)} />
        </List.Item>
      )} />
    </Card>
  );

  const production = (
    <Row gutter={[20, 20]}>{productionStages.map((stage) => <Col xs={24} lg={12} key={stage.key}><Card title={<Space><BuildOutlined />{stage.label}</Space>}><Typography.Paragraph type="secondary">{stage.summary || 'Production handoff status'}</Typography.Paragraph><Flex justify="space-between"><StatusBadge status={stage.status} /><Typography.Text type="secondary">{stage.owner || 'Unassigned'}</Typography.Text></Flex><Flex className={styles.entities} gap="small" wrap>{stage.entities.map((entity) => <Tag key={entity.id}>{entity.reference}</Tag>)}</Flex></Card></Col>)}</Row>
  );

  const quality = (
    <Card title={<Typography.Title level={3} className={styles.cardTitle}>Quality evidence and holds</Typography.Title>}>
      {lifecycle.exceptions.length === 0 ? <Empty image={<CheckCircleOutlined />} description="No open quality exceptions." /> : <List dataSource={lifecycle.exceptions} renderItem={(exception) => <List.Item extra={exception.entity ? <Tag>{exception.entity.reference}</Tag> : null}><List.Item.Meta avatar={<WarningOutlined className={exception.severity === 'critical' ? styles.danger : styles.warning} />} title={exception.message} description={`${exception.kind} · ${exception.severity}`} /></List.Item>} />}
    </Card>
  );

  const activity = (
    <Card title="Order activity">
      <List dataSource={lifecycle.stages.filter((stage) => stage.timestamp)} renderItem={(stage) => <List.Item><List.Item.Meta avatar={<ClockCircleOutlined />} title={stage.label} description={`${formatDate(stage.timestamp)} · ${stage.status.replaceAll('_', ' ')}`} /></List.Item>} />
    </Card>
  );

  return (
    <Space direction="vertical" size="large" className={styles.page}>
      <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/sales/orders')} type="text">Sales orders</Button>
      <PageHeader eyebrow="Order workspace" title={`SO-${String(order.id).padStart(5, '0')}`} description={`${lifecycle.customer} · Created ${formatDate(order.created_at_date || order.created_at)}`} actions={<Flex gap="small" align="center"><StatusBadge status={order.status} />{nextAction && <Button className={styles.desktopAction} loading={statusMutation.isPending} onClick={executeNext} type="primary">{nextAction.label} <ArrowRightOutlined /></Button>}</Flex>} />
      {lifecycle.blockers.length > 0 && <Alert icon={<AlertOutlined />} showIcon type="error" message={`${lifecycle.blockers.length} blocker${lifecycle.blockers.length === 1 ? '' : 's'} require attention`} description={<ul>{lifecycle.blockers.slice(0, 3).map((blocker, index) => <li key={`${blocker.message}-${index}`}>{blocker.message}</li>)}</ul>} />}
      <Card><LifecycleRail stages={lifecycle.stages} /></Card>
      <Tabs activeKey={tab} onChange={(key: string) => setTab(key as Tab)} items={tabs.map((item) => ({ key: item, label: item, children: item === 'Overview' ? overview : item === 'Lifecycle' ? linkedLifecycle : item === 'Production' ? production : item === 'Quality' ? quality : activity }))} />
      {nextAction && <div className={styles.mobileAction}><Button block loading={statusMutation.isPending} onClick={executeNext} type="primary">{nextAction.label} <ArrowRightOutlined /></Button></div>}
    </Space>
  );
}
