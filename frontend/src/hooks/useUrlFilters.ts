import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

/**
 * Keeps list filters in the URL query string, so filtered views survive reloads
 * and can be shared as links (e.g. /assets?status=Available&category=Laptop).
 */
export function useUrlFilters<T extends Record<string, string>>(defaults: T) {
  const [params, setParams] = useSearchParams();

  const filters = useMemo(() => {
    const out = { ...defaults };
    (Object.keys(defaults) as (keyof T)[]).forEach((k) => {
      const v = params.get(k as string);
      if (v !== null) out[k] = v as T[keyof T];
    });
    return out;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  /** Update one or more filters in a single URL change (multiple setSearchParams calls in one tick would clobber each other). */
  const setFilters = useCallback(
    (changes: Partial<Record<keyof T, string>>) => {
      setParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          (Object.keys(changes) as (keyof T)[]).forEach((key) => {
            const value = changes[key] ?? "";
            if (value === "" || value === defaults[key]) next.delete(key as string);
            else next.set(key as string, value);
          });
          if (!("page" in changes)) next.delete("page"); // any filter change resets pagination
          return next;
        },
        { replace: true },
      );
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [setParams],
  );

  const setFilter = useCallback(
    (key: keyof T, value: string) => setFilters({ [key]: value } as Partial<Record<keyof T, string>>),
    [setFilters],
  );

  const reset = useCallback(() => setParams({}, { replace: true }), [setParams]);
  const active = (Object.keys(defaults) as (keyof T)[]).filter((k) => k !== "page" && filters[k] !== defaults[k]).length;

  return { filters, setFilter, setFilters, reset, activeCount: active };
}

export function useDebounced<T>(value: T, delay = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(id);
  }, [value, delay]);
  return debounced;
}
