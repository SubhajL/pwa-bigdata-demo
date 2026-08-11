import { BASEMAP_CATALOG, type BasemapId } from "./gisLayers";

export interface GisLayerControlsProps {
  readonly basemap: BasemapId;
  readonly onBasemapChange: (basemap: BasemapId) => void;
  readonly basemapFallbackReason: string | null;
}

/** Compact basemap-only selector. Operational overlays stay visible as map context. */
export function GisLayerControls(props: GisLayerControlsProps): JSX.Element {
  return (
    <section
      aria-label="GIS basemap controls"
      className="inline-flex max-w-full flex-wrap items-center gap-2 rounded-lg border border-outline-variant bg-surface-container-lowest/95 px-3 py-2"
    >
      <BasemapChoices {...props} />
      {props.basemapFallbackReason != null && (
        <p role="status" className="basis-full text-dense text-status-warning">
          {props.basemapFallbackReason}
        </p>
      )}
    </section>
  );
}

function BasemapChoices({ basemap, onBasemapChange }: GisLayerControlsProps): JSX.Element {
  return (
    <fieldset
      role="radiogroup"
      aria-label="Basemap"
      data-layout="horizontal"
      className="flex flex-wrap items-center gap-3"
    >
      <legend className="sr-only">Basemap</legend>
      {BASEMAP_CATALOG.map((entry) => (
        <label key={entry.id} className="flex items-center gap-1 text-dense text-on-surface">
          <input
            type="radio"
            name="gis-basemap"
            checked={basemap === entry.id}
            onChange={() => onBasemapChange(entry.id)}
          />
          {entry.label}
        </label>
      ))}
    </fieldset>
  );
}

export function GisBasemapAttribution({ basemap }: { readonly basemap: BasemapId }): JSX.Element | null {
  const selected = BASEMAP_CATALOG.find(({ id }) => id === basemap);
  if (selected == null || selected.attributions.length === 0) return null;
  return (
    <p data-testid="gis-basemap-attribution" className="text-[11px] text-on-surface-variant">
      {selected.attributions.map((attribution, index) => (
        <span key={attribution.href}>
          {index > 0 && " · "}
          <a
            href={attribution.href}
            target="_blank"
            rel="noreferrer"
            className="underline"
          >
            {attribution.label}
          </a>
        </span>
      ))}
    </p>
  );
}
