import { JobStatus } from "../lib/api";

const STAGES = [
  { key: "depth", label: "Depth estimation (Depth Anything V2 / classical fallback)" },
  { key: "segmentation", label: "Segmentation (SAM 3 / classical fallback)" },
  { key: "calibration", label: "Elevation calibration (DEM fusion + confidence)" },
  { key: "mesh", label: "3D terrain mesh generation" },
  { key: "done", label: "Complete" },
];

export default function Processing({ status }: { status: JobStatus }) {
  const currentIdx = STAGES.findIndex((s) => s.key === status.status);
  return (
    <div className="panel">
      <div style={{ fontFamily: "var(--mono)", fontSize: 12.5, color: "var(--text-dim)", marginBottom: 4 }}>
        JOB {status.job_id}
      </div>
      <div className="progress-bar-track">
        <div className="progress-bar-fill" style={{ width: `${status.progress}%` }} />
      </div>
      {STAGES.map((s, i) => {
        let cls = "";
        if (status.status === "error" && i === Math.max(currentIdx, 0)) cls = "error";
        else if (i < currentIdx || status.status === "done") cls = "done";
        else if (i === currentIdx) cls = "active";
        return (
          <div className="progress-stage" key={s.key}>
            <div className={`stage-dot ${cls}`} />
            <span className={`stage-label ${i === currentIdx ? "current" : ""}`}>{s.label}</span>
          </div>
        );
      })}
      {status.status === "error" && (
        <div className="notice" style={{ borderLeftColor: "var(--danger)", marginTop: 12 }}>
          Pipeline error: {status.error}
        </div>
      )}
    </div>
  );
}
