import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';
import axe from 'axe-core';
import LoginPage from './LoginPage';
import { useAuthStore } from '@/features/auth/store/authStore';

describe('LoginPage accessibility', () => {
  beforeEach(() => useAuthStore.setState({ accessToken: null, user: null, isInitialized: true, isAuthenticating: false, error: null }));

  it('has no critical or serious accessibility violations', async () => {
    render(<MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><LoginPage /></MemoryRouter>);
    expect(screen.getByRole('heading', { name: /sign in to your workspace/i })).toBeInTheDocument();
    const result = await axe.run(document.body, { rules: { 'color-contrast': { enabled: false } } });
    expect(result.violations.filter((item) => ['critical', 'serious'].includes(item.impact ?? ''))).toEqual([]);
  });
});
