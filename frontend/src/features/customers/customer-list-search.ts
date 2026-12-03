import { parseListSearch, type ListSearch } from "@/features/shared/list-search";

const CUSTOMER_SORTS = ["number", "name", "city", "created_at"] as const;
export const CUSTOMER_LIST_DEFAULTS = {
  q: "",
  archived: false,
  provisional: false,
  sort: "number",
  dir: "asc",
  page: 1,
} as const;

export interface CustomerListSearch extends ListSearch<(typeof CUSTOMER_SORTS)[number]> {
  readonly provisional: boolean;
}

export function parseCustomerListSearch(raw: Record<string, unknown>): CustomerListSearch {
  return {
    ...parseListSearch(raw, CUSTOMER_SORTS, "number"),
    provisional: raw["provisional"] === true,
  };
}
