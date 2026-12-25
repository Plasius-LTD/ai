import { createSchema, field } from "@plasius/schema";
import type { FieldBuilder, SchemaShape } from "@plasius/schema";

export const completionSchema = createSchema(
  {
    id: field
      .string()
      .description("A unique ID for this completion")
      .version("1.0"),
    type: field
      .string()
      .description("The type of completion (e.g. 'chat', 'text', 'speech')")
      .version("1.0"),
    model: field
      .string()
      .description("The model used to generate this completion")
      .version("1.0"),
    durationMs: field
      .number()
      .description("How long the AI task took in milliseconds")
      .version("1.0"),
    createdAt: field
      .string()
      .description("ISO timestamp when the completion was created")
      .version("1.0"),
    partitionKey: field
      .string()
      .description("User or system identifier that made the request")
      .version("1.0")
      .internal(),
    usage: field
      .object<Record<string, FieldBuilder<number>>>({} as SchemaShape)
      .description("Optional usage metrics like token count or cost")
      .version("1.0")
      .optional()
      .as<Record<string, number>>(),
  },
  "completion",
  {
    version: "1.0",
    piiEnforcement: "none",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface Completion {
  id: string;
  partitionKey: string;
  type: string;
  model: string;
  durationMs: number;
  createdAt: string;
  usage?: Record<string, number>;
}

export const chatCompletionSchema = createSchema(
  {
    message: field
      .string()
      .description("The response from the AI")
      .version("1.0"),
    outputUser: field
      .string()
      .description("The 'actor' who is chatting")
      .version("1.0"),
  },
  "chatCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface ChatCompletion extends Completion {
  message: string;
  outputUser: string;
}

export const textCompletionSchema = createSchema(
  {
    message: field
      .string()
      .description("The response from the AI")
      .version("1.0"),
  },
  "textCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface TextCompletion extends Completion {
  message: string;
}

export const imageCompletionSchema = createSchema(
  {
    url: field
      .string()
      .description("The response from the AI")
      .version("1.0")
      .as<URL>(),
  },
  "imageCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface ImageCompletion extends Completion {
  url: URL;
}

export const speechCompletionSchema = createSchema(
  {
    url: field
      .string()
      .description("The response from the AI")
      .version("1.0")
      .as<URL>(),
  },
  "speechCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface SpeechCompletion extends Completion {
  url: URL;
}

export const videoCompletionSchema = createSchema(
  {
    url: field
      .string()
      .description("The response from the AI")
      .version("1.0")
      .as<URL>(),
  },
  "videoCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface VideoCompletion extends Completion {
  url: URL;
}

export const modelCompletionSchema = createSchema(
  {
    modelId: field
      .string()
      .description("Identifier for the generated model")
      .version("1.0"),
    artifactUrl: field
      .string()
      .description("Optional URL to a generated model artifact")
      .version("1.0")
      .optional()
      .as<URL>(),
  },
  "modelCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface ModelCompletion extends Completion {
  modelId: string;
  artifactUrl?: URL;
}

export const balanceCompletionSchema = createSchema(
  {
    balance: field.number().description("Current balance").version("1.0"),
  },
  "balanceCompletion",
  {
    version: "1.0",
    table: "completions",
    schemaValidator: () => {
      return true;
    },
  }
);

export interface BalanceCompletion extends Completion {
  balance: number;
}

export enum AICapability {
  Chat,
  Text,
  Speech,
  Image,
  Video,
  Balance,
  Model,
}

export interface AIPlatform {
  canHandle?: (
    userId: string,
    capabilities: AICapability[]
  ) => Promise<boolean>;
  chatWithAI: (
    userId: string,
    input: string,
    context: string,
    model: string
  ) => Promise<ChatCompletion>;
  synthesizeSpeech: (
    userId: string,
    input: string,
    voice: string,
    context: string,
    model: string
  ) => Promise<SpeechCompletion>;
  transcribeSpeech: (
    userId: string,
    input: Buffer,
    context: string,
    model: string
  ) => Promise<TextCompletion>;
  generateImage: (
    userId: string,
    input: string,
    context: string,
    model: string
  ) => Promise<ImageCompletion>;
  produceVideo: (
    userId: string,
    imput: string,
    image: URL,
    context: string,
    model: string
  ) => Promise<VideoCompletion>;
  generateModel: (
    userId: string,
    input: string,
    context: string,
    model: string
  ) => Promise<ModelCompletion>;
  checkBalance: (userId: string) => Promise<BalanceCompletion>;
  currentBalance: number;
}

export type {
  HttpClientPolicy,
} from "./http-resilience.js";
export type {
  ProviderBalance,
  VideoGenerationRequest,
  VideoGenerationResult,
  VideoJobResult,
  VideoJobState,
  VideoProviderAdapter,
  VideoProviderRequestContext,
} from "./video-provider-adapter.js";
export { createHttpVideoProviderAdapter } from "./video-provider-adapter.js";
export type {
  AdapterBalanceRequest,
  AdapterChatRequest,
  AdapterGenerateImageRequest,
  AdapterGenerateModelRequest,
  AdapterPlatformProps,
  AdapterRequestContext,
  AdapterSynthesizeSpeechRequest,
  AdapterTranscribeSpeechRequest,
  AdapterVideoRequest,
  AICapabilityAdapter,
} from "./adapter-platform.js";
export { createAdapterPlatform } from "./adapter-platform.js";
export type { VideoProviderPlatformProps } from "./video-provider-platform.js";
export type { VideoProviderPlatform } from "./video-provider-platform.js";
export { VIDEO_PROVIDER_PLATFORM_HARDENING_FEATURE_FLAG } from "./video-provider-platform.js";
export { createVideoProviderPlatform } from "./video-provider-platform.js";
export type { OpenAIAdapterOptions } from "./openai-adapter.js";
export { createOpenAIAdapter } from "./openai-adapter.js";
export { createOpenAIResponsesClient } from "./openai-responses-client.js";
export type {
  OpenAIResponsesClientOptions,
  OpenAIResponsesContext,
  OpenAIResponsesCountResult,
  OpenAIResponsesCredentials,
  OpenAIResponsesFailure,
  OpenAIResponsesFailureReason,
  OpenAIResponsesModelsResult,
  OpenAIResponsesTextRequest,
  OpenAIResponsesTextResult,
  OpenAIResponsesUsage,
  OpenAITextMessage,
} from "./openai-responses-client.js";
export type { GeminiAdapterOptions } from "./gemini-adapter.js";
export { createGeminiAdapter } from "./gemini-adapter.js";
export type { GrokAdapterOptions } from "./grok-adapter.js";
export { createGrokAdapter } from "./grok-adapter.js";
export type { MetaAIAdapterOptions } from "./meta-ai-adapter.js";
export { createMetaAIAdapter } from "./meta-ai-adapter.js";
export type { PixelverseAdapterOptions } from "./pixelverse-adapter.js";
export { createPixelverseAdapter } from "./pixelverse-adapter.js";
