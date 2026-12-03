import { useState } from "react";
import { useI18n } from "@/components/i18n/use-i18n";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { FormAlert } from "@/features/shared/form-alert";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { useSaveSupplier, type Supplier, type SupplierInput } from "@/features/suppliers/api";

interface Props {
  readonly initial: string;
  readonly onClose: () => void;
  readonly onSaved: (supplier: Supplier) => void;
}

export function SupplierDialog({ initial, onClose, onSaved }: Props) {
  const { t } = useI18n();
  const save = useSaveSupplier();
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open && !save.isPending) onClose();
      }}
    >
      <DialogContent aria-describedby={undefined} closeLabel={t("common.close")}>
        <DialogHeader>
          <DialogTitle>{t("suppliers.new")}</DialogTitle>
        </DialogHeader>
        <SupplierForm initial={initial} save={save} onCancel={onClose} onSaved={onSaved} />
      </DialogContent>
    </Dialog>
  );
}

export function SupplierForm({
  initial,
  save,
  onSaved,
  onCancel,
}: {
  readonly initial: string | Supplier;
  readonly save: ReturnType<typeof useSaveSupplier>;
  readonly onSaved: (supplier: Supplier) => void;
  readonly onCancel?: () => void;
}) {
  const { t } = useI18n();
  const existing = typeof initial === "string" ? undefined : initial;
  const [draft, setDraft] = useState<SupplierInput>(() =>
    typeof initial === "string"
      ? { name: initial, street: "", postal_code: "", city: "", email: "", archived: false }
      : {
          name: initial.name,
          street: initial.street,
          postal_code: initial.postal_code,
          city: initial.city,
          email: initial.email,
          archived: initial.archived,
        },
  );
  const errorMessage = useErrorMessage();
  return (
    <form
      className="grid gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        event.stopPropagation();
        save.mutate({ ...draft, name: draft.name.trim() }, { onSuccess: onSaved });
      }}
    >
      <fieldset className="grid gap-4 sm:grid-cols-2" disabled={save.isPending}>
        {(
          [
            ["name", "customers.name", 200],
            ["street", "address.street", 150],
            ["postal_code", "address.postalCode", 16],
            ["city", "address.city", 80],
            ["email", "customers.email", 254],
          ] as const
        ).map(([field, label, max]) => (
          <Field
            key={field}
            label={t(label)}
            className={field === "postal_code" || field === "city" ? "" : "sm:col-span-2"}
          >
            <Input
              required={field === "name"}
              type={field === "email" ? "email" : "text"}
              value={draft[field]}
              maxLength={max}
              onChange={(e) => {
                setDraft({ ...draft, [field]: e.target.value });
              }}
            />
          </Field>
        ))}
        {existing ? (
          <label className="flex min-h-9 items-center gap-2">
            <input
              type="checkbox"
              checked={draft.archived}
              onChange={(e) => {
                setDraft({ ...draft, archived: e.target.checked });
              }}
            />
            {t("common.archived")}
          </label>
        ) : null}
      </fieldset>
      <FormAlert message={save.isError ? errorMessage(save.error) : null} />
      <div className="flex justify-end gap-2">
        {onCancel ? (
          <Button type="button" variant="outline" disabled={save.isPending} onClick={onCancel}>
            {t("common.cancel")}
          </Button>
        ) : null}
        <Button type="submit" disabled={save.isPending || !draft.name.trim()}>
          {t("common.save")}
        </Button>
      </div>
    </form>
  );
}
