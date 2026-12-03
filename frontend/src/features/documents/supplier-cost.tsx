import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";

import { api, CLIENT_HEADER, unwrap } from "@/api/client";
import { useI18n } from "@/components/i18n/use-i18n";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { documentKeys } from "@/features/documents/api";
import {
  costForm,
  costInput,
  type CostForm,
  type CostRequest,
  type SupplierCost,
} from "@/features/documents/supplier-cost-model";
import { demoQuery } from "@/features/shared/demo-api";
import { FileLink } from "@/features/shared/file-link";
import { FormAlert } from "@/features/shared/form-alert";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { toApiError } from "@/lib/api-error";
import { SupplierPicker } from "@/features/suppliers/supplier-picker";
import { parseDecimal } from "@/lib/format/parse-decimal";
import { formatDecimalInput, formatMoney } from "@/lib/format";

export function EstimateFields({
  value,
  change,
  currency,
}: {
  readonly value: CostForm;
  readonly change: (value: CostForm) => void;
  readonly currency: CostRequest["currency"];
}) {
  const { t } = useI18n();
  return (
    <>
      <Field label={t("cost.supplier")}>
        <SupplierPicker
          name={value.supplier}
          onPick={(supplier) => {
            change({ ...value, supplier: supplier.name, supplier_id: supplier.id });
          }}
        />
      </Field>
      <Field label={t("cost.expected", { currency })}>
        <Input
          inputMode="decimal"
          value={value.expected}
          onChange={(e) => {
            change({ ...value, expected: e.target.value });
          }}
        />
      </Field>
    </>
  );
}

const path = "/api/documents/{document_id}/supplier-cost";

export function SupplierCostCard({
  id,
  currency,
}: {
  readonly id: string;
  readonly currency: CostRequest["currency"];
}) {
  const { t, locale } = useI18n();
  const [open, setOpen] = useState(false);
  const errorMessage = useErrorMessage();
  const query = useQuery({
    queryKey: ["supplier-cost", id],
    queryFn: () => unwrap(api.GET(path, { params: { path: { document_id: id } } })),
  });
  const cost = query.data;
  return (
    <Card className="print:hidden">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-semibold">{t("cost.title")}</h2>
        <Button
          type="button"
          variant="outline"
          disabled={cost === undefined}
          onClick={() => {
            setOpen(true);
          }}
        >
          {t(cost ? "common.edit" : "cost.add")}
        </Button>
      </div>
      <FormAlert message={query.isError ? errorMessage(query.error) : null} />
      {cost ? (
        <div className="grid gap-1 text-sm">
          <span>
            {cost.supplier} {cost.reference}
          </span>
          <span>
            {t("cost.estimateLine", { amount: formatMoney(cost.expected, cost.currency, locale) })}
          </span>
          {cost.actual === null ? (
            <span>{t("cost.awaiting")}</span>
          ) : (
            <span>
              {t("cost.actualLine", { amount: formatMoney(cost.actual, cost.currency, locale) })}
            </span>
          )}
          {cost.variance === null ? null : (
            <span>
              {t("cost.variance", { amount: formatMoney(cost.variance, cost.currency, locale) })}
            </span>
          )}
          {cost.actual !== null ? (
            <span>
              {t(cost.reconciled ? "cost.reconciled" : "cost.unchecked")} ·{" "}
              {t(cost.paid ? "cost.paid" : "cost.unpaid")}
            </span>
          ) : null}
        </div>
      ) : null}
      {cost ? <Receipt id={id} name={cost.file_name} /> : null}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent closeLabel={t("common.close")}>
          <DialogHeader>
            <DialogTitle>{t("cost.title")}</DialogTitle>
            <DialogDescription>{t("cost.private")}</DialogDescription>
          </DialogHeader>
          <CostEditor
            id={id}
            initial={cost ?? null}
            currency={cost?.currency ?? currency}
            close={() => {
              setOpen(false);
            }}
          />
        </DialogContent>
      </Dialog>
    </Card>
  );
}

