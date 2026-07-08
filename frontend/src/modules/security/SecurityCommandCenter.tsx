import {
  Badge,
  Button,
  Group,
  SegmentedControl,
  Text,
  Title,
  Tooltip,
} from '@mantine/core';
import {
  Activity,
  BadgeCheck,
  Check,
  CircleGauge,
  Clock3,
  Database,
  Eye,
  FileWarning,
  Fingerprint,
  LockKeyhole,
  Network,
  Radar,
  ServerCog,
  ShieldAlert,
  ShieldCheck,
  Siren,
  X,
} from 'lucide-react';
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Remediation, SecurityFinding, SecuritySnapshot } from './types';

type ViewMode = 'risks' | 'all' | 'remediation' | 'events';

type Props = {
  snapshot: SecuritySnapshot;
  canManageRemediation?: boolean;
  actionId?: string | null;
  onDecision?: (item: Remediation, decision: 'approve' | 'reject') => Promise<void>;
};

const severityColor: Record<string, string> = {
  critical: 'red',
  high: 'orange',
  warning: 'yellow',
  info: 'cyan',
};

const CONTROL_DESCRIPTIONS: Record<string, string> = {
  'PDPL art-10': 'المادة 10 — حماية البيانات: اتخاذ التدابير التنظيمية والإدارية والتقنية اللازمة لحماية البيانات الشخصية',
  'PDPL art-14': 'المادة 14 — أمن البيانات: تطبيق الإجراءات اللازمة لمنع أي تسريب أو إتلاف أو وصول غير مشروع',
  'PDPL art-19': 'المادة 19 — الإبلاغ عن التسريبات: إخطار الجهة المختصة في حال وقوع تسريب للبيانات الشخصية',
  'ECC 2-1-3': 'ECC 2-1-3 — إدارة أمن المعلومات: تطبيق سياسات وإجراءات لحماية الأصول المعلوماتية',
  'ECC 2-2-1': 'ECC 2-2-1 — إدارة الهويات: التحكم في صلاحيات الوصول وتطبيق مبدأ الحد الأدنى من الصلاحيات',
  'ECC 2-2-3': 'ECC 2-2-3 — إدارة الوصول المميز: التحكم في الحسابات ذات الصلاحيات العالية ومراقبتها',
  'ECC 2-3-1': 'ECC 2-3-1 — التشفير: تطبيق التشفير لحماية البيانات أثناء النقل والتخزين',
  'ECC 2-3-2': 'ECC 2-3-2 — إدارة مفاتيح التشفير: حماية اتصالات الشبكة باستخدام بروتوكولات آمنة',
  'ECC 2-4-1': 'ECC 2-4-1 — إدارة الثغرات: الكشف عن الثغرات الأمنية ومعالجتها في الوقت المناسب',
  'ECC 2-5-1': 'ECC 2-5-1 — أمن الشبكات: حماية البنية التحتية للشبكة من الوصول غير المصرح به',
  'ECC 2-6-1': 'ECC 2-6-1 — إدارة السجلات والمراقبة: تفعيل سجلات الأحداث الأمنية ومراقبتها',
  'ECC 2-8-1': 'ECC 2-8-1 — النسخ الاحتياطي والاستعادة: ضمان النسخ الاحتياطي الدوري واختبار الاستعادة',
  'NCNICC 2-2-1': 'NCNICC 2-2-1 — التحكم في الوصول: تطبيق آليات التحقق من الهوية وصلاحيات الوصول',
  'NCNICC 3-1-1': 'NCNICC 3-1-1 — حماية البيانات: تشفير البيانات الحساسة وتأمين قواعد البيانات',
  'NCNICC 3-2-1': 'NCNICC 3-2-1 — أمن الاتصالات: حماية قنوات الاتصال والبيانات المنقولة عبر الشبكة',
  'NCNICC 4-1-1': 'NCNICC 4-1-1 — إدارة الثغرات: تقييم الثغرات وتطبيق التحديثات الأمنية',
  'NCNICC 5-1-1': 'NCNICC 5-1-1 — استمرارية الأعمال: ضمان توفر الأنظمة واستعادتها عند الكوارث',
};

