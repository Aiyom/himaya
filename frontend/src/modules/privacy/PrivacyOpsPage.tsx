import {
  Alert,
  Badge,
  Button,
  Loader,
  Select,
  Switch,
  Tabs,
  Text,
  TextInput,
  Textarea,
  Title,
  Tooltip,
} from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import {
  BellRing,
  CalendarClock,
  FileCheck2,
  Globe2,
  Handshake,
  RefreshCw,
  ShieldAlert,
  TimerReset,
  UserCheck,
} from 'lucide-react';
import { FormEvent, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '@/api/client';
import type {
  ConsentRecord,
  DSRRecord,
  IncidentRecord,
  RetentionRecord,
  VendorRecord,
} from '@/api/types';
import { useApiQuery } from '@/hooks/useApi';

type PrivacyResource = 'dsr' | 'consents' | 'incidents' | 'retention' | 'vendors';

type PrivacyFormState = {
  request_type: string;
  subject_name: string;
  subject_email: string;
  due_at: string;
  subject_ref: string;
  purpose: string;
  policy_version: string;
  granted_at: string;
  title: string;
  severity: string;
  discovered_at: string;
  data_category: string;
  target_system: string;
  action: string;
  scheduled_at: string;
  legal_hold: boolean;
  vendor_name: string;
  risk_score: string;
  cross_border: boolean;
  transfer_country: string;
  safeguards: string;
  details: string;
};

const resourceKeys: PrivacyResource[] = ['dsr', 'incidents', 'retention', 'vendors', 'consents'];

function localInputDate(days = 0) {
  const date = new Date(Date.now() + days * 24 * 60 * 60 * 1000);
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 16);
}

function initialForm(): PrivacyFormState {
  return {
    request_type: 'access',
    subject_name: '',
    subject_email: '',
    due_at: localInputDate(30),
    subject_ref: '',
    purpose: '',
    policy_version: 'v1.0',
    granted_at: localInputDate(),
    title: '',
    severity: 'medium',
    discovered_at: localInputDate(),
    data_category: '',
    target_system: '',
    action: 'delete',
    scheduled_at: localInputDate(14),
    legal_hold: false,
    vendor_name: '',
    risk_score: '35',
    cross_border: false,
    transfer_country: '',
    safeguards: '',
    details: '',
  };
}

function jsonDetails(value: string) {
  return value.trim() ? { note: value.trim() } : {};
}

