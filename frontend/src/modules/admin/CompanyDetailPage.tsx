import {
  Alert,
  Badge,
  Button,
  Group,
  Loader,
  Select,
  Text,
  TextInput,
  Textarea,
  Title,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  ArrowRight,
  Building2,
  Calendar,
  CircleGauge,
  Database,
  FileCheck2,
  Globe2,
  Mail,
  Pencil,
  Phone,
  ShieldCheck,
  TimerReset,
  User,
} from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate, useNavigate, useParams } from 'react-router-dom';
import { api } from '@/api/client';
import type { DiscoveryLatest } from '@/api/types';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';
import { SecurityCommandCenter } from '@/modules/security/SecurityCommandCenter';
import type { Remediation, SecuritySnapshot } from '@/modules/security/types';
import type { CompanySummary } from './AdminPage';

type CompanyDetail = {
  company: CompanySummary;
  discovery: DiscoveryLatest;
  security: SecuritySnapshot;
};

const statusColor: Record<string, string> = {
  critical: 'red',
  attention: 'yellow',
  clear: 'green',
  not_scanned: 'gray',
};

const planColor: Record<string, string> = {
  demo: 'gray',
  starter: 'blue',
  professional: 'cyan',
  enterprise: 'violet',
};

const subStatusColor: Record<string, string> = {
  trial: 'gray',
  active: 'green',
  suspended: 'yellow',
  cancelled: 'red',
};

