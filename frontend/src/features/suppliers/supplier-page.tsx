import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { toast } from "sonner";

import { useI18n } from "@/components/i18n/use-i18n";
import { Card, CardTitle } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { useDocumentTitle } from "@/components/use-document-title";
import { BackLink } from "@/features/shared/back-link";
import { FormAlert } from "@/features/shared/form-alert";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { supplierQuery, useSaveSupplier } from "@/features/suppliers/api";
import { SupplierForm } from "@/features/suppliers/supplier-dialog";

export function SupplierPage({
  id,
  invoices,
}: {
  readonly id: number;
  readonly invoices: ReactNode;
}) {
  const { t } = useI18n();
  const query = useQuery(supplierQuery(id));
  const save = useSaveSupplier(id);
  const errorMessage = useErrorMessage();
  const supplier = query.data;
  useDocumentTitle(t("app.pageTitle", { title: supplier?.name ?? t("nav.suppliers") }));
  return (
    <>
      <BackLink to="/suppliers" label={t("nav.suppliers")} />
      {query.isError ? (
        <FormAlert message={errorMessage(query.error)} />
      ) : supplier ? (
        <>
          <PageHeader
            title={supplier.name}
            {...(supplier.archived ? { description: t("common.archived") } : {})}
          />
          <div className="grid items-start gap-6 xl:grid-cols-2">
            <Card>
              <CardTitle>{t("customers.sectionBasics")}</CardTitle>
              <SupplierForm
                initial={supplier}
                save={save}
                onSaved={() => {
                  toast.success(t("common.saved"));
                }}
              />
            </Card>
            {invoices}
          </div>
        </>
      ) : (
        <p>{t("app.loading")}</p>
      )}
    </>
  );
}
