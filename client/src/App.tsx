import { useEffect, useMemo, useState } from 'react';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { App as AntApp, ConfigProvider } from 'antd';
import AppRoutes from '@/routes';
import { useUIStore } from '@/shared/state/uiStore';
import { AxiosError } from 'axios';
import { createThemeConfig, type ResolvedTheme } from '@/app/theme';

export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  const status = error instanceof AxiosError ? error.response?.status : undefined;
  if (status && status >= 400 && status < 500) return false;
  return failureCount < 1;
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30_000, retry: shouldRetryQuery, refetchOnWindowFocus: false },
    mutations: { retry: 0 },
  },
});

const App = () => {
  const themeMode = useUIStore((state) => state.theme);
  const density = useUIStore((state) => state.density);
  const [resolvedTheme, setResolvedTheme] = useState<ResolvedTheme>(() => {
    if (themeMode === 'light' || themeMode === 'dark') return themeMode;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  });

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');

    const computeTheme = (): 'light' | 'dark' => {
      if (themeMode === 'dark') return 'dark';
      if (themeMode === 'light') return 'light';
      return mq.matches ? 'dark' : 'light';
    };

    const updateTheme = () => {
      const next = computeTheme();
      setResolvedTheme(next);
      document.documentElement.classList.toggle('dark', next === 'dark');
      document.documentElement.classList.toggle('light', next === 'light');
      document.documentElement.style.colorScheme = next;
    };

    updateTheme();

    if (themeMode === 'system') {
      mq.addEventListener('change', updateTheme);
      return () => mq.removeEventListener('change', updateTheme);
    }

    return undefined;
  }, [themeMode]);

  const antTheme = useMemo(
    () => createThemeConfig(resolvedTheme, density),
    [density, resolvedTheme],
  );

  return (
    <ConfigProvider theme={antTheme} componentSize={density === 'compact' ? 'small' : 'middle'}>
      <AntApp notification={{ placement: 'topRight' }}>
        <QueryClientProvider client={queryClient}>
          <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
            <AppRoutes />
          </BrowserRouter>
        </QueryClientProvider>
      </AntApp>
    </ConfigProvider>
  );
};

export default App;

