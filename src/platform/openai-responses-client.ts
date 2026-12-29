/** Server-only credentials. Neither the client nor its results serialize these. */
export interface OpenAIResponsesCredentials {
  readonly apiKey: string;
  readonly projectId: string;
}
export interface OpenAITextMessage {
  readonly role: "system" | "developer" | "user" | "assistant";
  readonly content: string;
}
export interface OpenAIResponsesContext {
  readonly deadlineAtMs: number;
  readonly signal: AbortSignal;
}
export interface OpenAIResponsesTextRequest extends OpenAIResponsesContext {
  readonly model: string;
  readonly messages: readonly OpenAITextMessage[];
  readonly maximumOutputTokens: number;
  /** Explicit small-model latency/cost policy. Omit to retain the legacy default. */
  readonly reasoningEffort?: "none";
}
export interface OpenAIResponsesClientOptions {
  readonly credentials: () => OpenAIResponsesCredentials | undefined;
  readonly fetchFn?: typeof fetch;
  readonly now?: () => number;
}
export type OpenAIResponsesFailureReason =
  | "invalid-input"
  | "credentials"
  | "deadline"
  | "cancelled"
  | "transport"
  | "http"
  | "budget"
  | "rate-limit"
  | "response"
  | "limit";
export interface OpenAIResponsesFailure {
  readonly status: "unavailable";
  readonly dispatch: "not-started" | "attempted";
  readonly reason: OpenAIResponsesFailureReason;
}
export interface OpenAIResponsesUsage {
  readonly inputTokens: number;
  readonly outputTokens: number;
  readonly totalTokens: number;
}
export type OpenAIResponsesTextResult =
  | OpenAIResponsesFailure
  | {
      readonly status: "completed";
      readonly dispatch: "attempted";
      readonly text: string;
      readonly model: string;
      readonly usage: OpenAIResponsesUsage;
    };
export type OpenAIResponsesModelsResult =
  | OpenAIResponsesFailure
  | {
      readonly status: "completed";
      readonly dispatch: "attempted";
      readonly modelIds: readonly string[];
    };
export type OpenAIResponsesCountResult =
  | OpenAIResponsesFailure
  | {
      readonly status: "completed";
      readonly dispatch: "attempted";
      readonly inputTokens: number;
      readonly model: string;
    };

class Failed extends Error {
  constructor(readonly reason: OpenAIResponsesFailureReason) {
    super(reason);
  }
}
const fail = (reason: OpenAIResponsesFailureReason): never => {
  throw new Failed(reason);
};
const isCount = (n: unknown): n is number =>
  Number.isSafeInteger(n) && (n as number) >= 0;
const isId = (s: unknown): s is string =>
  typeof s === "string" && /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,255}$/.test(s);
const object = (value: unknown): Record<string, unknown> => {
  if (!value || typeof value !== "object" || Array.isArray(value))
    return fail("response");
  return value as Record<string, unknown>;
};

/** Bounded additive Responses protocol. Host rollout, knowledge and budget
 * reservation precede invocation. An attempted request may have incurred cost,
 * even when its transport is cancelled or its response cannot be validated.
 * Legacy OpenAI/Grok/Meta capability adapters remain unchanged.
 */
