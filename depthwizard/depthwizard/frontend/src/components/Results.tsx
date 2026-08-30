import { useState } from "react";
import { ResultsOut } from "../lib/api";
import Viewer3D from "./Viewer3D";

const TABS = ["Original", "Depth Map", "Segmentation", "Elevation", "3D", "Analysis"] as const;
type Tab = typeof TABS[number];

function confClass(c: number | null) {
  if (c == null) return "";
  if (c < 0.4) return "conf-low";
  if (c < 0.7) return "conf-mid";
  return "conf-high";
}

export default function Results({ results }: { results: ResultsOut }) {
  const [tab, setTab] = useState<Tab>("Original");

  return (
    <div className="panel">
      <div className={`notice ${results.is_metric ? "metric" : ""}`}>{results.notes}</div>

      <div className="tabs">
        {TABS.map((t) => (
          <div key={t} className={`tab ${tab === t ? "active" : ""}`} onClick={() => setTab(t)}>
            {t}
          </div>
        ))}
      </div>

      {tab === "Original" && (
        <div className="result-img-wrap"><img src={results.image_urls.original} /></div>
      )}
      {tab === "Depth Map" && (
        <div className="result-img-wrap"><img src={results.image_urls.depth} /></div>
      )}
      {tab === "Segmentation" && (
        <div className="result-img-wrap"><img src={results.image_urls.segmentation} /></div>
      )}
      {tab === "Elevation" && (
        <div className="result-img-wrap"><img src={results.image_urls.elevation} /></div>
      )}
      {tab === "3D" && <Viewer3D glbUrl={results.export_urls.mesh_glb} />}

      {tab === "Analysis" && (
        <div>
          <h3 style={{ marginTop: 0, fontSize: 14 }}>Buildings detected ({results.buildings.length})</h3>
          {results.buildings.length === 0 && (
            <p style={{ color: "var(--text-dim)", fontSize: 13 }}>No building masks passed detection thresholds.</p>
          )}
          {results.buildings.map((b) => (
            <div className="building-card" key={b.id}>
              <div>
                <div className="label">Building #{b.id}</div>
                <div className="val">
                  {b.height_m != null ? `${b.height_m.toFixed(1)} m` : "Relative depth only — height unavailable"}
                </div>
              </div>
              <div className={confClass(b.confidence)}>
                Confidence: {b.confidence != null ? `${Math.round(b.confidence * 100)}%` : "—"}
              </div>
            </div>
          ))}

          <h3 style={{ fontSize: 14 }}>Confidence map</h3>
          <div className="result-img-wrap"><img src={results.image_urls.confidence} /></div>

          <h3 style={{ fontSize: 14 }}>Exports</h3>
          <div className="exports-grid">
            <a className="export-link" href={results.export_urls.depth_png} download>Depth PNG</a>
            <a className="export-link" href={results.export_urls.height_geotiff} download>Height GeoTIFF</a>
            <a className="export-link" href={results.export_urls.confidence_png} download>Confidence map</a>
            <a className="export-link" href={results.export_urls.buildings_csv} download>Building-height CSV</a>
            <a className="export-link" href={results.export_urls.segmentation_geojson} download>Segmentation GeoJSON</a>
            <a className="export-link" href={results.export_urls.mesh_glb} download>3D mesh (GLB)</a>
          </div>
        </div>
      )}
    </div>
  );
}
