import { useQuery } from "@tanstack/react-query";
import { UserPlusIcon } from "lucide-react";
import { useState } from "react";
import { useI18n } from "@/components/i18n/use-i18n";
import { Autocomplete } from "@/components/ui/autocomplete";
import { useDebouncedValue } from "@/components/use-debounced-value";
import { useErrorMessage } from "@/features/shared/use-error-message";
import { supplierListQuery, type Supplier } from "@/features/suppliers/api";
import { SupplierDialog } from "@/features/suppliers/supplier-dialog";

interface Props {
  readonly name: string;
  readonly onPick: (supplier: Supplier) => void;
  readonly id?: string | undefined;
  readonly "aria-describedby"?: string | undefined;
  readonly "aria-invalid"?: boolean | undefined;
}

export function SupplierPicker({ name, onPick, ...aria }: Props) {
  const { t } = useI18n();
  const message = useErrorMessage();
  const [typed, setTyped] = useState<string | null>(null);
  const [creating, setCreating] = useState<string | null>(null);
  const term = useDebouncedValue(typed?.trim() ?? "", 200);
  const options = useQuery(supplierListQuery(term, false, 0, 20));
  const ready = (typed?.trim() ?? "") === term && options.isSuccess;
  const rows = ready ? options.data.items : [];
  const canCreate =
    ready &&
    term.length > 0 &&
    !rows.some((row) => row.name.toLocaleLowerCase() === term.toLocaleLowerCase());
  function pick(supplier: Supplier) {
    setTyped(null);
    setCreating(null);
    onPick(supplier);
  }
  return (
    <>
      <Autocomplete
        {...aria}
        value={typed ?? name}
        onValueChange={setTyped}
        minLength={0}
        onSelect={pick}
        onBlur={() => {
          setTyped(null);
        }}
        options={rows}
        optionKey={(item) => String(item.id)}
        listLabel={t("nav.suppliers")}
        countLabel={(count) => t("common.results", { count })}
        placeholder={t("suppliers.search")}
        emptyText={
          options.isError
            ? (message(options.error) ?? t("error.generic"))
            : ready
              ? t("suppliers.none")
              : t("app.loading")
        }
        renderOption={(item) => (
          <>
            <span className="font-medium">{item.name}</span>
            <span className="text-xs text-muted-foreground">
              {item.id} {item.city}
            </span>
          </>
        )}
        action={
          canCreate
            ? {
                label: (
                  <>
                    <UserPlusIcon aria-hidden="true" />
                    {t("suppliers.createNamed", { name: term })}
                  </>
                ),
                onSelect: () => {
                  setCreating(term);
                },
              }
            : undefined
        }
      />
      {creating === null ? null : (
        <SupplierDialog
          initial={creating}
          onClose={() => {
            setCreating(null);
          }}
          onSaved={pick}
        />
      )}
    </>
  );
}
