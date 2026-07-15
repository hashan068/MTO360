import {
  BarChartOutlined,
  BuildOutlined,
  DashboardOutlined,
  InboxOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  SafetyCertificateOutlined,
  ShoppingCartOutlined,
  ShoppingOutlined,
} from '@ant-design/icons';
import { useLocation, useNavigate } from 'react-router-dom';
import { Button, Drawer, Layout, Menu } from 'antd';
import { useAuthStore } from '@/features/auth/store/authStore';
import { useUIStore } from '@/shared/state/uiStore';
import styles from './Sidebar.module.css';

const modules = [
  { key: '/dashboard', label: 'Overview', icon: <DashboardOutlined />, permission: '' },
  { key: '/sales', label: 'Sales', icon: <ShoppingCartOutlined />, permission: 'sales.' },
  { key: '/manufacturing', label: 'Manufacturing', icon: <BuildOutlined />, permission: 'mfg.' },
  { key: '/inventory', label: 'Inventory', icon: <InboxOutlined />, permission: 'inv.' },
  { key: '/procurement', label: 'Procurement', icon: <ShoppingOutlined />, permission: 'proc.' },
  { key: '/quality/dashboard', label: 'Quality', icon: <SafetyCertificateOutlined />, permission: 'qa.' },
];
const workspaces = [
  { key: '/sales/orders', label: 'Orders', icon: <ShoppingCartOutlined />, permission: 'sales.' },
  { key: '/manufacturing/shop-floor', label: 'Shop floor', icon: <BuildOutlined />, permission: 'mfg.' },
  { key: '/manufacturing/analytics', label: 'Analytics', icon: <BarChartOutlined />, permission: 'mfg.' },
];

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const navigate = useNavigate();
  const location = useLocation();
  const collapsed = useUIStore((state) => state.isSidebarCollapsed);
  const toggle = useUIStore((state) => state.toggleSidebar);
  const user = useAuthStore((state) => state.user);
  const canSee = (prefix: string) => !prefix || user?.is_superuser || user?.permissions.includes('*') || user?.permissions.some((code) => code.startsWith(prefix));
  const visibleModules = modules.filter((item) => canSee(item.permission));
  const visibleWorkspaces = workspaces.filter((item) => canSee(item.permission));
  const selected = [...workspaces, ...modules].find((item) => location.pathname.startsWith(item.key))?.key ?? '/dashboard';

  return (
    <div className={styles.inner}>
      <div className={styles.brand}><span className={styles.logo}><BuildOutlined /></span>{!collapsed && <span><strong>MTO360</strong><small>Operations suite</small></span>}</div>
      <Menu
        className={styles.menu}
        theme="dark"
        mode="inline"
        inlineCollapsed={collapsed}
        selectedKeys={[selected]}
        items={[
          { type: 'group', label: 'Modules', children: visibleModules },
          { type: 'group', label: 'Workspaces', children: visibleWorkspaces },
        ]}
        onClick={({ key }) => { navigate(key); onNavigate?.(); }}
      />
      <div className={styles.trigger}>
        <Button type="text" block icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />} onClick={toggle}>
          {!collapsed && 'Collapse sidebar'}
        </Button>
      </div>
    </div>
  );
}

export default function Sidebar({ mobileOpen, onMobileClose }: { mobileOpen: boolean; onMobileClose: () => void }) {
  const collapsed = useUIStore((state) => state.isSidebarCollapsed);
  return (
    <>
      <Layout.Sider className={styles.desktop} width={248} collapsedWidth={76} collapsed={collapsed} trigger={null}>
        <SidebarContent />
      </Layout.Sider>
      <Drawer className={styles.mobile} placement="left" width={300} open={mobileOpen} onClose={onMobileClose} closable={false} styles={{ body: { padding: 0 } }}>
        <SidebarContent onNavigate={onMobileClose} />
      </Drawer>
    </>
  );
}
