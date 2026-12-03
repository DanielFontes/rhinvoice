import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { PlusIcon, SearchIcon } from "lucide-react";
import { useState } from "react";
import { useI18n } from "@/components/i18n/use-i18n";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PageHeader } from "@/components/ui/page-header";
import { Switch } from "@/components/ui/switch";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useDebouncedValue } from "@/components/use-debounced-value";
import { useDocumentTitle } from "@/components/use-document-title";
import { FormAlert } from "@/features/shared/form-alert";
import { Pagination } from "@/features/shared/pagination";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { supplierListQuery } from "@/features/suppliers/api";
import { SupplierDialog } from "@/features/suppliers/supplier-dialog";

export function SupplierListPage() {
  const { t } = useI18n();
  useDocumentTitle(t("app.pageTitle", { title: t("nav.suppliers") }));
  const [term, setTerm] = useState("");
  const [archived, setArchived] = useState(false);
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const navigate = useNavigate();
  const query = useQuery(supplierListQuery(useDebouncedValue(term, 200), archived, offset));
  const errorMessage = useErrorMessage();
  return (
    <>
      <PageHeader
        title={t("nav.suppliers")}
        actions={
          <Button
            onClick={() => {
              setCreating(true);
            }}
          >
            <PlusIcon aria-hidden="true" />
            {t("suppliers.new")}
          </Button>
        }
      />
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative w-full sm:max-w-sm">
          <SearchIcon
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            type="search"
            className="pl-9"
            data-page-search
            aria-label={t("suppliers.search")}
            maxLength={200}
            placeholder={t("customers.searchPlaceholder")}
            value={term}
            onChange={(e) => {
              setTerm(e.target.value);
              setOffset(0);
            }}
          />
        </div>
        <Switch
          id="supplier-archived"
          checked={archived}
          onCheckedChange={(value) => {
            setArchived(value);
            setOffset(0);
          }}
        />
        <Label htmlFor="supplier-archived">{t("common.showArchived")}</Label>
        <p className="text-sm text-muted-foreground sm:ml-auto" aria-live="polite">
          {query.data ? t("common.results", { count: query.data.total }) : null}
        </p>
      </div>
      <FormAlert message={query.isError ? errorMessage(query.error) : null} />
      {query.isPending ? <p>{t("app.loading")}</p> : null}
      {query.data ? (
        <>
          {query.data.items.length ? (
            <Table scrollLabel={t("nav.suppliers")}>
              <TableHeader>
                <TableRow>
                  {(
                    [
                      "customers.number",
                      "customers.name",
                      "customers.city",
                      "customers.email",
                    ] as const
                  ).map((key) => (
                    <TableHead key={key}>{t(key)}</TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {query.data.items.map((item) => (
                  <TableRow key={item.id}>
                    <TableCell>{item.id}</TableCell>
                    <TableCell>
                      <Link
                        to="/suppliers/$supplierId"
                        params={{ supplierId: String(item.id) }}
                        className="inline-flex min-h-8 items-center font-medium underline-offset-4 hover:underline"
                      >
                        {item.name}
                      </Link>
                      {item.archived ? (
                        <span className="ml-2 text-xs text-muted-foreground">
                          {t("common.archived")}
                        </span>
                      ) : null}
                    </TableCell>
                    <TableCell>
                      {[item.postal_code, item.city].filter(Boolean).join(" ") || "—"}
                    </TableCell>
                    <TableCell>{item.email || "—"}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <p className="py-6 text-muted-foreground">{t("suppliers.none")}</p>
          )}
          <Pagination offset={offset} total={query.data.total} limit={50} onChange={setOffset} />
        </>
      ) : null}
      {creating ? (
        <SupplierDialog
          initial=""
          onClose={() => {
            setCreating(false);
          }}
          onSaved={(supplier) => {
            setCreating(false);
            void navigate({
              to: "/suppliers/$supplierId",
              params: { supplierId: String(supplier.id) },
            });
          }}
        />
      ) : null}
    </>
  );
}
