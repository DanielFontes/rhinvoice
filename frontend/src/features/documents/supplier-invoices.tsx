import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { useI18n } from "@/components/i18n/use-i18n";
import { Card, CardTitle } from "@/components/ui/card";
import { documentListQuery } from "@/features/documents/api";
import { DocumentStatusBadge } from "@/features/shared/document-status";
import { FormAlert } from "@/features/shared/form-alert";
import { Pagination } from "@/features/shared/pagination";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { formatDate, formatMoney } from "@/lib/format";

const PAGE_SIZE = 20;

export function SupplierInvoices({ supplierId }: { readonly supplierId: number }) {
  const { t, locale } = useI18n();
  const errorMessage = useErrorMessage();
  const [offset, setOffset] = useState(0);
  const query = useQuery(
    documentListQuery({
      types: ["invoice"],
      statuses: [],
      supplierId,
      q: "",
      sort: "created_at",
      direction: "desc",
      offset,
      limit: PAGE_SIZE,
    }),
  );
  const page = query.data;
  return (
    <Card aria-labelledby="supplier-invoices">
      <CardTitle id="supplier-invoices">{t("suppliers.invoices")}</CardTitle>
      {query.isError ? (
        <FormAlert message={errorMessage(query.error)} />
      ) : !page ? (
        <p>{t("app.loading")}</p>
      ) : page.total === 0 ? (
        <p className="text-sm text-muted-foreground">{t("suppliers.noInvoices")}</p>
      ) : (
        <>
          <ul className="divide-y">
            {page.items.map((invoice) => {
              const cost = page.supplier_costs?.[invoice.id];
              return (
                <li
                  key={invoice.id}
                  className="relative flex flex-wrap items-start justify-between gap-2 py-3"
                >
                  <div className="flex min-w-0 flex-col gap-1">
                    <Link
                      to="/documents/$documentId"
                      params={{ documentId: invoice.id }}
                      className="font-medium underline-offset-4 after:absolute after:inset-0 hover:underline"
                    >
                      {invoice.number ??
                        t("documents.draftTitle", { kind: t("documentType.invoice") })}
                    </Link>
                    <span className="text-sm">{invoice.customer_name}</span>
                    <span className="text-xs text-muted-foreground">
                      {[
                        formatDate(invoice.issue_date ?? invoice.created_at.slice(0, 10), locale),
                        invoice.subject,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </span>
                  </div>
                  <div className="flex flex-col items-start gap-1 text-sm sm:items-end">
                    <DocumentStatusBadge
                      status={invoice.display_status}
                      dueDate={invoice.due_date}
                    />
                    {cost && (
                      <span className="tabular-nums">
                        {t(cost.actual == null ? "suppliers.estimatedAmount" : "suppliers.billedAmount", {
                          amount: formatMoney(cost.actual ?? cost.expected, cost.currency, locale),
                        })}
                      </span>
                    )}
                    {cost?.reference && (
                      <span className="text-xs text-muted-foreground">
                        {t("cost.reference")} {cost.reference}
                      </span>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
          <Pagination limit={PAGE_SIZE} offset={offset} total={page.total} onChange={setOffset} />
        </>
      )}
    </Card>
  );
}