function CostEditor({
  id,
  initial,
  currency,
  close,
}: {
  readonly id: string;
  readonly initial: SupplierCost | null;
  readonly currency: CostRequest["currency"];
  readonly close: () => void;
}) {
  const { t, locale } = useI18n();
  const client = useQueryClient();
  const errorMessage = useErrorMessage();
  const [value, change] = useState(() => costForm(initial, locale));
  const [error, setError] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: (body: CostRequest | null) => {
      const params = { path: { document_id: id } };
      return body === null
        ? unwrap(api.DELETE(path, { params }))
        : unwrap(api.PUT(path, { params, body }));
    },
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: ["supplier-cost", id] }),
        client.invalidateQueries({ queryKey: documentKeys.detail(id) }),
        client.invalidateQueries({ queryKey: documentKeys.lists }),
        client.invalidateQueries({ queryKey: documentKeys.dashboard }),
        client.invalidateQueries({ queryKey: ["suppliers", "totals"] }),
      ]);
      close();
      toast.success(t("common.saved"));
    },
  });
  return (
    <form
      className="grid gap-4"
      onSubmit={(e) => {
        e.preventDefault();
        const result = costInput(value, currency, locale);
        if (result.error) {
          setError(t(result.error));
          return;
        }
        setError(null);
        save.mutate(result.body);
      }}
    >
      <fieldset disabled={save.isPending} className="grid gap-4 sm:grid-cols-2">
        <EstimateFields value={value} change={change} currency={currency} />
        <Field label={t("cost.reference")}>
          <Input
            value={value.reference}
            maxLength={100}
            onChange={(e) => {
              change({ ...value, reference: e.target.value });
            }}
          />
        </Field>
        <Field label={t("cost.actual", { currency })}>
          <Input
            inputMode="decimal"
            value={value.actual}
            onChange={(e) => {
              change({ ...value, actual: e.target.value });
            }}
          />
        </Field>
        {(["reconciled", "paid"] as const).map((k) => (
          <label key={k} className="flex min-h-9 items-center gap-2">
            <input
              type="checkbox"
              checked={value[k]}
              onChange={(e) => {
                change({ ...value, [k]: e.target.checked });
              }}
            />
            {t(`cost.${k}`)}
          </label>
        ))}
      </fieldset>
      <FormAlert message={error ?? (save.isError ? errorMessage(save.error) : null)} />
      <div className="flex flex-wrap justify-end gap-2">
        {initial ? (
          <Button
            type="button"
            variant="ghost"
            disabled={save.isPending}
            onClick={() => {
              if (window.confirm(t("cost.deleteConfirm"))) save.mutate(null);
            }}
          >
            {t("common.delete")}
          </Button>
        ) : null}
        <Button type="button" variant="outline" onClick={close}>
          {t("common.cancel")}
        </Button>
        <Button type="submit" disabled={save.isPending}>
          {t("common.save")}
        </Button>
      </div>
    </form>
  );
}

function Receipt({ id, name }: { readonly id: string; readonly name: string | null }) {
  const { t } = useI18n();
  const client = useQueryClient();
  const errorMessage = useErrorMessage();
  const demo = useQuery(demoQuery).data?.enabled;
  const url = `/api/documents/${encodeURIComponent(id)}/supplier-cost/files`;
  const upload = useMutation({
    mutationFn: async (file: File) => {
      const body = new FormData();
      body.append("file", file);
      const result = await fetch(url, {
        method: "PUT",
        body,
        credentials: "same-origin",
        headers: { [CLIENT_HEADER]: "web" },
      });
      if (!result.ok) throw toApiError(result.status, await result.json().catch(() => undefined));
    },
    onSuccess: () =>
      Promise.all([
        client.invalidateQueries({ queryKey: ["supplier-cost", id] }),
        client.invalidateQueries({ queryKey: documentKeys.detail(id) }),
        client.invalidateQueries({ queryKey: documentKeys.dashboard }),
      ]),
  });
  return (
    <div className="grid gap-2 text-sm">
      {name ? (
        <FileLink href={url} className="text-primary underline">
          {name}
        </FileLink>
      ) : null}
      {demo === false ? (
        <Field label={t(name ? "cost.replaceReceipt" : "cost.receipt")}>
          <Input
            type="file"
            accept=".pdf,.xml"
            disabled={upload.isPending}
            onChange={(e) => {
              const file = e.currentTarget.files?.[0];
              e.currentTarget.value = "";
              if (file) upload.mutate(file);
            }}
          />
        </Field>
      ) : null}
      <FormAlert message={upload.isError ? errorMessage(upload.error) : null} />
    </div>
  );
}

export function SupplierPaymentDialog({
  cost,
  busy,
  close,
  onPay,
}: {
  readonly cost: SupplierCost;
  readonly busy: boolean;
  readonly close: () => void;
  readonly onPay: (actual: string, reference: string) => void;
}) {
  const { t, locale } = useI18n();
  const [amount, setAmount] = useState(
    cost.actual === null ? "" : formatDecimalInput(cost.actual, locale),
  );
  const [reference, setReference] = useState(cost.reference);
  const actual = parseDecimal(amount, locale);
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open && !busy) close();
      }}
    >
      <DialogContent closeLabel={t("common.close")}>
        <DialogHeader>
          <DialogTitle>{t("cost.markPaid")}</DialogTitle>
          <DialogDescription>
            {cost.supplier} ·{" "}
            {t("cost.estimateLine", { amount: formatMoney(cost.expected, cost.currency, locale) })}
          </DialogDescription>
        </DialogHeader>
        <form
          className="grid gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            if (actual && reference.trim()) onPay(actual, reference.trim());
          }}
        >
          <Field label={t("cost.reference")}>
            <Input
              required
              maxLength={100}
              value={reference}
              readOnly={Boolean(cost.reference)}
              onChange={(e) => setReference(e.target.value)}
            />
          </Field>
          <Field label={t("cost.actual", { currency: cost.currency })}>
            <Input
              required
              inputMode="decimal"
              value={amount}
              readOnly={cost.actual !== null}
              onChange={(e) => setAmount(e.target.value)}
            />
          </Field>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" disabled={busy} onClick={close}>
              {t("common.cancel")}
            </Button>
            <Button
              type="submit"
              disabled={
                busy || !actual || !/^\d{1,10}(\.\d{1,2})?$/.test(actual) || !reference.trim()
              }
            >
              {t("cost.markPaid")}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
