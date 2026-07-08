import {
  Alert,
  Badge,
  Button,
  Loader,
  Pagination,
  Select,
  Table,
  Text,
  TextInput,
  Title,
  Tooltip,
} from '@mantine/core';
import { useDebouncedValue } from '@mantine/hooks';
import {
  Activity,
  ArrowUpDown,
  BellRing,
  Building2,
  CalendarClock,
  Database,
  FileCheck2,
  Globe2,
  RefreshCw,
  Search,
  TriangleAlert,
} from 'lucide-react';
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate, useNavigate } from 'react-router-dom';
import type { PrivacyStats } from '@/api/types';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';

type CompanyStatus = 'critical' | 'attention' | 'clear' | 'not_scanned';

export type CompanySummary = {
  id: string;
  name: string;
  schema_name: string;
  is_active: boolean;
  industry: string | null;
  city: string | null;
  employee_count: number | null;
  ceo_name: string | null;
  ceo_email: string | null;
  ceo_phone: string | null;
  it_head_name: string | null;
  it_head_email: string | null;
  it_head_phone: string | null;
  subscription_plan: string;
  subscription_status: string;
  subscription_start: string | null;
  subscription_end: string | null;
  notes: string | null;
  users_count: number;
  agents_count: number;
  active_agents: number;
  scans_count: number;
  last_scan_at: string | null;
  findings_count: number;
  high_risk_findings: number;
  pii_findings_count: number;
  pending_remediations: number;
  privacy_ops: PrivacyStats;
  compliance_score: number | null;
  status: CompanyStatus;
};

export type AdminOverview = {
  totals: {
    companies: number;
    scanned_companies: number;
    active_agents: number;
    findings: number;
    high_risk_findings: number;
    privacy_ops: PrivacyStats;
  };
  companies: CompanySummary[];
};

