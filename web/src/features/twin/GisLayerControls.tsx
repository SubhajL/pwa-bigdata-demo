import {
  BASEMAP_CATALOG,
  OPERATIONAL_LAYER_CATALOG,
  type BasemapId,
  type LayerVisibility,
  type OperationalLayerCategory,
  type OperationalLayerId,
} from "./gisLayers";

export interface GisLayerControlsProps {
  readonly basemap: BasemapId;
  readonly onBasemapChange: (basemap: BasemapId) => void;
  readonly layerVisibility: LayerVisibility;
  readonly onLayerVisibilityChange: (layerId: OperationalLayerId, visible: boolean) => void;
  readonly sourceFingerprint: string;
  readonly basemapFallbackReason: string | null;
}

const CATEGORIES: readonly OperationalLayerCategory[] = ["Infrastructure", "Context", "Scenario"];

/** Controlled catalog controls; rendering map layers remains the map view's responsibility. */
export function GisLayerControls(props: GisLayerControlsProps): JSX.Element {
  return (
    <section
      aria-label="GIS layer controls"
      className="flex flex-col gap-4 rounded-lg border border-outline-variant bg-surface-container-lowest/95 p-3"
    >
      <BasemapChoices {...props} />
      {props.basemapFallbackReason != null && (
        <p role="status" className="text-dense text-status-warning">
          {props.basemapFallbackReason}
        </p>
      )}
      <Provenance fingerprint={props.sourceFingerprint} />
      <div className="flex flex-col gap-4">
        {CATEGORIES.map((category) => (
          <LayerCategory key={category} category={category} {...props} />
        ))}
      </div>
    </section>
  );
}

function BasemapChoices({ basemap, onBasemapChange }: GisLayerControlsProps): JSX.Element {
  return (
    <fieldset className="flex flex-wrap gap-3">
      <legend className="text-dense font-semibold text-on-surface">Basemap</legend>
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

function Provenance({ fingerprint }: { readonly fingerprint: string }): JSX.Element {
  return (
    <p className="text-dense text-on-surface-variant">
      PIPE RY · REAL · source fingerprint {fingerprint.slice(0, 12)}
    </p>
  );
}

function LayerCategory(
  props: GisLayerControlsProps & { readonly category: OperationalLayerCategory },
): JSX.Element {
  const layers = OPERATIONAL_LAYER_CATALOG.filter((layer) => layer.category === props.category);
  const available = layers.filter((layer) => layer.available);
  const allVisible = available.length > 0 && available.every((layer) => props.layerVisibility[layer.id]);
  const action = allVisible ? "Hide" : "Show";
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="text-dense font-semibold text-on-surface">{props.category}</legend>
      <div className="flex items-center justify-between gap-2">
        {available.length > 0 && (
          <button
            type="button"
            onClick={() =>
              toggleCategory(available, allVisible, props.onLayerVisibilityChange)
            }
            className="rounded-md border border-outline-variant px-2 py-1 text-dense text-on-surface hover:border-primary"
          >
            {action} all {props.category}
          </button>
        )}
      </div>
      {layers.map((layer) => (
        <LayerRow
          key={layer.id}
          layer={layer}
          visibility={props.layerVisibility}
          onChange={props.onLayerVisibilityChange}
        />
      ))}
    </fieldset>
  );
}

function LayerRow({
  layer,
  visibility,
  onChange,
}: {
  readonly layer: (typeof OPERATIONAL_LAYER_CATALOG)[number];
  readonly visibility: LayerVisibility;
  readonly onChange: GisLayerControlsProps["onLayerVisibilityChange"];
}): JSX.Element {
  return (
    <label className="flex items-start gap-2 text-dense text-on-surface">
      <input
        type="checkbox"
        checked={visibility[layer.id]}
        disabled={!layer.available}
        onChange={() => onChange(layer.id, !visibility[layer.id])}
      />
      <span>
        {layer.label}
        <span className="ml-1 rounded border border-outline-variant px-1 text-[10px] font-semibold text-on-surface-variant">
          {layer.provenance}
        </span>
        {!layer.available && (
          <span className="block text-on-surface-variant">{layer.unavailableReason}</span>
        )}
      </span>
    </label>
  );
}

function toggleCategory(
  layers: readonly (typeof OPERATIONAL_LAYER_CATALOG)[number][],
  allVisible: boolean,
  onChange: GisLayerControlsProps["onLayerVisibilityChange"],
): void {
  for (const layer of layers) onChange(layer.id, !allVisible);
}
