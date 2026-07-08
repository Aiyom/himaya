import { Alert, Button, Checkbox, Group, Loader, Text, TextInput, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { Bot, Check, CreditCard, Database, Pencil, Users, X } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate } from 'react-router-dom';
import { api } from '@/api/client';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';

type PlanData = {
  id: string;
  key: string;
  name_ar: string;
  name_en: string;
  name_ru: string;
  color: string;
  monthly_price: number | null;
  yearly_price: number | null;
  max_agents: number;
  max_users: number;
  max_databases: number;
  features: string[];
  is_active: boolean;
  sort_order: number;
};

const FEATURE_LABELS: Record<string, Record<string, string>> = {
  ar: {
    pii_scan: 'فحص البيانات الشخصية',
    basic_report: 'تقرير أساسي',
    security_audit: 'تدقيق أمني مستمر',
    policy_generator: 'مولد السياسات (Jais AI)',
    auto_remediation: 'معالجة تلقائية',
    ropa: 'سجل أنشطة المعالجة',
    email_alerts: 'تنبيهات بالبريد',
    slack_integration: 'تكامل Slack',
    dedicated_support: 'دعم مخصص',
    custom_integration: 'تكاملات مخصصة',
    sla: 'اتفاقية مستوى الخدمة',
  },
  en: {
    pii_scan: 'PII data scanning',
    basic_report: 'Basic report',
    security_audit: 'Continuous security audit',
    policy_generator: 'Policy generator (Jais AI)',
    auto_remediation: 'Auto-remediation',
    ropa: 'Processing activities registry',
    email_alerts: 'Email alerts',
    slack_integration: 'Slack integration',
    dedicated_support: 'Dedicated support',
    custom_integration: 'Custom integrations',
    sla: 'SLA agreement',
  },
  ru: {
    pii_scan: 'Сканирование персональных данных',
    basic_report: 'Базовый отчёт',
    security_audit: 'Непрерывный аудит безопасности',
    policy_generator: 'Генератор политик (Jais AI)',
    auto_remediation: 'Автоматическое исправление',
    ropa: 'Реестр операций обработки',
    email_alerts: 'Уведомления на email',
    slack_integration: 'Интеграция со Slack',
    dedicated_support: 'Выделенная поддержка',
    custom_integration: 'Индивидуальные интеграции',
    sla: 'Соглашение об уровне сервиса',
  },
};

