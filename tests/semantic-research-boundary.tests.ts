import { describe, expect, it } from "vitest";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const modules = ["semantic-intent", "semantic-intent.contract", "semantic-intent.validation", "semantic-catalogue", "semantic-confidence", "semantic-resolver"];

describe("semantic research publication boundary", () => {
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
