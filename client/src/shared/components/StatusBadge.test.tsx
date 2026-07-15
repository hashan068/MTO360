import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { StatusBadge } from './StatusBadge';

describe('StatusBadge', () => {
  it.each([
    ['completed', 'completed'],
    ['cancelled', 'cancelled'],
    ['accepted', 'accepted'],
    ['quotation_sent', 'quotation sent'],
    ['pending', 'pending'],
    ['draft', 'draft'],
    ['production_delayed', 'production delayed'],
    ['quality_hold', 'quality hold'],
  ])('renders %s as readable semantic status', (status, label) => {
    render(<StatusBadge status={status} />);
    expect(screen.getByText(label)).toBeInTheDocument();
  });
});
