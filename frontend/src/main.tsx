import { createRoot } from "react-dom/client";
import { lazy, Suspense, useEffect, useState } from "react";
import {
  BrowserRouter,
  useSearchParams,
  NavLink,
  Routes,
  Route,
} from "react-router-dom";
import {
  ScanFace,
  ChartNoAxesCombined,
  History,
  ShieldCheck,
  ImagePlus,
  ScanLine,
  ArrowRight,
  LockKeyhole,
  Download,
  RotateCcw,
  ExternalLink,
  CheckCircle2,
  CircleX,
} from "lucide-react";
import { base, names, request, useData, type RecordRow } from "./api";
import "./style.css";
import "./designs.css";
const Benchmark = lazy(() => import("./Benchmark"));
function Upload({
  title,
  file,
  set,
  busy,
}: {
  title: string;
  file?: File;
  set: (f: File) => void;
  busy: boolean;
}) {
  const [url, preview] = useState("");
  useEffect(() => {
    if (!file) {
      preview("");
      return;
    }
    const src = URL.createObjectURL(file);
    preview(src);
    return () => URL.revokeObjectURL(src);
  }, [file]);
  return (
    <div>
      <h3>{title}</h3>
      <label
        className="drop"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (!busy && e.dataTransfer.files[0]) set(e.dataTransfer.files[0]);
        }}
      >
        <input
          disabled={busy}
          type="file"
          aria-label={title}
          accept="image/png,image/jpeg"
          onChange={(e) => {
            if (e.target.files?.[0]) set(e.target.files[0]);
            e.target.value = "";
          }}
        />
        {url ? (
          <>
            <img src={url} alt={title + " preview"} />
            <b>Replace photo</b>
          </>
        ) : (
          <>
            <span className="icon">
              <ImagePlus size={25} />
            </span>
            <b>Choose photo</b>
            <small>or drag and drop here</small>
          </>
        )}
      </label>
    </div>
  );
}
function Verify() {
  const { data, error } = useData<{ available: string[]; threshold: number }>(
    "/models",
  );
  const [files, set] = useState<File[]>([]),
    [choice, choose] = useState(""),
    [busy, wait] = useState(false),
    [failure, fail] = useState(""),
    [row, result] = useState<RecordRow>();
  const model = choice || data?.available[0] || "";
  function clear() {
    fail("");
    result(undefined);
  }
  async function submit() {
    clear();
    wait(true);
    const body = new FormData();
    body.append("reference", files[0]);
    body.append("comparison", files[1]);
    body.append("model", model);
    try {
      result(await request<RecordRow>("/verify", body));
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const Status = row
    ? row.decision === "VERIFIED"
      ? CheckCircle2
      : CircleX
    : ScanFace;
  return (
    <>
      <h1>Identity verification</h1>
      <p>Compare two authorized portraits using facial similarity.</p>
      <div className="workspace">
        <section>
          <div className="flex justify-between items-center">
            <h2>Photo comparison</h2>
            <button
              className="reset"
              disabled={busy || (!files[0] && !files[1] && !failure)}
              onClick={() => {
                clear();
                set([]);
              }}
            >
              <RotateCcw size={14} />
              Reset
            </button>
          </div>
          <div className="photos">
            {["Reference photo", "Comparison photo"].map((title, i) => (
              <Upload
                key={title}
                title={title}
                busy={busy}
                file={files[i]}
                set={(file) => {
                  clear();
                  const next = files.slice();
                  if (
                    !["image/png", "image/jpeg"].includes(file.type) ||
                    file.size > 5242880
                  ) {
                    delete next[i];
                    fail("Choose a JPEG or PNG up to 5 MiB.");
                  } else next[i] = file;
                  set(next);
                }}
              />
            ))}
          </div>
          <small>JPG or PNG · Up to 5 MiB each · One face per photo</small>
          <hr />
          <label>
            Inference model
            <select
              disabled={busy || !model}
              value={model}
              onChange={(e) => {
                clear();
                choose(e.target.value);
              }}
            >
              {!model && (
                <option>
                  {data ? "No models installed" : "Loading models…"}
                </option>
              )}
              {data?.available.map((m) => (
                <option key={m} value={m}>
                  {names[m]}
                </option>
              ))}
            </select>
          </label>
          {(failure || error) && <div role="alert">{failure || error}</div>}
          <button
            className="primary"
            disabled={busy || !files[0] || !files[1] || !model}
            onClick={submit}
          >
            {busy ? "Comparing photos…" : "Verify identity"}
            <ArrowRight size={18} />
          </button>
        </section>
        <section className="output" aria-live="polite">
          <h2>Verification result</h2>
          <div className={"radar " + row?.decision}>
            <Status size={55} strokeWidth={1.4} />
          </div>
          <h2 className="text-center">
            {busy ? "Running inference…" : row?.decision || "Awaiting photos"}
          </h2>
          <dl>
            {[
              ["Cosine similarity", row?.similarity_score.toFixed(4)],
              ["Decision threshold", data?.threshold.toFixed(3)],
              [
                "Inference latency",
                row && row.inference_latency_ms.toFixed(1) + " ms",
              ],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v || "—"}</dd>
              </div>
            ))}
          </dl>
          <small>
            Cosine similarity ranges from −1 to 1. It does not measure the
            probability of identity.
          </small>
        </section>
      </div>
      <footer>
        <LockKeyhole size={17} />
        Photos and embeddings stay in memory. Only verification metadata is
        saved. Never upload identity documents.
      </footer>
    </>
  );
}
function Logs() {
  const [page, go] = useState(1),
    [model, filter] = useState(""),
    [decision, decide] = useState("");
  const params = new URLSearchParams({ page: String(page) });
  if (model) params.set("model", model);
  if (decision) params.set("decision", decision);
  const { data, error } = useData<{ total: number; items: RecordRow[] }>(
    "/history?" + params,
  );
  return (
    <>
      <h1>Verification history</h1>
      <p>Completed comparisons from the workspace and research runs.</p>
      <section>
        <div className="flex flex-wrap gap-3 items-center">
          <select
            aria-label="Filter model"
            value={model}
            onChange={(e) => {
              filter(e.target.value);
              go(1);
            }}
          >
            <option value="">All models</option>
            {Object.keys(names).map((m) => (
              <option key={m} value={m}>
                {names[m]}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter decision"
            value={decision}
            onChange={(e) => {
              decide(e.target.value);
              go(1);
            }}
          >
            <option value="">All decisions</option>
            <option>VERIFIED</option>
            <option>REJECTED</option>
          </select>
          <a className="download" href={base + "/export/excel"}>
            <Download size={16} />
            Export all to Excel
          </a>
        </div>
        {!data ? (
          <p>{error || "Loading…"}</p>
        ) : !data.total ? (
          <p>No matching records.</p>
        ) : (
          <>
            <div className="overflow-auto">
              <table>
                <thead>
                  <tr>
                    {[
                      "Time",
                      "Source",
                      "Model",
                      "Similarity",
                      "Decision",
                      "Latency",
                    ].map((h) => (
                      <th key={h}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((r) => (
                    <tr key={r.verification_id}>
                      <td>{new Date(r.timestamp).toLocaleString()}</td>
                      <td>{r.experiment_id ? "Experiment" : "Upload"}</td>
                      <td>{names[r.model]}</td>
                      <td>{r.similarity_score.toFixed(4)}</td>
                      <td className={r.decision}>{r.decision}</td>
                      <td>{r.inference_latency_ms.toFixed(1)} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center gap-4">
              <button disabled={page === 1} onClick={() => go(page - 1)}>
                Previous
              </button>{" "}
              Page {page} of {Math.ceil(data.total / 10)}
              <button
                disabled={page * 10 >= data.total}
                onClick={() => go(page + 1)}
              >
                Next
              </button>
            </div>
          </>
        )}
      </section>
    </>
  );
}
function App() {
  const { data, error } = useData("/health");
  const [params] = useSearchParams();
  const design = params.get("design");
  const preview =
    design === "cassette" || design === "flat" || design === "craft";
  const search = preview ? "?design=" + design : "";
  const status = error ? "API offline" : data ? "API online" : "Connecting…";
  const nav = (
    <nav aria-label="Main">
      <NavLink end to={"/" + search}>
        <ScanLine />
        Verification
      </NavLink>
      <NavLink to={"/benchmark" + search}>
        <ChartNoAxesCombined />
        Benchmark
      </NavLink>
      <NavLink to={"/history" + search}>
        <History />
        History
      </NavLink>
    </nav>
  );
  const content = (
    <main>
      <Suspense fallback="Loading…">
        <Routes>
          <Route path="/" element={<Verify />} />
          <Route path="/benchmark" element={<Benchmark />} />
          <Route path="/history" element={<Logs />} />
        </Routes>
      </Suspense>
    </main>
  );
  if (preview)
    return (
      <div className={"preview " + design}>
        <header>
          <div className="mast">
            <div className="wordmark">Kyra</div>
            {nav}
            <div className="services">
              <div
                role="status"
                className={error ? "offline" : data ? "online" : ""}
              >
                {status}
              </div>
              <a href={base + "/docs"}>
                API docs <ExternalLink size={14} />
              </a>
            </div>
          </div>
        </header>
        {content}
      </div>
    );
  return (
    <div className="layout">
      <aside>
        <div className="brand">
          <ShieldCheck size={32} />
          Kyra
        </div>
        {nav}
        <a className="docs" href={base + "/docs"}>
          API documentation <ExternalLink size={15} />
        </a>
      </aside>
      <div className="min-w-0">
        <header>
          Research workspace{" "}
          <span>
            {data ? "●  " : ""}
            {status}
          </span>
        </header>
        {content}
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
