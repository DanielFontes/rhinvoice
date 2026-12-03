import type { components } from "@/api/client";
import { formatDecimalInput } from "@/lib/format";
import { parseDecimal } from "@/lib/format/parse-decimal";
import type { Locale } from "@/lib/locale";

export type SupplierCost = components["schemas"]["SupplierCostResponse"];
export type CostRequest = components["schemas"]["SupplierCostRequest"];

export function costForm(cost: SupplierCost | null, locale: Locale) {
  const actual = cost?.actual ?? "";
  return {
    supplier_id: cost?.supplier_id ?? null,
    supplier: cost?.supplier ?? "",
    expected: cost ? formatDecimalInput(cost.expected, locale) : "",
    actual: actual === "" ? "" : formatDecimalInput(actual, locale),
    reference: cost?.reference ?? "",
    reconciled: cost?.reconciled ?? false,
    paid: cost?.paid ?? false,
  };
}

export type CostForm = ReturnType<typeof costForm>;

const amount = /^\d{1,10}(\.\d{1,2})?$/;

export function costInput(form: CostForm, currency: CostRequest["currency"], locale: Locale) {
  const expected = parseDecimal(form.expected, locale);
  const actual = parseDecimal(form.actual, locale);
  if (form.supplier_id === null) return { error: "cost.needSupplier" } as const;
  if (
    !expected ||
    !amount.test(expected) ||
    (form.actual.trim() && (!actual || !amount.test(actual)))
  ) {
    return { error: "cost.needAmount" } as const;
  }
  if ((form.reconciled || form.paid) && (actual === null || !form.reference.trim())) {
    return { error: "cost.needInvoice" } as const;
  }
  return { body: { ...form, expected, actual, currency } } as const;
}
