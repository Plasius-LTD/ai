import { describe, expect, it, vi } from "vitest";
import { createOpenAIResponsesClient } from "../src/platform/index.js";

const completed = () => ({
  id: "response-fixture",
  model: "fixture-model",
  status: "completed",
  output: [
    {
      type: "message",
      role: "assistant",
      content: [{ type: "output_text", text: "The lantern is lit." }],
    },
  ],
  usage: { input_tokens: 20, output_tokens: 8, total_tokens: 28 },
});
const request = () => ({
  model: "fixture-model",
  maximumOutputTokens: 64,
  messages: [
    { role: "system" as const, content: "Only use known facts." },
    { role: "user" as const, content: "Is the lantern lit?" },
  ],
  deadlineAtMs: performance.now() + 250,
  signal: new AbortController().signal,
});
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "content-type": "application/json" },
  });
function fixture(fetchFn = vi.fn<typeof fetch>(async () => json(completed()))) {
  return {
    fetchFn,
    client: createOpenAIResponsesClient({
      credentials: () => ({
        apiKey: "synthetic-test-key",
        projectId: "proj_fixture",
      }),
      fetchFn,
    }),
  };
}

describe("bounded OpenAI Responses client", () => {
  it("cancels an unread response delivered after a noncooperative fetch deadline", async () => {
    let release!: (response: Response) => void;
    const cancelled = vi.fn();
    const f = fixture(vi.fn<typeof fetch>(() => new Promise(resolve => { release = resolve; })));
    expect(await f.client.completeText({ ...request(), deadlineAtMs: performance.now() + 5 })).toMatchObject({ reason: "deadline" });
    release(new Response(new ReadableStream({ cancel: cancelled })));
    await new Promise<void>(resolve => setTimeout(resolve, 0));
    expect(cancelled).toHaveBeenCalledTimes(1);
  });
  it("supports explicit no-reasoning policy and rejects unsupported overrides before I/O", async () => {
    const f = fixture();
    expect(await f.client.completeText({ ...request(), reasoningEffort: "none" })).toMatchObject({ status: "completed" });
    expect(JSON.parse(String(f.fetchFn.mock.calls[0]?.[1]?.body))).toMatchObject({ reasoning: { effort: "none" }, service_tier: "default", tools: [] });
    expect(await f.client.completeText({ ...request(), reasoningEffort: "max" } as never)).toMatchObject({ dispatch: "not-started", reason: "invalid-input" });
    expect(f.fetchFn).toHaveBeenCalledTimes(1);
  });

  it("reports provider billing limits as fixed safe reasons without retry", async () => {
    for (const code of ["project_spend_limit_exceeded", "api_key_spend_limit_exceeded", "organization_usage_limit_exceeded", "insufficient_quota"]) {
      const f = fixture(vi.fn<typeof fetch>(async () => json({ error: { code, message: "private-detail" } }, 429)));
      expect(await f.client.completeText(request())).toEqual({ status: "unavailable", dispatch: "attempted", reason: "budget" });
      expect(f.fetchFn).toHaveBeenCalledTimes(1);
    }
    const rate = fixture(vi.fn<typeof fetch>(async () => json({ error: { code: "rate_limit_exceeded" } }, 429)));
    expect(await rate.client.completeText(request())).toMatchObject({ reason: "rate-limit" });
  });
  it("preserves project, selected model and message roles without tools or API storage", async () => {
    const s = fixture(),
      input = request();
    const result = await s.client.completeText(input);
    expect(result).toEqual({
      status: "completed",
      dispatch: "attempted",
      text: "The lantern is lit.",
      model: "fixture-model",
      usage: { inputTokens: 20, outputTokens: 8, totalTokens: 28 },
    });
    expect(Object.isFrozen(result)).toBe(true);
    const [url, init] = s.fetchFn.mock.calls[0];
    expect(url).toBe("https://api.openai.com/v1/responses");
    expect(init?.redirect).toBe("error");
    expect(new Headers(init?.headers).get("Authorization")).toBe(
      "Bearer synthetic-test-key",
    );
    expect(new Headers(init?.headers).get("OpenAI-Project")).toBe(
      "proj_fixture",
    );
    expect(JSON.parse(init?.body as string)).toEqual({
      model: input.model,
      input: input.messages,
      max_output_tokens: 64,
      store: false,
      tools: [],
      tool_choice: "none",
      service_tier: "default",
    });
    expect(s.fetchFn).toHaveBeenCalledTimes(1);
    expect(JSON.stringify({ client: s.client, result })).not.toMatch(
      /synthetic-test-key|proj_fixture|Authorization/,
    );
  });
  it("keeps history detached from caller mutations during asynchronous credential lookup", async () => {
    const input = request(),
      fetchFn = vi.fn<typeof fetch>(async () => json(completed()));
    const client = createOpenAIResponsesClient({
      credentials: () => {
        input.messages[1].content = "substituted";
        return { apiKey: "synthetic-test-key", projectId: "proj_fixture" };
      },
      fetchFn,
    });
    expect((await client.completeText(input)).status).toBe("completed");
    expect(
      JSON.parse(fetchFn.mock.calls[0][1]?.body as string).input[1].content,
    ).toBe("Is the lantern lit?");
  });
  it("does not dispatch expired, aborted, malformed or oversized input", async () => {
    const s = fixture(),
      aborted = new AbortController();
    aborted.abort();
    for (const input of [
      { ...request(), deadlineAtMs: performance.now() - 1 },
      { ...request(), signal: aborted.signal },
      { ...request(), model: " " },
      { ...request(), maximumOutputTokens: 0 },
      { ...request(), maximumOutputTokens: 4097 },
      { ...request(), messages: [] },
      { ...request(), messages: [{ role: "tool", content: "forged" }] },
      {
        ...request(),
        messages: [{ role: "user", content: "界".repeat(40000) }],
      },
      {
        ...request(),
        messages: [{ role: "user", content: "hello", extra: "ignored" }],
      },
    ])
      expect(
        await s.client.completeText(input as ReturnType<typeof request>),
      ).toMatchObject({ status: "unavailable", dispatch: "not-started" });
    expect(s.fetchFn).not.toHaveBeenCalled();
  });
  it("requires usable credentials and never projects thrown credential/provider details", async () => {
    const fetchFn = vi.fn<typeof fetch>(async () => {
      throw Error("synthetic-private-provider-detail");
    });
    for (const credentials of [
      () => undefined,
      () => ({ apiKey: "", projectId: "proj_fixture" }),
      () => ({ apiKey: "synthetic-test-key", projectId: "bad\r\nheader" }),
      () => {
        throw Error("synthetic-private-credential-detail");
      },
    ]) {
      const client = createOpenAIResponsesClient({ credentials, fetchFn });
      const result = await client.completeText(request());
      expect(result).toMatchObject({
        status: "unavailable",
        dispatch: "not-started",
      });
      expect(JSON.stringify(result)).not.toMatch(
        /synthetic-private|synthetic-test-key/,
      );
    }
    expect(fetchFn).not.toHaveBeenCalled();
    const result = await fixture(fetchFn).client.completeText(request());
    expect(result).toMatchObject({
      status: "unavailable",
      dispatch: "attempted",
    });
    expect(JSON.stringify(result)).not.toContain("synthetic-private");
  });
  it("rejects a requested deadline beyond the transport ceiling before dispatch", async () => {
    const fetchFn = vi.fn<typeof fetch>(async () => json(completed()));
    const client = createOpenAIResponsesClient({
      credentials: () => ({
        apiKey: "synthetic-test-key",
        projectId: "proj_fixture",
      }),
      fetchFn,
      now: () => 100,
    });
    expect(
      await client.completeText({ ...request(), deadlineAtMs: 120101 }),
    ).toMatchObject({
      status: "unavailable",
      dispatch: "not-started",
      reason: "invalid-input",
    });
    expect(fetchFn).not.toHaveBeenCalled();
    expect(
      (await client.completeText({ ...request(), deadlineAtMs: 120100 }))
        .status,
    ).toBe("completed");
  });
  it("rejects completed responses carrying an error or incomplete marker", async () => {
    for (const value of [
      { ...completed(), error: { code: "fixture" } },
      { ...completed(), incomplete_details: { reason: "max_output_tokens" } },
    ]) {
      expect(
        await fixture(
          vi.fn<typeof fetch>(async () => json(value)),
        ).client.completeText(request()),
      ).toMatchObject({ status: "unavailable", dispatch: "attempted" });
    }
  });
  it("rejects noncompleted, refused, wrong-model, nontext and invalid-usage responses", async () => {
    const invalid = [
      { ...completed(), status: "incomplete" },
      { ...completed(), model: "other-model" },
      {
        ...completed(),
        output: [{ type: "function_call", name: "change-world" }],
      },
      {
        ...completed(),
        output: [
          {
            type: "message",
            role: "assistant",
            content: [{ type: "refusal", refusal: "fixture" }],
          },
        ],
      },
      { ...completed(), output: [] },
      {
        ...completed(),
        usage: { input_tokens: -1, output_tokens: 8, total_tokens: 7 },
      },
      {
        ...completed(),
        usage: { input_tokens: 20, output_tokens: 65, total_tokens: 85 },
      },
      {
        ...completed(),
        usage: { input_tokens: 20, output_tokens: 8, total_tokens: 1 },
      },
      { ...completed(), usage: undefined },
    ];
    for (const value of invalid) {
      const s = fixture(vi.fn<typeof fetch>(async () => json(value)));
      expect(await s.client.completeText(request())).toMatchObject({
        status: "unavailable",
        dispatch: "attempted",
      });
      expect(s.fetchFn).toHaveBeenCalledTimes(1);
    }
  });
  it("does not retry rate limits, invalid JSON, redirects or transport failures", async () => {
    for (const response of [
      json({ error: { message: "synthetic-private-error" } }, 429),
      new Response("not-json"),
      new Response("", {
        status: 302,
        headers: { location: "https://elsewhere.invalid" },
      }),
    ]) {
      const s = fixture(vi.fn<typeof fetch>(async () => response));
      const result = await s.client.completeText(request());
      expect(result).toMatchObject({
        status: "unavailable",
        dispatch: "attempted",
      });
      expect(s.fetchFn).toHaveBeenCalledTimes(1);
      expect(JSON.stringify(result)).not.toMatch(/synthetic-private|elsewhere/);
    }
  });
  it("bounds streaming response bytes and text length without truncating an accepted reply", async () => {
    for (const response of [
      new Response("x".repeat(1024 * 1024 + 1)),
      json({
        ...completed(),
        output: [
          {
            type: "message",
            role: "assistant",
            content: [{ type: "output_text", text: "x".repeat(12001) }],
          },
        ],
      }),
    ]) {
      const s = fixture(vi.fn<typeof fetch>(async () => response));
      expect(await s.client.completeText(request())).toMatchObject({
        status: "unavailable",
        dispatch: "attempted",
      });
    }
  });
  it("bounds a transport which ignores abort by the original whole-request deadline", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "performance"] });
    try {
      let signal: AbortSignal | null | undefined;
      const s = fixture(
        vi.fn<typeof fetch>(async (_url, init) => {
          signal = init?.signal;
          return new Promise<Response>(() => {});
        }),
      );
      const pending = s.client.completeText({
        ...request(),
        deadlineAtMs: performance.now() + 25,
      });
      await vi.advanceTimersByTimeAsync(24);
      expect(signal?.aborted).toBe(false);
      await vi.advanceTimersByTimeAsync(1);
      expect(await pending).toMatchObject({
        status: "unavailable",
        reason: "deadline",
        dispatch: "attempted",
      });
      expect(signal?.aborted).toBe(true);
      expect(s.fetchFn).toHaveBeenCalledTimes(1);
      expect(vi.getTimerCount()).toBe(0);
    } finally {
      vi.useRealTimers();
    }
  });
  it("does not refresh the deadline after headers and cancels an unresponsive body", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "performance"] });
    try {
      let cancelled = false;
      const stream = new ReadableStream<Uint8Array>({
        cancel() {
          cancelled = true;
        },
      });
      const s = fixture(vi.fn<typeof fetch>(async () => new Response(stream)));
      const pending = s.client.completeText({
        ...request(),
        deadlineAtMs: performance.now() + 25,
      });
      await vi.advanceTimersByTimeAsync(25);
      expect(await pending).toMatchObject({
        status: "unavailable",
        reason: "deadline",
        dispatch: "attempted",
      });
      expect(cancelled).toBe(true);
      expect(vi.getTimerCount()).toBe(0);
    } finally {
      vi.useRealTimers();
    }
  });
  it("relays caller cancellation and retains attempted billing status", async () => {
    const abort = new AbortController();
    let started!: () => void;
    const entered = new Promise<void>((resolve) => {
      started = resolve;
    });
    const s = fixture(
      vi.fn<typeof fetch>(async () => {
        started();
        return new Promise<Response>(() => {});
      }),
    );
    const pending = s.client.completeText({
      ...request(),
      signal: abort.signal,
    });
    await entered;
    abort.abort();
    expect(await pending).toMatchObject({
      status: "unavailable",
      reason: "cancelled",
      dispatch: "attempted",
    });
    expect(s.fetchFn).toHaveBeenCalledTimes(1);
  });
  it("discovers only bounded unique account model identifiers without inventing capabilities or prices", async () => {
    const s = fixture(
      vi.fn<typeof fetch>(async () =>
        json({
          data: [
            { id: "model-b", owned_by: "fixture" },
            { id: "model-a" },
            { id: "model-b" },
          ],
        }),
      ),
    );
    const result = await s.client.listModels({
      deadlineAtMs: performance.now() + 250,
      signal: new AbortController().signal,
    });
    expect(result).toEqual({
      status: "completed",
      dispatch: "attempted",
      modelIds: ["model-a", "model-b"],
    });
    expect(s.fetchFn.mock.calls[0][0]).toBe("https://api.openai.com/v1/models");
    expect(s.fetchFn.mock.calls[0][1]?.method).toBe("GET");
    expect(JSON.stringify(result)).not.toMatch(
      /owned_by|fixture|price|confidence/,
    );
    if (result.status !== "completed") throw Error("Discovery fixture failed");
    expect(Object.isFrozen(result.modelIds)).toBe(true);
  });
  it("counts the same model and role-preserving input before generation without output parameters", async () => {
    const s = fixture(
      vi.fn<typeof fetch>(async () =>
        json({ object: "response.input_tokens", input_tokens: 47 }),
      ),
    );
    const input = request();
    expect(await s.client.countInputTokens(input)).toEqual({
      status: "completed",
      dispatch: "attempted",
      model: input.model,
      inputTokens: 47,
    });
    expect(s.fetchFn.mock.calls[0][0]).toBe(
      "https://api.openai.com/v1/responses/input_tokens",
    );
    expect(JSON.parse(s.fetchFn.mock.calls[0][1]?.body as string)).toEqual({
      model: input.model,
      input: input.messages,
      tools: [],
    });
  });
  it("does not accept a token estimate with the wrong protocol type or unsafe count", async () => {
    for (const value of [
      { input_tokens: 47 },
      { object: "other", input_tokens: 47 },
      { object: "response.input_tokens", input_tokens: -1 },
      { object: "response.input_tokens", input_tokens: 1.5 },
    ]) {
      const s = fixture(vi.fn<typeof fetch>(async () => json(value)));
      expect(await s.client.countInputTokens(request())).toMatchObject({
        status: "unavailable",
        dispatch: "attempted",
        reason: "response",
      });
    }
  });
});