export function PrivacyOpsPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [activeForm, setActiveForm] = useState<PrivacyResource>('dsr');
  const [form, setForm] = useState<PrivacyFormState>(() => initialForm());
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const dsr = useApiQuery<DSRRecord[]>(['privacy-ops', 'dsr'], '/api/v1/privacy-ops/dsr');
  const consents = useApiQuery<ConsentRecord[]>(['privacy-ops', 'consents'], '/api/v1/privacy-ops/consents');
  const incidents = useApiQuery<IncidentRecord[]>(['privacy-ops', 'incidents'], '/api/v1/privacy-ops/incidents');
  const retention = useApiQuery<RetentionRecord[]>(['privacy-ops', 'retention'], '/api/v1/privacy-ops/retention');
  const vendors = useApiQuery<VendorRecord[]>(['privacy-ops', 'vendors'], '/api/v1/privacy-ops/vendors');

  const loading = dsr.isLoading || consents.isLoading || incidents.isLoading || retention.isLoading || vendors.isLoading;
  const failed = dsr.isError || consents.isError || incidents.isError || retention.isError || vendors.isError;

  const summary = useMemo(() => {
    const now = Date.now();
    const dsrRows = dsr.data ?? [];
    const incidentRows = incidents.data ?? [];
    const retentionRows = retention.data ?? [];
    const vendorRows = vendors.data ?? [];
    const consentRows = consents.data ?? [];
    return {
      dsrOpen: dsrRows.filter((item) => !['closed', 'completed', 'rejected'].includes(item.status)).length,
      dsrOverdue: dsrRows.filter((item) => !['closed', 'completed', 'rejected'].includes(item.status) && Date.parse(item.due_at) < now).length,
      incidentOpen: incidentRows.filter((item) => !['closed', 'resolved'].includes(item.status)).length,
      incidentHigh: incidentRows.filter((item) => ['high', 'critical'].includes(item.severity) && !['closed', 'resolved'].includes(item.status)).length,
      retentionDue: retentionRows.filter((item) => item.status === 'scheduled' && !item.legal_hold && Date.parse(item.scheduled_at) < now).length,
      vendorsCrossBorder: vendorRows.filter((item) => item.cross_border).length,
      vendorsHighRisk: vendorRows.filter((item) => item.risk_score >= 70).length,
      consentsActive: consentRows.filter((item) => item.status === 'granted').length,
    };
  }, [consents.data, dsr.data, incidents.data, retention.data, vendors.data]);

  async function refreshAll() {
    await Promise.all(resourceKeys.map((key) => qc.invalidateQueries({ queryKey: ['privacy-ops', key] })));
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.post(`/api/v1/privacy-ops/${activeForm}`, buildPayload(activeForm, form));
      setForm(initialForm());
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('common.error'));
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <div className="page-loading"><Loader /></div>;
  if (failed) return <Alert color="red">{t('common.error')}</Alert>;

  return (
    <div className="privacy-ops-page">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><FileCheck2 size={15} /> {t('privacyOps.eyebrow')}</div>
          <Title order={1}>{t('privacyOps.title')}</Title>
          <Text c="dimmed">{t('privacyOps.subtitle')}</Text>
        </div>
        <Tooltip label={t('common.refresh')}>
          <Button className="icon-action" variant="default" aria-label={t('common.refresh')} onClick={() => void refreshAll()}>
            <RefreshCw size={18} />
          </Button>
        </Tooltip>
      </header>

      <section className="privacy-hero animate-in delay-1">
        <div className="privacy-hero-copy">
          <span className="live-label"><span className="live-dot" /> {t('privacyOps.liveOps')}</span>
          <Title order={2}>{t('privacyOps.commandTitle')}</Title>
          <Text>{t('privacyOps.commandSubtitle')}</Text>
          <div className="privacy-hero-flags">
            <span><UserCheck size={15} /> {summary.consentsActive} {t('privacyOps.metrics.activeConsents')}</span>
            <span><BellRing size={15} /> {summary.incidentHigh} {t('privacyOps.metrics.highIncidents')}</span>
            <span><Globe2 size={15} /> {summary.vendorsCrossBorder} {t('privacyOps.metrics.crossBorder')}</span>
          </div>
        </div>
        <div className="privacy-radar" aria-hidden="true">
          <span />
          <span />
          <span />
          <strong>{Math.max(0, summary.dsrOpen + summary.incidentOpen + summary.retentionDue)}</strong>
        </div>
        <div className="privacy-signal-grid">
          <PrivacySignal icon={TimerReset} label={t('privacyOps.metrics.openDsr')} value={summary.dsrOpen} tone={summary.dsrOverdue ? 'danger' : 'good'} />
          <PrivacySignal icon={ShieldAlert} label={t('privacyOps.metrics.openIncidents')} value={summary.incidentOpen} tone={summary.incidentHigh ? 'danger' : 'warn'} />
          <PrivacySignal icon={CalendarClock} label={t('privacyOps.metrics.retentionDue')} value={summary.retentionDue} tone={summary.retentionDue ? 'warn' : 'good'} />
          <PrivacySignal icon={Handshake} label={t('privacyOps.metrics.vendorRisk')} value={summary.vendorsHighRisk} tone={summary.vendorsHighRisk ? 'danger' : 'good'} />
        </div>
      </section>

      <section className="privacy-layout animate-in delay-2">
        <form className="privacy-intake" onSubmit={(event) => void submit(event)}>
          <div className="section-heading compact">
            <div>
              <Text className="section-kicker">{t('privacyOps.intake')}</Text>
              <Title order={2}>{t(`privacyOps.resources.${activeForm}`)}</Title>
            </div>
          </div>
          <Tabs value={activeForm} onChange={(value) => value && setActiveForm(value as PrivacyResource)}>
            <Tabs.List>
              {resourceKeys.map((key) => <Tabs.Tab key={key} value={key}>{t(`privacyOps.tabs.${key}`)}</Tabs.Tab>)}
            </Tabs.List>
          </Tabs>
          {error && <Alert color="red">{error}</Alert>}
          <PrivacyFields resource={activeForm} form={form} setForm={setForm} />
          <Button type="submit" loading={saving}>{t('privacyOps.create')}</Button>
        </form>

        <div className="privacy-stream">
          <PrivacyLane title={t('privacyOps.resources.dsr')} icon={TimerReset} rows={(dsr.data ?? []).slice(0, 5)} empty={t('privacyOps.empty.dsr')} render={(item) => (
            <PrivacyRow key={item.id} title={item.subject_name} meta={item.subject_email} status={item.status} date={item.due_at} danger={Date.parse(item.due_at) < Date.now() && !['closed', 'completed', 'rejected'].includes(item.status)} />
          )} />
          <PrivacyLane title={t('privacyOps.resources.incidents')} icon={ShieldAlert} rows={(incidents.data ?? []).slice(0, 5)} empty={t('privacyOps.empty.incidents')} render={(item) => (
            <PrivacyRow key={item.id} title={item.title} meta={t(`privacyOps.severity.${item.severity}`)} status={item.status} date={item.notification_due_at} danger={['high', 'critical'].includes(item.severity)} />
          )} />
          <PrivacyLane title={t('privacyOps.resources.vendors')} icon={Globe2} rows={(vendors.data ?? []).slice(0, 5)} empty={t('privacyOps.empty.vendors')} render={(item) => (
            <PrivacyRow key={item.id} title={item.vendor_name} meta={item.cross_border ? item.transfer_country ?? t('privacyOps.crossBorder') : t('privacyOps.localVendor')} status={`${item.risk_score}%`} date={item.created_at} danger={item.risk_score >= 70} />
          )} />
        </div>
      </section>
    </div>
  );
}

