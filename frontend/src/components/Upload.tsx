import { useRef, useState } from "react";

interface Props {
  onSubmit: (file: File, dem: File | null) => void;
  busy: boolean;
}

export default function Upload({ onSubmit, busy }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [demFile, setDemFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [drag, setDrag] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const demRef = useRef<HTMLInputElement>(null);

  const handleFile = (f: File) => {
    setFile(f);
    setPreview(URL.createObjectURL(f));
  };

  return (
    <div>
      <div
        className={`dropzone ${drag ? "drag" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault(); setDrag(false);
          const f = e.dataTransfer.files?.[0];
          if (f) handleFile(f);
        }}
      >
        <h2>Drop an aerial or satellite image</h2>
        <p>RGB imagery — cities, villages, terrain, coastline. India-optimized.</p>
        <div className="hint">JPG / PNG / TIFF · optional GeoTIFF DEM for metric calibration</div>
        <input
          ref={inputRef} type="file" accept="image/*,.tif,.tiff" hidden
          onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
        />
      </div>

      {preview && (
        <div className="preview-row" style={{ marginTop: 18 }}>
          <img src={preview} className="preview-img" />
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div>
              <div style={{ fontSize: 12.5, color: "var(--text-dim)", marginBottom: 6 }}>
                Optional: reference DEM (GeoTIFF) for metric elevation
              </div>
              <button className="btn secondary" onClick={() => demRef.current?.click()}>
                {demFile ? demFile.name : "Attach DEM"}
              </button>
              <input
                ref={demRef} type="file" accept=".tif,.tiff" hidden
                onChange={(e) => e.target.files?.[0] && setDemFile(e.target.files[0])}
              />
            </div>
            <button
              className="btn" disabled={busy}
              onClick={() => file && onSubmit(file, demFile)}
            >
              {busy ? "Processing…" : "Run pipeline →"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