const statusColor: Record<CompanyStatus, string> = {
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

type SortKey = 'name' | 'status' | 'score' | 'findings' | 'lastScan';

const PER_PAGE = 10;
const emptyPrivacyStats: PrivacyStats = {
  dsr_total: 0,
  dsr_open: 0,
  dsr_overdue: 0,
  consents_total: 0,
  consents_active: 0,
  consents_withdrawn: 0,
  incidents_total: 0,
  incidents_open: 0,
  incidents_high_risk: 0,
  incidents_overdue_notice: 0,
  retention_total: 0,
  retention_scheduled: 0,
  retention_due: 0,
  retention_legal_hold: 0,
  vendors_total: 0,
  vendors_high_risk: 0,
  vendors_cross_border: 0,
};

export function AdminPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [debouncedSearch] = useDebouncedValue(search, 250);
  const [statusFilter, setStatusFilter] = useState<string | null>(null);
  const [sortKey, setSortKey] = useState<SortKey>('name');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [page, setPage] = useState(1);

  const overview = useApiQuery<AdminOverview>(['admin-overview'], '/api/v1/admin/overview');

  const filtered = useMemo(() => {
    if (!overview.data) return [];
    let list = overview.data.companies;
    if (debouncedSearch) {
      const q = debouncedSearch.toLowerCase();
      list = list.filter(
        (c) =>
          c.name.toLowerCase().includes(q) ||
          c.industry?.toLowerCase().includes(q) ||
          c.city?.toLowerCase().includes(q),
      );
    }
    if (statusFilter) {
      list = list.filter((c) => c.status === statusFilter);
    }
    list = [...list].sort((a, b) => {
      let cmp = 0;
      switch (sortKey) {
        case 'name':
          cmp = a.name.localeCompare(b.name);
          break;
        case 'status': {
          const order: Record<CompanyStatus, number> = { critical: 0, attention: 1, clear: 2, not_scanned: 3 };
          cmp = order[a.status] - order[b.status];
          break;
        }
        case 'score':
          cmp = (a.compliance_score ?? -1) - (b.compliance_score ?? -1);
          break;
        case 'findings':
          cmp = a.findings_count - b.findings_count;
          break;
        case 'lastScan': {
          const ta = a.last_scan_at ? new Date(a.last_scan_at).getTime() : 0;
          const tb = b.last_scan_at ? new Date(b.last_scan_at).getTime() : 0;
          cmp = ta - tb;
          break;
        }
      }
      return sortDir === 'asc' ? cmp : -cmp;
    });
    return list;
  }, [overview.data, debouncedSearch, statusFilter, sortKey, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PER_PAGE));
  const safePage = Math.min(page, totalPages);
  const pageSlice = filtered.slice((safePage - 1) * PER_PAGE, safePage * PER_PAGE);

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (overview.isLoading) return <div className="page-loading"><Loader /></div>;
  if (overview.isError || !overview.data) return <Alert color="red">{t('common.error')}</Alert>;

  const { totals } = overview.data;
  const privacyOps = totals.privacy_ops ?? emptyPrivacyStats;

  function toggleSort(key: SortKey) {
    if (sortKey === key) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    else { setSortKey(key); setSortDir('asc'); }
  }

  function formatDate(iso: string | null) {
    if (!iso) return '—';
    return new Date(iso).toLocaleDateString();
  }

  function SortHeader({ label, sortBy }: { label: string; sortBy: SortKey }) {
    const active = sortKey === sortBy;
    return (
      <Table.Th className={`sortable-th ${active ? 'active' : ''}`} onClick={() => toggleSort(sortBy)}>
        <span>{label}</span>
        <ArrowUpDown size={13} className={`sort-icon ${active ? (sortDir === 'desc' ? 'desc' : '') : ''}`} />
      </Table.Th>
    );
  }

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><Building2 size={15} /> {t('admin.platformConsole')}</div>
          <Title order={1}>{t('admin.title')}</Title>
          <Text c="dimmed">{t('admin.subtitle')}</Text>
        </div>
        <Tooltip label={t('common.refresh')}>
          <Button className="icon-action" variant="default" loading={overview.isFetching} aria-label={t('common.refresh')} onClick={() => void overview.refetch()}>
            <RefreshCw size={18} />
          </Button>
        </Tooltip>
      </header>

      <section className="platform-metrics animate-in delay-1" aria-label={t('admin.summary')}>
        <PlatformMetric icon={Building2} label={t('admin.companies')} value={totals.companies} tone="ink" />
        <PlatformMetric icon={Activity} label={t('admin.activeAgents')} value={totals.active_agents} tone="good" />
        <PlatformMetric icon={Database} label={t('admin.scanned')} value={totals.scanned_companies} tone="cyan" />
        <PlatformMetric icon={TriangleAlert} label={t('admin.highRisk')} value={totals.high_risk_findings} tone="danger" />
      </section>

      <section className="admin-privacy-cockpit animate-in delay-2">
        <div className="section-heading compact">
          <div>
            <Text className="section-kicker"><FileCheck2 size={14} /> {t('admin.privacyCockpit.kicker')}</Text>
            <Title order={2}>{t('admin.privacyCockpit.title')}</Title>
          </div>
        </div>
        <div className="admin-privacy-grid">
          <AdminPrivacyTile icon={CalendarClock} label={t('admin.privacyCockpit.openDsr')} value={privacyOps.dsr_open} danger={privacyOps.dsr_overdue > 0} detail={t('admin.privacyCockpit.overdue', { count: privacyOps.dsr_overdue })} />
          <AdminPrivacyTile icon={BellRing} label={t('admin.privacyCockpit.openIncidents')} value={privacyOps.incidents_open} danger={privacyOps.incidents_high_risk > 0 || privacyOps.incidents_overdue_notice > 0} detail={t('admin.privacyCockpit.highRisk', { count: privacyOps.incidents_high_risk })} />
          <AdminPrivacyTile icon={Database} label={t('admin.privacyCockpit.retentionDue')} value={privacyOps.retention_due} danger={privacyOps.retention_due > 0} detail={t('admin.privacyCockpit.legalHold', { count: privacyOps.retention_legal_hold })} />
          <AdminPrivacyTile icon={Globe2} label={t('admin.privacyCockpit.crossBorder')} value={privacyOps.vendors_cross_border} danger={privacyOps.vendors_high_risk > 0} detail={t('admin.privacyCockpit.vendorRisk', { count: privacyOps.vendors_high_risk })} />
        </div>
      </section>

      <section className="portfolio-section animate-in delay-3">
        <div className="section-heading">
          <div><Text className="section-kicker">{t('admin.portfolio')}</Text><Title order={2}>{t('admin.companyList')}</Title></div>
          <Text size="sm" c="dimmed">{totals.findings} {t('admin.findings').toLowerCase()}</Text>
        </div>

        <div className="table-toolbar">
          <TextInput
            className="table-search"
            placeholder={t('admin.search')}
            leftSection={<Search size={16} />}
            value={search}
            onChange={(e) => { setSearch(e.currentTarget.value); setPage(1); }}
          />
          <Select
            className="table-filter"
            placeholder={t('admin.allStatuses')}
            clearable
            value={statusFilter}
            onChange={(v) => { setStatusFilter(v); setPage(1); }}
            data={[
              { value: 'critical', label: t('admin.statuses.critical') },
              { value: 'attention', label: t('admin.statuses.attention') },
              { value: 'clear', label: t('admin.statuses.clear') },
              { value: 'not_scanned', label: t('admin.statuses.not_scanned') },
            ]}
          />
        </div>

        <div className="table-scroll">
          <Table className="admin-table" highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <SortHeader label={t('admin.company')} sortBy="name" />
                <SortHeader label={t('admin.status')} sortBy="status" />
                <Table.Th>{t('admin.subscriptionPlan')}</Table.Th>
                <Table.Th>{t('admin.agents')}</Table.Th>
                <SortHeader label={t('admin.score')} sortBy="score" />
                <SortHeader label={t('admin.findings')} sortBy="findings" />
                <SortHeader label={t('admin.lastScan')} sortBy="lastScan" />
                <Table.Th>{t('security.pending')}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {pageSlice.length === 0 && (
                <Table.Tr><Table.Td colSpan={8}><Text ta="center" c="dimmed" py="xl">{t('admin.noCompanies')}</Text></Table.Td></Table.Tr>
              )}
              {pageSlice.map((c) => {
                const score = c.compliance_score ?? 0;
                return (
                  <Table.Tr key={c.id} className={`company-row status-${c.status}`} onClick={() => navigate(`/admin/companies/${c.id}`)}>
                    <Table.Td>
                      <div className="company-cell">
                        <strong>{c.name}</strong>
                        {c.industry && <span>{c.industry}</span>}
                      </div>
                    </Table.Td>
                    <Table.Td><Badge color={statusColor[c.status]} variant="light">{t(`admin.statuses.${c.status}`)}</Badge></Table.Td>
                    <Table.Td><Badge color={planColor[c.subscription_plan] ?? 'gray'} variant="dot">{t(`admin.plans.${c.subscription_plan || 'demo'}`, { defaultValue: c.subscription_plan || 'demo' })}</Badge></Table.Td>
                    <Table.Td><span className="agent-count">{c.active_agents}/{c.agents_count}</span></Table.Td>
                    <Table.Td className="score-cell">
                      <div className={`mini-score-inline ${score < 50 ? 'danger' : score < 75 ? 'watch' : 'good'}`}>
                        <div className="score-bar" style={{ width: `${score}%` }} />
                        <span>{score > 0 ? `${score}%` : '—'}</span>
                      </div>
                    </Table.Td>
                    <Table.Td>
                      <span className={c.high_risk_findings > 0 ? 'text-danger' : ''}>{c.findings_count}</span>
                      {c.high_risk_findings > 0 && <span className="text-danger text-sm"> ({c.high_risk_findings})</span>}
                    </Table.Td>
                    <Table.Td><span className="text-muted">{formatDate(c.last_scan_at)}</span></Table.Td>
                    <Table.Td>{c.pending_remediations > 0 ? <Badge color="orange" variant="filled" size="sm">{c.pending_remediations}</Badge> : <span className="text-muted">0</span>}</Table.Td>
                  </Table.Tr>
                );
              })}
            </Table.Tbody>
          </Table>
        </div>
        {totalPages > 1 && (
          <div className="table-pagination">
            <Pagination total={totalPages} value={safePage} onChange={setPage} size="sm" />
          </div>
        )}
      </section>
    </div>
  );
}

function PlatformMetric({ icon: Icon, label, value, tone }: { icon: typeof Building2; label: string; value: number; tone: string }) {
  return <div className={`platform-metric metric-${tone}`}><Icon size={19} /><div><span>{label}</span><strong>{value}</strong></div></div>;
}

function AdminPrivacyTile({ icon: Icon, label, value, detail, danger }: { icon: typeof CalendarClock; label: string; value: number; detail: string; danger: boolean }) {
  return (
    <div className={`admin-privacy-tile ${danger ? 'danger' : 'clear'}`}>
      <Icon size={19} />
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
        <small>{detail}</small>
      </div>
    </div>
  );
}