function buildPayload(resource: PrivacyResource, form: PrivacyFormState) {
  switch (resource) {
    case 'dsr':
      return {
        request_type: form.request_type,
        subject_name: form.subject_name,
        subject_email: form.subject_email,
        due_at: new Date(form.due_at).toISOString(),
        details: jsonDetails(form.details),
      };
    case 'consents':
      return {
        subject_ref: form.subject_ref,
        purpose: form.purpose,
        policy_version: form.policy_version,
        granted_at: new Date(form.granted_at).toISOString(),
        evidence: jsonDetails(form.details),
      };
    case 'incidents':
      return {
        title: form.title,
        severity: form.severity,
        discovered_at: new Date(form.discovered_at).toISOString(),
        details: jsonDetails(form.details),
      };
    case 'retention':
      return {
        data_category: form.data_category,
        target_system: form.target_system,
        action: form.action,
        scheduled_at: new Date(form.scheduled_at).toISOString(),
        legal_hold: form.legal_hold,
      };
    case 'vendors':
      return {
        vendor_name: form.vendor_name,
        risk_score: Number(form.risk_score),
        cross_border: form.cross_border,
        transfer_country: form.cross_border ? form.transfer_country : null,
        safeguards: form.cross_border ? form.safeguards : null,
        answers: jsonDetails(form.details),
      };
  }
}

