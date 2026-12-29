import { describe, expect, it, vi } from "vitest";
import { createOpenAIAudioClient, type OpenAIRealtimeSocket } from "../src/platform/openai-audio.js";
import { readBoundedJsonBody } from "@plasius/api/body-reader";

const audioClient = (options: Parameters<typeof createOpenAIAudioClient>[0]) => createOpenAIAudioClient({ readJsonBody: readBoundedJsonBody, ...options });

function wave(samples = 1600) {
  const bytes = new Uint8Array(44 + samples * 2), d = new DataView(bytes.buffer);
  const text = (offset: number, value: string) => bytes.set(new TextEncoder().encode(value), offset);
  text(0, "RIFF"); d.setUint32(4, bytes.length - 8, true); text(8, "WAVEfmt "); d.setUint32(16, 16, true);
  d.setUint16(20, 1, true); d.setUint16(22, 1, true); d.setUint32(24, 16000, true); d.setUint32(28, 32000, true);
  d.setUint16(32, 2, true); d.setUint16(34, 16, true); text(36, "data"); d.setUint32(40, samples * 2, true);
  return bytes;
}
const context = () => ({ signal: new AbortController().signal, deadlineAtMs: performance.now() + 300 });
const credentials = () => ({ apiKey: "synthetic-key", projectId: "proj_fixture" });
const json = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { "content-type": "application/json" } });
class Socket implements OpenAIRealtimeSocket {
  listeners = new Map<string, ((value?: unknown) => void)[]>();
  sent: Record<string, unknown>[] = [];
  terminated = false;
  on(event: string, listener: (value?: unknown) => void) { this.listeners.set(event, [...this.listeners.get(event) ?? [], listener]); }
  emit(event: string, value?: unknown) { for (const listener of this.listeners.get(event) ?? []) listener(value); }
  send(text: string) { this.sent.push(JSON.parse(text)); }
  terminate() { this.terminated = true; }
  event(value: unknown) { this.emit("message", JSON.stringify(value)); }
}
function realtime(extra: Record<string, unknown> = {}) {
  const socket = new Socket(), connect = vi.fn(() => socket);
  const client = audioClient({ credentials, connect, admit: () => true, ...extra });
  const input = { text: "The lantern is lit.", voice: "marin", maximumOutputTokens: 256, ...context() };
  const start = () => {
    const pending = client.synthesize(input);
    socket.emit("open");
    socket.event({ type: "session.updated", session: { audio: { output: { format: { type: "audio/pcm", rate: 24000 }, voice: "marin" } } } });
    socket.event({ type: "response.created", response: { id: "response-a" } });
    return pending;
  };
  const finish = (transcript = input.text, usage: unknown = { input_tokens: 10, output_tokens: 21, total_tokens: 31, input_token_details: { text_tokens: 10, audio_tokens: 0, image_tokens: 0 }, output_token_details: { text_tokens: 1, audio_tokens: 20 } }) => {
    socket.event({ type: "response.output_audio.delta", response_id: "response-a", delta: Buffer.alloc(960).toString("base64") });
    socket.event({ type: "response.output_audio.done", response_id: "response-a" });
    socket.event({ type: "response.output_audio_transcript.done", response_id: "response-a", transcript });
    socket.event({ type: "response.done", response: { id: "response-a", status: "completed", usage } });
  };
  return { socket, connect, client, input, start, finish };
}

