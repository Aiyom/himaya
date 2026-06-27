import { Button, Select, TextInput, Textarea, Title } from '@mantine/core';
import { Download } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { PolicyResponse } from '@/api/types';
import { useApiMutation } from '@/hooks/useApi';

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
  const mutation = useApiMutation<PolicyResponse, PolicyPayload>('/api/v1/policy/generate');

  function generate() {
    mutation.mutate({
      policy_type: policyType ?? 'privacy',
      company_name: companyName,
      sector,
      data_categories: ['الهوية', 'الهاتف', 'البريد الإلكتروني'],
    });
  }

  function download() {
    if (!mutation.data) return;
    const blob = new Blob([mutation.data.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${mutation.data.title}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <>
      <Title order={2}>{t('policy.title')}</Title>
      <div className="grid two-column">
        <form className="card form" onSubmit={(e) => { e.preventDefault(); generate(); }}>
          <Select label={t('policy.title')} value={policyType} onChange={setPolicyType} data={['privacy', 'consent', 'retention', 'incident', 'employee'].map((value) => ({ value, label: t(`policy.types.${value}`) }))} />
          <TextInput label={t('policy.companyName')} value={companyName} onChange={(e) => setCompanyName(e.currentTarget.value)} />
          <TextInput label={t('policy.sector')} value={sector} onChange={(e) => setSector(e.currentTarget.value)} />
          <Button type="submit" loading={mutation.isPending}>{t('policy.generate')}</Button>
        </form>
        <section className="card">
          <div className="toolbar">
            <Title order={3}>{mutation.data?.title ?? t('policy.preview')}</Title>
            <Button
              leftSection={<Download size={16} />}
              variant="light"
              disabled={!mutation.data}
              onClick={download}
            >
              {t('policy.download')}
            </Button>
          </div>
          <Textarea autosize minRows={18} value={mutation.data?.content ?? ''} readOnly />
        </section>
      </div>
    </>
  );
}
