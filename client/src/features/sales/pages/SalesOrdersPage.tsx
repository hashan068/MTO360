import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useDeferredValue, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Card, Flex, Grid, Input, Select, Space, Table, Typography, type TableColumnsType as ColumnsType } from 'antd';
import { ArrowLeftOutlined, ArrowRightOutlined, SearchOutlined, ShoppingCartOutlined } from '@ant-design/icons';
import { salesOrdersApi } from '@/features/sales/api';
import type { SalesOrder, SalesOrderStatus } from '@/features/sales/types';
import { EmptyState } from '@/shared/components/EmptyState';
import { PageHeader } from '@/shared/components/PageHeader';
import { StatusBadge } from '@/shared/components/StatusBadge';
import { formatCurrency, formatDate } from '@/shared/lib/utils';
import styles from './SalesOrdersPage.module.css';

const statuses: Array<{ value: '' | SalesOrderStatus; label: string }> = [
  { value: '', label: 'All statuses' }, { value: 'pending', label: 'Pending' }, { value: 'confirmed', label: 'Confirmed' }, { value: 'processing', label: 'Processing' }, { value: 'production_scheduled', label: 'Production scheduled' }, { value: 'in_production', label: 'In production' }, { value: 'production_delayed', label: 'Delayed' }, { value: 'ready_to_ship', label: 'Ready to ship' }, { value: 'delivered', label: 'Delivered' }, { value: 'cancelled', label: 'Cancelled' },
];

export default function SalesOrdersPage() {
  const navigate = useNavigate();
  const screens = Grid.useBreakpoint();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<'' | SalesOrderStatus>('');
  const deferredSearch = useDeferredValue(search);
  const pageSize = 10;
  const { data, isLoading, isFetching } = useQuery({
    queryKey: ['sales', 'orders', 'workspace-list', page, deferredSearch, status],
    queryFn: () => salesOrdersApi.listPage({ page, page_size: pageSize, search: deferredSearch || undefined, status: status || undefined, sort_by: 'created_at', sort_order: 'desc' }),
    placeholderData: keepPreviousData,
  });
  const orders = data?.items ?? [];
  const openOrder = (order: SalesOrder) => navigate(`/sales/orders/${order.id}`);
  const columns: ColumnsType<SalesOrder> = [
    { title: 'Order', key: 'order', render: (_, order) => <Typography.Text strong>SO-{String(order.id).padStart(5, '0')}</Typography.Text> },
    { title: 'Customer', key: 'customer', render: (_, order) => order.customer_name || `Customer ${order.customer_id}` },
    { title: 'Created', key: 'created', render: (_, order) => formatDate(order.created_at_date || order.created_at) },
    { title: 'Commitment', dataIndex: 'delivery_date', render: (value) => formatDate(value) },
    { title: 'Value', dataIndex: 'total_amount', align: 'right', render: (value) => formatCurrency(value) },
    { title: 'Status', dataIndex: 'status', render: (value) => <StatusBadge status={value} /> },
    { title: '', key: 'open', width: 44, render: () => <ArrowRightOutlined aria-hidden="true" /> },
  ];

  return (
    <Space direction="vertical" size="large" className={styles.page}>
      <PageHeader eyebrow="Sales workspace" title="Sales orders" description="Prioritize customer commitments, production handoffs, and fulfillment exceptions." />
      <Card>
        <Flex className={styles.filters} gap="middle" wrap>
          <Input
            allowClear
            aria-label="Search sales orders"
            className={styles.search}
            onChange={(event) => { setSearch(event.target.value); setPage(1); }}
            placeholder="Search order or customer…"
            prefix={<SearchOutlined />}
            value={search}
          />
          <Select
            aria-label="Filter by status"
            className={styles.status}
            onChange={(value) => { setStatus(value); setPage(1); }}
            options={statuses}
            value={status}
          />
        </Flex>
        {screens.md ? (
          <Table<SalesOrder>
            columns={columns}
            dataSource={orders}
            loading={isLoading || isFetching}
            locale={{ emptyText: <EmptyState icon={ShoppingCartOutlined} title="No sales orders found" description="Try a broader search or clear the status filter." /> }}
            onRow={(order) => ({
              className: styles.row,
              onClick: () => openOrder(order),
              onKeyDown: (event) => { if (event.key === 'Enter') openOrder(order); },
              role: 'button',
              tabIndex: 0,
            })}
            pagination={{ current: page, pageSize, total: data?.total ?? 0, showSizeChanger: false, onChange: setPage, showTotal: (total) => `${total} orders` }}
            rowKey="id"
            scroll={{ x: 820 }}
          />
        ) : (
          <Space direction="vertical" className={styles.page}>
            {isLoading ? <Card loading /> : orders.length === 0 ? <EmptyState icon={ShoppingCartOutlined} title="No sales orders found" description="Try a broader search or clear the status filter." /> : orders.map((order) => (
              <button key={order.id} type="button" className={styles.mobileButton} onClick={() => openOrder(order)}>
                <Card className={styles.mobileCard}>
                  <Flex justify="space-between" gap="small" align="flex-start"><div><Typography.Text strong>SO-{String(order.id).padStart(5, '0')}</Typography.Text><br /><Typography.Text type="secondary">{order.customer_name || `Customer ${order.customer_id}`}</Typography.Text></div><StatusBadge status={order.status} /></Flex>
                  <Flex justify="space-between" align="flex-end" className={styles.mobileFooter}><div><Typography.Text type="secondary">Delivery</Typography.Text><br /><Typography.Text>{formatDate(order.delivery_date)}</Typography.Text></div><Typography.Text strong>{formatCurrency(order.total_amount)}</Typography.Text></Flex>
                </Card>
              </button>
            ))}
            <Flex justify="space-between">
              <Button icon={<ArrowLeftOutlined />} disabled={page === 1 || isFetching} onClick={() => setPage((value) => value - 1)}>Previous</Button>
              <Button disabled={page * pageSize >= (data?.total ?? 0) || isFetching} onClick={() => setPage((value) => value + 1)}>Next <ArrowRightOutlined /></Button>
            </Flex>
          </Space>
        )}
      </Card>
    </Space>
  );
}