describe("current bounded file STT", () => {
  it("sends exact verified WAV bytes and scoped project, once, after admission", async () => {
    const bytes = wave();
    const fetchFn = vi.fn<typeof fetch>(async (url, init) => {
      expect(url).toBe("https://api.openai.com/v1/audio/transcriptions");
      expect(init?.redirect).toBe("error"); expect(new Headers(init?.headers).get("OpenAI-Project")).toBe("proj_fixture");
      const form = init?.body as FormData;
      expect(form.get("model")).toBe("gpt-transcribe");
      const file = form.get("file") as File; expect(file.type).toBe("audio/wav");
      expect(new Uint8Array(await file.arrayBuffer())).toEqual(bytes);
      return json({ text: "Hello there.", languages: [{ code: "en" }] });
    });
    const client = audioClient({ credentials, fetchFn, admit: () => true });
    expect(await client.transcribe({ audio: bytes, ...context() })).toMatchObject({ status: "completed", dispatch: "attempted", text: "Hello there.", durationMs: 100, model: "gpt-transcribe" });
    expect(fetchFn).toHaveBeenCalledTimes(1);
  });

  it("denies bad audio/credentials/admission before any provider I/O", async () => {
    const fetchFn = vi.fn<typeof fetch>();
    expect(await createOpenAIAudioClient({ credentials, fetchFn, admit: () => true }).transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "invalid-input", dispatch: "not-started" });
    const client = audioClient({ credentials, fetchFn, admit: () => true });
    for (const audio of [new Uint8Array(), wave(192001), wave(0), Uint8Array.from(wave(), (n, i) => i === 24 ? 1 : n)]) {
      expect(await client.transcribe({ audio, ...context() })).toMatchObject({ status: "unavailable", dispatch: "not-started" });
    }
    const denied = audioClient({ credentials, fetchFn, admit: () => false });
    expect(await denied.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "admission", dispatch: "not-started" });
    const missing = audioClient({ credentials: () => undefined, fetchFn, admit: () => true });
    expect(await missing.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "credentials", dispatch: "not-started" });
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("bounds noncooperative requests and response bodies, cancellation and private errors", async () => {
    for (const fetchFn of [async () => new Promise<Response>(() => {}), async () => new Response(new ReadableStream({ start() {} }))]) {
      const client = audioClient({ credentials, fetchFn, admit: () => true });
      expect(await client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 10 })).toMatchObject({ status: "unavailable", dispatch: "attempted", reason: "deadline" });
    }
    for (const response of [json({ text: "" }), json({ text: "x".repeat(4097) }), json({ text: "ok" }, 302), new Response("invalid-json"), new Response("x".repeat(65537))]) {
      const client = audioClient({ credentials, fetchFn: async () => response, admit: () => true });
      expect(await client.transcribe({ audio: wave(), ...context() })).toMatchObject({ status: "unavailable", dispatch: "attempted" });
    }
    const c = new AbortController(); c.abort(); const fetchFn = vi.fn<typeof fetch>();
    const client = audioClient({ credentials, fetchFn, admit: () => true });
    expect(await client.transcribe({ audio: wave(), ...context(), signal: c.signal })).toMatchObject({ dispatch: "not-started", reason: "cancelled" });
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("classifies provider budget failures without leaking or retrying their messages", async () => {
    for (const code of ["project_spend_limit_exceeded", "api_key_spend_limit_exceeded", "organization_usage_limit_exceeded", "insufficient_quota"]) {
      const fetchFn = vi.fn<typeof fetch>(async () => json({ error: { code, message: "private-provider-message" } }, 429));
      const client = audioClient({ credentials, fetchFn, admit: () => true });
      const result = await client.transcribe({ audio: wave(), ...context() });
      expect(result).toMatchObject({ reason: "budget", dispatch: "attempted" });
      expect(JSON.stringify(result)).not.toContain("private-provider-message"); expect(fetchFn).toHaveBeenCalledTimes(1);
    }
  });

  it("distinguishes temporary rate errors and rejects malformed context, clock and credentials", async () => {
    for (const [status, body, reason] of [[429, { error: { code: "rate_limit_exceeded" } }, "rate-limit"], [500, { error: { code: "server_error" } }, "http"], [401, {}, "http"]] as const) {
      const client = audioClient({ credentials, admit: () => true, fetchFn: async () => json(body, status) });
      expect(await client.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason });
    }
    for (const auth of [() => { throw Error("private"); }, () => ({ apiKey: "bad\nkey", projectId: "proj_fixture" }), () => ({ apiKey: "key", projectId: "bad project" })]) {
      const f = audioClient({ credentials: auth, admit: () => true });
      expect(await f.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "credentials", dispatch: "not-started" });
    }
    for (const change of [{ deadlineAtMs: NaN }, { deadlineAtMs: performance.now() + 60000 }, { signal: {} as AbortSignal }]) {
      const f = audioClient({ credentials, admit: () => true });
      expect(await f.transcribe({ audio: wave(), ...context(), ...change })).toMatchObject({ reason: "invalid-input" });
    }
    const broken = audioClient({ credentials, admit: () => { throw Error("private"); } });
    expect(await broken.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "admission" });
    const badClock = audioClient({ credentials, admit: () => true, now: () => NaN });
    expect(await badClock.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "invalid-input" });
  });

  it("snapshots audio and withholds revoked or late transcripts", async () => {
    let allowed = true, release!: (value: Response) => void;
    const bytes = wave(), original = Uint8Array.from(bytes);
    const fetchFn = vi.fn<typeof fetch>(async (_url, init) => {
      const file = (init?.body as FormData).get("file") as File;
      expect(new Uint8Array(await file.arrayBuffer())).toEqual(original);
      return new Promise<Response>(resolve => { release = resolve; });
    });
    const client = audioClient({ credentials, fetchFn, admit: () => allowed });
    const pending = client.transcribe({ audio: bytes, ...context() }); bytes.fill(0);
    await new Promise<void>(resolve => setTimeout(resolve, 0)); allowed = false; release(json({ text: "private-late-transcript" }));
    const result = await pending;
    expect(result).toMatchObject({ reason: "admission", dispatch: "attempted" }); expect(JSON.stringify(result)).not.toContain("private-late-transcript");
  });

  it("holds noncooperative physical slots after deadline instead of admitting unlimited calls", async () => {
    const fetchFn = vi.fn<typeof fetch>(async () => new Promise<Response>(() => {}));
    const client = audioClient({ credentials, fetchFn, admit: () => true });
    await Promise.all(Array.from({ length: 4 }, () => client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 5 })));
    expect(await client.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "capacity", dispatch: "not-started" });
    expect(fetchFn).toHaveBeenCalledTimes(4);
  });

  it("cancels a late response body and retains its slot until cancellation completes", async () => {
    let resolveFetch!: (response: Response) => void, resolveCancel!: () => void;
    const cancelled = vi.fn(() => new Promise<void>(resolve => { resolveCancel = resolve; }));
    const fetchFn = vi.fn<typeof fetch>().mockImplementationOnce(() => new Promise(resolve => { resolveFetch = resolve; })).mockImplementation(async () => new Promise<Response>(() => {}));
    const client = audioClient({ credentials, fetchFn, admit: () => true });
    expect(await client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 5 })).toMatchObject({ reason: "deadline" });
    resolveFetch(new Response(new ReadableStream({ cancel: cancelled })));
    await new Promise<void>(resolve => setTimeout(resolve, 0));
    expect(cancelled).toHaveBeenCalledTimes(1);
    await Promise.all(Array.from({ length: 3 }, () => client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 5 })));
    expect(await client.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "capacity", dispatch: "not-started" });
    resolveCancel(); await new Promise<void>(resolve => setTimeout(resolve, 0));
    expect(await client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 5 })).toMatchObject({ reason: "deadline", dispatch: "attempted" });
  });

  it("does not release a physical slot when late-body cancellation itself fails", async () => {
    let release!: (response: Response) => void;
    const fetchFn = vi.fn<typeof fetch>().mockImplementationOnce(() => new Promise(resolve => { release = resolve; })).mockImplementation(async () => new Promise<Response>(() => {}));
    const client = audioClient({ credentials, fetchFn, admit: () => true });
    expect(await client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 5 })).toMatchObject({ reason: "deadline" });
    release(new Response(new ReadableStream({ cancel() { throw Error("private-cleanup-detail"); } })));
    await new Promise<void>(resolve => setTimeout(resolve, 0));
    await Promise.all(Array.from({ length: 3 }, () => client.transcribe({ audio: wave(), ...context(), deadlineAtMs: performance.now() + 5 })));
    expect(await client.transcribe({ audio: wave(), ...context() })).toMatchObject({ reason: "capacity", dispatch: "not-started" });
  });
});