const auditorIcons = {
  access: Fingerprint,
  backup: Database,
  config: ServerCog,
  cve: Siren,
  discovery: Eye,
  encryption: LockKeyhole,
  monitoring: Activity,
  network: Network,
} as const;

export function SecurityCommandCenter({
  snapshot,
  canManageRemediation = false,
  actionId,
  onDecision,
}: Props) {
  const { t, i18n } = useTranslation();
  const [view, setView] = useState<ViewMode>('risks');
  const score = Math.round(snapshot.summary.score * 10) / 10;
  const scoreTone = score >= 75 ? 'good' : score >= 50 ? 'watch' : 'danger';
  const latestHeartbeat = snapshot.heartbeats.at(-1);
  const locale = i18n.resolvedLanguage === 'ar' ? 'ar-SA' : i18n.resolvedLanguage === 'ru' ? 'ru-RU' : 'en-US';
  const visibleFindings = useMemo(
    () => snapshot.findings.filter((item) => view === 'all' || item.status === 'fail'),
    [snapshot.findings, view],
  );
  const orderedRemediations = useMemo(
    () => [...snapshot.remediations].sort((a, b) => Number(b.steps.length > 0) - Number(a.steps.length > 0)),
    [snapshot.remediations],
  );

  return (
    <div className="security-center">
      <section className="security-stage animate-in" aria-label={t('security.posture')}>
        <div className="security-stage-copy">
          <div className="live-label">
            <span className="live-dot" />
            {snapshot.summary.online_agents > 0 ? t('security.live') : t('security.offline')}
          </div>
          <Title order={2}>{snapshot.company.name}</Title>
          <Text>{t('security.commandSubtitle')}</Text>
          <div className="stage-meta">
            <span><ShieldCheck size={15} /> {t('security.controlsChecked', { count: snapshot.summary.total_findings })}</span>
            <span><Clock3 size={15} /> {snapshot.latest_report ? formatDate(snapshot.latest_report.created_at, locale) : t('common.noData')}</span>
          </div>
        </div>

        <div className={`score-orbit ${scoreTone}`} style={{ '--score': `${score * 3.6}deg` } as React.CSSProperties}>
          <div className="score-orbit-inner">
            <span>{score}%</span>
            <small>{t('security.posture')}</small>
          </div>
        </div>

        <div className="signal-grid">
          <Signal icon={ShieldAlert} label={t('security.critical')} value={snapshot.summary.critical_findings} tone="danger" />
          <Signal icon={FileWarning} label={t('security.failed')} value={snapshot.summary.failed_findings} tone="warning" />
          <Signal icon={CircleGauge} label={t('security.pending')} value={snapshot.summary.pending_remediations} tone="cyan" />
          <Signal icon={Activity} label={t('security.rules')} value={latestHeartbeat?.metrics.rules_enabled ?? 0} tone="good" />
        </div>
      </section>

      <section className="security-band framework-band animate-in delay-1">
        <div className="section-heading">
          <div><Text className="section-kicker">{t('security.frameworks')}</Text><Title order={3}>{t('security.complianceMap')}</Title></div>
          <Badge variant="light" color="gray">{snapshot.latest_report?.passed_controls ?? 0} {t('security.passed')}</Badge>
        </div>
        <div className="framework-grid">
          {(snapshot.latest_report?.framework_scores ?? []).map((framework) => (
            <div className="framework-card" key={framework.framework} data-framework={framework.framework.includes('PDPL') ? 'pdpl' : framework.framework.includes('ECC') ? 'ecc' : 'ncnicc'}>
              <div className="framework-head"><strong>{shortFramework(framework.framework)}</strong><span>{framework.score_percent}%</span></div>
              <div className="framework-track"><span style={{ width: `${framework.score_percent}%` }} /></div>
              <div className="framework-meta">
                <span className="pass-text"><Check size={14} /> {framework.passed}</span>
                <span className="fail-text"><X size={14} /> {framework.failed}</span>
                <span>{framework.manual} {t('security.manual')}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      <div className="security-split animate-in delay-2">
        <section className="security-band history-panel">
          <div className="section-heading compact">
            <div><Text className="section-kicker">{t('security.trajectory')}</Text><Title order={3}>{t('security.scoreHistory')}</Title></div>
            <Badge color={scoreTone === 'danger' ? 'red' : scoreTone === 'watch' ? 'yellow' : 'green'}>{score}%</Badge>
          </div>
          <div className="history-chart" aria-label={t('security.scoreHistory')}>
            {snapshot.history.map((point, index) => (
              <Tooltip key={point.id} label={`${formatDate(point.created_at, locale)} · ${point.score_percent}%`}>
                <div className="history-column">
                  <span style={{ height: `${Math.max(point.score_percent, 4)}%`, animationDelay: `${index * 45}ms` }} />
                </div>
              </Tooltip>
            ))}
          </div>
        </section>

        <section className="security-band heartbeat-panel">
          <div className="section-heading compact">
            <div><Text className="section-kicker">{t('security.telemetry')}</Text><Title order={3}>{t('security.agentPulse')}</Title></div>
            <span className="pulse-status"><span />{snapshot.agents.filter((item) => item.is_online).length}/{snapshot.agents.length}</span>
          </div>
          <div className="heartbeat-wave" aria-label={t('security.agentPulse')}>
            {snapshot.heartbeats.map((beat, index) => {
              const activity = (beat.metrics.active_connections ?? 0) + (beat.metrics.anomalies_detected ?? 0) * 2;
              return <span key={beat.id} style={{ height: `${Math.min(84, 16 + activity * 14)}%`, animationDelay: `${index * 30}ms` }} />;
            })}
          </div>
          <div className="telemetry-facts">
            <span><Database size={15} /> {latestHeartbeat?.metrics.database_reachable ? t('security.databaseReachable') : t('security.databaseDown')}</span>
            <span><Radar size={15} /> {latestHeartbeat?.metrics.query_monitor_available ? t('security.queryActive') : t('security.queryLimited')}</span>
          </div>
        </section>
      </div>

      <section className="security-band intelligence-panel animate-in delay-3">
        <div className="intelligence-toolbar">
          <div><Text className="section-kicker">{t('security.intelligence')}</Text><Title order={3}>{t('security.findingsAndActions')}</Title></div>
          <SegmentedControl
            value={view}
            onChange={(value) => setView(value as ViewMode)}
            data={[
              { label: t('security.risks'), value: 'risks' },
              { label: t('security.all'), value: 'all' },
              { label: t('security.remediation'), value: 'remediation' },
              { label: t('security.events'), value: 'events' },
            ]}
          />
        </div>

        {(view === 'risks' || view === 'all') && (
          <div className="finding-list">
            {visibleFindings.map((finding, index) => (
              <FindingRow finding={finding} index={index} key={finding.id} />
            ))}
          </div>
        )}

        {view === 'remediation' && (
          <div className="remediation-list">
            {orderedRemediations.map((item) => (
              <div className="remediation-row" key={item.id}>
                <div className={`remediation-risk risk-${item.risk_level}`}>{item.risk_level}</div>
                <div className="remediation-copy">
                  <Group gap="xs"><strong>{humanize(item.finding.check_name)}</strong><Badge size="xs" variant="light" color={item.status === 'pending_approval' ? 'yellow' : item.status === 'approved' ? 'cyan' : 'gray'}>{t(`security.remediationStatus.${item.status}`, { defaultValue: item.status })}</Badge></Group>
                  <Text size="sm" c="dimmed">{item.impact}</Text>
                  <small>{item.dry_run_result ?? t('security.noDryRun')} · {item.downtime_estimate}</small>
                </div>
                {canManageRemediation && item.status === 'pending_approval' && item.steps.length > 0 && onDecision && (
                  <Group gap="xs" wrap="nowrap">
                    <Tooltip label={t('security.reject')}><Button className="icon-action" variant="default" loading={actionId === item.id} aria-label={t('security.reject')} onClick={() => void onDecision(item, 'reject')}><X size={16} /></Button></Tooltip>
                    <Button leftSection={<Check size={16} />} loading={actionId === item.id} onClick={() => void onDecision(item, 'approve')}>{t('security.approve')}</Button>
                  </Group>
                )}
              </div>
            ))}
          </div>
        )}

        {view === 'events' && (
          snapshot.events.length ? (
            <div className="event-list">{snapshot.events.map((event) => (
              <div className="event-row" key={event.id}>
                <Siren size={18} />
                <div>
                  <strong>{humanize(event.event_type)}</strong>
                  <Text size="sm" c="dimmed">{event.recommended_action}</Text>
                  <EventDetails details={event.details} />
                </div>
                <Badge color={severityColor[event.severity] ?? 'gray'}>{event.risk_score}</Badge>
              </div>
            ))}</div>
          ) : <EmptyRadar label={t('security.noEvents')} />
        )}
      </section>
    </div>
  );
}

function Signal({ icon: Icon, label, value, tone }: { icon: typeof Activity; label: string; value: number; tone: string }) {
  return <div className={`signal signal-${tone}`}><Icon size={18} /><div><strong>{value}</strong><span>{label}</span></div></div>;
}

function EventDetails({ details }: { details: Record<string, unknown> }) {
  const detail = typeof details.detail === 'string' ? details.detail : '';
  const pairs = detail
    .split(';')
    .map((item) => item.trim())
    .filter(Boolean)
    .slice(0, 6);
  if (!pairs.length) return null;
  return (
    <div className="event-detail-tags">
      {pairs.map((pair) => {
        const [key, ...rest] = pair.split('=');
        return <span key={pair}>{humanize(key)}: {rest.join('=')}</span>;
      })}
    </div>
  );
}

function FindingRow({ finding, index }: { finding: SecurityFinding; index: number }) {
  const { t } = useTranslation();
  const Icon = auditorIcons[finding.auditor as keyof typeof auditorIcons] ?? ShieldAlert;
  return (
    <div className={`finding-row finding-${finding.severity}`} style={{ animationDelay: `${Math.min(index, 10) * 35}ms` }}>
      <div className={`finding-icon severity-${finding.severity}`}><Icon size={18} /></div>
      <div className="finding-copy">
        <Group gap="xs"><strong>{humanize(finding.check_name)}</strong><Badge size="xs" color={severityColor[finding.severity]} variant="light">{t(`security.severity.${finding.severity}`)}</Badge></Group>
        <Text size="sm" c="dimmed">{finding.detail}</Text>
        <div className="control-tags">{finding.controls.map((control) => <Tooltip key={control} label={CONTROL_DESCRIPTIONS[control] ?? control} multiline w={320} withArrow><span data-framework={control.startsWith('PDPL') ? 'pdpl' : control.startsWith('ECC') ? 'ecc' : 'ncnicc'}>{control}</span></Tooltip>)}</div>
      </div>
      <div className={`finding-status status-${finding.status}`}>{finding.status === 'pass' || finding.status === 'info' ? <BadgeCheck size={17} /> : finding.status === 'manual' ? <Clock3 size={17} /> : <ShieldAlert size={17} />}</div>
    </div>
  );
}

function EmptyRadar({ label }: { label: string }) {
  return <div className="empty-radar"><div className="radar-scope"><Radar size={28} /></div><Text>{label}</Text></div>;
}

function shortFramework(value: string) {
  if (value.includes('ECC')) return 'NCA ECC';
  if (value.includes('NCNICC')) return 'NCNICC';
  return 'Saudi PDPL';
}

function humanize(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatDate(value: string, locale: string) {
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value));
}
