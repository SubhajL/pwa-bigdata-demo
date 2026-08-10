import { cn } from "@/lib/utils";

import type { GisManifest, GisScope } from "./types";

export interface GisScopeSwitcherProps {
  readonly manifest: GisManifest;
  readonly scope: GisScope;
  readonly loadingScope: GisScope | null;
  readonly onChange: (scope: GisScope) => void;
}

const SCOPES: ReadonlyArray<{ scope: GisScope; label: string }> = [
  { scope: "map-ta-phut", label: "Map Ta Phut focus" },
  { scope: "full", label: "Rayong overview" },
];

/** Explicit scope selection: the 19-pipe incident focus is first; Rayong is opt-in/lazy. */
export function GisScopeSwitcher({
  manifest,
  scope,
  loadingScope,
  onChange,
}: GisScopeSwitcherProps): JSX.Element {
  return (
    <div
      role="group"
      aria-label="GIS network scope"
      className="flex flex-wrap gap-2"
      data-testid="gis-scope-switcher"
    >
      {SCOPES.map((option) => {
        const selected = option.scope === scope;
        const loading = option.scope === loadingScope;
        const count = manifest.datasets[option.scope]?.feature_count ?? 0;
        const label = `${option.label} · ${count.toLocaleString("en-US")} pipes`;
        return (
          <button
            key={option.scope}
            type="button"
            aria-pressed={selected}
            aria-busy={loading}
            disabled={loading}
            onClick={() => {
              if (!selected || loadingScope != null) onChange(option.scope);
            }}
            className={cn(
              "rounded-md border px-3 py-2 text-dense transition-colors duration-[var(--anim-fast)]",
              selected
                ? "border-primary bg-primary-container text-on-primary-container"
                : "border-outline-variant bg-surface-container-lowest text-on-surface hover:border-primary",
              loading && "cursor-wait opacity-70",
            )}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}
