import { Badge, Button, Select, TextInput, Textarea, Title, Text, Stack, Group, Paper, ActionIcon, Tooltip } from '@mantine/core';
import { Download, FileText, Clock, Cpu } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { PolicyResponse, PolicyHistoryItem } from '@/api/types';
import { useApiMutation, useApiQuery } from '@/hooks/useApi';
import { api } from '@/api/client';

type PolicyPayload = {
  policy_type: string;
  company_name: string;
  sector: string;
  data_categories: string[];
};

export function PolicyPage() {
  const { t } = useTranslation();
  const [policyType, setPolicyType] = useState<string | null>('privacy');
  const [companyName, setCompanyName] = useState('شركة حماية التجريبية');
  const [sector, setSector] = useState('الصحة');
  const [selected, setSelected] = useState<PolicyResponse | null>(null);

  const history = useApiQuery<PolicyHistoryItem[]>(
    ['policy-history'],
    '/api/v1/policy/history',
  );

  const mutation = useApiMutation<PolicyResponse, PolicyPayload>(
    '/api/v1/policy/generate',
    'post',
    { onSuccess: (data) => { setSelected(data); history.refetch(); } },
  );

  const current = selected ?? mutation.data ?? null;

  function generate() {
    mutation.mutate({
      policy_type: policyType ?? 'privacy',
      company_name: companyName,
      sector,
      data_categories: ['الهوية', 'الهاتف', 'البريد الإلكتروني'],
    });
  }

  async function loadPolicy(id: string) {
    const res = await api.get<{ data: PolicyResponse }>(`/api/v1/policy/history/${id}`);
    if (res.data.data) setSelected(res.data.data);
  }

  async function downloadDocx() {
    if (!current?.id) return;
    const res = await api.get(`/api/v1/policy/history/${current.id}/export?fmt=docx`, {
      responseType: 'blob',
    });
    const blob = new Blob([res.data as BlobPart], {
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${current.title}.docx`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function downloadTxt() {
    if (!current) return;
    const blob = new Blob([current.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${current.title}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <Title order={2}>{t('policy.title')}</Title>
      <div className="grid two-column">
        <Stack gap="md">
          <form className="card form" onSubmit={(e) => { e.preventDefault(); generate(); }}>
            <Select
              label={t('policy.title')}
              value={policyType}
              onChange={setPolicyType}
              data={['privacy', 'consent', 'retention', 'incident', 'employee'].map((value) => ({
                value,
                label: t(`policy.types.${value}`),
              }))}
            />
            <TextInput label={t('policy.companyName')} value={companyName} onChange={(e) => setCompanyName(e.currentTarget.value)} />
            <TextInput label={t('policy.sector')} value={sector} onChange={(e) => setSector(e.currentTarget.value)} />
            <Button type="submit" loading={mutation.isPending}>{t('policy.generate')}</Button>
          </form>

          {history.data && history.data.length > 0 && (
            <Paper className="card" p="md">
              <Title order={4} mb="sm">{t('policy.history')}</Title>
              <Stack gap="xs">
                {history.data.map((item) => (
                  <Paper
                    key={item.id}
                    p="xs"
                    withBorder
                    style={{ cursor: 'pointer', background: current?.id === item.id ? 'var(--mantine-color-blue-light)' : undefined }}
                    onClick={() => loadPolicy(item.id)}
                  >
                    <Group justify="space-between" wrap="nowrap">
                      <div style={{ minWidth: 0 }}>
                        <Text size="sm" truncate fw={500}>{item.title}</Text>
                        <Group gap={4}>
                          <Clock size={12} />
                          <Text size="xs" c="dimmed">{new Date(item.created_at).toLocaleDateString('ar-SA')}</Text>
                        </Group>
                      </div>
                      <Badge
                        size="xs"
                        color={item.source === 'jais' ? 'teal' : 'gray'}
                        variant="light"
                        leftSection={item.source === 'jais' ? <Cpu size={10} /> : <FileText size={10} />}
                      >
                        {item.source === 'jais' ? t('policy.sourceJais') : t('policy.sourceTemplate')}
                      </Badge>
                    </Group>
                  </Paper>
                ))}
              </Stack>
            </Paper>
          )}
        </Stack>

        <section className="card">
          <div className="toolbar">
            <Group gap="sm">
              <Title order={3}>{current?.title ?? t('policy.preview')}</Title>
              {current?.source && (
                <Badge
                  color={current.source === 'jais' ? 'teal' : 'gray'}
                  variant="light"
                  leftSection={current.source === 'jais' ? <Cpu size={12} /> : <FileText size={12} />}
                >
                  {current.source === 'jais' ? t('policy.sourceJais') : t('policy.sourceTemplate')}
                </Badge>
              )}
            </Group>
            <Group gap="xs">
              <Tooltip label={t('policy.downloadDocx')}>
                <ActionIcon variant="light" disabled={!current?.id} onClick={downloadDocx}>
                  <Download size={16} />
                </ActionIcon>
              </Tooltip>
              <Button
                leftSection={<FileText size={16} />}
                variant="light"
                size="xs"
                disabled={!current}
                onClick={downloadTxt}
              >
                {t('policy.downloadTxt')}
              </Button>
            </Group>
          </div>
          <Textarea autosize minRows={18} value={current?.content ?? ''} readOnly />
        </section>
      </div>
    </>
  );
}