describe("exact-text current Realtime speech", () => {
  it("returns verified PCM WAV and modality-specific usage without tools or caller-controlled URLs", async () => {
    const f = realtime(), pending = f.start();
    f.finish(); const result = await pending;
    expect(result).toMatchObject({ status: "completed", dispatch: "attempted", model: "gpt-realtime-2.1-mini", usage: { inputTextTokens: 10, inputAudioTokens: 0, outputTextTokens: 1, outputAudioTokens: 20 } });
    if (result.status !== "completed") throw Error("speech");
    expect(result.wave.byteLength).toBe(1004); expect(new TextDecoder().decode(result.wave.slice(0, 4))).toBe("RIFF");
    expect(f.socket.terminated).toBe(true);
    expect(f.connect.mock.calls[0]?.[0]).toBe("wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini");
    expect(f.socket.sent[0]).toMatchObject({ session: { tools: [], tool_choice: "none", audio: { input: { turn_detection: null } } } });
    expect(f.socket.sent.at(-1)).toMatchObject({ response: { max_output_tokens: 256, tool_choice: "none" } });
  });

  it("withholds mismatched transcripts, missing or malformed usage and foreign responses", async () => {
    const cases: [string, unknown][] = [["Different words.", undefined], ["The lantern is lit.", null], ["The lantern is lit.", { input_tokens: 1, output_tokens: 1, total_tokens: 999 }]];
    for (const [text, usage] of cases) {
      const f = realtime(), pending = f.start(); f.finish(text, usage);
      expect(await pending).toMatchObject({ status: "unavailable", dispatch: "attempted" });
    }
    const f = realtime(), pending = f.start();
    f.socket.event({ type: "response.output_audio.delta", response_id: "foreign", delta: "AAAA" });
    expect(await pending).toMatchObject({ reason: "protocol" });
  });

  it("denies unapproved work before connecting and stops on revoke, abort, timeout and quota", async () => {
    const denied = realtime({ admit: () => false });
    expect(await denied.client.synthesize(denied.input)).toMatchObject({ reason: "admission", dispatch: "not-started" }); expect(denied.connect).not.toHaveBeenCalled();
    const timed = realtime();
    expect(await timed.client.synthesize({ ...timed.input, deadlineAtMs: performance.now() + 5 })).toMatchObject({ reason: "deadline" }); expect(timed.socket.terminated).toBe(true);
    const quota = realtime(), q = quota.start(); quota.socket.event({ type: "error", error: { code: "project_spend_limit_exceeded", message: "secret" } });
    expect(await q).toMatchObject({ reason: "budget" });
    const c = new AbortController(), f = realtime(), p = f.client.synthesize({ ...f.input, signal: c.signal }); c.abort();
    expect(await p).toMatchObject({ reason: "cancelled" }); expect(f.socket.terminated).toBe(true);
  });

  it("classifies failed response.done billing and rate errors before checking playback completion", async () => {
    for (const [code, reason] of [["insufficient_quota", "budget"], ["project_spend_limit_exceeded", "budget"], ["rate_limit_exceeded", "rate-limit"], ["server_error", "http"]]) {
      const f = realtime(), pending = f.start();
      f.socket.event({ type: "response.done", response: { id: "response-a", status: "failed", status_details: { error: { code, message: "private-provider-detail" } } } });
      const result = await pending;
      expect(result).toEqual({ status: "unavailable", dispatch: "attempted", reason });
      expect(JSON.stringify(result)).not.toContain("private-provider-detail");
    }
  });

  it("rejects malformed audio frames, format changes and oversized output", async () => {
    const format = realtime(), p = format.client.synthesize(format.input); format.socket.emit("open");
    format.socket.event({ type: "session.updated", session: { audio: { output: { format: { type: "audio/pcm", rate: 16000 }, voice: "marin" } } } });
    expect(await p).toMatchObject({ status: "unavailable" });
    for (const delta of ["!bad", "AAAA=", ""]) {
      const f = realtime(), pending = f.start(); f.socket.event({ type: "response.output_audio.delta", response_id: "response-a", delta });
      expect(await pending).toMatchObject({ reason: "protocol" });
    }
    const delta = Buffer.alloc(750000).toString("base64");
    const huge = realtime(), pending = huge.start();
    for (let n = 0; n < 4; n++) huge.socket.event({ type: "response.output_audio.delta", response_id: "response-a", delta });
    expect(await pending).toMatchObject({ reason: "limit" });
    const ended = realtime(), end = ended.start(); ended.socket.event({ type: "response.output_audio.done", response_id: "response-a" });
    ended.finish(); expect(await end).toMatchObject({ reason: "protocol" });
  });

  it("denies bad inputs or credentials and catches connection failures without raw details", async () => {
    const f = realtime();
    for (const change of [{ voice: "unknown" }, { text: "" }, { text: "!" }, { text: "x".repeat(601) }, { maximumOutputTokens: 2049 }]) {
      expect(await f.client.synthesize({ ...f.input, ...change })).toMatchObject({ reason: "invalid-input", dispatch: "not-started" });
    }
    expect(f.connect).not.toHaveBeenCalled();
    const missing = realtime({ credentials: () => undefined }); expect(await missing.client.synthesize(missing.input)).toMatchObject({ reason: "credentials" });
    const broken = realtime({ connect: () => { throw Error("private-connection-detail"); } });
    expect(await broken.client.synthesize(broken.input)).toEqual({ status: "unavailable", dispatch: "attempted", reason: "transport" });
    let allowed = true; const revoked = realtime({ admit: () => allowed }), pending = revoked.start(); allowed = false; revoked.finish();
    expect(await pending).toMatchObject({ reason: "admission" });
  });

  it("handles native byte frames, padding and harmless protocol events without changing audio", async () => {
    for (const length of [961, 962]) {
      const f = realtime(), pending = f.start();
      f.socket.event({ type: "session.created" });
      f.socket.emit("message", new TextEncoder().encode(JSON.stringify({ type: "response.output_audio.delta", response_id: "response-a", delta: Buffer.alloc(length).toString("base64") })));
      if (length % 2) f.socket.event({ type: "response.output_audio.delta", response_id: "response-a", delta: "AA==" });
      f.socket.event({ type: "response.output_audio.done", response_id: "response-a" });
      f.socket.event({ type: "response.output_audio_transcript.done", response_id: "response-a", transcript: f.input.text });
      f.socket.event({ type: "response.done", response: { id: "response-a", status: "completed", usage: { input_tokens: 10, output_tokens: 21, total_tokens: 31, input_token_details: { text_tokens: 10, audio_tokens: 0 }, output_token_details: { text_tokens: 1, audio_tokens: 20 } } } });
      expect(await pending).toMatchObject({ status: "completed" });
      f.socket.emit("open"); f.finish(); // Late callbacks cannot produce a second result.
    }
  });

  it("withholds every unaccountable modality, output overrun and incomplete playback result", async () => {
    const base = { input_tokens: 10, output_tokens: 21, total_tokens: 31, input_token_details: { text_tokens: 10, audio_tokens: 0 }, output_token_details: { text_tokens: 1, audio_tokens: 20 } };
    for (const usage of [
      { ...base, input_tokens: -1 },
      { ...base, input_tokens: 11, total_tokens: 32 },
      { ...base, output_token_details: { text_tokens: 2, audio_tokens: 20 } },
      { ...base, input_tokens: 125953, total_tokens: 125974, input_token_details: { text_tokens: 125953, audio_tokens: 0 } },
      { ...base, output_tokens: 257, total_tokens: 267, output_token_details: { text_tokens: 1, audio_tokens: 256 } },
      { ...base, input_token_details: { text_tokens: 9, audio_tokens: 1 } },
      { ...base, input_token_details: { text_tokens: 9, audio_tokens: 0, image_tokens: 1 } },
    ]) {
      const f = realtime(), pending = f.start(); f.finish(f.input.text, usage);
      expect(await pending).toMatchObject({ status: "unavailable", reason: "response" });
    }
    for (const event of [
      { type: "response.created", response: { id: "again" } },
      { type: "response.output_audio_transcript.done", response_id: "response-a", transcript: 42 },
      { type: "response.output_audio_transcript.done", response_id: "response-a", transcript: "x".repeat(1201) },
      { type: "response.done", response: { id: "response-a", status: "completed", usage: base } },
    ]) {
      const f = realtime(), pending = f.start(); f.socket.event(event);
      expect(await pending).toMatchObject({ status: "unavailable" });
    }
  });

  it("closes malformed, oversized and failed sockets without exposing their payloads", async () => {
    for (const raw of [42, "x".repeat(1048577), new Uint8Array(1048577), "not-json"]) {
      const f = realtime(), pending = f.start(); f.socket.emit("message", raw);
      expect(await pending).toMatchObject({ status: "unavailable" });
    }
    for (const event of ["close", "error"]) {
      const f = realtime(), pending = f.start(); f.socket.emit(event, Error("private-detail"));
      expect(await pending).toEqual({ status: "unavailable", dispatch: "attempted", reason: "transport" });
    }
    const send = realtime(); send.socket.send = () => { throw Error("private"); };
    const pending = send.client.synthesize(send.input); send.socket.emit("open"); expect(await pending).toMatchObject({ reason: "transport" });
    const terminate = realtime(); terminate.socket.terminate = () => { throw Error("private"); };
    const completed = terminate.start(); terminate.finish(); expect(await completed).toMatchObject({ status: "completed" });
  });
});
