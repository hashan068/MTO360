import {
  ArrowRightOutlined,
  BuildOutlined,
  LoadingOutlined,
  LoginOutlined,
  LockOutlined,
  SafetyCertificateOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { useEffect } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { Alert, App, Button, Card, Divider, Form, Input, Typography } from 'antd';
import type { FormInstance } from 'antd';
import { DemoPersona } from '@/features/auth/api';
import { useAuthStore } from '@/features/auth/store/authStore';
import { parseZodForm } from '@/shared/forms/zod';
import styles from './LoginPage.module.css';

const schema = z.object({
  username: z.string().trim().min(1, 'Enter your username'),
  password: z.string().min(1, 'Enter your password'),
});
type LoginValues = z.infer<typeof schema>;

const personas: Array<{ key: DemoPersona; label: string; description: string }> = [
  { key: 'executive', label: 'Executive', description: 'KPIs and exceptions' },
  { key: 'sales', label: 'Sales', description: 'RFQ to order' },
  { key: 'planner', label: 'Planner', description: 'Capacity and shortages' },
  { key: 'operator', label: 'Operator', description: 'Assigned operations' },
  { key: 'quality', label: 'Quality', description: 'Holds, NCRs and CAPA' },
];

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { message } = App.useApp();
  const [form] = Form.useForm<LoginValues>() as [FormInstance<LoginValues>];
  const {
    signIn,
    signInWithOrganization,
    startDemo,
    isAuthenticating,
    isInitialized,
    oidcEnabled,
    accessToken,
    error,
  } = useAuthStore();
  const fromPath = (location.state as { from?: Location } | null)?.from?.pathname ?? '/dashboard';

  useEffect(() => {
    if (isInitialized && accessToken) navigate(fromPath, { replace: true });
  }, [accessToken, fromPath, isInitialized, navigate]);

  if (isInitialized && accessToken) return <Navigate to={fromPath} replace />;

  const submit = async (values: LoginValues) => {
    const parsed = parseZodForm(form, schema, values);
    if (!parsed) return;
    try {
      await signIn(parsed.username, parsed.password);
      message.success('Welcome back');
      navigate(fromPath, { replace: true });
    } catch {
      // The auth store exposes the normalized, actionable error below.
    }
  };

  const launchDemo = async (persona: DemoPersona) => {
    try {
      await startDemo(persona);
      navigate('/dashboard?journey=mto', { replace: true });
    } catch {
      // Production intentionally does not register the demo route.
    }
  };

  return (
    <main className={styles.page}>
      <section className={styles.brandPanel}>
        <div className={styles.brandGlow} />
        <Brand />
        <div className={styles.heroCopy}>
          <Typography.Text className={styles.eyebrow}>ONE TRACEABLE ORDER WORKSPACE</Typography.Text>
          <Typography.Title className={styles.heroTitle} level={1}>
            From customer request to quality-approved completion.
          </Typography.Title>
          <Typography.Paragraph className={styles.heroDescription}>
            Role-aware decisions, production handoffs, and quality evidence in one secure operating view.
          </Typography.Paragraph>
        </div>
        <div className={styles.proofs}>
          <Proof icon={<SafetyCertificateOutlined />} title="Private" text="Invitation-only access" />
          <Proof icon={<BuildOutlined />} title="Connected" text="Sales through quality" />
          <Proof icon={<ArrowRightOutlined />} title="Actionable" text="Next permitted step" />
        </div>
      </section>

      <section className={styles.formPanel}>
        <div className={styles.formWrap}>
          <div className={styles.mobileBrand}><Brand /></div>
          <Card className={styles.card} variant="outlined">
            <Typography.Title level={2}>Sign in to your workspace</Typography.Title>
            <Typography.Paragraph type="secondary">
              Use your organization account. Production access is invitation-only.
            </Typography.Paragraph>

            {oidcEnabled ? (
              <>
                <Button
                  type="primary"
                  block
                  size="large"
                  icon={<LoginOutlined />}
                  disabled={isAuthenticating}
                  onClick={() => void signInWithOrganization(fromPath)}
                >
                  Sign in with Keycloak organization account
                </Button>
                <Alert
                  type="info"
                  showIcon
                  title="Using mto360-owner? Sign in with Keycloak above."
                  description="The emergency form below accepts a separate local break-glass account; Keycloak credentials will not work there."
                  className={styles.authHint}
                />
                <Divider plain>Emergency local account — different credentials</Divider>
              </>
            ) : null}

            <Form form={form} layout="vertical" onFinish={submit} requiredMark="optional">
              {error ? <div role="alert" className={styles.error}>{error}</div> : null}
              <Form.Item<LoginValues>
                label="Username"
                name="username"
                rules={[{ required: true, message: 'Enter your username' }]}
              >
                <Input prefix={<UserOutlined />} autoComplete="username" placeholder="Username" />
              </Form.Item>
              <Form.Item<LoginValues>
                label="Password"
                name="password"
                rules={[{ required: true, message: 'Enter your password' }]}
              >
                <Input.Password prefix={<LockOutlined />} autoComplete="current-password" placeholder="Password" />
              </Form.Item>
              <Button
                type="primary"
                htmlType="submit"
                block
                size="large"
                disabled={isAuthenticating}
                icon={isAuthenticating ? <LoadingOutlined /> : <ArrowRightOutlined />}
              >
                Sign in
              </Button>
            </Form>

            <Divider plain>Portfolio demo</Divider>
            <div className={styles.personas}>
              {personas.map((persona) => (
                <Button
                  key={persona.key}
                  className={styles.persona}
                  onClick={() => void launchDemo(persona.key)}
                  disabled={isAuthenticating}
                >
                  <span><strong>{persona.label}</strong><small>{persona.description}</small></span>
                </Button>
              ))}
            </div>
            <Typography.Paragraph className={styles.demoNote} type="secondary">
              Demo personas are available only in the isolated demo environment.
            </Typography.Paragraph>
          </Card>
        </div>
      </section>
    </main>
  );
}

function Brand() {
  return (
    <div className={styles.brand}>
      <span className={styles.brandIcon}><BuildOutlined /></span>
      <span><strong>MTO360</strong><small>Operations command center</small></span>
    </div>
  );
}

function Proof({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return <div className={styles.proof}>{icon}<strong>{title}</strong><small>{text}</small></div>;
}
