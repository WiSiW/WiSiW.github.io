---
title: 【Langchain】Langchian的基本使用
date: 2026-02-22 11:44:05
tags:
  - LangChain
  - LLM
---


# 【Langchain】Langchian的基本使用

## 安装

## 模型初始化

## 模型调用

### invoke
阻塞式，一次性返回完整结果，适用于问答、批处理任务、无需实时反馈的场景

### stream
流式输出，实时返回每个token，适用于聊天机器人、长文本生成的场景

### batch
批量处理多个输入，适用于高并发，需要同时处理大量请求的场景

### ainvoke
非阻塞式，能提高系统吞吐量。适用于高并发web应用、IO密集型任务

### asteam
非阻塞式，能提高系统吞吐量。适用于高并发web应用、IO密集型任务

### abatch
非阻塞式，能提高系统吞吐量。适用于高并发web应用、IO密集型任务


## 字典列表

### 多轮对话

### 消息对象列表

消息类 | 格式 | 作用
SystemMessage | `{"role": "system", ...}` | 系统提示
HumanMessage | `{"role": "user", ...}` | 用户输入
AIMessage | `{"role": "assistant", ...}` | AI回复
ToolMessage | `{"role": "tool", "tool_call_id: "", ...}` | 



```python
from rich import print as rprint
from langchain_ollama import ChatOllama
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage,
    ToolMessage
)
from langchain_core.callbacks import StdOutCallbackHandler
from langchain_core.tools import tool
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import BaseModel, Field
handler = StdOutCallbackHandler()

llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class WeatherInput(BaseModel):
    city: str = Field(
        description="具体的城市",
        default="北京"
    )

@tool(parse_docstring=True, description="获取天气", args_schema=WeatherInput)
def get_weather(city: str):
    """
    获取天气
    """
    return city + "还不错"

# rprint(convert_to_openai_tool(get_weather))

model_width_tool = llm.bind_tools([get_weather])

list = [
    SystemMessage(content="你是一位问答助手"),
    HumanMessage(
        content="获取上海天气",
    )
]
res = model_width_tool.invoke(input=list)

for tool_call in res.tool_calls:
    if tool_call["name"] == 'get_weather':
        msg = get_weather.invoke(tool_call)
        rprint(msg)
        list.append(msg)

res = llm.invoke(list)
rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'上海还不错'</span>, <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>, <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'b89de321-fe59-49ea-a923-f25e58f0e612'</span><span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
    <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
    <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
    <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-23T07:42:16.9745068Z'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
        <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">19246402900</span>,
        <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">318518500</span>,
        <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">148</span>,
        <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">979156000</span>,
        <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">105</span>,
        <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">17929512000</span>,
        <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2075a-c05d-79c3-8c27-00d00c1fd29c-0'</span>,
    <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'上海'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'dbe971cf-fb26-47eb-97a3-eef7789b469c'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
    <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">148</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">105</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">253</span><span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




```python
from rich import print as rprint
from langchain_ollama import ChatOllama
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage,
    ToolMessage
)
from langchain_core.callbacks import StdOutCallbackHandler
from langchain_core.tools import tool
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import BaseModel, Field
handler = StdOutCallbackHandler()

llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class Person(BaseModel):
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

output_model = llm.with_structured_output(Person, include_raw=True)

list = [
    SystemMessage(content="你是一位问答助手"),
    HumanMessage(
        content="小王是一名全栈工程师",
    )
]
res = output_model.invoke(input=list)

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'raw'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'{\n  "name": "小王",\n  "age": "She is a full-stack engineer, so her age is not specified here. </span>
<span style="color: #008000; text-decoration-color: #008000">However, full-stack engineers can be of any age and are typically in their 20s to 40s, depending on experience and </span>
<span style="color: #008000; text-decoration-color: #008000">career path. If you have a specific question about her, feel free to ask!"\n}'</span>,
        <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-23T09:18:09.0171673Z'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
            <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">67692565400</span>,
            <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">275881400</span>,
            <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">332</span>,
            <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1153256000</span>,
            <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">77</span>,
            <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">13875230000</span>,
            <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a207b1-c80a-7f70-8398-c3a80e4794a2-0'</span>,
        <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
        <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
        <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">332</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">77</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">409</span><span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parsed'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Person</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小王'</span>,
        <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'She is a full-stack engineer, so her age is not specified here. However, full-stack engineers can be </span>
<span style="color: #008000; text-decoration-color: #008000">of any age and are typically in their 20s to 40s, depending on experience and career path. If you have a specific </span>
<span style="color: #008000; text-decoration-color: #008000">question about her, feel free to ask!'</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parsing_error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
<span style="font-weight: bold">}</span>
</pre>


