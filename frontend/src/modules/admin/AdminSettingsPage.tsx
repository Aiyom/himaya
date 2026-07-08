import { Alert, Button, Group, Loader, Switch, Text, TextInput, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { Bell, Check, Mail, Send, Wrench } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate } from 'react-router-dom';
import { api } from '@/api/client';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';

type ChannelData = {
  id: string;
  channel_type: 'email' | 'slack';
  is_enabled: boolean;
  smtp_host: string | null;
  smtp_port: number | null;
  smtp_user: string | null;
  smtp_password: string | null;
  smtp_use_tls: boolean;
  from_email: string | null;
  recipients: string[] | null;
  slack_webhook_url: string | null;
  slack_channel: string | null;
  on_scan_complete: boolean;
  on_critical_finding: boolean;
  on_audit_alert: boolean;
  on_remediation_request: boolean;
};

const EVENT_KEYS = ['on_scan_complete', 'on_critical_finding', 'on_audit_alert', 'on_remediation_request'] as const;

export function AdminSettingsPage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const lang = i18n.language;

  const channels = useApiQuery<ChannelData[]>(['notification-channels'], '/api/v1/notifications/channels');
  const [emailForm, setEmailForm] = useState<Partial<ChannelData>>({});
  const [slackForm, setSlackForm] = useState<Partial<ChannelData>>({});
  const [saving, setSaving] = useState<string | null>(null);
  const [testing, setTesting] = useState<string | null>(null);
  const [recipientsText, setRecipientsText] = useState('');

  useEffect(() => {
    if (channels.data) {
      const email = channels.data.find((c) => c.channel_type === 'email');
      const slack = channels.data.find((c) => c.channel_type === 'slack');
      if (email) {
        setEmailForm(email);
        setRecipientsText(email.recipients?.join(', ') ?? '');
      }
      if (slack) setSlackForm(slack);
    }
  }, [channels.data]);

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (channels.isLoading) return <div className="page-loading"><Loader /></div>;
  if (channels.isError) return <Alert color="red">{t('common.error')}</Alert>;

  const l = (ar: string, ru: string, en: string) => lang === 'ar' ? ar : lang === 'ru' ? ru : en;

  async function saveChannel(type: 'email' | 'slack') {
    setSaving(type);
    try {
      const data = type === 'email'
        ? { ...emailForm, recipients: recipientsText.split(',').map((s) => s.trim()).filter(Boolean) }
        : slackForm;
      await api.put(`/api/v1/notifications/channels/${type}`, data);
      await channels.refetch();
      notifications.show({ message: l('تم الحفظ', 'Сохранено', 'Saved'), color: 'green' });
    } catch {
      notifications.show({ message: l('خطأ', 'Ошибка', 'Error'), color: 'red' });
    } finally {
      setSaving(null);
    }
  }

  async function testChannel(type: 'email' | 'slack') {
    setTesting(type);
    try {
      const res = await api.post<{ data: { success: boolean; error: string | null } }>(
        `/api/v1/notifications/channels/${type}/test`
      );
      if (res.data.data?.success) {
        notifications.show({ message: l('تم الإرسال بنجاح', 'Успешно отправлено', 'Test sent successfully'), color: 'green' });
      } else {
        notifications.show({ message: res.data.data?.error ?? 'Failed', color: 'red' });
      }
    } catch {
      notifications.show({ message: l('خطأ في الاختبار', 'Ошибка теста', 'Test failed'), color: 'red' });
    } finally {
      setTesting(null);
    }
  }

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><Wrench size={15} /> {t('admin.settingsPage.title')}</div>
          <Title order={1}>{t('admin.settingsPage.title')}</Title>
          <Text c="dimmed">{t('admin.settingsPage.subtitle')}</Text>
        </div>
      </header>

      <div className="settings-grid animate-in delay-1">
        {/* ---- EMAIL CHANNEL ---- */}
        <div className="settings-card">
          <div className="settings-card-header">
            <Mail size={20} />
            <Text fw={600} size="lg">{l('البريد الإلكتروني', 'Email-уведомления', 'Email Notifications')}</Text>
            <Switch
              checked={emailForm.is_enabled ?? false}
              onChange={(e) => setEmailForm({ ...emailForm, is_enabled: e.currentTarget.checked })}
              className="settings-toggle"
            />
          </div>

          <div className="settings-card-body">
            <div className="settings-row-2">
              <TextInput label="SMTP Host" size="xs" placeholder="smtp.gmail.com" value={emailForm.smtp_host ?? ''} onChange={(e) => setEmailForm({ ...emailForm, smtp_host: e.currentTarget.value })} />
              <TextInput label="SMTP Port" size="xs" type="number" placeholder="587" value={emailForm.smtp_port?.toString() ?? ''} onChange={(e) => setEmailForm({ ...emailForm, smtp_port: Number(e.currentTarget.value) || null })} />
            </div>
            <div className="settings-row-2">
              <TextInput label={l('المستخدم', 'Логин', 'Username')} size="xs" value={emailForm.smtp_user ?? ''} onChange={(e) => setEmailForm({ ...emailForm, smtp_user: e.currentTarget.value })} />
              <TextInput label={l('كلمة المرور', 'Пароль', 'Password')} size="xs" type="password" value={emailForm.smtp_password ?? ''} onChange={(e) => setEmailForm({ ...emailForm, smtp_password: e.currentTarget.value })} />
            </div>
            <TextInput label={l('البريد المرسل', 'От кого', 'From Email')} size="xs" placeholder="noreply@company.sa" value={emailForm.from_email ?? ''} onChange={(e) => setEmailForm({ ...emailForm, from_email: e.currentTarget.value })} />
            <TextInput label={l('المستلمون (مفصولة بفواصل)', 'Получатели (через запятую)', 'Recipients (comma-separated)')} size="xs" placeholder="security@company.sa, it@company.sa" value={recipientsText} onChange={(e) => setRecipientsText(e.currentTarget.value)} />

            <Switch
              label="TLS"
              size="xs"
              checked={emailForm.smtp_use_tls ?? true}
              onChange={(e) => setEmailForm({ ...emailForm, smtp_use_tls: e.currentTarget.checked })}
              mt="xs"
            />

            <Text size="xs" fw={500} mt="md" mb={4}>{l('الأحداث', 'События', 'Events')}</Text>
            <div className="settings-events">
              {EVENT_KEYS.map((key) => (
                <Switch
                  key={key}
                  size="xs"
                  label={l(EVENT_LABELS_AR[key], EVENT_LABELS_RU[key], EVENT_LABELS_EN[key])}
                  checked={(emailForm as Record<string, boolean>)[key] ?? true}
                  onChange={(e) => setEmailForm({ ...emailForm, [key]: e.currentTarget.checked })}
                />
              ))}
            </div>

            <Group mt="md">
              <Button size="xs" leftSection={<Check size={14} />} loading={saving === 'email'} onClick={() => void saveChannel('email')}>
                {l('حفظ', 'Сохранить', 'Save')}
              </Button>
              <Button size="xs" variant="light" leftSection={<Send size={14} />} loading={testing === 'email'} onClick={() => void testChannel('email')}>
                {l('اختبار', 'Тест', 'Test')}
              </Button>
            </Group>
          </div>
        </div>

        {/* ---- SLACK CHANNEL ---- */}
        <div className="settings-card">
          <div className="settings-card-header">
            <Bell size={20} />
            <Text fw={600} size="lg">Slack</Text>
            <Switch
              checked={slackForm.is_enabled ?? false}
              onChange={(e) => setSlackForm({ ...slackForm, is_enabled: e.currentTarget.checked })}
              className="settings-toggle"
            />
          </div>

          <div className="settings-card-body">
            <TextInput label="Webhook URL" size="xs" placeholder="https://hooks.slack.com/services/..." value={slackForm.slack_webhook_url ?? ''} onChange={(e) => setSlackForm({ ...slackForm, slack_webhook_url: e.currentTarget.value })} />
            <TextInput label={l('القناة (اختياري)', 'Канал (необязательно)', 'Channel (optional)')} size="xs" placeholder="#security-alerts" value={slackForm.slack_channel ?? ''} onChange={(e) => setSlackForm({ ...slackForm, slack_channel: e.currentTarget.value })} />

            <Text size="xs" fw={500} mt="md" mb={4}>{l('الأحداث', 'События', 'Events')}</Text>
            <div className="settings-events">
              {EVENT_KEYS.map((key) => (
                <Switch
                  key={key}
                  size="xs"
                  label={l(EVENT_LABELS_AR[key], EVENT_LABELS_RU[key], EVENT_LABELS_EN[key])}
                  checked={(slackForm as Record<string, boolean>)[key] ?? true}
                  onChange={(e) => setSlackForm({ ...slackForm, [key]: e.currentTarget.checked })}
                />
              ))}
            </div>

            <Group mt="md">
              <Button size="xs" leftSection={<Check size={14} />} loading={saving === 'slack'} onClick={() => void saveChannel('slack')}>
                {l('حفظ', 'Сохранить', 'Save')}
              </Button>
              <Button size="xs" variant="light" leftSection={<Send size={14} />} loading={testing === 'slack'} onClick={() => void testChannel('slack')}>
                {l('اختبار', 'Тест', 'Test')}
              </Button>
            </Group>
          </div>
        </div>
      </div>
    </div>
  );
}

const EVENT_LABELS_AR: Record<string, string> = {
  on_scan_complete: 'عند اكتمال الفحص',
  on_critical_finding: 'عند وجود نتيجة حرجة',
  on_audit_alert: 'عند تنبيه أمني',
  on_remediation_request: 'عند طلب معالجة',
};

const EVENT_LABELS_RU: Record<string, string> = {
  on_scan_complete: 'Завершение сканирования',
  on_critical_finding: 'Критическая находка',
  on_audit_alert: 'Уведомление аудита',
  on_remediation_request: 'Запрос на исправление',
};

const EVENT_LABELS_EN: Record<string, string> = {
  on_scan_complete: 'Scan complete',
  on_critical_finding: 'Critical finding',
  on_audit_alert: 'Audit alert',
  on_remediation_request: 'Remediation request',
};
