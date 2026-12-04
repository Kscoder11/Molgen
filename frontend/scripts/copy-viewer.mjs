import { mkdirSync, copyFileSync } from "node:fs";
mkdirSync("public/vendor", { recursive: true });
copyFileSync(
  "node_modules/3dmol/build/3Dmol-min.js",
  "public/vendor/3Dmol-min.js",
);

copyFileSync(
  "node_modules/3dmol/build/3Dmol-min.js.LICENSE.txt",
  "public/vendor/3Dmol-min.js.LICENSE.txt",
);
