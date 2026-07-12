import {
  Alert,
  Badge,
  Button,
  Loader,
  Select,
  Text,
  Textarea,
  Title,
} from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  MessageSquare,
  Search,
  ShieldAlert,
  UserCheck,
  XCircle,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api } from '@/api/client';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';
import type { SecuritySnapshot } from './types';

type SecurityEvent = SecuritySnapshot['events'][number];

type EventsResponse = {
  events: SecurityEvent[];
  summary: {
    total: number;
    open: number;
    critical: number;
    high: number;
    investigating: number;
    resolved: number;
    false_positive: number;
  };
};

const severityColor: Record<string, string> = {
  critical: 'red',
  high: 'orange',
  warning: 'yellow',
  info: 'cyan',
};

const statusColor: Record<string, string> = {
  new: 'red',
  investigating: 'blue',
  resolved: 'green',
  false_positive: 'gray',
};

export function SecurityEventsPage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const qc = useQueryClient();
  const [status, setStatus] = useState<string | null>('new');
  const [severity, setSeverity] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [saving, setSaving] = useState(false);
  const params = new URLSearchParams();
  if (status) params.set('status', status);
  if (severity) params.set('severity', severity);
  const query = useApiQuery<EventsResponse>(
    ['security-events', status ?? 'all', severity ?? 'all'],
    `/api/v1/security-events?${params.toString()}`,
  );
  const locale = i18n.resolvedLanguage === 'ar' ? 'ar-SA' : i18n.resolvedLanguage === 'ru' ? 'ru-RU' : 'en-US';

  const events = query.data?.events ?? [];
  const selected = useMemo(
    () => events.find((item) => item.id === selectedId) ?? events[0] ?? null,
    [events, selectedId],
  );

  async function updateEvent(event: SecurityEvent, nextStatus: string, resolution?: string) {
    setSaving(true);
    try {
      await api.put(`/api/v1/security-events/${event.id}`, {
        status: nextStatus,
        resolution,
        resolution_note: note || undefined,
        note: note || undefined,
      });
      setNote('');
      await qc.invalidateQueries({ queryKey: ['security-events'] });
      await qc.invalidateQueries({ queryKey: ['dashboard-security'] });
    } finally {
      setSaving(false);
    }
  }

  if (query.isLoading) return <div className="page-loading"><Loader /></div>;
  if (query.isError || !query.data) return <Alert color="red">{t('common.error')}</Alert>;

  return (
    <div className="events-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><ShieldAlert size={15} /> {t('securityEvents.eyebrow')}</div>
          <Title order={1}>{t('securityEvents.title')}</Title>
          <Text c="dimmed">{t('securityEvents.subtitle')}</Text>
        </div>
      </header>

      <section className="events-summary animate-in delay-1">
        <EventMetric icon={AlertTriangle} label={t('securityEvents.open')} value={query.data.summary.open} tone="danger" />
        <EventMetric icon={ShieldAlert} label={t('securityEvents.critical')} value={query.data.summary.critical} tone="danger" />
        <EventMetric icon={Clock3} label={t('securityEvents.investigating')} value={query.data.summary.investigating} tone="warn" />
        <EventMetric icon={CheckCircle2} label={t('securityEvents.resolved')} value={query.data.summary.resolved} tone="good" />
      </section>

      <div className="events-toolbar animate-in delay-1">
        <Select
          className="table-filter"
          data={[
            { value: '', label: t('securityEvents.allStatuses') },
            { value: 'new', label: t('securityEvents.status.new') },
            { value: 'investigating', label: t('securityEvents.status.investigating') },
            { value: 'resolved', label: t('securityEvents.status.resolved') },
            { value: 'false_positive', label: t('securityEvents.status.false_positive') },
          ]}
          value={status ?? ''}
          onChange={(value) => setStatus(value || null)}
        />
        <Select
          className="table-filter"
          data={[
            { value: '', label: t('securityEvents.allSeverities') },
            { value: 'critical', label: t('security.severity.critical') },
            { value: 'high', label: t('security.severity.high') },
            { value: 'warning', label: t('security.severity.warning') },
            { value: 'info', label: t('security.severity.info') },
          ]}
          value={severity ?? ''}
          onChange={(value) => setSeverity(value || null)}
        />
      </div>

      <section className="events-layout animate-in delay-2">
        <div className="events-queue">
          {events.length === 0 && <div className="empty-radar"><Search size={34} /><Text>{t('securityEvents.empty')}</Text></div>}
          {events.map((event) => (
            <button
              type="button"
              key={event.id}
              className={`event-card ${selected?.id === event.id ? 'active' : ''}`}
              onClick={() => setSelectedId(event.id)}
            >
              <div className="event-card-head">
                <Badge color={severityColor[event.severity] ?? 'gray'}>{t(`security.severity.${event.severity}`, { defaultValue: event.severity })}</Badge>
                <Badge variant="light" color={statusColor[event.status ?? 'new'] ?? 'gray'}>{t(`securityEvents.status.${event.status ?? 'new'}`)}</Badge>
              </div>
              <strong>{humanize(event.event_type)}</strong>
              <span>{event.company_name ?? event.tenant_schema ?? user?.tenant_schema}</span>
              <small>{new Date(event.created_at).toLocaleString(locale)}</small>
            </button>
          ))}
        </div>

        {selected && (
          <article className="event-investigation">
            <div className="event-investigation-head">
              <div>
                <Text className="section-kicker">{t('securityEvents.investigation')}</Text>
                <Title order={2}>{humanize(selected.event_type)}</Title>
                <Text c="dimmed">{selected.recommended_action}</Text>
              </div>
              <div className="risk-score-badge" data-score={selected.risk_score}>{selected.risk_score}</div>
            </div>

            <div className="event-evidence-grid">
              <Evidence label={t('securityEvents.company')} value={selected.company_name ?? selected.tenant_schema ?? '—'} />
              <Evidence label={t('securityEvents.source')} value={detailValue(selected.details, 'accessor') || detailValue(selected.details, 'user') || '—'} />
              <Evidence label={t('securityEvents.data')} value={detailValue(selected.details, 'columns') || detailValue(selected.details, 'tables') || detailValue(selected.details, 'table') || '—'} />
              <Evidence label={t('securityEvents.volume')} value={detailValue(selected.details, 'rows') || detailValue(selected.details, 'size_bytes') || '—'} />
              <Evidence label={t('securityEvents.time')} value={new Date(selected.created_at).toLocaleString(locale)} />
              <Evidence label={t('securityEvents.controls')} value={selected.related_controls.join(', ') || '—'} />
            </div>

            <div className="event-detail-tags large">
              {detailPairs(selected.details).map((pair) => <span key={pair}>{pair}</span>)}
            </div>

            <div className="event-notes">
              <Text className="section-kicker"><MessageSquare size={14} /> {t('securityEvents.notes')}</Text>
              {(selected.investigation_notes ?? []).length === 0 && <Text c="dimmed">{t('securityEvents.noNotes')}</Text>}
              {(selected.investigation_notes ?? []).map((item) => (
                <div className="event-note" key={`${item.created_at}-${item.user_id}`}>
                  <strong>{new Date(item.created_at).toLocaleString(locale)}</strong>
                  <span>{item.note}</span>
                </div>
              ))}
            </div>

            <Textarea
              label={t('securityEvents.addNote')}
              minRows={3}
              value={note}
              onChange={(event) => setNote(event.currentTarget.value)}
            />

            <div className="event-actions">
              <Button leftSection={<UserCheck size={16} />} variant="light" loading={saving} onClick={() => void updateEvent(selected, 'investigating')}>
                {t('securityEvents.actions.investigate')}
              </Button>
              <Button leftSection={<CheckCircle2 size={16} />} color="green" loading={saving} onClick={() => void updateEvent(selected, 'resolved', 'remediated')}>
                {t('securityEvents.actions.resolve')}
              </Button>
              <Button leftSection={<XCircle size={16} />} color="gray" variant="light" loading={saving} onClick={() => void updateEvent(selected, 'false_positive', 'false_positive')}>
                {t('securityEvents.actions.falsePositive')}
              </Button>
            </div>
          </article>
        )}
      </section>
    </div>
  );
}

function EventMetric({ icon: Icon, label, value, tone }: { icon: LucideIcon; label: string; value: number; tone: string }) {
  return (
    <div className={`admin-privacy-tile ${tone === 'danger' ? 'danger' : ''}`}>
      <Icon />
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
    </div>
  );
}

function Evidence({ label, value }: { label: string; value: string }) {
  return <div className="event-evidence"><span>{label}</span><strong>{value}</strong></div>;
}

function detailPairs(details: Record<string, unknown>) {
  const detail = typeof details.detail === 'string' ? details.detail : '';
  return detail.split(';').map((item) => item.trim()).filter(Boolean).slice(0, 12);
}

function detailValue(details: Record<string, unknown>, key: string) {
  const prefix = `${key}=`;
  return detailPairs(details).find((item) => item.startsWith(prefix))?.slice(prefix.length) ?? '';
}

function humanize(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (char) => char.toUpperCase());
}
