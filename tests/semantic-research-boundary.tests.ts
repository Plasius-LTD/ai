import { describe, expect, it } from "vitest";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const modules = ["semantic-intent", "semantic-intent.contract", "semantic-intent.validation", "semantic-catalogue", "semantic-confidence", "semantic-resolver"];

describe("semantic research publication boundary", () => {
  it("cleans nested generated outputs with declared tools while preserving source and dependencies", () => {
    const fixture = mkdtempSync(join(tmpdir(), "semantic-clean-boundary-"));
    try {
      const manifest = JSON.parse(readFileSync("package.json", "utf8"));
      writeFileSync(join(fixture, "package.json"), JSON.stringify({ private: true, scripts: { clean: manifest.scripts.clean } }));
      for (const dir of ["dist/nested", "dist-cjs/nested", "src", "node_modules"]) { mkdirSync(join(fixture, dir), { recursive: true });writeFileSync(join(fixture, dir, "keep.txt"), "fixture"); }
      writeFileSync(join(fixture, "tsconfig.tsbuildinfo"), "stale cache");
      execFileSync(process.platform === "win32" ? "npm.cmd" : "npm", ["run", "clean", "--ignore-scripts"], { cwd: fixture, encoding: "utf8", timeout: 20000 });
      for (const generated of ["dist", "dist-cjs", "tsconfig.tsbuildinfo"]) expect(existsSync(join(fixture, generated))).toBe(false);
      for (const retained of ["src/keep.txt", "node_modules/keep.txt"]) expect(readFileSync(join(fixture, retained), "utf8")).toBe("fixture");
    } finally { rmSync(fixture, { recursive: true, force: true }); }
  }, 30000);
  it("keeps prototype orchestration outside product source and public exports", () => {
    expect(modules.filter(name => existsSync(join("src", name + ".ts")))).toEqual([]);
    expect(readFileSync("src/index.ts", "utf8")).not.toMatch(/from ["']\.\/semantic-/);
    const manifest = JSON.parse(readFileSync("package.json", "utf8"));
    expect(Object.keys(manifest.exports).filter(key => /semantic|research/.test(key))).toEqual([]);
  });

  it("checks the actual built package inventory, including stale generated files", () => {
    const cache = mkdtempSync(join(tmpdir(), "semantic-package-boundary-"));
    try {
      const npm = process.platform === "win32" ? "npm.cmd" : "npm";
      const packed = JSON.parse(execFileSync(npm, ["pack", "--dry-run", "--json", "--ignore-scripts", "--cache", cache], { encoding: "utf8", timeout: 20000 }));
      const paths: string[] = packed[0].files.map((f: {path: string}) => f.path);
      expect(paths).toContain("dist/index.js");
      expect(paths).toContain("dist-cjs/index.js");
      expect(paths.filter(p => p.startsWith("experiments/") || p.startsWith("output/") || p.startsWith("qualification/"))).toEqual([]);
      const forbidden = ["src", "dist", "dist-cjs"].flatMap(root => modules.flatMap(name => [".ts", ".js", ".d.ts", ".js.map", ".d.ts.map"].map(ext => `${root}/${name}${ext}`)));
      expect(paths.filter(p => forbidden.includes(p))).toEqual([]);
    } finally { rmSync(cache, { recursive: true, force: true }); }
  }, 30000);
});
