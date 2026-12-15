// React Query hooks: one place for every backend call + cache invalidation rules.

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import type {
  Asset, AssetDetail, DashboardSummary, DistributionSlice, Employee, EmployeeAssignment, ExpenseBreakdown,
  LicenseUtilizationRow, Paginated, Recommendation, Subscription, SubscriptionDetail, UpcomingRenewal,
  WarrantyExpiring,
} from "../types";

type Params = Record<string, string | number | boolean | undefined | null>;

async function list<T>(path: string, params: Params): Promise<Paginated<T>> {
  const res = await api.get<T[]>(path, params);
  return { data: res.data, meta: res.meta! };
}

// ------------------------------------------------------------------ employees
export const useEmployees = (params: Params) =>
  useQuery({
    queryKey: ["employees", params],
    queryFn: () => list<Employee>("/employees", params),
    placeholderData: keepPreviousData,
  });

/** All active employees, for assignment dropdowns. */
export const useActiveEmployees = () =>
  useQuery({
    queryKey: ["employees", "active-all"],
    queryFn: async () => (await api.get<Employee[]>("/employees", { status: "Active", page_size: 100 })).data,
  });

export const useAllEmployees = () =>
  useQuery({
    queryKey: ["employees", "all"],
    queryFn: async () => (await api.get<Employee[]>("/employees", { page_size: 100 })).data,
  });

export const useDepartments = () =>
  useQuery({ queryKey: ["employees", "departments"], queryFn: async () => (await api.get<string[]>("/employees/departments")).data });

export const useEmployee = (id: number) =>
  useQuery({ queryKey: ["employees", id], queryFn: async () => (await api.get<Employee>(`/employees/${id}`)).data });

export const useEmployeeAssets = (id: number) =>
  useQuery({ queryKey: ["employees", id, "assets"], queryFn: async () => (await api.get<Asset[]>(`/employees/${id}/assets`)).data });

export const useEmployeeHistory = (id: number) =>
  useQuery({
    queryKey: ["employees", id, "history"],
    queryFn: async () => (await api.get<EmployeeAssignment[]>(`/employees/${id}/assignment-history`)).data,
  });

export function useSaveEmployee() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id?: number; body: Record<string, unknown> }) =>
      id ? api.patch<Employee>(`/employees/${id}`, body) : api.post<Employee>("/employees", body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["employees"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

// ------------------------------------------------------------------ assets
export const useAssets = (params: Params) =>
  useQuery({ queryKey: ["assets", params], queryFn: () => list<Asset>("/assets", params), placeholderData: keepPreviousData });

export const useAsset = (id: number) =>
  useQuery({ queryKey: ["assets", id], queryFn: async () => (await api.get<AssetDetail>(`/assets/${id}`)).data });

function useAssetMutation<V>(fn: (v: V) => Promise<{ data: AssetDetail; message: string | null }>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["assets"] });
      qc.invalidateQueries({ queryKey: ["employees"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export const useCreateAsset = () => useAssetMutation((body: Record<string, unknown>) => api.post<AssetDetail>("/assets", body));
export const useUpdateAsset = (id: number) =>
  useAssetMutation((body: Record<string, unknown>) => api.patch<AssetDetail>(`/assets/${id}`, body));
export const useAssignAsset = (id: number) =>
  useAssetMutation((body: { employee_id: number; notes?: string }) => api.post<AssetDetail>(`/assets/${id}/assign`, body));
export const useUnassignAsset = (id: number) =>
  useAssetMutation((body: { notes?: string }) => api.post<AssetDetail>(`/assets/${id}/unassign`, body));

// ------------------------------------------------------------------ subscriptions
export const useSubscriptions = (params: Params) =>
  useQuery({
    queryKey: ["subscriptions", params],
    queryFn: () => list<Subscription>("/subscriptions", params),
    placeholderData: keepPreviousData,
  });

export const useSubscription = (id: number) =>
  useQuery({ queryKey: ["subscriptions", id], queryFn: async () => (await api.get<SubscriptionDetail>(`/subscriptions/${id}`)).data });

export const useProviders = () =>
  useQuery({ queryKey: ["subscriptions", "providers"], queryFn: async () => (await api.get<string[]>("/subscriptions/providers")).data });

function useSubscriptionMutation<V>(fn: (v: V) => Promise<{ data: SubscriptionDetail; message: string | null }>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["subscriptions"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export const useCreateSubscription = () =>
  useSubscriptionMutation((body: Record<string, unknown>) => api.post<SubscriptionDetail>("/subscriptions", body));
export const useUpdateSubscription = (id: number) =>
  useSubscriptionMutation((body: Record<string, unknown>) => api.patch<SubscriptionDetail>(`/subscriptions/${id}`, body));
export const useRenewSubscription = (id: number) =>
  useSubscriptionMutation((_: void) => api.post<SubscriptionDetail>(`/subscriptions/${id}/renew`));

// ------------------------------------------------------------------ dashboard
const dash = <T,>(key: string, path: string, params?: Params) => ({
  queryKey: ["dashboard", key, params],
  queryFn: async () => (await api.get<T>(path, params)).data,
});

export const useDashboardSummary = () => useQuery(dash<DashboardSummary>("summary", "/dashboard/summary"));
export const useExpenses = () => useQuery(dash<ExpenseBreakdown>("expenses", "/dashboard/expenses"));
export const useUpcomingRenewals = () => useQuery(dash<UpcomingRenewal[]>("renewals", "/dashboard/upcoming-renewals"));
export const useWarrantyExpiring = () => useQuery(dash<WarrantyExpiring[]>("warranty", "/dashboard/warranty-expiring"));
export const useAssetDistribution = () =>
  useQuery(dash<{ by_category: DistributionSlice[]; by_status: DistributionSlice[] }>("distribution", "/dashboard/asset-distribution"));
export const useLicenseUtilization = () => useQuery(dash<LicenseUtilizationRow[]>("licenses", "/dashboard/license-utilization"));
export const useRecommendations = () => useQuery(dash<Recommendation[]>("recommendations", "/dashboard/recommendations"));

export function useSetBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (monthly_budget: string | null) => api.put<{ monthly_budget: number | null }>("/settings/budget", { monthly_budget }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["dashboard"] }),
  });
}
