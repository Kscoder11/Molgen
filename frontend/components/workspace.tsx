"use client";
import Link from "next/link";
import {
  useCallback,
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  Activity,
  Atom,
  Boxes,
  Box,
  ChevronRight,
  CircleDot,
  ClipboardList,
  Database,
  Dna,
  FlaskConical,
  Folder,
  Layers3,
  LayoutDashboard,
  ListOrdered,
  Menu,
  Microscope,
  Network,
  Orbit,
  Plus,
  ScanLine,
  Settings,
  SlidersHorizontal,
  Workflow,
} from "lucide-react";
import Structure from "./viewer";
import Diagnostics from "./diagnostics";
import { Button } from "./ui/button";
const api = "/api/v1";
const nav = [
  ["overview", "Overview", LayoutDashboard],
  ["projects", "Research Projects", Folder],
  ["molgen", "MolGen Forge", Atom],
  ["dockforge", "DockForge", ScanLine],
  ["rankforge", "RankForge", ListOrdered],
  ["policyforge", "PolicyForge", Workflow],
  ["optiforge", "OptiForge", SlidersHorizontal],
  ["mdforge", "MDForge", Orbit],
  ["netforge", "NetForge", Network],
  ["doe", "DOE Forge", ClipboardList],
  ["formulation", "Formulation Forge", FlaskConical],
  ["settings", "Settings", Settings],
] as const;
type Project = { id: number; name: string };
type Protein = Project & {
  sha256: string;
  format: string;
  summary: {
    chains: Record<string, string[]>;
    atoms: number;
    residues: number;
  };
};
type Pocket = {
  id: number;
  protein_id: number;
  method: string;
  residues: string[];
  center: number[];
};
type Mol = Project & {
  smiles: string;
  pocket_id: number;
  properties: Record<string, number>;
  provenance: { source: string };
};
type Job = {
  id: number;
  created: string;
  kind: string;
  status: string;
  log: string;
  result: Record<string, unknown>;
};
type Dock = {
  id: number;
  molecule_id: number;
  score: number;
  validation: { passed: boolean | null; contacts?: number };
};
type Rank = {
  id: number;
  molecule_id: number;
  score: number | null;
  components: { missing: string[] };
};
type Experiment = Project & { config: Record<string, unknown>; status: string };
type Snapshot = {
  projects: Project[];
  proteins: Protein[];
  pockets: Pocket[];
  molecules: Mol[];
  jobs: Job[];
  docks: Dock[];
  rankings: Rank[];
  experiments: Experiment[];
  engines: Record<string, string>;
  counts: { generated: number; validated: number; docking: number };
  checkpoint: string | null;
};
function Panel({
  title,
  icon,
  children,
}: {
  title: string;
  icon?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panelhead">
        <h2>
          {icon}
          {title}
        </h2>
      </div>
      {children}
    </section>
  );
}
function Badge({ value }: { value: string }) {
  return (
    <span
      className={
        "pill " +
        (["available", "completed", "ready"].includes(value) ? "" : "wait")
      }
    >
      {value}
    </span>
  );
}
function Field({ name, children }: { name: string; children: ReactNode }) {
  return (
    <label>
      {name}
      {children}
    </label>
  );
}
function Table({ heads, rows }: { heads: string[]; rows: ReactNode[][] }) {
  return rows.length ? (
    <div className="tablebox">
      <table>
        <thead>
          <tr>
            {heads.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <p className="pad muted">No records yet.</p>
  );
}
export default function Workspace({ page }: { page: string }) {
  const [data, setData] = useState<Snapshot | null>(null),
    [project, setProject] = useState(0),
    [pid, setPid] = useState(0),
    [kid, setKid] = useState(0),
    [mid, setMid] = useState(0),
    [chain, setChain] = useState(""),
    [error, setError] = useState(""),
    [network, setNetwork] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false),
    [open, setOpen] = useState(false);
  useEffect(() => {
    const saved = Number(sessionStorage.getItem("molgen.project"));
    if (saved > 0) setProject(saved);
  }, []);
  useEffect(() => {
    if (project) sessionStorage.setItem("molgen.project", String(project));
  }, [project]);
  const refresh = useCallback(
    async (signal?: AbortSignal) => {
      const r = await fetch(api + "/workspace?project_id=" + project, {
        cache: "no-store",
        signal,
      });
      if (!r.ok) throw Error("API returned " + r.status);
      const d: Snapshot = await r.json();
      if (signal?.aborted) return;
      setData(d);
      setNetwork("");
    },
    [project],
  );
  useEffect(() => {
    const ac = new AbortController();
    const get = () =>
      refresh(ac.signal).catch((e) => {
        if (!ac.signal.aborted) setNetwork(String(e));
      });
    get();
    const t = setInterval(get, 5000);
    return () => {
      ac.abort();
      clearInterval(t);
    };
  }, [refresh]);
  const proj =
      data?.projects.find((x) => x.id === project) || data?.projects[0],
    protein = data?.proteins.find((x) => x.id === pid) || data?.proteins[0],
    pockets = data?.pockets.filter((p) => p.protein_id === protein?.id) || [],
    pocket = pockets.find((x) => x.id === kid) || pockets[0],
    mol = data?.molecules.find((x) => x.id === mid) || data?.molecules[0],
    dock = data?.docks.find((d) => d.molecule_id === mol?.id),
    molPocket = data?.pockets.find((x) => x.id === mol?.pocket_id),
    dockProtein = data?.proteins.find((x) => x.id === molPocket?.protein_id);
  const diagnostic = data?.jobs.find(
    (j) => j.kind === "optimizer diagnostic" && j.status === "completed",
  );
  const current = nav.find((n) => n[0] === page);
  async function post(path: string, payload: unknown) {
    if (busy) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const form = payload instanceof FormData;
      const r = await fetch(api + path, {
        method: "POST",
        headers: form ? {} : { "Content-Type": "application/json" },
        body: form ? payload : JSON.stringify(payload),
      });
      const result = await r.json();
      if (!r.ok)
        throw Error(
          typeof result.detail === "string"
            ? result.detail
            : JSON.stringify(result.detail),
        );
      setMessage(
        result.status === "queued"
          ? "Job #" +
              result.id +
              " queued. Follow its status in Recent activity."
          : "Saved to workspace.",
      );
      if (path === "/projects" || path === "/demo") setProject(result.id);
      if (path === "/proteins/upload") setPid(result.id);
      if (path === "/pockets/manual") setKid(result.id);
      await refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  function form(fn: (v: FormData) => void) {
    return (e: FormEvent<HTMLFormElement>) => {
      e.preventDefault();
      fn(new FormData(e.currentTarget));
    };
  }
  const submit = (label: string, disabled = false) => (
    <Button disabled={busy || disabled}>{label}</Button>
  );
  const protSelect = (
    <Field name="Structure">
      <select
        value={protein?.id || ""}
        onChange={(e) => {
          setPid(+e.target.value);
          setChain("");
          setKid(0);
        }}
      >
        {data?.proteins.map((x) => (
          <option key={x.id} value={x.id}>
            {x.name}
          </option>
        ))}
      </select>
    </Field>
  );
  const pkSelect = (
    <Field name="Binding pocket">
      <select
        value={pocket?.id || ""}
        onChange={(e) => setKid(+e.target.value)}
      >
        {pockets.map((x) => (
          <option key={x.id} value={x.id}>
            #{x.id} · {x.method} · {x.residues.length} residues
          </option>
        ))}
      </select>
    </Field>
  );
  const molSelect = (
    <Field name="Candidate">
      <select value={mol?.id || ""} onChange={(e) => setMid(+e.target.value)}>
        {data?.molecules.map((x) => (
          <option key={x.id} value={x.id}>
            {x.name} · #{x.id}
          </option>
        ))}
      </select>
    </Field>
  );
  const scene = (p?: Protein, selection?: Pocket, pose?: string) => (
    <>
      <Structure
        url={p ? api + "/proteins/" + p.id + "/structure" : api + "/reference"}
        format={p?.format || "pdb"}
        center={selection?.center}
        residues={selection?.residues}
        pose={pose}
      />
      <div className="scene-foot">
        <span>{p ? p.name : "1HEW · Hen egg-white lysozyme"}</span>
        <span>
          {p ? p.summary.residues + " residues" : "RCSB PDB · 1.75 Å"}
        </span>
      </div>
      {selection && (
        <details className="pocket-detail">
          <summary>
            Inspect {selection.method} pocket · {selection.residues.length}{" "}
            residues
          </summary>
          <p>
            Center (Å) {selection.center.map((n) => n.toFixed(2)).join(", ")}
          </p>
          <code>{selection.residues.join(" · ")}</code>
        </details>
      )}
    </>
  );
  const history = (
    <Panel title="Recent activity" icon={<Activity />}>
      <Table
        heads={["Job", "Workflow", "State", "Result / log"]}
        rows={(data?.jobs || []).slice(0, 30).map((j) => [
          "#" + j.id,
          j.kind,
          <Badge value={j.status} />,
          <details>
            <summary>{j.created.slice(0, 19).replace("T", " ")} UTC</summary>
            <pre>{j.log + "\n" + JSON.stringify(j.result, null, 2)}</pre>
            {["running", "queued"].includes(j.status) && (
              <Button onClick={() => post("/jobs/" + j.id + "/cancel", {})}>
                Cancel job
              </Button>
            )}
          </details>,
        ])}
      />
    </Panel>
  );
  return (
    <div className="layout">
      <aside>
        <button
          className="menu"
          aria-label="Toggle navigation"
          onClick={() => setOpen(!open)}
        >
          <Menu />
        </button>
        <Link href="/" className="brand">
          <Dna />
          <span>
            MolGen<small>INTELLIGENCE</small>
          </span>
        </Link>
        <div className={"sidebarlinks " + (open ? "open" : "")}>
          {nav.map(([slug, label, Icon], i) => (
            <div key={slug} className={i === 11 ? "bottom" : ""}>
              {[0, 2, 6].includes(i) && (
                <div className="section-label">
                  {i === 0
                    ? "Workspace"
                    : i === 2
                      ? "Research engines"
                      : "In development"}
                </div>
              )}
              <Link
                className={
                  "nav " +
                  (slug === page ? "active " : "") +
                  (i >= 6 && i < 11 ? "future" : "")
                }
                href={slug === "overview" ? "/" : "/" + slug}
              >
                <Icon />
                {label}
              </Link>
            </div>
          ))}
        </div>
      </aside>
      <main>
        <div className="top">
          <span>
            <Layers3 size={15} /> Workspace <ChevronRight size={12} />
            {current?.[1] || "Unknown page"}
          </span>
          <span>
            <i className={"dot " + (data && !network ? "" : "off")} />
            {network ? "API offline" : data ? "Connected" : "Connecting"}
          </span>
        </div>
        <article>
          <header>
            <div>
              <div className="eyebrow">Research workspace</div>
              <h1>
                {page === "overview"
                  ? "Workspace overview"
                  : current?.[1] || "Page unavailable"}
              </h1>
            </div>
            {page === "overview" ? (
              <Button asChild>
                <Link href="/projects">
                  <Plus /> Research project
                </Link>
              </Button>
            ) : data?.projects.length ? (
              <select
                aria-label="Active project"
                style={{ width: "auto", maxWidth: 250 }}
                value={proj?.id}
                onChange={(e) => {
                  setProject(+e.target.value);
                  setPid(0);
                  setKid(0);
                  setMid(0);
                }}
              >
                {data.projects.map((p) => (
                  <option value={p.id} key={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            ) : null}
          </header>
          {network && (
            <p role="alert" className="error">
              Workspace connection failed. {network}
            </p>
          )}
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          {message && (
            <p role="status" className="notice">
              {message}
            </p>
          )}
          {page === "overview" && (
            <>
              <div className="metrics">
                {[
                  ["Research projects", data?.projects.length, Folder],
                  ["Generated molecules", data?.counts.generated, Atom],
                  ["Docking jobs", data?.counts.docking, ScanLine],
                  ["Validated candidates", data?.counts.validated, CircleDot],
                ].map(([label, value, Icon]) => {
                  const I = Icon as typeof Atom;
                  return (
                    <div className="metric" key={String(label)}>
                      <I className="icon" size={18} />
                      <span>{String(label)}</span>
                      <b>{value === undefined ? "—" : String(value)}</b>
                    </div>
                  );
                })}
              </div>
              <div className="duo">
                <Panel title="Structure explorer" icon={<Box />}>
                  {scene(protein, pocket)}
                </Panel>
                <Panel title="Pipeline status" icon={<Workflow />}>
                  <div className="pad">
                    {Object.entries(data?.engines || {}).map(([k, v]) => (
                      <div className="row" key={k}>
                        <span>{k}</span>
                        <Badge value={v} />
                      </div>
                    ))}
                    <div className="row">
                      <span>Training experiments</span>
                      <code>{data?.experiments.length ?? "—"}</code>
                    </div>
                    <div className="row">
                      <span>Policy checkpoint</span>
                      <code>{data?.checkpoint || "Unassigned"}</code>
                    </div>
                  </div>
                </Panel>
              </div>
              {history}
            </>
          )}
          {page === "projects" && (
            <>
              <Panel title="Create research project" icon={<Folder />}>
                <form
                  className="pad gridform"
                  onSubmit={form((v) =>
                    post("/projects", { name: v.get("name") }),
                  )}
                >
                  <Field name="Project name">
                    <input
                      name="name"
                      required
                      maxLength={100}
                      placeholder="Project name"
                    />
                  </Field>
                  {submit("Create project")}
                </form>
              </Panel>
              <Panel title="Project library">
                <Table
                  heads={["Project", "Report"]}
                  rows={(data?.projects || []).map((p) => [
                    p.name,
                    <a
                      className="textlink"
                      href={api + "/projects/" + p.id + "/report"}
                      target="_blank"
                    >
                      Open JSON report ↗
                    </a>,
                  ])}
                />
              </Panel>
              <Panel title="Reference project">
                <div className="pad row">
                  <div>
                    Hen egg-white lysozyme
                    <small>
                      Import PDB 1HEW and its ligand-neighbour pocket.
                    </small>
                  </div>
                  <Button
                    variant="secondary"
                    disabled={busy}
                    onClick={() => post("/demo", {})}
                  >
                    Load reference
                  </Button>
                </div>
              </Panel>
            </>
          )}
          {page === "molgen" && (
            <>
              <Panel title="Protein upload" icon={<Database />}>
                <form
                  className="pad gridform"
                  onSubmit={form((v) => {
                    v.set("project_id", String(proj?.id));
                    post("/proteins/upload", v);
                  })}
                >
                  <Field name="PDB or mmCIF">
                    <input
                      required
                      name="file"
                      type="file"
                      accept=".pdb,.cif,.mmcif"
                    />
                  </Field>
                  {submit("Upload structure", !proj)}
                </form>
              </Panel>
              <div className="duo">
                <Panel title="Protein and pocket">
                  {scene(protein, pocket)}
                </Panel>
                <Panel title="Binding pocket">
                  <div className="pad gridform">
                    {protSelect}
                    <Field name="Chain">
                      <select
                        value={chain}
                        onChange={(e) => setChain(e.target.value)}
                      >
                        <option value="">All chains</option>
                        {Object.keys(protein?.summary.chains || {}).map((x) => (
                          <option key={x}>{x}</option>
                        ))}
                      </select>
                    </Field>
                    <Button
                      disabled={busy || !protein}
                      onClick={() =>
                        post("/pockets/predict", {
                          protein_id: protein?.id,
                          chain: chain || null,
                        })
                      }
                    >
                      Predict with P2Rank
                    </Button>
                  </div>
                  <form
                    className="pad gridform"
                    onSubmit={form((v) =>
                      post("/pockets/manual", {
                        protein_id: protein?.id,
                        residues: v.getAll("residues"),
                      }),
                    )}
                  >
                    <Field name="Manual residues · Ctrl/⌘ to select">
                      <select multiple required name="residues">
                        {Object.entries(protein?.summary.chains || {})
                          .filter(([k]) => !chain || k === chain)
                          .flatMap(([, v]) =>
                            v.map((x) => <option key={x}>{x}</option>),
                          )}
                      </select>
                    </Field>
                    {submit("Save pocket", !protein)}
                  </form>
                </Panel>
              </div>
              <Panel title="Generate with DiffSBDD">
                <p className="pad muted">
                  The installed checkpoint is enabled for the 1HEW reference
                  study.
                </p>
                <form
                  className="pad gridform"
                  onSubmit={form((v) =>
                    post("/generation/run", {
                      pocket_id: pocket?.id,
                      count: Number(v.get("count")),
                      seed: Number(v.get("seed")),
                    }),
                  )}
                >
                  {pkSelect}
                  <Field name="Samples">
                    <input
                      type="number"
                      name="count"
                      defaultValue="1"
                      min="1"
                      max="32"
                    />
                  </Field>
                  <Field name="Seed">
                    <input
                      type="number"
                      name="seed"
                      defaultValue="42"
                      min="1"
                    />
                  </Field>
                  {submit(
                    "Run generation",
                    !pocket ||
                      protein?.sha256 !==
                        "297680cf76f0b5ab8342116682078ed5aac87103785ed9e1bca165f31a47ebb9",
                  )}
                </form>
              </Panel>
              <Panel title="Import a control molecule">
                <form
                  className="pad gridform"
                  onSubmit={form((v) =>
                    post("/molecules/control", {
                      pocket_id: pocket?.id,
                      name: v.get("name"),
                      smiles: v.get("smiles"),
                    }),
                  )}
                >
                  <Field name="Name">
                    <input name="name" required placeholder="Control name" />
                  </Field>
                  <Field name="SMILES">
                    <input
                      name="smiles"
                      required
                      placeholder="Canonical SMILES"
                    />
                  </Field>
                  {submit("Embed control", !pocket)}
                </form>
              </Panel>
              {history}
            </>
          )}
          {page === "dockforge" && (
            <>
              <Panel title="Dock a candidate" icon={<ScanLine />}>
                <form
                  className="pad gridform"
                  onSubmit={form((v) =>
                    post("/docking/run", {
                      molecule_id: mol?.id,
                      box_size: Number(v.get("size")),
                      exhaustiveness: Number(v.get("effort")),
                      seed: Number(v.get("seed")),
                    }),
                  )}
                >
                  {molSelect}
                  <Field name="Cubic box edge (Å)">
                    <input
                      name="size"
                      type="number"
                      min="8"
                      max="40"
                      defaultValue="20"
                    />
                  </Field>
                  <Field name="Exhaustiveness">
                    <input
                      type="number"
                      name="effort"
                      defaultValue="4"
                      min="1"
                      max="32"
                    />
                  </Field>
                  <Field name="Seed">
                    <input
                      type="number"
                      name="seed"
                      defaultValue="42"
                      min="1"
                    />
                  </Field>
                  {submit("Run Vina", !mol)}
                </form>
              </Panel>
              {dock && (
                <Panel title="Top-scoring pose">
                  {scene(
                    dockProtein,
                    molPocket,
                    api + "/docking/" + dock.id + "/pose",
                  )}
                </Panel>
              )}
              <Panel title="Docking results">
                <Table
                  heads={[
                    "Candidate",
                    "Vina (kcal/mol)",
                    "PoseBusters",
                    "Pose",
                  ]}
                  rows={(data?.docks || []).map((d) => [
                    "#" + d.molecule_id,
                    d.score,
                    d.validation.passed == null
                      ? "Unavailable"
                      : d.validation.passed
                        ? "Passed"
                        : "Failed",
                    <a
                      className="textlink"
                      href={api + "/docking/" + d.id + "/pose"}
                    >
                      SDF ↓
                    </a>,
                  ])}
                />
              </Panel>
              {history}
            </>
          )}
          {page === "rankforge" && (
            <>
              <Panel title="Ranking weights" icon={<ListOrdered />}>
                <form
                  className="pad gridform"
                  onSubmit={form((v) =>
                    post("/ranking/run", {
                      project_id: proj?.id,
                      weights: Object.fromEntries(
                        [...v.entries()].map(([k, n]) => [k, Number(n)]),
                      ),
                    }),
                  )}
                >
                  {Object.entries({
                    affinity: 0.4,
                    qed: 0.25,
                    synthesis: 0.2,
                    validity: 0.15,
                  }).map(([k, n]) => (
                    <Field name={k} key={k}>
                      <input
                        type="number"
                        name={k}
                        defaultValue={n}
                        step=".01"
                        min="0"
                        max="1"
                      />
                    </Field>
                  ))}
                  {submit("Rank library", !proj)}
                </form>
              </Panel>
              <Panel title="Candidate library">
                <Table
                  heads={[
                    "Candidate",
                    "Origin",
                    "SMILES",
                    "QED",
                    "SA",
                    "MW",
                    "Structure",
                    "SMILES file",
                  ]}
                  rows={(data?.molecules || []).map((m) => [
                    m.name,
                    m.provenance.source,
                    m.smiles,
                    m.properties.qed?.toFixed(3),
                    m.properties.sa?.toFixed(2),
                    m.properties.mw?.toFixed(1),
                    <a
                      className="textlink"
                      href={api + "/molecules/" + m.id + "/sdf"}
                    >
                      SDF ↓
                    </a>,
                    <a
                      className="textlink"
                      href={api + "/molecules/" + m.id + "/smiles"}
                    >
                      SMI
                    </a>,
                  ])}
                />
              </Panel>
              <Panel title="Synthesis evaluation">
                <div className="pad gridform">
                  {molSelect}
                  <Button
                    disabled={busy || !mol}
                    onClick={() =>
                      post("/molecules/" + mol?.id + "/accessibility", {})
                    }
                  >
                    Evaluate accessibility
                  </Button>
                </div>
                <Table
                  heads={[
                    "Job",
                    "Candidate",
                    "RA probability",
                    "Route evaluation",
                  ]}
                  rows={(data?.jobs || [])
                    .filter(
                      (j) =>
                        j.kind === "reward evaluation" &&
                        j.status === "completed",
                    )
                    .map((j) => [
                      "#" + j.id,
                      String(j.result.molecule_id),
                      Number(j.result.ra_probability).toFixed(4),
                      String(j.result.route_status),
                    ])}
                />
              </Panel>
              <Panel title="Latest ranking">
                <Table
                  heads={["Candidate", "Score", "Missing measurements"]}
                  rows={(data?.rankings || []).map((r) => [
                    "#" + r.molecule_id,
                    r.score?.toFixed(4) ?? "Unranked",
                    r.components.missing.join(", ") || "—",
                  ])}
                />
              </Panel>
              {history}
            </>
          )}
          {page === "policyforge" && (
            <>
              <Panel title="Policy experiment" icon={<Workflow />}>
                <div className="pad muted">
                  Molecular training requires a pretrained categorical policy
                  with verified transition likelihoods. DiffSBDD is available as
                  a generation baseline.
                </div>
                <form
                  className="pad gridform"
                  onSubmit={form((v) =>
                    post("/policy/experiments", {
                      project_id: proj?.id,
                      name: v.get("name"),
                      pocket_ids: v.getAll("train").map(Number),
                      held_out_ids: v.getAll("hold").map(Number),
                      iterations: Number(v.get("iterations")),
                      batch_size: Number(v.get("batch")),
                    }),
                  )}
                >
                  <Field name="Experiment name">
                    <input name="name" required />
                  </Field>
                  {["train", "hold"].map((k) => (
                    <Field
                      key={k}
                      name={
                        k === "train" ? "Training pockets" : "Held-out pockets"
                      }
                    >
                      <select name={k} multiple required>
                        {data?.pockets.map((p) => (
                          <option key={p.id} value={p.id}>
                            Protein {p.protein_id} · pocket {p.id}
                          </option>
                        ))}
                      </select>
                    </Field>
                  ))}
                  <Field name="Iterations">
                    <input
                      type="number"
                      name="iterations"
                      min="1"
                      defaultValue="250"
                    />
                  </Field>
                  <Field name="Batch size">
                    <input
                      type="number"
                      name="batch"
                      min="2"
                      defaultValue="128"
                    />
                  </Field>
                  {submit("Register experiment", !proj)}
                </form>
              </Panel>
              <Panel title="Terminal reward">
                <div className="pad row">
                  <span>
                    Synthesis <b>0.45</b>
                  </span>
                  <span>
                    Affinity <b>0.35</b>
                  </span>
                  <span>
                    Validity <b>0.20</b>
                  </span>
                </div>
              </Panel>
              <Panel title="Experiments">
                <Table
                  heads={["Name", "State", "Configuration"]}
                  rows={(data?.experiments || []).map((e) => [
                    e.name,
                    <Badge value={e.status} />,
                    <details>
                      <summary>Parameters</summary>
                      <pre>{JSON.stringify(e.config, null, 2)}</pre>
                    </details>,
                  ])}
                />
              </Panel>
              <Diagnostics
                result={diagnostic?.result}
                jobId={diagnostic?.id}
                disabled={!proj || busy}
                onRun={() =>
                  post("/policy/diagnostics", {
                    project_id: proj?.id,
                    seed: 42,
                  })
                }
              />
              <Panel title="Molecular training metrics and checkpoints">
                <p className="pad muted">
                  No molecular training runs have produced trajectories, KL
                  measurements, losses, checkpoints or held-out comparisons.
                </p>
              </Panel>
              {history}
            </>
          )}
          {page === "settings" && (
            <Panel title="Runtime capabilities" icon={<Settings />}>
              <div className="pad">
                {Object.entries(data?.engines || {}).map(([k, v]) => (
                  <div className="row" key={k}>
                    {k}
                    <Badge value={v} />
                  </div>
                ))}
                <div className="row">
                  API schema
                  <a className="textlink" href="/api/openapi.json">
                    OpenAPI JSON ↗
                  </a>
                </div>
              </div>
            </Panel>
          )}
          {nav.slice(6, 11).some((n) => n[0] === page) && (
            <Panel title={current?.[1] || ""} icon={<Microscope />}>
              <div className="pad row">
                <p>
                  {
                    (
                      {
                        optiforge: "Molecular optimization",
                        mdforge: "Molecular dynamics",
                        netforge: "Protein targets and pathways",
                        doe: "Experimental design",
                        formulation: "Pharmaceutical formulation",
                      } as Record<string, string>
                    )[page]
                  }
                </p>
                <Badge value="Planned" />
              </div>
            </Panel>
          )}
        </article>
      </main>
    </div>
  );
}
