"use client";
import { useEffect, useRef, useState } from "react";
import Script from "next/script";
type Viewer = {
  addModel: (data: string, format: string) => unknown;
  setStyle: (sel: object, style: object) => void;
  addSphere: (style: object) => void;
  zoomTo: () => void;
  render: () => void;
  clear: () => void;
  resize: () => void;
  rotate: (angle: number, axis: string) => void;
};
declare global {
  interface Window {
    $3Dmol?: { createViewer: (el: HTMLElement, opts: object) => Viewer };
  }
}
export default function Structure({
  url,
  format = "pdb",
  center,
  residues,
  pose,
}: {
  url: string;
  format?: string;
  center?: number[];
  residues?: string[];
  pose?: string;
}) {
  const host = useRef<HTMLDivElement>(null),
    [ready, setReady] = useState(false),
    [error, setError] = useState("");
  useEffect(() => {
    if (!ready || !host.current || !window.$3Dmol) return;
    const root = host.current,
      control = new AbortController();
    let viewer: Viewer | undefined;
    const observer = new ResizeObserver(() => {
      viewer?.resize();
      viewer?.render();
    });
    observer.observe(root);
    async function draw() {
      setError("");
      const read = async (u: string) => {
        const r = await fetch(u, { signal: control.signal });
        if (!r.ok) throw Error("Structure download failed");
        return r.text();
      };
      const data = await read(url),
        ligand = pose ? await read(pose) : null;
      if (control.signal.aborted) return;
      viewer = window.$3Dmol!.createViewer(root, {
        backgroundColor: "#101f30",
        antialias: true,
      });
      viewer.addModel(data, format);
      viewer.setStyle({}, { cartoon: { color: "#56aca8", thickness: 0.38 } });
      viewer.setStyle(
        { hetflag: true },
        { stick: { colorscheme: "cyanCarbon", radius: 0.18 } },
      );
      viewer.setStyle({ resn: "HOH" }, {});
      for (const id of residues || []) {
        const match = /^(.*):(-?\d+)([A-Za-z]?)$/.exec(id);
        if (!match) continue;
        const selection = {
          model: 0,
          chain: match[1],
          resi: Number(match[2]),
          ...(match[3] ? { icode: match[3] } : {}),
        };
        viewer.setStyle(selection, {
          cartoon: { color: "#73afbd" },
          stick: { radius: 0.12, colorscheme: "cyanCarbon" },
        });
      }
      if (ligand) {
        viewer.addModel(ligand, "sdf");
        viewer.setStyle(
          { model: 1 },
          { stick: { colorscheme: "magentaCarbon" } },
        );
      }
      if (center)
        viewer.addSphere({
          center: { x: center[0], y: center[1], z: center[2] },
          radius: 3,
          color: "#baa0fc",
          opacity: 0.45,
        });
      viewer.zoomTo();
      viewer.rotate(28, "y");
      viewer.render();
    }
    draw().catch((e) => {
      if (!control.signal.aborted) setError(String(e));
    });
    return () => {
      control.abort();
      observer.disconnect();
      viewer?.clear();
      root.replaceChildren();
    };
  }, [ready, url, format, pose, center?.join(","), residues?.join(",")]);
  return (
    <div className="scene">
      <Script
        src="/vendor/3Dmol-min.js"
        onReady={() => setReady(true)}
        onError={() => setError("Viewer library unavailable")}
      />
      <div className="canvas" ref={host} />
      {error && <span className="scene-error">{error}</span>}
    </div>
  );
}
