import { useEffect, useRef, useState } from "react";
import Upload from "./components/Upload";
import Processing from "./components/Processing";
import Results from "./components/Results";
import { uploadImage, getStatus, getResults, JobStatus, ResultsOut } from "./lib/api";

export default function App() {
  const [status, setStatus] = useState<JobStatus | null>(null);
  const [results, setResults] = useState<ResultsOut | null>(null);
  const [busy, setBusy] = useState(false);
  const pollRef = useRef<number | null>(null);

  const handleSubmit = async (file: File, dem: File | null) => {
    setBusy(true);
    setResults(null);
    try {
      const { job_id } = await uploadImage(file, dem);
      setStatus({ job_id, status: "queued", progress: 0, error: null });
    } catch (e: any) {
      setStatus({ job_id: "", status: "error", progress: 0, error: e.message });
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!status || status.status === "done" || status.status === "error") return;
    pollRef.current = window.setInterval(async () => {
      try {
        const s = await getStatus(status.job_id);
        setStatus(s);
        if (s.status === "done") {
          const r = await getResults(status.job_id);
          setResults(r);
          setBusy(false);
        } else if (s.status === "error") {
          setBusy(false);
        }
      } catch (e) {
        // transient poll error, keep trying
      }
    }, 900);
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [status?.job_id, status?.status]);

  return (
    <div className="app-shell">
      <div className="topbar">
        <span className="mark">DEPTHWIZARD</span>
        <span className="tag">image → depth → height → terrain → flythrough</span>
      </div>
      <div className="main">
        <Upload onSubmit={handleSubmit} busy={busy} />
        {status && status.status !== "done" && <Processing status={status} />}
        {results && <Results results={results} />}
      </div>
    </div>
  );
}
