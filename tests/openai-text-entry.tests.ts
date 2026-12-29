import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";

describe("focused server text entry", () => {
  it("exposes audio ESM/CJS entries without importing UI or a socket runtime", () => {
    const metadata = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
    expect(metadata.exports["./openai-audio"]).toEqual({ types: "./dist/platform/openai-audio.d.ts", import: "./dist/platform/openai-audio.js", require: "./dist-cjs/platform/openai-audio.js" });
    const cjs = spawnSync(process.execPath, ["-e", "const M=require('node:module');const load=M._load;M._load=function(id,...args){if(/^(react|ws|@plasius\\/translations|@plasius\\/api)(\\/|$)/.test(id))throw Error('Audio entry loaded an optional runtime');return load.call(this,id,...args)};if(typeof require('@plasius/ai/openai-audio').createOpenAIAudioClient!=='function')process.exit(1)"], { cwd: new URL("..", import.meta.url), encoding: "utf8", timeout: 5000 });
    expect(cjs.status, cjs.stderr).toBe(0);
    const esm = spawnSync(process.execPath, ["--input-type=module", "-e", "import{createOpenAIAudioClient}from'@plasius/ai/openai-audio';if(typeof createOpenAIAudioClient!=='function')process.exit(1)"], { cwd: new URL("..", import.meta.url), encoding: "utf8", timeout: 5000 });
    expect(esm.status, esm.stderr).toBe(0);
    expect(readFileSync(new URL("../dist/platform/openai-audio.d.ts", import.meta.url), "utf8")).not.toMatch(/react|translations|from ["']ws/);
  });
  it("exposes actual ESM/CJS text clients without loading legacy UI modules", () => {
    const metadata = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
    expect(metadata.exports["./openai-text"]).toEqual({ types: "./dist/platform/openai-responses-client.d.ts", import: "./dist/platform/openai-responses-client.js", require: "./dist-cjs/platform/openai-responses-client.js" });
    const cjs = spawnSync(process.execPath, ["-e", "const M=require('node:module');const load=M._load;M._load=function(id,...args){if(/^(react|@plasius\\/translations)(\\/|$)/.test(id))throw Error('Text entry loaded UI');return load.call(this,id,...args)};if(typeof require('@plasius/ai/openai-text').createOpenAIResponsesClient!=='function')process.exit(1)"], { cwd: new URL("..", import.meta.url), encoding: "utf8", timeout: 5000 });
    expect(cjs.status, cjs.stderr).toBe(0);
    const esm = spawnSync(process.execPath, ["--input-type=module", "-e", "import{createOpenAIResponsesClient}from'@plasius/ai/openai-text';if(typeof createOpenAIResponsesClient!=='function')process.exit(1)"], { cwd: new URL("..", import.meta.url), encoding: "utf8", timeout: 5000 });
    expect(esm.status, esm.stderr).toBe(0);
    expect(readFileSync(new URL("../dist/platform/openai-responses-client.d.ts", import.meta.url), "utf8")).not.toMatch(/react|translations/);
  });
});