export function createOpenAIResponsesClient(
  options: OpenAIResponsesClientOptions,
) {
  const credentials = options.credentials;
  const fetchFn = options.fetchFn ?? fetch;
  const now = options.now ?? (() => performance.now());

  const snapshotText = (input: OpenAIResponsesTextRequest) => {
    if (
      !isId(input.model) ||
      !isCount(input.maximumOutputTokens) ||
      input.maximumOutputTokens < 1 ||
      input.maximumOutputTokens > 4096 ||
      (input.reasoningEffort !== undefined && input.reasoningEffort !== "none") ||
      !Array.isArray(input.messages) ||
      input.messages.length < 1 ||
      input.messages.length > 64
    )
      return fail("invalid-input");
    const messages = input.messages.map((message) => {
      if (
        !message ||
        Object.keys(message).some(
          (key) => !["role", "content"].includes(key),
        ) ||
        !["system", "developer", "user", "assistant"].includes(message.role) ||
        typeof message.content !== "string" ||
        !message.content.trim()
      )
        return fail("invalid-input");
      return Object.freeze({ role: message.role, content: message.content });
    });
    if (
      new TextEncoder().encode(JSON.stringify(messages)).byteLength >
      96 * 1024
    )
      return fail("limit");
    return Object.freeze({
      model: input.model,
      messages: Object.freeze(messages),
      maximumOutputTokens: input.maximumOutputTokens,
      ...(input.reasoningEffort === "none" ? { reasoningEffort: "none" as const } : {}),
    });
  };

  async function invoke<T>(
    context: OpenAIResponsesContext,
    path: "responses" | "models" | "responses/input_tokens",
    body: unknown,
    parse: (value: unknown) => T,
  ): Promise<T | OpenAIResponsesFailure> {
    let attempted = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let reader: ReadableStreamDefaultReader<Uint8Array> | undefined;
    let removeAbort = () => {};
    const controller = new AbortController();
    try {
      const deadlineAtMs = context.deadlineAtMs;
      const signal = context.signal;
      const startedAtMs = now();
      if (
        !Number.isFinite(deadlineAtMs) ||
        !Number.isFinite(startedAtMs) ||
        deadlineAtMs - startedAtMs > 120000 ||
        !signal ||
        typeof signal.addEventListener !== "function"
      )
        return fail("invalid-input");
      const check = () => {
        if (signal.aborted) return fail("cancelled");
        const current = now();
        if (
          !Number.isFinite(current) ||
          current < startedAtMs ||
          current >= deadlineAtMs
        )
          return fail("deadline");
      };
      check();
      let auth: OpenAIResponsesCredentials | undefined;
      try {
        auth = credentials();
      } catch {
        return fail("credentials");
      }
      if (
        !auth ||
        typeof auth.apiKey !== "string" ||
        !auth.apiKey.trim() ||
        /[\r\n]/.test(auth.apiKey) ||
        !isId(auth.projectId)
      )
        return fail("credentials");
      const headers = Object.freeze({
        Authorization: "Bearer " + auth.apiKey.trim(),
        "OpenAI-Project": auth.projectId,
        "Content-Type": "application/json",
      });
      const encoded = body === undefined ? undefined : JSON.stringify(body);
      check();
      const stopped = new Promise<never>((_resolve, reject) => {
        const stop = (reason: "deadline" | "cancelled") => {
          controller.abort();
          void reader?.cancel().catch(() => {});
          reject(new Failed(reason));
        };
        const abort = () => stop("cancelled");
        signal.addEventListener("abort", abort, { once: true });
        removeAbort = () => signal.removeEventListener("abort", abort);
        timer = setTimeout(
          () => stop("deadline"),
          Math.max(1, deadlineAtMs - now()),
        );
      });
      check();
      const work = async () => {
        attempted = true;
        const response = await fetchFn("https://api.openai.com/v1/" + path, {
          method: path === "models" ? "GET" : "POST",
          headers,
          redirect: "error",
          signal: controller.signal,
          ...(encoded === undefined ? {} : { body: encoded }),
        });
        let handedToReader = false;
        try {
          check();
          if (controller.signal.aborted) return fail("cancelled");
          if (response.redirected) return fail("http");
          if (!response.body) return fail("response");
          const maximum = response.ok ? 1024 * 1024 : 65536;
          if (Number(response.headers.get("content-length")) > maximum)
            return fail("limit");
          reader = response.body.getReader();
          handedToReader = true;
          const chunks: Uint8Array[] = [];
          let bytes = 0;
          for (;;) {
            const next = await reader.read();
            check();
            if (controller.signal.aborted) return fail("cancelled");
            if (next.done) break;
            bytes += next.value.byteLength;
            if (bytes > maximum) return fail("limit");
            chunks.push(next.value);
          }
          const buffer = new Uint8Array(bytes);
          let offset = 0;
          for (const chunk of chunks) {
            buffer.set(chunk, offset);
            offset += chunk.byteLength;
          }
          let value: unknown;
          try {
            value = JSON.parse(
              new TextDecoder("utf-8", { fatal: true }).decode(buffer),
            );
          } catch {
            return fail(response.ok ? "response" : "http");
          }
          if (!response.ok) {
            const code = object(object(value).error).code;
            if (["project_spend_limit_exceeded", "api_key_spend_limit_exceeded", "organization_usage_limit_exceeded", "insufficient_quota"].includes(String(code))) return fail("budget");
            return fail(response.status === 429 ? "rate-limit" : "http");
          }
          const result = parse(value);
          check();
          return result;
        } finally {
          if (!handedToReader) {
            try { void response.body?.cancel().catch(() => {}); }
            catch { /* A late response cannot escape as a raw provider error. */ }
          }
        }
      };
      return await Promise.race([work(), stopped]);
    } catch (error) {
      return Object.freeze({
        status: "unavailable",
        dispatch: attempted ? "attempted" : "not-started",
        reason: error instanceof Failed ? error.reason : "transport",
      });
    } finally {
      if (timer !== undefined) clearTimeout(timer);
      removeAbort();
      controller.abort();
      void reader?.cancel().catch(() => {});
    }
  }

  const invalid = (): OpenAIResponsesFailure =>
    Object.freeze({
      status: "unavailable",
      dispatch: "not-started",
      reason: "invalid-input",
    });
  return Object.freeze({
    async completeText(
      input: OpenAIResponsesTextRequest,
    ): Promise<OpenAIResponsesTextResult> {
      let request: ReturnType<typeof snapshotText>;
      try {
        request = snapshotText(input);
      } catch {
        return invalid();
      }
      return invoke(
        input,
        "responses",
        {
          model: request.model,
          input: request.messages,
          max_output_tokens: request.maximumOutputTokens,
          store: false,
          tools: [],
          tool_choice: "none",
          service_tier: "default",
          ...(request.reasoningEffort === "none" ? { reasoning: { effort: "none" } } : {}),
        },
        (value) => {
          const result = object(value);
          if (
            result.status !== "completed" ||
            result.error != null ||
            result.incomplete_details != null ||
            result.model !== request.model ||
            !Array.isArray(result.output) ||
            !result.output.length
          )
            return fail("response");
          const texts: string[] = [];
          for (const item of result.output) {
            const message = object(item);
            if (message.type === "reasoning") continue;
            if (
              message.type !== "message" ||
              message.role !== "assistant" ||
              !Array.isArray(message.content)
            )
              return fail("response");
            for (const entry of message.content) {
              const content = object(entry);
              if (
                content.type !== "output_text" ||
                typeof content.text !== "string"
              )
                return fail("response");
              texts.push(content.text);
            }
          }
          const text = texts.join("\n").trim();
          if (!text || text.length > 12000) return fail("limit");
          const usage = object(result.usage);
          if (
            !isCount(usage.input_tokens) ||
            !isCount(usage.output_tokens) ||
            !isCount(usage.total_tokens) ||
            usage.output_tokens > request.maximumOutputTokens ||
            usage.total_tokens !== usage.input_tokens + usage.output_tokens
          )
            return fail("response");
          return Object.freeze({
            status: "completed" as const,
            dispatch: "attempted" as const,
            text,
            model: request.model,
            usage: Object.freeze({
              inputTokens: usage.input_tokens,
              outputTokens: usage.output_tokens,
              totalTokens: usage.total_tokens,
            }),
          });
        },
      );
    },
    async countInputTokens(
      input: OpenAIResponsesTextRequest,
    ): Promise<OpenAIResponsesCountResult> {
      let request: ReturnType<typeof snapshotText>;
      try {
        request = snapshotText(input);
      } catch {
        return invalid();
      }
      return invoke(
        input,
        "responses/input_tokens",
        { model: request.model, input: request.messages, tools: [] },
        (value) => {
          const result = object(value);
          if (
            result.object !== "response.input_tokens" ||
            !isCount(result.input_tokens)
          )
            return fail("response");
          return Object.freeze({
            status: "completed" as const,
            dispatch: "attempted" as const,
            inputTokens: result.input_tokens,
            model: request.model,
          });
        },
      );
    },
    async listModels(
      input: OpenAIResponsesContext,
    ): Promise<OpenAIResponsesModelsResult> {
      return invoke(input, "models", undefined, (value) => {
        const result = object(value);
        if (!Array.isArray(result.data) || result.data.length > 2000)
          return fail("response");
        const ids = result.data.map((entry) => object(entry).id);
        if (!ids.every(isId)) return fail("response");
        return Object.freeze({
          status: "completed" as const,
          dispatch: "attempted" as const,
          modelIds: Object.freeze([...new Set(ids)].sort()),
        });
      });
    },
  });
}
