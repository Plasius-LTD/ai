import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import ts from "typescript";
import { build } from "esbuild";

describe("pure adaptive intent package entry", () => {
  it("exports the existing focused ESM/CJS/declaration files without replacing other entries", () => {
    const metadata = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
    expect(metadata.exports["./adaptive-intent"]).toEqual({ types: "./dist/adaptive-intent.d.ts", import: "./dist/adaptive-intent.js", require: "./dist-cjs/adaptive-intent.js" });
    expect(metadata.exports["."].import).toBe("./dist/index.js");
    expect(metadata.exports["./openai-text"].import).toBe("./dist/platform/openai-responses-client.js");
    expect(metadata.files).toContain("dist");
    expect(metadata.files).toContain("dist-cjs");
    for (const path of Object.values(metadata.exports["./adaptive-intent"]) as string[]) expect(readFileSync(new URL("../" + path, import.meta.url), "utf8").length).toBeGreaterThan(0);
  });

  it.each(["esm", "cjs"])("loads actual %s helpers without UI, providers or Node-only runtime modules", format => {
    const guard = "if(id.startsWith('node:')||/^(react|@plasius\\/(profile|entity-manager|translations|error))(\\/|$)/.test(id)||/\\/platform\\//.test(id))throw Error('Unexpected runtime dependency');";
    const exercise = "if(api.ADAPTIVE_INTENT_LIMITS.maximumDecisionMs!==250||api.ADAPTIVE_INTENT_LIMITS.minimumAdmissionConfidence!==0.9||api.normalizeAdaptiveIntentName('  Test   Phrase ')!=='test phrase'||typeof api.assessAdaptiveFreshness!=='function'||typeof api.parseAdaptiveResolvedPlan!=='function')throw Error('Missing pure API');";
    const code = format === "esm"
      ? "import{registerHooks}from'node:module';registerHooks({resolve(id,context,next){" + guard + "return next(id,context)}});const api=await import('@plasius/ai/adaptive-intent');" + exercise
      : "const M=require('node:module');const load=M._load;M._load=function(id,...args){" + guard + "return load.call(this,id,...args)};const api=require('@plasius/ai/adaptive-intent');" + exercise;
    const result = spawnSync(process.execPath, [...(format === "esm" ? ["--input-type=module"] : []), "-e", code], { cwd: new URL("..", import.meta.url), encoding: "utf8", timeout: 5000 });
    expect(result.status, result.stderr).toBe(0);
  });

  it.each(["mts", "cts"])("compiles a strict %s consumer with DOM types and no Node or UI declarations", extension => {
    const file = fileURLToPath(new URL(`./.focused-consumer.${extension}`, import.meta.url));
    const source = "import{ADAPTIVE_INTENT_LIMITS,parseAdaptiveResolvedPlan}from'@plasius/ai/adaptive-intent';import type{AdaptiveResolvedPlan}from'@plasius/ai/adaptive-intent';const plan:AdaptiveResolvedPlan=parseAdaptiveResolvedPlan({});const threshold:0.9=ADAPTIVE_INTENT_LIMITS.minimumAdmissionConfidence;void plan;void threshold;";
    const options: ts.CompilerOptions = { module: ts.ModuleKind.NodeNext, moduleResolution: ts.ModuleResolutionKind.NodeNext, target: ts.ScriptTarget.ES2022, strict: true, noEmit: true, types: [], lib: ["lib.es2022.d.ts", "lib.dom.d.ts"], skipLibCheck: false };
    const host = ts.createCompilerHost(options), read = host.readFile, exists = host.fileExists, getSource = host.getSourceFile;
    host.readFile = path => path === file ? source : read(path);
    host.fileExists = path => path === file || exists(path);
    host.getSourceFile = (path, version, onError, create) => path === file ? ts.createSourceFile(path, source, version, true) : getSource(path, version, onError, create);
    const program = ts.createProgram([file], options, host);
    const diagnostics = ts.getPreEmitDiagnostics(program).map(item => ts.flattenDiagnosticMessageText(item.messageText, "\n"));
    expect(diagnostics).toEqual([]);
    expect(program.getSourceFiles().map(item => item.fileName).filter(path => /\/node_modules\/@types\/(node|react)\//.test(path))).toEqual([]);
  }, 15000);

  it("resolves the public focused entry in a browser bundle with no external imports", async () => {
    const root = fileURLToPath(new URL("..", import.meta.url));
    const result = await build({ stdin: { contents: "export{parseAdaptiveResolvedPlan,assessAdaptiveFreshness,assessAdaptivePlan}from'@plasius/ai/adaptive-intent';", resolveDir: root }, bundle: true, platform: "browser", format: "esm", target: "es2022", write: false, metafile: true, logLevel: "silent" });
    expect(Object.values(result.metafile!.outputs).flatMap(output => output.imports)).toEqual([]);
    const included = Object.values(result.metafile!.outputs).flatMap(output => Object.entries(output.inputs).filter(([, value]) => value.bytesInOutput > 0).map(([name]) => name));
    expect(included.some(path => path.includes("adaptive-intent.validation"))).toBe(true);
    expect(included.filter(path => /(?:\/platform\/)|(?:\/components\/)|(?:node_modules\/(react|@plasius\/(profile|entity-manager|translations|error))\/)/.test(path))).toEqual([]);
  });

  it("includes every declared focused entry target in the actual npm pack file list", () => {
    const metadata = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
    const result = spawnSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts", "--offline"], { cwd: new URL("..", import.meta.url), encoding: "utf8", timeout: 10000 });
    expect(result.status, result.stderr).toBe(0);
    const paths = JSON.parse(result.stdout)[0].files.map((entry: { path: string }) => entry.path);
    for (const target of Object.values(metadata.exports["./adaptive-intent"]) as string[]) expect(paths).toContain(target.slice(2));
    expect(paths).toContain("dist-cjs/package.json");
  });
});
