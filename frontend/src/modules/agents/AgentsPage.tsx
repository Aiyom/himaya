import { Badge, Button, TextInput, Title } from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useApiMutation, useApiQuery } from '@/hooks/useApi';

type Agent = {
  id: string;
  name: string;
  is_active: boolean;
  last_used_at: string | null;
  last_heartbeat_at: string | null;
  created_at: string | null;
};

type CreateAgentResponse = {
  id: string;
  name: string;
  api_key: string;
};

export function AgentsPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { data: agents = [] } = useApiQuery<Agent[]>(['agents'], '/api/v1/agents');
  const [name, setName] = useState('');
  const [newKey, setNewKey] = useState<string | null>(null);

  const createMutation = useApiMutation<CreateAgentResponse, { name: string }>(
    '/api/v1/agents',
    'post',
    {
      onSuccess: (data) => {
        setNewKey(data.api_key);
        setName('');
        void qc.invalidateQueries({ queryKey: ['agents'] });
      },
    },
  );

  const revokeMutation = useApiMutation<{ message: string }, Record<string, never>>(
    '',
    'post',
  );

  function handleRevoke(agentId: string) {
    revokeMutation.mutate({} as Record<string, never>, {
      mutationFn: async () => {
        const { api } = await import('@/api/client');
        const resp = await api.post(`/api/v1/agents/${agentId}/revoke`);
        return resp.data.data;
      },
      onSuccess: () => void qc.invalidateQueries({ queryKey: ['agents'] }),
    } as any);
  }

  function formatDate(iso: string | null) {
    if (!iso) return t('agents.never');
    return new Date(iso).toLocaleDateString();
  }

  return (
    <>
      <Title order={2}>{t('agents.title')}</Title>
      <div className="grid two-column" style={{ marginTop: 16 }}>
        <form className="card form" onSubmit={(e) => {
          e.preventDefault();
          createMutation.mutate({ name: name || 'Agent' });
        }}>
          <Title order={3}>{t('agents.createAgent')}</Title>
          <TextInput
            label={t('agents.agentName')}
            value={name}
            onChange={(e) => setName(e.currentTarget.value)}
            placeholder="clinic-db-agent"
          />
          <Button type="submit" loading={createMutation.isPending}>{t('agents.create')}</Button>
          {newKey && (
            <div style={{ marginTop: 12, padding: 12, background: 'var(--color-warning-bg, #fff3cd)', borderRadius: 8 }}>
              <p><strong>{t('agents.apiKeyWarning')}</strong></p>
              <TextInput label={t('agents.apiKey')} value={newKey} readOnly style={{ direction: 'ltr' }} />
            </div>
          )}
        </form>

        <div className="table-scroll">
          {agents.length === 0 ? (
            <p className="muted">{t('agents.noAgents')}</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>{t('agents.name')}</th>
                  <th>{t('agents.status')}</th>
                  <th>{t('agents.lastUsed')}</th>
                  <th>{t('agents.created')}</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {agents.map((agent) => (
                  <tr key={agent.id}>
                    <td>{agent.name}</td>
                    <td>
                      <Badge color={agent.is_active ? 'green' : 'red'}>
                        {agent.is_active ? t('agents.active') : t('agents.revoked')}
                      </Badge>
                    </td>
                    <td>{formatDate(agent.last_used_at)}</td>
                    <td>{formatDate(agent.created_at)}</td>
                    <td>
                      {agent.is_active && (
                        <Button size="xs" color="red" variant="light" onClick={() => handleRevoke(agent.id)}>
                          {t('agents.revoke')}
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </>
  );
}
