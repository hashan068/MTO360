import {
  BgColorsOutlined,
  DownOutlined,
  LogoutOutlined,
  MenuOutlined,
  SearchOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useMemo } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Avatar, Breadcrumb, Button, Dropdown, Layout, Space, Typography } from 'antd';
import { useAuthStore } from '@/features/auth/store/authStore';
import { type DensityMode, type ThemeMode, useUIStore } from '@/shared/state/uiStore';
import styles from './Header.module.css';

const titles: Record<string, string> = {
  dashboard: 'Command center', sales: 'Sales', manufacturing: 'Manufacturing',
  inventory: 'Inventory', procurement: 'Procurement', quality: 'Quality',
  finance: 'Finance', crm: 'CRM', maintenance: 'Maintenance', hr: 'People',
};

export default function Header({ onOpenMobile }: { onOpenMobile: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const signOut = useAuthStore((state) => state.signOut);
  const theme = useUIStore((state) => state.theme);
  const density = useUIStore((state) => state.density);
  const setTheme = useUIStore((state) => state.setTheme);
  const setDensity = useUIStore((state) => state.setDensity);
  const segments = location.pathname.split('/').filter(Boolean);
  const title = titles[segments[0] ?? 'dashboard'] ?? 'Workspace';
  const crumbs = useMemo(
    () => [{ title: 'MTO360' }, ...segments.map((segment) => ({ title: segment.replaceAll('-', ' ') }))],
    [segments],
  );
  const logout = async () => { await signOut(); navigate('/login', { replace: true }); };

  const settingsItems = [
    { type: 'group' as const, label: 'Theme', children: (['light', 'dark', 'system'] as ThemeMode[]).map((mode) => ({ key: `theme:${mode}`, label: `${theme === mode ? '✓ ' : ''}${mode[0].toUpperCase()}${mode.slice(1)}` })) },
    { type: 'group' as const, label: 'Density', children: (['compact', 'comfortable'] as DensityMode[]).map((mode) => ({ key: `density:${mode}`, label: `${density === mode ? '✓ ' : ''}${mode[0].toUpperCase()}${mode.slice(1)}` })) },
  ];

  return (
    <Layout.Header className={styles.header}>
      <Button className={styles.mobileMenu} type="text" icon={<MenuOutlined />} onClick={onOpenMobile} aria-label="Open navigation" />
      <div className={styles.heading}>
        <Breadcrumb className={styles.breadcrumb} items={crumbs} />
        <Typography.Title level={4} ellipsis className={styles.title}>{title}</Typography.Title>
      </div>
      <Button className={styles.search} icon={<SearchOutlined />}>Search or jump to… <kbd>⌘K</kbd></Button>
      <Dropdown
        menu={{
          items: settingsItems,
          onClick: ({ key }) => {
            const [kind, value] = key.split(':');
            if (kind === 'theme') setTheme(value as ThemeMode);
            if (kind === 'density') setDensity(value as DensityMode);
          },
        }}
        trigger={['click']}
      >
        <Button type="text" icon={theme === 'system' ? <SettingOutlined /> : <BgColorsOutlined />} aria-label="Appearance settings" />
      </Dropdown>
      <Dropdown
        trigger={['click']}
        menu={{ items: [{ key: 'logout', icon: <LogoutOutlined />, label: 'Sign out', onClick: () => void logout() }] }}
      >
        <Button type="text" className={styles.account}>
          <Space size={8}>
            <Avatar size={32}>{user?.username?.slice(0, 2).toUpperCase() ?? 'U'}</Avatar>
            <span className={styles.accountCopy}><strong>{user?.username ?? 'User'}</strong><small>{user?.roles?.[0] ?? 'Team member'}</small></span>
            <DownOutlined className={styles.chevron} />
          </Space>
        </Button>
      </Dropdown>
    </Layout.Header>
  );
}
