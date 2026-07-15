import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { Button, Form, Input, Table } from 'antd';

describe('Ant ERP foundation contract', () => {
  it('submits controlled form values through the shared form contract', async () => {
    const user = userEvent.setup();
    const onFinish = vi.fn();
    render(
      <Form onFinish={onFinish}>
        <Form.Item label="Order reference" name="reference" required>
          <Input />
        </Form.Item>
        <Button htmlType="submit" type="primary">Save order</Button>
      </Form>,
    );

    await user.type(screen.getByLabelText(/order reference/i), 'SO-00042');
    await user.click(screen.getByRole('button', { name: /save order/i }));
    expect(onFinish).toHaveBeenCalledWith({ reference: 'SO-00042' });
  });

  it('renders typed business records and exposes keyboard-focusable rows', () => {
    render(
      <Table
        rowKey="id"
        dataSource={[{ id: 42, customer: 'Apex Industrial' }]}
        columns={[
          { title: 'Order', dataIndex: 'id', render: (id: number) => `SO-${id}` },
          { title: 'Customer', dataIndex: 'customer' },
        ]}
        onRow={() => ({ tabIndex: 0 })}
        pagination={false}
      />,
    );

    expect(screen.getByText('SO-42')).toBeInTheDocument();
    expect(screen.getByText('Apex Industrial').closest('tr')).toHaveAttribute('tabindex', '0');
  });

  it('preserves nested line-item values produced by dynamic form lists', async () => {
    const user = userEvent.setup();
    const onFinish = vi.fn();
    render(
      <Form initialValues={{ items: [] }} onFinish={onFinish}>
        <Form.List name="items">
          {(fields, { add }) => <>
            {fields.map((field) => <Form.Item key={field.key} label="Product" name={[field.name, 'product']}><Input /></Form.Item>)}
            <Button onClick={() => add({})}>Add line</Button>
          </>}
        </Form.List>
        <Button htmlType="submit">Submit RFQ</Button>
      </Form>,
    );

    await user.click(screen.getByRole('button', { name: 'Add line' }));
    await user.type(screen.getByLabelText('Product'), 'Precision Drive Assembly');
    await user.click(screen.getByRole('button', { name: 'Submit RFQ' }));
    expect(onFinish).toHaveBeenCalledWith({ items: [{ product: 'Precision Drive Assembly' }] });
  });
});