function PrivacyFields({
  resource,
  form,
  setForm,
}: {
  resource: PrivacyResource;
  form: PrivacyFormState;
  setForm: (next: PrivacyFormState) => void;
}) {
  const { t } = useTranslation();
  const update = <K extends keyof PrivacyFormState>(key: K, value: PrivacyFormState[K]) => setForm({ ...form, [key]: value });

  if (resource === 'dsr') {
    return (
      <div className="privacy-form-grid">
        <Select label={t('privacyOps.fields.requestType')} value={form.request_type} onChange={(value) => update('request_type', value ?? 'access')} data={['access', 'correction', 'deletion', 'portability', 'withdrawal'].map((value) => ({ value, label: t(`privacyOps.requestTypes.${value}`) }))} />
        <TextInput required label={t('privacyOps.fields.subjectName')} value={form.subject_name} onChange={(event) => update('subject_name', event.currentTarget.value)} />
        <TextInput required type="email" label={t('privacyOps.fields.subjectEmail')} value={form.subject_email} onChange={(event) => update('subject_email', event.currentTarget.value)} />
        <TextInput required type="datetime-local" label={t('privacyOps.fields.dueAt')} value={form.due_at} onChange={(event) => update('due_at', event.currentTarget.value)} />
        <Textarea className="privacy-wide" label={t('privacyOps.fields.details')} value={form.details} onChange={(event) => update('details', event.currentTarget.value)} />
      </div>
    );
  }

  if (resource === 'consents') {
    return (
      <div className="privacy-form-grid">
        <TextInput required label={t('privacyOps.fields.subjectRef')} value={form.subject_ref} onChange={(event) => update('subject_ref', event.currentTarget.value)} />
        <TextInput required label={t('privacyOps.fields.purpose')} value={form.purpose} onChange={(event) => update('purpose', event.currentTarget.value)} />
        <TextInput required label={t('privacyOps.fields.policyVersion')} value={form.policy_version} onChange={(event) => update('policy_version', event.currentTarget.value)} />
        <TextInput required type="datetime-local" label={t('privacyOps.fields.grantedAt')} value={form.granted_at} onChange={(event) => update('granted_at', event.currentTarget.value)} />
        <Textarea className="privacy-wide" label={t('privacyOps.fields.evidence')} value={form.details} onChange={(event) => update('details', event.currentTarget.value)} />
      </div>
    );
  }

  if (resource === 'incidents') {
    return (
      <div className="privacy-form-grid">
        <TextInput required label={t('privacyOps.fields.incidentTitle')} value={form.title} onChange={(event) => update('title', event.currentTarget.value)} />
        <Select label={t('privacyOps.fields.severity')} value={form.severity} onChange={(value) => update('severity', value ?? 'medium')} data={['low', 'medium', 'high', 'critical'].map((value) => ({ value, label: t(`privacyOps.severity.${value}`) }))} />
        <TextInput required type="datetime-local" label={t('privacyOps.fields.discoveredAt')} value={form.discovered_at} onChange={(event) => update('discovered_at', event.currentTarget.value)} />
        <Textarea className="privacy-wide" label={t('privacyOps.fields.details')} value={form.details} onChange={(event) => update('details', event.currentTarget.value)} />
      </div>
    );
  }

  if (resource === 'retention') {
    return (
      <div className="privacy-form-grid">
        <TextInput required label={t('privacyOps.fields.dataCategory')} value={form.data_category} onChange={(event) => update('data_category', event.currentTarget.value)} />
        <TextInput required label={t('privacyOps.fields.targetSystem')} value={form.target_system} onChange={(event) => update('target_system', event.currentTarget.value)} />
        <Select label={t('privacyOps.fields.action')} value={form.action} onChange={(value) => update('action', value ?? 'delete')} data={['delete', 'anonymize', 'archive'].map((value) => ({ value, label: t(`privacyOps.actions.${value}`) }))} />
        <TextInput required type="datetime-local" label={t('privacyOps.fields.scheduledAt')} value={form.scheduled_at} onChange={(event) => update('scheduled_at', event.currentTarget.value)} />
        <Switch label={t('privacyOps.fields.legalHold')} checked={form.legal_hold} onChange={(event) => update('legal_hold', event.currentTarget.checked)} />
      </div>
    );
  }

  return (
    <div className="privacy-form-grid">
      <TextInput required label={t('privacyOps.fields.vendorName')} value={form.vendor_name} onChange={(event) => update('vendor_name', event.currentTarget.value)} />
      <TextInput required type="number" min={0} max={100} label={t('privacyOps.fields.riskScore')} value={form.risk_score} onChange={(event) => update('risk_score', event.currentTarget.value)} />
      <Switch label={t('privacyOps.fields.crossBorder')} checked={form.cross_border} onChange={(event) => update('cross_border', event.currentTarget.checked)} />
      {form.cross_border && (
        <>
          <TextInput required label={t('privacyOps.fields.transferCountry')} value={form.transfer_country} onChange={(event) => update('transfer_country', event.currentTarget.value)} />
          <Textarea required className="privacy-wide" label={t('privacyOps.fields.safeguards')} value={form.safeguards} onChange={(event) => update('safeguards', event.currentTarget.value)} />
        </>
      )}
      <Textarea className="privacy-wide" label={t('privacyOps.fields.answers')} value={form.details} onChange={(event) => update('details', event.currentTarget.value)} />
    </div>
  );
}

function PrivacySignal({ icon: Icon, label, value, tone }: { icon: typeof TimerReset; label: string; value: number; tone: 'good' | 'warn' | 'danger' }) {
  return (
    <div className={`privacy-signal privacy-${tone}`}>
      <Icon size={18} />
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function PrivacyLane<T>({
  title,
  icon: Icon,
  rows,
  empty,
  render,
}: {
  title: string;
  icon: typeof TimerReset;
  rows: T[];
  empty: string;
  render: (row: T) => JSX.Element;
}) {
  return (
    <section className="privacy-lane">
      <div className="privacy-lane-head"><Icon size={17} /><strong>{title}</strong><Badge variant="light">{rows.length}</Badge></div>
      {rows.length === 0 ? <Text c="dimmed" size="sm">{empty}</Text> : rows.map(render)}
    </section>
  );
}

function PrivacyRow({ title, meta, status, date, danger }: { title: string; meta: string; status: string; date: string; danger: boolean }) {
  return (
    <article className={`privacy-row ${danger ? 'privacy-row-danger' : ''}`}>
      <div>
        <strong>{title}</strong>
        <span>{meta}</span>
      </div>
      <div>
        <Badge color={danger ? 'red' : 'teal'} variant="light">{status}</Badge>
        <small>{new Date(date).toLocaleDateString()}</small>
      </div>
    </article>
  );
}
