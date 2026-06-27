import {
  useMutation,
  useQuery,
  type UseMutationOptions,
  type UseQueryOptions,
} from '@tanstack/react-query';
import { api } from '@/api/client';
import type { ApiResponse } from '@/api/types';

export function useApiQuery<T>(
  queryKey: string[],
  url: string,
  options?: Omit<UseQueryOptions<T>, 'queryKey' | 'queryFn'>,
) {
  return useQuery<T>({
    queryKey,
    queryFn: async () => {
      const response = await api.get<ApiResponse<T>>(url);
      if (response.data.error) throw new Error(response.data.error.message);
      if (response.data.data === null) throw new Error('API returned no data');
      return response.data.data;
    },
    ...options,
  });
}

export function useApiMutation<TData, TVariables>(
  url: string,
  method: 'post' | 'put' | 'patch' | 'delete' = 'post',
  options?: UseMutationOptions<TData, Error, TVariables>,
) {
  return useMutation<TData, Error, TVariables>({
    mutationFn: async (variables) => {
      const response = await api.request<ApiResponse<TData>>({
        method,
        url,
        data: variables,
      });
      if (response.data.error) throw new Error(response.data.error.message);
      if (response.data.data === null) throw new Error('API returned no data');
      return response.data.data;
    },
    ...options,
  });
}