export function CompanyDetailPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [actionId, setActionId] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [editData, setEditData] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  const detail = useApiQuery<CompanyDetail>(
    ['admin-company', id ?? 'none'],
    `/api/v1/admin/companies/${id ?? 'none'}`,
    { enabled: id !== undefined },
  );

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (detail.isLoading) return <div className="page-loading"><Loader /></div>;
  if (detail.isError || !detail.data) return <Alert color="red">{t('common.error')}</Alert>;

  const company = detail.data.company;
  const discovery = detail.data.discovery;
  const score = company.compliance_score ?? 0;
  const privacy = company.privacy_ops;
  const discoveryFindings = discovery.tables.flatMap((table) => table.findings);
  const piiColumns = discoveryFindings.length;
  const piiRecords = discoveryFindings.reduce((sum, finding) => sum + finding.count, 0);

  function startEdit() {
    setEditData({
      industry: company.industry ?? '',
      city: company.city ?? '',
      employee_count: company.employee_count?.toString() ?? '',
      ceo_name: company.ceo_name ?? '',
      ceo_email: company.ceo_email ?? '',
      ceo_phone: company.ceo_phone ?? '',
      it_head_name: company.it_head_name ?? '',
      it_head_email: company.it_head_email ?? '',
      it_head_phone: company.it_head_phone ?? '',
      subscription_plan: company.subscription_plan,
      subscription_status: company.subscription_status,
      subscription_start: company.subscription_start?.slice(0, 10) ?? '',
      subscription_end: company.subscription_end?.slice(0, 10) ?? '',
      notes: company.notes ?? '',
    });
    setEditing(true);
  }

  async function saveProfile() {
    if (!id) return;
    setSaving(true);
    try {
      const payload: Record<string, unknown> = { ...editData };
      if (payload.employee_count) payload.employee_count = Number(payload.employee_count);
      else payload.employee_count = null;
      if (!payload.subscription_start) payload.subscription_start = null;
      if (!payload.subscription_end) payload.subscription_end = null;
      await api.put(`/api/v1/admin/companies/${id}`, payload);
      await detail.refetch();
      setEditing(false);
      notifications.show({ message: t('admin.profileSaved'), color: 'green' });
    } finally {
      setSaving(false);
    }
  }

  async function handleDecision(item: Remediation, decision: 'approve' | 'reject') {
    setActionId(item.id);
    try {
      await api.post(`/api/v1/admin/remediations/${item.id}/${decision}`);
      await detail.refetch();
    } finally {
      setActionId(null);
    }
  }

  function formatDate(iso: string | null) {
    if (!iso) return '—';
    return new Date(iso).toLocaleDateString();
  }

  function Field({ label, value }: { label: string; value: React.ReactNode }) {
    return (
      <div className="sidebar-field">
        <span className="sidebar-field-label">{label}</span>
        {typeof value === 'string' ? <span className="sidebar-field-value">{value || '—'}</span> : value}
      </div>
    );
  }

  const planKey = company.subscription_plan || 'demo';
  const subStatusKey = company.subscription_status || 'trial';

  return (
    <div className="company-detail-page">
      <button type="button" className="back-link" onClick={() => navigate('/admin')}>
        <ArrowRight size={14} className="back-arrow" />
        {t('admin.companyList')}
      </button>

      <div className="company-detail-layout">
        {/* ---- SIDEBAR ---- */}
        <aside className="company-sidebar">
          {/* Header card */}
          <div className="sidebar-card sidebar-header-card">
            <Title order={3}>{company.name}</Title>
            <Badge color={statusColor[company.status]} variant="light" mt={6}>
              {t(`admin.statuses.${company.status}`)}
            </Badge>
            <div className="sidebar-score">
              <div className={`sidebar-score-orbit ${score < 50 ? 'danger' : score < 75 ? 'watch' : 'good'}`} style={{ '--score': `${score * 3.6}deg` } as React.CSSProperties}>
                <span>{score > 0 ? Math.round(score) : '—'}</span>
              </div>
              <div>
                <span className="sidebar-score-pct">{score > 0 ? `${score}%` : '—'}</span>
                <span className="sidebar-score-label">{t('admin.score')}</span>
              </div>
            </div>
          </div>

          {!editing ? (
            <>
              {/* Profile */}
              <div className="sidebar-card">
                <div className="sidebar-card-title"><Building2 size={14} /> {t('admin.overview')}</div>
                <Field label={t('admin.industry')} value={company.industry ?? '—'} />
                <Field label={t('admin.city')} value={company.city ?? '—'} />
                <Field label={t('admin.employeeCount')} value={company.employee_count?.toString() ?? '—'} />
                <Field label={t('admin.users')} value={company.users_count.toString()} />
                <Field label={t('admin.agents')} value={`${company.active_agents}/${company.agents_count}`} />
              </div>

              {/* CEO */}
              <div className="sidebar-card">
                <div className="sidebar-card-title"><User size={14} /> {t('admin.ceo')}</div>
                <ContactLine icon={User} label={company.ceo_name} />
                <ContactLine icon={Mail} label={company.ceo_email} href={company.ceo_email ? `mailto:${company.ceo_email}` : undefined} />
                <ContactLine icon={Phone} label={company.ceo_phone} href={company.ceo_phone ? `tel:${company.ceo_phone}` : undefined} />
              </div>

              {/* IT Head */}
              <div className="sidebar-card">
                <div className="sidebar-card-title"><ShieldCheck size={14} /> {t('admin.itHead')}</div>
                <ContactLine icon={User} label={company.it_head_name} />
                <ContactLine icon={Mail} label={company.it_head_email} href={company.it_head_email ? `mailto:${company.it_head_email}` : undefined} />
                <ContactLine icon={Phone} label={company.it_head_phone} href={company.it_head_phone ? `tel:${company.it_head_phone}` : undefined} />
              </div>

              {/* Subscription */}
              <div className="sidebar-card">
                <div className="sidebar-card-title"><Calendar size={14} /> {t('admin.subscription')}</div>
                <Field label={t('admin.subscriptionPlan')} value={<Badge color={planColor[planKey] ?? 'gray'} variant="light" size="sm">{t(`admin.plans.${planKey}`, { defaultValue: planKey })}</Badge>} />
                <Field label={t('admin.subscriptionStatus')} value={<Badge color={subStatusColor[subStatusKey] ?? 'gray'} variant="light" size="sm">{t(`admin.subStatuses.${subStatusKey}`, { defaultValue: subStatusKey })}</Badge>} />
                <Field label={t('admin.subscriptionStart')} value={formatDate(company.subscription_start)} />
                <Field label={t('admin.subscriptionEnd')} value={formatDate(company.subscription_end)} />
              </div>

              {/* Notes */}
              {company.notes && (
                <div className="sidebar-card sidebar-notes">
                  <div className="sidebar-card-title">{t('admin.notes')}</div>
                  <Text size="sm">{company.notes}</Text>
                </div>
              )}

              <Button variant="light" fullWidth leftSection={<Pencil size={14} />} onClick={startEdit}>
                {t('admin.editProfile')}
              </Button>
            </>
          ) : (
            /* ---- EDIT MODE ---- */
            <div className="sidebar-card sidebar-edit">
              <div className="sidebar-card-title"><Pencil size={14} /> {t('admin.editProfile')}</div>
              <TextInput label={t('admin.industry')} size="xs" value={editData.industry} onChange={(e) => setEditData({ ...editData, industry: e.currentTarget.value })} />
              <TextInput label={t('admin.city')} size="xs" value={editData.city} onChange={(e) => setEditData({ ...editData, city: e.currentTarget.value })} />
              <TextInput label={t('admin.employeeCount')} size="xs" type="number" value={editData.employee_count} onChange={(e) => setEditData({ ...editData, employee_count: e.currentTarget.value })} />

              <Text size="xs" fw={700} c="dimmed" mt="md" mb={4}>{t('admin.ceo')}</Text>
              <TextInput label={t('admin.ceoName')} size="xs" value={editData.ceo_name} onChange={(e) => setEditData({ ...editData, ceo_name: e.currentTarget.value })} />
              <TextInput label={t('admin.ceoEmail')} size="xs" value={editData.ceo_email} onChange={(e) => setEditData({ ...editData, ceo_email: e.currentTarget.value })} />
              <TextInput label={t('admin.ceoPhone')} size="xs" value={editData.ceo_phone} onChange={(e) => setEditData({ ...editData, ceo_phone: e.currentTarget.value })} />

              <Text size="xs" fw={700} c="dimmed" mt="md" mb={4}>{t('admin.itHead')}</Text>
              <TextInput label={t('admin.itHeadName')} size="xs" value={editData.it_head_name} onChange={(e) => setEditData({ ...editData, it_head_name: e.currentTarget.value })} />
              <TextInput label={t('admin.itHeadEmail')} size="xs" value={editData.it_head_email} onChange={(e) => setEditData({ ...editData, it_head_email: e.currentTarget.value })} />
              <TextInput label={t('admin.itHeadPhone')} size="xs" value={editData.it_head_phone} onChange={(e) => setEditData({ ...editData, it_head_phone: e.currentTarget.value })} />

              <Text size="xs" fw={700} c="dimmed" mt="md" mb={4}>{t('admin.subscription')}</Text>
              <Select size="xs" label={t('admin.subscriptionPlan')} value={editData.subscription_plan} onChange={(v) => setEditData({ ...editData, subscription_plan: v ?? 'demo' })} data={[
                { value: 'demo', label: t('admin.plans.demo') },
                { value: 'starter', label: t('admin.plans.starter') },
                { value: 'professional', label: t('admin.plans.professional') },
                { value: 'enterprise', label: t('admin.plans.enterprise') },
              ]} />
              <Select size="xs" label={t('admin.subscriptionStatus')} value={editData.subscription_status} onChange={(v) => setEditData({ ...editData, subscription_status: v ?? 'trial' })} data={[
                { value: 'trial', label: t('admin.subStatuses.trial') },
                { value: 'active', label: t('admin.subStatuses.active') },
                { value: 'suspended', label: t('admin.subStatuses.suspended') },
                { value: 'cancelled', label: t('admin.subStatuses.cancelled') },
              ]} />
              <TextInput label={t('admin.subscriptionStart')} size="xs" type="date" value={editData.subscription_start} onChange={(e) => setEditData({ ...editData, subscription_start: e.currentTarget.value })} />
              <TextInput label={t('admin.subscriptionEnd')} size="xs" type="date" value={editData.subscription_end} onChange={(e) => setEditData({ ...editData, subscription_end: e.currentTarget.value })} />

              <Textarea label={t('admin.notes')} size="xs" mt="md" minRows={3} value={editData.notes} onChange={(e) => setEditData({ ...editData, notes: e.currentTarget.value })} />

              <Group mt="md" grow>
                <Button size="xs" loading={saving} onClick={() => void saveProfile()}>{t('admin.saveProfile')}</Button>
                <Button size="xs" variant="default" onClick={() => setEditing(false)}>{t('admin.cancelEdit')}</Button>
              </Group>
            </div>
          )}
        </aside>

        {/* ---- MAIN CONTENT ---- */}
        <div className="company-main">
          <section className="company-command-deck animate-in">
            <div className="company-command-card company-command-primary">
              <div className="command-card-icon"><CircleGauge size={20} /></div>
              <div>
                <span>{t('admin.detail.posture')}</span>
                <strong>{score > 0 ? `${score}%` : '—'}</strong>
                <small>{t(`admin.statuses.${company.status}`)}</small>
              </div>
            </div>
            <div className="company-command-card">
              <div className="command-card-icon"><Database size={20} /></div>
              <div>
                <span>{t('admin.detail.discovery')}</span>
                <strong>{piiColumns}</strong>
                <small>{piiRecords} {t('admin.detail.records')}</small>
              </div>
            </div>
            <div className="company-command-card">
              <div className="command-card-icon"><ShieldCheck size={20} /></div>
              <div>
                <span>{t('admin.detail.agentsOnline')}</span>
                <strong>{company.active_agents}/{company.agents_count}</strong>
                <small>{formatDate(company.last_scan_at)}</small>
              </div>
            </div>
            <div className="company-command-card">
              <div className="command-card-icon"><TimerReset size={20} /></div>
              <div>
                <span>{t('admin.privacyCockpit.openDsr')}</span>
                <strong>{privacy.dsr_open}</strong>
                <small>{t('admin.privacyCockpit.overdue', { count: privacy.dsr_overdue })}</small>
              </div>
            </div>
            <div className="company-command-card">
              <div className="command-card-icon"><FileCheck2 size={20} /></div>
              <div>
                <span>{t('admin.privacyCockpit.openIncidents')}</span>
                <strong>{privacy.incidents_open}</strong>
                <small>{t('admin.privacyCockpit.highRisk', { count: privacy.incidents_high_risk })}</small>
              </div>
            </div>
            <div className="company-command-card">
              <div className="command-card-icon"><Globe2 size={20} /></div>
              <div>
                <span>{t('admin.privacyCockpit.crossBorder')}</span>
                <strong>{privacy.vendors_cross_border}</strong>
                <small>{t('admin.privacyCockpit.vendorRisk', { count: privacy.vendors_high_risk })}</small>
              </div>
            </div>
          </section>

          <section className="company-intel-strip animate-in delay-1">
            <div>
              <Text className="section-kicker">{t('admin.detail.latestDiscovery')}</Text>
              <Title order={3}>{discovery.source_name ?? discovery.source_type ?? t('common.noData')}</Title>
              <Text size="sm" c="dimmed">{discovery.tables.length} {t('discovery.tables')} · {piiColumns} {t('discovery.columns')}</Text>
            </div>
            <div className="intel-risk-chips">
              {discoveryFindings.slice(0, 6).map((finding) => (
                <Badge key={`${finding.table_name}-${finding.column_name}-${finding.pii_type}`} color={finding.nca_level >= 3 ? 'red' : 'cyan'} variant="light">
                  {finding.pii_type}
                </Badge>
              ))}
              {discoveryFindings.length === 0 && <Badge color="green" variant="light">{t('admin.noFindings')}</Badge>}
            </div>
          </section>

          <SecurityCommandCenter
            snapshot={detail.data.security}
            canManageRemediation
            actionId={actionId}
            onDecision={handleDecision}
          />
        </div>
      </div>
    </div>
  );
}

function ContactLine({ icon: Icon, label, href }: { icon: typeof User; label: string | null; href?: string }) {
  return (
    <div className="contact-line">
      <Icon size={14} className="contact-line-icon" />
      {href && label ? (
        <a href={href} className="contact-line-link">{label}</a>
      ) : (
        <span className={label ? '' : 'text-muted'}>{label || '—'}</span>
      )}
    </div>
  );
}
