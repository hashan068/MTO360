import { theme, type ThemeConfig } from 'antd';

export type ResolvedTheme = 'light' | 'dark';
export type DensityMode = 'compact' | 'comfortable';

const sharedTokens: ThemeConfig['token'] = {
  colorPrimary: '#315f91',
  colorInfo: '#2878bd',
  colorSuccess: '#2f855a',
  colorWarning: '#b7791f',
  colorError: '#c53030',
  colorLink: '#315f91',
  borderRadius: 8,
  borderRadiusLG: 12,
  controlHeight: 40,
  fontFamily:
    'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
};

export function createThemeConfig(
  mode: ResolvedTheme,
  density: DensityMode,
): ThemeConfig {
  const algorithms = [mode === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm];
  if (density === 'compact') algorithms.push(theme.compactAlgorithm);

  return {
    cssVar: { key: `mto360-${mode}-${density}`, prefix: 'mto' },
    algorithm: algorithms,
    hashed: true,
    token: {
      ...sharedTokens,
      colorBgLayout: mode === 'dark' ? '#101720' : '#f5f7fa',
      colorBgContainer: mode === 'dark' ? '#18212d' : '#ffffff',
      colorBorderSecondary: mode === 'dark' ? '#2b3745' : '#e7ebf0',
      // Ant's default secondary/tertiary text is intentionally subtle, but at
      // compact ERP font sizes it falls below WCAG 2.2 AA. Keep supporting
      // information readable instead of relying on opacity for hierarchy.
      colorTextSecondary: mode === 'dark' ? '#c4cbd3' : '#595959',
      colorTextTertiary: mode === 'dark' ? '#aeb8c4' : '#595959',
      colorTextQuaternary: mode === 'dark' ? '#98a5b3' : '#595959',
    },
    components: {
      Button: { controlHeight: density === 'compact' ? 36 : 40 },
      Breadcrumb: {
        itemColor: mode === 'dark' ? '#c4cbd3' : '#595959',
        linkColor: mode === 'dark' ? '#c4cbd3' : '#595959',
        separatorColor: mode === 'dark' ? '#aeb8c4' : '#595959',
      },
      Card: { bodyPadding: density === 'compact' ? 16 : 20, headerHeight: 52 },
      Form: { itemMarginBottom: density === 'compact' ? 16 : 20 },
      Layout: {
        bodyBg: mode === 'dark' ? '#101720' : '#f5f7fa',
        headerBg: mode === 'dark' ? '#18212d' : '#ffffff',
        siderBg: '#102238',
      },
      Table: {
        cellPaddingBlock: density === 'compact' ? 10 : 14,
        cellPaddingInline: density === 'compact' ? 12 : 16,
        headerBg: mode === 'dark' ? '#202b38' : '#f7f9fb',
      },
    },
  };
}
