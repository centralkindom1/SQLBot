from typing import Any, Dict, Iterator, Optional, cast, Mapping
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    AIMessageChunk,
    BaseMessage,
    BaseMessageChunk,
    ChatMessageChunk,
    FunctionMessageChunk,
    HumanMessageChunk,
    SystemMessageChunk,
)
from langchain_core.messages.tool import tool_call_chunk
from langchain_core.outputs import ChatGenerationChunk
from langchain_core.outputs.chat_generation import ChatGeneration
from langchain_core.runnables import RunnableConfig, ensure_config
from langchain_core.language_models import LanguageModelInput

def _convert_delta_to_message_chunk(
        _dict: Mapping[str, Any], default_class: type
) -> BaseMessageChunk:
    id_ = _dict.get("id")
    role = cast(str, _dict.get("role"))
    content = cast(str, _dict.get("content") or "")
    additional_kwargs: dict = {}
    reasoning_content = _dict.get('reasoning_content')
    if not reasoning_content:
        reasoning_content = _dict.get('reasoning')
    if reasoning_content:
        additional_kwargs['reasoning_content'] = reasoning_content

    if _dict.get("function_call"):
        function_call = dict(_dict["function_call"])
        if "name" in function_call and function_call["name"] is None:
            function_call["name"] = ""
        additional_kwargs["function_call"] = function_call

    tool_call_chunks = []
    if raw_tool_calls := _dict.get("tool_calls"):
        additional_kwargs["tool_calls"] = raw_tool_calls
        try:
            tool_call_chunks = [
                tool_call_chunk(
                    name=rtc["function"].get("name"),
                    args=rtc["function"].get("arguments"),
                    id=rtc.get("id"),
                    index=rtc["index"],
                )
                for rtc in raw_tool_calls
            ]
        except KeyError:
            pass

    if role == "user" or default_class == HumanMessageChunk:
        return HumanMessageChunk(content=content, id=id_)
    elif role == "assistant" or default_class == AIMessageChunk:
        return AIMessageChunk(
            content=content,
            additional_kwargs=additional_kwargs,
            id=id_,
            tool_call_chunks=tool_call_chunks,
        )
    elif role in ("system", "developer") or default_class == SystemMessageChunk:
        return SystemMessageChunk(content=content, id=id_, additional_kwargs=additional_kwargs)
    else:
        return default_class(content=content, id=id_)

class BaseChatOpenAI(ChatOpenAI):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.usage_metadata: dict = {}

    def _stream(self, *args: Any, **kwargs: Any) -> Iterator[ChatGenerationChunk]:
        kwargs['stream_usage'] = True
        for chunk in super()._stream(*args, **kwargs):
            if hasattr(chunk.message, 'usage_metadata') and chunk.message.usage_metadata is not None:
                self.usage_metadata = chunk.message.usage_metadata
            yield chunk

class LLMFactory:
    @staticmethod
    def create_llm(config):
        if config.model_type in ["openai", "vllm", "tongyi"]:
            return BaseChatOpenAI(
                model=config.model_name,
                api_key=config.api_key or 'Empty',
                base_url=config.api_base_url,
                streaming=True,
                **config.additional_params
            )
        else:
            raise ValueError(f"Unsupported model type: {config.model_type}")
