"""One small interface for three AI companies: Anthropic (Claude), OpenAI (GPT) and Google (Gemini).

    brain = Brain("claude", system="You fly a drone.", tools=TOOLS)
    reply = brain.ask("Take off to 10 m")       # reply.text, reply.calls
    reply = brain.send_results(results)          # after we ran the tools

Each company formats messages and tool calls in its own way.
The three small classes below translate, so the rest of our code stays the same.
Your keys go in a file called .env (see .env.example).
"""
import base64
import json
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()

MODELS = {
    "claude": "claude-opus-5-5",
    "gpt": "gpt-6.3-astra",
    "gemini": "gemini-3.8-flash",
}


@dataclass
class Call:
    id: str
    name: str
    args: dict


@dataclass
class Reply:
    text: str
    calls: list = field(default_factory=list)


class Claude:
    def __init__(self, model, system, tools):
        import anthropic
        self.client = anthropic.Anthropic()
        self.model, self.system, self.history = model, system, []
        self.tools = [{"name": t["name"], "description": t["description"],
                       "input_schema": t["parameters"]} for t in tools]
        self.tokens = 0

    def _image(self, photo):
        return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                            "data": base64.b64encode(photo).decode()}}

    def _next(self):
        extra = {"tools": self.tools} if self.tools else {}
        r = self.client.messages.create(model=self.model, max_tokens=4096, system=self.system,
                                        messages=self.history, **extra)
        self.tokens += r.usage.input_tokens + r.usage.output_tokens
        self.history.append({"role": "assistant", "content": r.content})
        text = "".join(b.text for b in r.content if b.type == "text")
        calls = [Call(b.id, b.name, b.input) for b in r.content if b.type == "tool_use"]
        return Reply(text, calls)

    def ask(self, text, photo=None):
        content = [{"type": "text", "text": text}] + ([self._image(photo)] if photo else [])
        self.history.append({"role": "user", "content": content})
        return self._next()

    def send_results(self, results):
        content = []
        for call, text, photo in results:
            parts = [{"type": "text", "text": text}] + ([self._image(photo)] if photo else [])
            content.append({"type": "tool_result", "tool_use_id": call.id, "content": parts})
        self.history.append({"role": "user", "content": content})
        return self._next()


class GPT:
    def __init__(self, model, system, tools):
        import openai
        self.client = openai.OpenAI()
        self.model, self.system, self.history = model, system, []
        self.tools = [{"type": "function", "name": t["name"], "description": t["description"],
                       "parameters": t["parameters"]} for t in tools]
        self.tokens = 0

    def _image(self, photo):
        return {"type": "input_image",
                "image_url": "data:image/jpeg;base64," + base64.b64encode(photo).decode()}

    def _next(self):
        extra = {"tools": self.tools} if self.tools else {}
        r = self.client.responses.create(model=self.model, instructions=self.system,
                                         input=self.history, **extra)
        self.tokens += r.usage.input_tokens + r.usage.output_tokens
        self.history += [item.model_dump(exclude_none=True) for item in r.output]
        calls = [Call(o.call_id, o.name, json.loads(o.arguments))
                 for o in r.output if o.type == "function_call"]
        return Reply(r.output_text, calls)

    def ask(self, text, photo=None):
        content = [{"type": "input_text", "text": text}] + ([self._image(photo)] if photo else [])
        self.history.append({"role": "user", "content": content})
        return self._next()

    def send_results(self, results):
        photos = []
        for call, text, photo in results:
            self.history.append({"type": "function_call_output", "call_id": call.id, "output": text})
            if photo:
                photos.append(self._image(photo))
        if photos:  # GPT gets the photos in a normal message right after the results
            self.history.append({"role": "user", "content": [
                {"type": "input_text", "text": "Here is the photo from look()."}] + photos})
        return self._next()


class Gemini:
    def __init__(self, model, system, tools):
        from google import genai
        from google.genai import types
        self.types = types
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                                   http_options=types.HttpOptions(api_version="v1beta"))
        self.model, self.history = model, []
        declarations = [types.FunctionDeclaration(name=t["name"], description=t["description"],
                                                  parameters_json_schema=t["parameters"]) for t in tools]
        self.config = types.GenerateContentConfig(
            system_instruction=system,
            tools=[types.Tool(function_declarations=declarations)] if tools else None,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
        self.tokens = 0

    def _image(self, photo):
        return self.types.Part.from_bytes(data=photo, mime_type="image/jpeg")

    def _next(self):
        r = self.client.models.generate_content(model=self.model, contents=self.history,
                                                config=self.config)
        self.tokens += r.usage_metadata.total_token_count or 0
        content = r.candidates[0].content
        self.history.append(content)
        parts = content.parts or []
        text = "".join(p.text for p in parts if p.text and not p.thought)
        calls = [Call(p.function_call.id or p.function_call.name, p.function_call.name,
                      dict(p.function_call.args or {})) for p in parts if p.function_call]
        return Reply(text, calls)

    def ask(self, text, photo=None):
        parts = [self.types.Part.from_text(text=text)] + ([self._image(photo)] if photo else [])
        self.history.append(self.types.Content(role="user", parts=parts))
        return self._next()

    def send_results(self, results):
        parts = []
        for call, text, photo in results:
            parts.append(self.types.Part.from_function_response(name=call.name, response={"result": text}))
            if photo:
                parts.append(self._image(photo))
        self.history.append(self.types.Content(role="user", parts=parts))
        return self._next()


def Brain(name, system="", tools=()):
    """Make a brain for 'claude', 'gpt' or 'gemini'."""
    classes = {"claude": Claude, "gpt": GPT, "gemini": Gemini}
    return classes[name](MODELS[name], system, list(tools))
