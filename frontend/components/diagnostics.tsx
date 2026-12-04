import { Button } from "./ui/button";
type Metric = {
  loss: number;
  kl: number;
  mean_ratio: number;
  gradient_norm: number;
};
type Result = {
  epochs?: Metric[];
  transitions?: number;
  checkpoint_id?: number;
  held_out?: { reference: number; updated: number };
};
export default function Diagnostics({
  result,
  jobId,
  onRun,
  disabled,
}: {
  result?: Result;
  jobId?: number;
  onRun: () => void;
  disabled: boolean;
}) {
  const metrics = result?.epochs || [];
  const largestKL = Math.max(...metrics.map((m) => m.kl), Number.EPSILON);
  return (
    <section className="panel">
      <div className="panelhead">
        <h2>Optimizer numerical control</h2>
        <Button variant="secondary" onClick={onRun} disabled={disabled}>
          Run diagnostic
        </Button>
      </div>
      <div className="pad">
        <p className="muted">
          A labelled-point benchmark checks stochastic action replay, clipped
          updates and checkpoint recovery.
        </p>
        {metrics.length > 0 && (
          <>
            <figure
              className="kl-chart"
              aria-label="Measured forward KL by optimization epoch"
            >
              <figcaption>Forward KL by optimization epoch</figcaption>
              {metrics.map((m, index) => (
                <div key={index}>
                  <span>Epoch {index + 1}</span>
                  <i>
                    <b style={{ width: `${(100 * m.kl) / largestKL}%` }} />
                  </i>
                  <code>{m.kl.toExponential(2)}</code>
                </div>
              ))}
            </figure>
            <div className="row">
              <span>Stored transitions</span>
              <b>{result?.transitions}</b>
            </div>
            <div className="row">
              <span>Held-out point reward · reference / updated</span>
              <code>
                {result?.held_out?.reference.toFixed(5)} /{" "}
                {result?.held_out?.updated.toFixed(5)}
              </code>
            </div>
            <table>
              <thead>
                <tr>
                  {[
                    "Epoch",
                    "KL divergence",
                    "Loss",
                    "Mean ratio",
                    "Gradient norm",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {metrics.map((m, i) => (
                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>{m.kl.toExponential(3)}</td>
                    <td>{m.loss.toFixed(5)}</td>
                    <td>{m.mean_ratio.toFixed(5)}</td>
                    <td>{m.gradient_norm.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="row">
              <a
                className="textlink"
                href={"/api/v1/policy/diagnostics/" + jobId}
              >
                Trajectory and reward report ↗
              </a>
              <a
                className="textlink"
                href={"/api/v1/policy/checkpoints/" + result?.checkpoint_id}
              >
                Download checkpoint ↓
              </a>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
