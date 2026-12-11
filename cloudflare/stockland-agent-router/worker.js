const DEFAULT_MODEL = "@cf/zai-org/glm-4.7-flash";
const CHAT_PATH = "/v1/chat/completions";
const HEALTH_PATH = "/health";
const MAX_BODY_BYTES = 1048576;
const MAX_COMPLETION_TOKENS = 512;

function json(body, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      ...extraHeaders
    }
  });
}

function constantTimeEqual(left, right) {
  const a = new TextEncoder().encode(String(left || ""));
  const b = new TextEncoder().encode(String(right || ""));
  let difference = a.length ^ b.length;
  const length = Math.max(a.length, b.length);
  for (let index = 0; index < length; index += 1) {
    difference |= (a[index] || 0) ^ (b[index] || 0);
  }
  return difference === 0;
}

function allowedModel(model, env) {
  if (typeof model !== "string" || model.length > 180 || !/^@cf\/[A-Za-z0-9][A-Za-z0-9._/-]*$/.test(model)) {
    return false;
  }
  const configured = String(env.ALLOWED_MODELS || DEFAULT_MODEL)
    .split(",")
    .map((entry) => entry.trim())
    .filter(Boolean);
  return configured.includes(model);
}

function normalizeCompletion(result, model) {
  const root = result && result.result && typeof result.result === "object" ? result.result : result;
  const sourceChoice = Array.isArray(root && root.choices) ? root.choices[0] : null;
  const sourceMessage = sourceChoice && sourceChoice.message && typeof sourceChoice.message === "object"
    ? sourceChoice.message
    : {};
  const toolCalls = Array.isArray(sourceMessage.tool_calls)
    ? sourceMessage.tool_calls.slice(0, 32).map((call) => ({
        id: String(call.id || ""),
        type: "function",
        function: {
          name: String((call.function && call.function.name) || ""),
          arguments: typeof (call.function && call.function.arguments) === "string"
            ? call.function.arguments
            : JSON.stringify((call.function && call.function.arguments) || {})
        }
      }))
    : [];
  let content = typeof sourceMessage.content === "string" ? sourceMessage.content : null;
  if (null === content && typeof (root && root.response) === "string") {
    content = root.response;
  }
  if (null === content && toolCalls.length === 0) {
    throw new Error("provider_incomplete_output");
  }
  const finishReason = toolCalls.length
    ? "tool_calls"
    : String((sourceChoice && sourceChoice.finish_reason) || "stop");
  const message = { role: "assistant", content };
  if (toolCalls.length) message.tool_calls = toolCalls;
  const usage = root && root.usage && typeof root.usage === "object"
    ? {
        prompt_tokens: Number(root.usage.prompt_tokens || 0),
        completion_tokens: Number(root.usage.completion_tokens || 0),
        total_tokens: Number(root.usage.total_tokens || 0)
      }
    : undefined;
  const response = {
    id: String((root && root.id) || ("stockland-" + crypto.randomUUID())),
    object: "chat.completion",
    created: Number((root && root.created) || Math.floor(Date.now() / 1000)),
    model,
    choices: [{ index: 0, message, finish_reason: finishReason }]
  };
  if (usage) response.usage = usage;
  return response;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === HEALTH_PATH && request.method === "GET") {
      return json({
        status: "ok",
        service: "Stockland optional Workers AI provider router",
        api: "OpenAI Chat Completions",
        default_model: DEFAULT_MODEL,
        function_calling: true
      });
    }
    if (url.pathname !== CHAT_PATH) {
      return json({ error: { message: "Route not found", type: "not_found" } }, 404);
    }
    if (request.method !== "POST") {
      return json({ error: { message: "POST is required", type: "method_not_allowed" } }, 405, { allow: "POST" });
    }

    const expectedKey = String(env.STOCKLAND_ROUTER_API_KEY || "");
    const authorization = String(request.headers.get("authorization") || "");
    const suppliedKey = authorization.startsWith("Bearer ") ? authorization.slice(7).trim() : "";
    if (expectedKey.length < 48 || !constantTimeEqual(suppliedKey, expectedKey)) {
      return json({ error: { message: "Authentication required", type: "authentication_error" } }, 401);
    }
    if (!(request.headers.get("content-type") || "").toLowerCase().includes("application/json")) {
      return json({ error: { message: "Content-Type must be application/json", type: "invalid_request_error" } }, 415);
    }
    const declaredLength = Number(request.headers.get("content-length") || 0);
    if (declaredLength > MAX_BODY_BYTES) {
      return json({ error: { message: "Request body is too large", type: "request_too_large" } }, 413);
    }

    let body;
    try {
      const raw = await request.text();
      if (new TextEncoder().encode(raw).byteLength > MAX_BODY_BYTES) {
        return json({ error: { message: "Request body is too large", type: "request_too_large" } }, 413);
      }
      body = JSON.parse(raw);
    } catch (_) {
      return json({ error: { message: "A valid JSON object is required", type: "invalid_request_error" } }, 400);
    }
    if (!body || typeof body !== "object" || Array.isArray(body)
      || !Array.isArray(body.messages) || body.messages.length < 1 || body.messages.length > 80
      || (body.tools !== undefined && (!Array.isArray(body.tools) || body.tools.length > 64))) {
      return json({ error: { message: "The chat request schema is invalid", type: "invalid_request_error" } }, 400);
    }
    if (body.stream === true) {
      return json({ error: { message: "Streaming is not enabled on this ERP route", type: "unsupported_feature" } }, 400);
    }

    const model = String(body.model || env.DEFAULT_MODEL || DEFAULT_MODEL);
    if (!allowedModel(model, env)) {
      return json({ error: { message: "This model is not in the router allowlist", type: "model_not_allowed" } }, 400);
    }
    const requestedTokens = Number(body.max_completion_tokens ?? body.max_tokens ?? MAX_COMPLETION_TOKENS);
    if (!Number.isFinite(requestedTokens) || requestedTokens < 1) {
      return json({ error: { message: "max_tokens must be a positive number", type: "invalid_request_error" } }, 400);
    }
    const input = { ...body };
    delete input.model;
    delete input.api_key;
    delete input.stream;
    delete input.max_tokens;
    input.max_completion_tokens = Math.min(Math.floor(requestedTokens), MAX_COMPLETION_TOKENS);
    input.stream = false;
    input.reasoning_effort = "low";
    input.chat_template_kwargs = {
      ...(body.chat_template_kwargs && typeof body.chat_template_kwargs === "object" ? body.chat_template_kwargs : {}),
      enable_thinking: false
    };
    if (Array.isArray(input.tools) && input.tools.length) {
      input.parallel_tool_calls = false;
    }

    try {
      const raw = await env.AI.run(model, input);
      const completion = normalizeCompletion(raw, model);
      return json(completion);
    } catch (_) {
      // Do not log prompts, ERP data, credentials, model reasoning, or provider response bodies.
      return json({
        error: {
          message: "Workers AI could not complete this request. Check the model, daily Neuron allowance and request format.",
          type: "provider_error"
        }
      }, 502);
    }
  }
};
