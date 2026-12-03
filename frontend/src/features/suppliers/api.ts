import { queryOptions, useQueryClient } from "@tanstack/react-query";
import { api, unwrap, type components } from "@/api/client";
import { useIdempotentMutation } from "@/features/shared/use-idempotent-mutation";

export type Supplier = components["schemas"]["SupplierResponse"];
export type SupplierInput = components["schemas"]["SupplierRequest"];

export const supplierTotalsQuery = queryOptions({
  queryKey: ["suppliers", "totals"],
  queryFn: () => unwrap(api.GET("/api/suppliers/totals")),
});

export function supplierQuery(id: number) {
  return queryOptions({
    queryKey: ["suppliers", "detail", id],
    queryFn: () =>
      unwrap(api.GET("/api/suppliers/{supplier_id}", { params: { path: { supplier_id: id } } })),
  });
}

export function supplierListQuery(q: string, archived = false, offset = 0, limit = 50) {
  return queryOptions({
    queryKey: ["suppliers", "list", q, archived, offset, limit],
    queryFn: () =>
      unwrap(
        api.GET("/api/suppliers", {
          params: { query: { q, include_archived: archived, offset, limit } },
        }),
      ),
  });
}

export function useSaveSupplier(id?: number) {
  const client = useQueryClient();
  return useIdempotentMutation({
    mutationFn: (body: SupplierInput, { headers }) =>
      id === undefined
        ? unwrap(api.POST("/api/suppliers", { body, headers }))
        : unwrap(
            api.PUT("/api/suppliers/{supplier_id}", {
              body,
              headers,
              params: { path: { supplier_id: id } },
            }),
          ),
    onSuccess: (supplier) => {
      client.setQueryData(supplierQuery(supplier.id).queryKey, supplier);
      void client.invalidateQueries({ queryKey: ["suppliers"] });
      if (id !== undefined) {
        void client.invalidateQueries({ queryKey: ["supplier-cost"] });
        void client.invalidateQueries({ queryKey: ["documents", "list"] });
      }
    },
  });
}
