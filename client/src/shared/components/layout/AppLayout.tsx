import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Layout } from 'antd';
import Header from './Header';
import Sidebar from './Sidebar';
import styles from './AppLayout.module.css';

export default function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  return (
    <Layout className={styles.shell}>
      <a href="#main-content" className={styles.skipLink}>Skip to content</a>
      <Sidebar mobileOpen={mobileOpen} onMobileClose={() => setMobileOpen(false)} />
      <Layout className={styles.workspace}>
        <Header onOpenMobile={() => setMobileOpen(true)} />
        <Layout.Content id="main-content" className={styles.content}>
          <Outlet />
        </Layout.Content>
      </Layout>
    </Layout>
  );
}