export function PlansPage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const lang = i18n.language;
  const featureLabels = FEATURE_LABELS[lang] ?? FEATURE_LABELS.en;
  const currency = t('admin.plansPage.currency');

  const plans = useApiQuery<PlanData[]>(['admin-plans'], '/api/v1/admin/plans');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editData, setEditData] = useState<Partial<PlanData>>({});
  const [saving, setSaving] = useState(false);

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (plans.isLoading) return <div className="page-loading"><Loader /></div>;
  if (plans.isError || !plans.data) return <Alert color="red">{t('common.error')}</Alert>;

  function startEdit(plan: PlanData) {
    setEditingId(plan.id);
    setEditData({ ...plan });
  }

  function cancelEdit() {
    setEditingId(null);
    setEditData({});
  }

  async function saveEdit() {
    if (!editingId) return;
    setSaving(true);
    try {
      await api.put(`/api/v1/admin/plans/${editingId}`, editData);
      await plans.refetch();
      setEditingId(null);
      notifications.show({ message: t('admin.profileSaved'), color: 'green' });
    } finally {
      setSaving(false);
    }
  }

  function planName(plan: PlanData): string {
    if (lang === 'ar') return plan.name_ar || plan.key;
    if (lang === 'ru') return plan.name_ru || plan.key;
    return plan.name_en || plan.key;
  }

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><CreditCard size={15} /> {t('admin.plansPage.title')}</div>
          <Title order={1}>{t('admin.plansPage.title')}</Title>
          <Text c="dimmed">{t('admin.plansPage.subtitle')}</Text>
        </div>
      </header>

      <div className="plans-grid animate-in delay-1">
        {plans.data.map((plan) => {
          const isEditing = editingId === plan.id;

          return (
            <div key={plan.id} className={`plan-card ${!plan.is_active ? 'inactive' : ''}`} style={{ '--plan-color': isEditing ? editData.color ?? plan.color : plan.color } as React.CSSProperties}>

              {!isEditing ? (
                /* ---- VIEW MODE ---- */
                <>
                  <div className="plan-header">
                    <Text className="plan-name">{planName(plan)}</Text>
                    <button type="button" className="plan-edit-btn" onClick={() => startEdit(plan)} aria-label="Edit">
                      <Pencil size={14} />
                    </button>
                  </div>

                  <div className="plan-price">
                    {plan.monthly_price !== null ? (
                      <>
                        <span className="plan-amount">{plan.monthly_price.toLocaleString()}</span>
                        <span className="plan-currency">{currency} / {lang === 'ar' ? 'شهر' : lang === 'ru' ? 'мес' : 'mo'}</span>
                      </>
                    ) : (
                      <span className="plan-custom">{lang === 'ar' ? 'حسب الطلب' : lang === 'ru' ? 'По запросу' : 'Custom'}</span>
                    )}
                  </div>

                  {plan.yearly_price !== null && plan.yearly_price > 0 && (
                    <Text size="xs" c="dimmed" mt={-4}>{plan.yearly_price.toLocaleString()} {currency} / {lang === 'ar' ? 'سنة' : lang === 'ru' ? 'год' : 'yr'}</Text>
                  )}

                  <div className="plan-limits">
                    <div className="plan-limit"><Bot size={14} /><span>{plan.max_agents === -1 ? '∞' : plan.max_agents} {t('admin.plansPage.maxAgents')}</span></div>
                    <div className="plan-limit"><Users size={14} /><span>{plan.max_users === -1 ? '∞' : plan.max_users} {t('admin.plansPage.maxUsers')}</span></div>
                    <div className="plan-limit"><Database size={14} /><span>{plan.max_databases === -1 ? '∞' : plan.max_databases} {t('admin.plansPage.maxDatabases')}</span></div>
                  </div>

                  <div className="plan-features">
                    {plan.features.map((f) => (
                      <div key={f} className="plan-feature">
                        <Check size={14} className="plan-check" />
                        <span>{featureLabels[f] ?? f}</span>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                /* ---- EDIT MODE ---- */
                <div className="plan-edit-form">
                  <div className="plan-edit-row">
                    <TextInput label={lang === 'ar' ? 'الاسم بالعربي' : lang === 'ru' ? 'Название AR' : 'Name AR'} size="xs" value={editData.name_ar ?? ''} onChange={(e) => setEditData({ ...editData, name_ar: e.currentTarget.value })} />
                    <TextInput label={lang === 'ar' ? 'الاسم بالإنجليزي' : lang === 'ru' ? 'Название EN' : 'Name EN'} size="xs" value={editData.name_en ?? ''} onChange={(e) => setEditData({ ...editData, name_en: e.currentTarget.value })} />
                    <TextInput label={lang === 'ar' ? 'الاسم بالروسي' : lang === 'ru' ? 'Название RU' : 'Name RU'} size="xs" value={editData.name_ru ?? ''} onChange={(e) => setEditData({ ...editData, name_ru: e.currentTarget.value })} />
                  </div>

                  <div className="plan-edit-row">
                    <TextInput label={t('admin.plansPage.monthlyPrice')} size="xs" type="number" value={editData.monthly_price?.toString() ?? ''} onChange={(e) => setEditData({ ...editData, monthly_price: e.currentTarget.value ? Number(e.currentTarget.value) : null })} />
                    <TextInput label={t('admin.plansPage.yearlyPrice')} size="xs" type="number" value={editData.yearly_price?.toString() ?? ''} onChange={(e) => setEditData({ ...editData, yearly_price: e.currentTarget.value ? Number(e.currentTarget.value) : null })} />
                    <TextInput label={lang === 'ar' ? 'اللون' : lang === 'ru' ? 'Цвет' : 'Color'} size="xs" value={editData.color ?? ''} onChange={(e) => setEditData({ ...editData, color: e.currentTarget.value })} />
                  </div>

                  <div className="plan-edit-row">
                    <TextInput label={t('admin.plansPage.maxAgents')} size="xs" type="number" value={editData.max_agents?.toString() ?? ''} onChange={(e) => setEditData({ ...editData, max_agents: Number(e.currentTarget.value) })} />
                    <TextInput label={t('admin.plansPage.maxUsers')} size="xs" type="number" value={editData.max_users?.toString() ?? ''} onChange={(e) => setEditData({ ...editData, max_users: Number(e.currentTarget.value) })} />
                    <TextInput label={t('admin.plansPage.maxDatabases')} size="xs" type="number" value={editData.max_databases?.toString() ?? ''} onChange={(e) => setEditData({ ...editData, max_databases: Number(e.currentTarget.value) })} />
                  </div>

                  <div className="plan-edit-features">
                    <Text size="xs" fw={500} mb={4}>{lang === 'ar' ? 'الميزات' : lang === 'ru' ? 'Возможности' : 'Features'}</Text>
                    <div className="plan-features-grid">
                      {Object.entries(featureLabels).map(([key, label]) => {
                        const checked = editData.features?.includes(key) ?? false;
                        return (
                          <Checkbox
                            key={key}
                            size="xs"
                            label={label}
                            checked={checked}
                            onChange={(e) => {
                              const current = editData.features ?? [];
                              setEditData({
                                ...editData,
                                features: e.currentTarget.checked
                                  ? [...current, key]
                                  : current.filter((f) => f !== key),
                              });
                            }}
                          />
                        );
                      })}
                    </div>
                  </div>

                  <Group mt="md" grow>
                    <Button size="xs" loading={saving} onClick={() => void saveEdit()}>{t('admin.saveProfile')}</Button>
                    <Button size="xs" variant="default" leftSection={<X size={14} />} onClick={cancelEdit}>{t('admin.cancelEdit')}</Button>
                  </Group>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
