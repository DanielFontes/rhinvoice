import { Link } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { useI18n } from "@/components/i18n/use-i18n";
import { Card, CardTitle, CardHeader, CardDescription } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { FormAlert } from "@/features/shared/form-alert";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { supplierTotalsQuery } from "@/features/suppliers/api";
import { formatMoney } from "@/lib/format";

export function SupplierTotals() {
  const { t, locale } = useI18n();
  const query = useQuery(supplierTotalsQuery);
  const errorMessage = useErrorMessage();
  if (query.isError) return <FormAlert message={errorMessage(query.error)} />;
  if (!query.data?.length) return null;
  return (
    <Card className="mt-6">
      <CardHeader>
        <CardTitle>{t("suppliers.costs")}</CardTitle>
        <CardDescription>{t("suppliers.period")}</CardDescription>
      </CardHeader>
      <Table scrollLabel={t("suppliers.costs")}>
        <TableHeader>
          <TableRow>
            <TableHead>{t("cost.supplier")}</TableHead>
            <TableHead className="text-right">{t("suppliers.jobs")}</TableHead>
            <TableHead className="text-right">{t("suppliers.billed")}</TableHead>
            <TableHead className="text-right">{t("suppliers.pending")}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {query.data.map((row) => (
            <TableRow key={`${String(row.supplier_id)}-${row.currency}`}>
              <TableCell className="font-medium">
                <Link
                  to="/suppliers/$supplierId"
                  params={{ supplierId: String(row.supplier_id) }}
                  className="hover:underline"
                >
                  {row.name}
                </Link>
              </TableCell>
              <TableCell className="text-right tabular-nums">{row.jobs}</TableCell>
              <TableCell className="text-right whitespace-nowrap tabular-nums">
                {formatMoney(row.actual, row.currency, locale)}
              </TableCell>
              <TableCell className="text-right whitespace-nowrap tabular-nums">
                {formatMoney(row.outstanding_estimate, row.currency, locale)}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Card>
  );
}
