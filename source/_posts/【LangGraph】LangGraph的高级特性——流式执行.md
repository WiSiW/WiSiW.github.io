---
title: 【LangGraph】LangGraph的高级特性——流式执行
date: 2026-12-01 11:44:05
tags:
  - LangGraph
  - 高级特性
  - 流式执行
---

# 【LangGraph】LangGraph的高级特性——流式执行

### 流式执行

**流式执行（`Streaming Execution`）**，是指程序在任务尚未全部完成时，就将执行过程中已经产生的中间结果、状态变化或事件持续输出给调用方，而不是等待整个任务结束后一次性返回最终结果。


`LangGraph` 的流式执行是指：状态图计算过程中，将节点输出、状态更新、消息增量、自定义事件或调试信息等写入流式队列，并在特定的时机将流式队列中的信息返还给调用者。

在同步执行中，这些数据最终进入内部的**同步流式队列**；在异步执行中，则进入对应的**异步队列**。调用方通过**迭代器**逐条消费这些数据，因此不必等到整张图执行完毕后再获得反馈。

### API

`LangGraph` 提供了两套流式执行 `API`

#### `stream/astream`

获取 `LangGraph` 执行过程中的业务数据或运行时数据

- `stream`：同步 `API`
- `astream`：异步 `API`

调用方通过 `stream_mode` 选择需要消费的内容，例如状态、节点更新、模型消息、自定义数据、检查点或任务事件。这是本章的重点。

`stream`与`astream`的区别

维度       | `stream()`                               | `astream()`
----------|-------------------------------------------|---
调用方式   | 同步迭代 `for chunk in graph.stream(...)` | 异步迭代 `async for chunk in graph.astream(...)`
运行环境   | 普通 Python 脚本                          | `asyncio` 事件循环（Jupyter、FastAPI 等）
参数与输出 | 相同 `stream_mode`，语义一致               | 相同 `stream_mode`，语义一致
适用场景   | 同步批处理、CLI 工具                       | `async` 服务端、结合其他异步 IO

#### `astream_events`

获取图运行过程中产生的 `Runnable` 标准事件（组件生命周期、父子调用关系、输入输出等）。

## `stream/astream`

`astream` 是 `stream` 的异步版本。二者使用相同的流模式，且在参数一致时，输出数据的语义和封装格式一致；区别主要在于调用方分别使用同步迭代和异步迭代进行消费。

### `stream_mode`

模式          | 输出内容                                               | 适用场景
--------------|-------------------------------------------------------|---
`values`      | 每个超步后的完整状态                                    | 需要完整状态快照
`updates`     | 节点产生的状态更新（增量）                              | 只关心节点输出变化
`messages`    | `messages` 状态字段的增量更新                           | LLM 对话流式输出
`checkpoints` | 检查点更新事件（需检查点存储器）                         | 持久化监控、中断调试
`tasks`       | 任务开始/结果事件（含触发通道、异常）                    | 运行时观测、任务追踪
`debug`       | `checkpoints` + `tasks` 的统一封装，附加超步编号、时间戳 | 调试排错
`custom`      | 节点/工具通过 `stream_writer` 主动写出的自定义数据       | 进度通知、阶段说明


#### `values`




```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    node_1_output: str
    node_2_output: str

def node_1(state: OverAllState) -> OverAllState:
    return {
        "node_1_output": "节点A的输出"
    }

def node_2(state: OverAllState) -> OverAllState:
    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", END)

graph = builder.compile()

from IPython.display import display
display(graph)

for chunk in graph.stream(
    {"initial_state": "初始状态"},
    stream_mode=["values"],
):
    rprint(chunk)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_2_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'values'</span>, <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">})</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'values'</span>, <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">})</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'values'</span>, <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">})</span>
</pre>



#### `updates`




```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    node_1_output: str
    node_2_output: str

def node_1(state: OverAllState) -> OverAllState:
    return {
        "node_1_output": "节点A的输出"
    }

def node_2(state: OverAllState) -> OverAllState:
    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", END)

graph = builder.compile()

from IPython.display import display
display(graph)

for chunk in graph.stream(
    {"initial_state": "初始状态"},
    stream_mode=["updates"],
):
    rprint(chunk)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_4_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'updates'</span>, <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">}})</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'updates'</span>, <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}})</span>
</pre>



#### `messages` 




```python
from langgraph.graph import StateGraph, START, END, MessagesState

from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

def node_llm(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    response = llm.invoke(messages)

    return {
        "messages": [response],
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("node_llm", node_llm)
builder.add_edge(START, "node_llm")
builder.add_edge("node_llm", END)

graph = builder.compile()

from IPython.display import display
display(graph)

for chunk in graph.stream(
        {
            "messages":[HumanMessage(content="你好!")]
        },
    stream_mode=["values","messages"],
):
    rprint(chunk)


```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_6_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'values'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好!'</span>,
                <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
                <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'21f2f21e-1ab1-4156-8c85-c002e6dfb0e3'</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'有什么'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'我可以'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'帮助'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你的'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'吗'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:26:44.0081338Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">17604059600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">251192700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">12</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">361249000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">112</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">16981008000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">12</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">112</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">124</span><span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>,
    <span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessageChunk</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_chunks</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">chunk_position</span>=<span style="color: #008000; text-decoration-color: #008000">'last'</span>
        <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langchain_chat_model'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_llm'</span>,<span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_llm'</span><span style="font-weight: bold">)</span>,
            <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_llm:550ca343-0f78-da74-8a15-2c1342ee4a7f'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_model_type'</span>: <span style="color: #008000; text-decoration-color: #008000">'chat'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'ls_temperature'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0.1</span>,
            <span style="color: #008000; text-decoration-color: #008000">'lc_versions'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'langchain-core'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.6.2'</span>, <span style="color: #008000; text-decoration-color: #008000">'langchain'</span>: <span style="color: #008000; text-decoration-color: #008000">'1.4.0'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'values'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好!'</span>,
                <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
                <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'21f2f21e-1ab1-4156-8c85-c002e6dfb0e3'</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好！有什么我可以帮助你的吗？'</span>,
                <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
                <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:26:44.0081338Z'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">17604059600</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">251192700</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">12</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">361249000</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">112</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">16981008000</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
                <span style="font-weight: bold">}</span>,
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a26b81-9de1-7463-b377-c7bcf7218a8f'</span>,
                <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
                <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
                <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">12</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">112</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">124</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>



#### `checkpoints`

`checkpoints` 模式依赖检查点存储器。它输出的是运行时构造的检查点事件，其结构接近 `get_state()` 返回的状态快照.



```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import interrupt, Command
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    parallel_node_1_1: str
    parallel_node_1_2: str
    node_2_output: str

def parallel_node_1_1(state: OverAllState) -> OverAllState:
    return {
        "parallel_node_1_1": "并行节点A-1的输出"
    }

def parallel_node_1_2(state: OverAllState) -> OverAllState:
    return {
        "parallel_node_1_2": "并行节点A-2的输出"
    }

def node_2(state: OverAllState) -> OverAllState:
    interrupt("hello")
    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("parallel_node_1_1", parallel_node_1_1)
builder.add_node("parallel_node_1_2", parallel_node_1_2)
builder.add_node("node_2", node_2)
builder.add_edge(START, "parallel_node_1_1")
builder.add_edge(START, "parallel_node_1_2")
builder.add_edge(["parallel_node_1_1", "parallel_node_1_2"], "node_2")
builder.add_edge("node_2", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "001"}}
for chunk in graph.stream(
    {"initial_state": "初始状态"},
    stream_mode=["checkpoints"],
    config=config
):
    rprint(chunk)

print('=' * 30, '-> 中断前后分界线 <-', '=' * 30)

for chunk in graph.stream(
    Command(resume=""),
    stream_mode=["checkpoints"],
    config=config
):
    rprint(chunk)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_8_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'checkpoints'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2248-6735-bfff-31a2fa2171fc'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">]</span>,
        <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
            <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'10ef41f7-5955-876e-5e0e-4ee98548a2f6'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'__start__'</span>, <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>, <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'checkpoints'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2254-6a5f-8000-b01e3757ac4a'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2248-6735-bfff-31a2fa2171fc'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>, <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span><span style="font-weight: bold">]</span>,
        <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
            <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1036f83f-2dad-802e-5c5d-3ffea049caf6'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>,
                <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">}</span>,
            <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'3041649b-794e-1ca2-b5f7-5a481dc7b0b3'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>,
                <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'checkpoints'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2265-6ba7-8001-7cf3ae873854'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2254-6a5f-8000-b01e3757ac4a'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">]</span>,
        <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
            <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'10db2e3e-d0ae-99ee-9c2c-bbd8edb6d137'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>, <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>, <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>



    ============================== -> 中断前后分界线 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'checkpoints'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2265-6ba7-8001-7cf3ae873854'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2254-6a5f-8000-b01e3757ac4a'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">]</span>,
        <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
            <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'10db2e3e-d0ae-99ee-9c2c-bbd8edb6d137'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">(</span>
                    <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'value'</span>: <span style="color: #008000; text-decoration-color: #008000">'hello'</span>, <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'d89d025e0cd9467dd4ff6208c9378600'</span>, <span style="color: #008000; text-decoration-color: #008000">'response_schema'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'checkpoints'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-228a-6595-8002-f533c4c215a1'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657c-2265-6ba7-8001-7cf3ae873854'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[]</span>,
        <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>



与`get_state_history()`的区别：

对比维度          | `get_state_history()` | `checkpoints` 流
------------------|----------------------|-----------------------------------------------
排序方式          | 时间倒序（最新在前）    | 超步编号升序（正向执行顺序）
顶层 `interrupts` | 有                    | **无**（中断信息附着在 `tasks[].interrupts` 中）

**中断时序说明**：检查点 `chunk` 在超步**第一阶段**输出，中断在**第二阶段**触发。因此中断发生时最新检查点仍为上一步（`step=1`），任务中断信息尚为空；恢复执行后第一阶段重新输出 `step=1` 检查点时，中断信息已被记录。

#### `tasks`

`tasks` 模式以任务为单位输出开始事件和结果事件。它比 `updates` 更偏向运行时观测：除了任务结果，还会暴露任务输入、触发通道、异常和中断信息。



```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    parallel_node_1_1: str
    parallel_node_1_2: str
    node_2_output: str

def parallel_node_1_1(state: OverAllState) -> OverAllState:
    return {
        "parallel_node_1_1": "并行节点A-1的输出"
    }

def parallel_node_1_2(state: OverAllState) -> OverAllState:
    return {
        "parallel_node_1_2": "并行节点A-2的输出"
    }

def node_2(state: OverAllState) -> OverAllState:
    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("parallel_node_1_1", parallel_node_1_1)
builder.add_node("parallel_node_1_2", parallel_node_1_2)
builder.add_node("node_2", node_2)
builder.add_edge(START, "parallel_node_1_1")
builder.add_edge(START, "parallel_node_1_2")
builder.add_edge(["parallel_node_1_1", "parallel_node_1_2"], "node_2")
builder.add_edge("node_2", END)

graph = builder.compile()

from IPython.display import display
display(graph)

for chunk in graph.stream(
    {"initial_state": "初始状态"},
    stream_mode=["tasks"]
):
    rprint(chunk)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_11_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0146ac51-8b4b-d8ac-f226-c39555949206'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:parallel_node_1_1'</span>,<span style="font-weight: bold">)</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b1438dbe-a3f4-9fe8-12f0-530f38795b28'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:parallel_node_1_2'</span>,<span style="font-weight: bold">)</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0146ac51-8b4b-d8ac-f226-c39555949206'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b1438dbe-a3f4-9fe8-12f0-530f38795b28'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'c3f49c2b-7343-c6f0-b109-b0cd1bf3ae17'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_2'</span>, <span style="color: #008000; text-decoration-color: #008000">'join:parallel_node_1_1+parallel_node_1_2:node_2'</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'c3f49c2b-7343-c6f0-b109-b0cd1bf3ae17'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[]</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>



任务 `chunk` 分为两类：

事件类型     | 产生时机                | 关键字段
------------|------------------------|---------------------------------------------------
任务开始事件 | 任务准备完毕，尚未执行   | `input`（任务输入）、`triggers`（触发通道）
任务结果事件 | 任务执行完成/失败/中断后 | `error`（异常，`None`=正常）、`result`、`interrupts`

并行任务时：所有**开始事件**（第一阶段）全部输出后，才出现**结果事件**（第二阶段）。

#### `debug`




```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import interrupt, Command
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    parallel_node_1_1: str
    parallel_node_1_2: str
    node_2_output: str

def parallel_node_1_1(state: OverAllState) -> OverAllState:
    return {
        "parallel_node_1_1": "并行节点A-1的输出"
    }

def parallel_node_1_2(state: OverAllState) -> OverAllState:
    return {
        "parallel_node_1_2": "并行节点A-2的输出"
    }

def node_2(state: OverAllState) -> OverAllState:
    interrupt("hello")
    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("parallel_node_1_1", parallel_node_1_1)
builder.add_node("parallel_node_1_2", parallel_node_1_2)
builder.add_node("node_2", node_2)
builder.add_edge(START, "parallel_node_1_1")
builder.add_edge(START, "parallel_node_1_2")
builder.add_edge(["parallel_node_1_1", "parallel_node_1_2"], "node_2")
builder.add_edge("node_2", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}
for chunk in graph.stream(
    {"initial_state": "初始状态"},
    stream_mode=["debug"],
    config=config
):
    rprint(chunk)

print('=' * 30, '-> 中断前后分界线 <-', '=' * 30)

for chunk in graph.stream(
    Command(resume=""),
    stream_mode=["debug"],
    config=config
):
    rprint(chunk)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_14_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.922052+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'checkpoint'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-de85-6702-bfff-6dc13e4f6ad8'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">]</span>,
            <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'e0a2a119-1a98-92a1-933e-db9226cc9731'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.927041+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'checkpoint'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-de91-6a68-8000-6f5c37b69c2a'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-de85-6702-bfff-6dc13e4f6ad8'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>, <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span><span style="font-weight: bold">]</span>,
            <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'502f8e88-ed32-e0bc-4f3b-585f6d97f535'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'71ccb814-5903-9ad4-610a-9803b98954dc'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.927041+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'502f8e88-ed32-e0bc-4f3b-585f6d97f535'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:parallel_node_1_1'</span>,<span style="font-weight: bold">)</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.927041+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'71ccb814-5903-9ad4-610a-9803b98954dc'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:parallel_node_1_2'</span>,<span style="font-weight: bold">)</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.938040+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task_result'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'502f8e88-ed32-e0bc-4f3b-585f6d97f535'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.939040+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task_result'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'71ccb814-5903-9ad4-610a-9803b98954dc'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.946036+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'checkpoint'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-dec2-6709-8001-c77454a2ab5c'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-de91-6a68-8000-6f5c37b69c2a'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">]</span>,
            <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2a7fef75-a982-e0a2-b2ae-7dbee87affff'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>, <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">()</span>, <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.946036+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2a7fef75-a982-e0a2-b2ae-7dbee87affff'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_2'</span>, <span style="color: #008000; text-decoration-color: #008000">'join:parallel_node_1_1+parallel_node_1_2:node_2'</span><span style="font-weight: bold">)</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.956299+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task_result'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2a7fef75-a982-e0a2-b2ae-7dbee87affff'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[{</span><span style="color: #008000; text-decoration-color: #008000">'value'</span>: <span style="color: #008000; text-decoration-color: #008000">'hello'</span>, <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'ea32281cc8c70d944ce45cecadb12e7c'</span>, <span style="color: #008000; text-decoration-color: #008000">'response_schema'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">}]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>



    ============================== -> 中断前后分界线 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.960302+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'checkpoint'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-dec2-6709-8001-c77454a2ab5c'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-de91-6a68-8000-6f5c37b69c2a'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">]</span>,
            <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2a7fef75-a982-e0a2-b2ae-7dbee87affff'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">(</span>
                        <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'value'</span>: <span style="color: #008000; text-decoration-color: #008000">'hello'</span>, <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'ea32281cc8c70d944ce45cecadb12e7c'</span>, <span style="color: #008000; text-decoration-color: #008000">'response_schema'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">}</span>,
                    <span style="font-weight: bold">)</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'state'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.960302+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2a7fef75-a982-e0a2-b2ae-7dbee87affff'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_2'</span>, <span style="color: #008000; text-decoration-color: #008000">'join:parallel_node_1_1+parallel_node_1_2:node_2'</span><span style="font-weight: bold">)</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.971262+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'task_result'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2a7fef75-a982-e0a2-b2ae-7dbee87affff'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'error'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #008000; text-decoration-color: #008000">'result'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'interrupts'</span>: <span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="color: #008000; text-decoration-color: #008000">'debug'</span>,
    <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'timestamp'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-12-12T18:14:53.972276+00:00'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'checkpoint'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'payload'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-df00-606e-8002-d5d1ee42db46'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'parent_config'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f657e-dec2-6709-8001-c77454a2ab5c'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'values'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_1'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-1的输出'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'parallel_node_1_2'</span>: <span style="color: #008000; text-decoration-color: #008000">'并行节点A-2的输出'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
            <span style="color: #008000; text-decoration-color: #008000">'next'</span>: <span style="font-weight: bold">[]</span>,
            <span style="color: #008000; text-decoration-color: #008000">'tasks'</span>: <span style="font-weight: bold">[]</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">)</span>
</pre>



`debug` 模式 = `checkpoints` + `tasks` 的统一封装，外层增加调试字段：

字段        | 含义
------------|:--
`step`      | 超步编号
`timestamp` | chunk 生成时间
`type`      | `checkpoint` / `task` / `task_result`
`payload`   | 对应模式下 chunk 的原始内容

chunk 输出顺序：每个超步第一阶段按 `准备任务 → 检查点日志 → 任务日志` 的顺序生成，因此任务 chunk 位于前后两个超步的检查点 chunk 之间。中断恢复时对应超步会重新执行，任务 chunk 会再次生成。

具体来说，`step=2` 的超步发生了中断，恢复运行时，`step=2` 会重新执行，其第一阶段会再次准备任务，并生成这一阶段的所有任务 `chunk`。


#### `custom`

`custom` 模式允许**节点或工具**主动写出自定义数据，调用方通过 `stream/astream` 消费这些数据。

它适合输出进度、阶段说明、外部 API 的增量结果等非状态数据。


##### 节点中写出内容

节点中写出内容通过 **`Runtime`** 实例的 **`stream_writer`**（也可通过 `get_stream_writer()` 获取，二者等效）。当 `stream_mode` 包含 `custom` 时，底层会定义 `stream_writer` 并注入 `Runtime`，相关源码：

定义 `stream_writer`

```python
if "custom" in stream_modes:
    def stream_writer(c: Any) -> None:
        stream.put((
            tuple(
                get_config()[CONF][CONFIG_KEY_CHECKPOINT_NS].split(
                    NS_SEP
                )[:-1]
            ),
            "custom",
            c,
        ))
```

创建 `Runtime` 实例

```python
runtime = Runtime(
    context=_coerce_context(self.context_schema, context),
    store=store,
    stream_writer=stream_writer,
    previous=None,
)
```



```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    node_1_output: str
    node_2_output: str

def node_1(state: OverAllState, runtime: Runtime) -> OverAllState:
    stream_writer = runtime.stream_writer
    stream_writer("节点 A 正在执行...")

    return {
        "node_1_output": "节点A的输出"
    }

def node_2(state: OverAllState, runtime: Runtime) -> OverAllState:
    stream_writer = runtime.stream_writer
    stream_writer("节点 B 正在执行...")

    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", END)

graph = builder.compile()

from IPython.display import display
display(graph)

for chunk in graph.stream(
    {"initial_state": "初始状态"},
    stream_mode=["custom"],
):
    rprint(chunk)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E6%B5%81%E5%BC%8F%E6%89%A7%E8%A1%8C_17_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'custom'</span>, <span style="color: #008000; text-decoration-color: #008000">'节点 A 正在执行...'</span><span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'custom'</span>, <span style="color: #008000; text-decoration-color: #008000">'节点 B 正在执行...'</span><span style="font-weight: bold">)</span>
</pre>



##### 工具中写出内容


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt.tool_node import ToolNode, ToolRuntime
from langgraph.runtime import Runtime
from langchain.tools import tool

from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool(parse_docstring=True)
def get_weather(city: str, runtime: ToolRuntime) -> str:
    """
    根据城市查询当日天气

    Args:
        city: 城市名称
    """
    stream_writer = runtime.stream_writer
    stream_writer(f"正在查询 {city} 今天的天气...")
    return f"{city} 今天天气不错"

tools = [get_weather]
llm_with_tools = llm.bind_tools(tools=tools)

def node_llm(state: MessagesState, runtime: Runtime) -> MessagesState:
    messages = state["messages"]
    response = llm_with_tools.invoke(messages)

    stream_writer = runtime.stream_writer
    stream_writer("正在执行 node_llm...")

    return {
        "messages": [response]
    }

def router(state: MessagesState) -> Literal["tool_node", END]:
    last_msg = state["messages"][-1]
    if last_msg.tool_calls:
        return "tool_node"
    return END

builder = StateGraph(state_schema=MessagesState)
builder.add_node("node_llm", node_llm)
builder.add_node("tool_node", ToolNode(tools=tools))
builder.add_edge(START, "node_llm")
builder.add_conditional_edges("node_llm", router, path_map=["tool_node", END])
builder.add_edge("tool_node", "node_llm")

graph = builder.compile()

from IPython.display import display
display(graph)

for chunk in graph.stream(
    {"messages": [HumanMessage("今天北京天气如何？")]},
    stream_mode=["custom"]
):
    rprint(chunk)

```


    ---------------------------------------------------------------------------

    ValueError                                Traceback (most recent call last)

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:997, in Pregel._repr_mimebundle_(self, **kwargs)
        993 def _repr_mimebundle_(self, **kwargs: Any) -> dict[str, Any]:
        994     """Mime bundle used by Jupyter to display the graph"""
        995     return {
        996         "text/plain": repr(self),
    --> 997         "image/png": self.get_graph().draw_mermaid_png(),
        998     }
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain_core\runnables\graph.py:695, in Graph.draw_mermaid_png(self, curve_style, node_colors, wrap_label_n_words, output_file_path, draw_method, background_color, padding, max_retries, retry_delay, frontmatter_config, base_url, proxies)
        685 from langchain_core.runnables.graph_mermaid import (  # noqa: PLC0415
        686     draw_mermaid_png,
        687 )
        689 mermaid_syntax = self.draw_mermaid(
        690     curve_style=curve_style,
        691     node_colors=node_colors,
        692     wrap_label_n_words=wrap_label_n_words,
        693     frontmatter_config=frontmatter_config,
        694 )
    --> 695 return draw_mermaid_png(
        696     mermaid_syntax=mermaid_syntax,
        697     output_file_path=output_file_path,
        698     draw_method=draw_method,
        699     background_color=background_color,
        700     padding=padding,
        701     max_retries=max_retries,
        702     retry_delay=retry_delay,
        703     proxies=proxies,
        704     base_url=base_url,
        705 )
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain_core\runnables\graph_mermaid.py:314, in draw_mermaid_png(mermaid_syntax, output_file_path, draw_method, background_color, padding, max_retries, retry_delay, base_url, proxies)
        308     img_bytes = asyncio.run(
        309         _render_mermaid_using_pyppeteer(
        310             mermaid_syntax, output_file_path, background_color, padding
        311         )
        312     )
        313 elif draw_method == MermaidDrawMethod.API:
    --> 314     img_bytes = _render_mermaid_using_api(
        315         mermaid_syntax,
        316         output_file_path=output_file_path,
        317         background_color=background_color,
        318         max_retries=max_retries,
        319         retry_delay=retry_delay,
        320         base_url=base_url,
        321         proxies=proxies,
        322     )
        323 else:
        324     supported_methods = ", ".join([m.value for m in MermaidDrawMethod])  # type: ignore[unreachable]
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain_core\runnables\graph_mermaid.py:484, in _render_mermaid_using_api(mermaid_syntax, output_file_path, background_color, file_type, max_retries, retry_delay, proxies, base_url)
        479     # For other status codes, fail immediately
        480     msg = (
        481         f"Failed to reach {base_url} API while trying to render "
        482         f"your graph. Status code: {response.status_code}.\n\n"
        483     ) + error_msg_suffix
    --> 484     raise ValueError(msg)
        486 except (requests.RequestException, requests.Timeout) as e:
        487     if attempt < max_retries:
        488         # Exponential backoff with jitter
    

    ValueError: Failed to reach https://mermaid.ink API while trying to render your graph. Status code: 400.
    
    To resolve this issue:
    1. Check your internet connection and try again
    2. Try with higher retry settings: `draw_mermaid_png(..., max_retries=5, retry_delay=2.0)`
    3. Use the Pyppeteer rendering method which will render your graph locally in a browser: `draw_mermaid_png(..., draw_method=MermaidDrawMethod.PYPPETEER)`



    <langgraph.graph.state.CompiledStateGraph at 0x1d475815a30>



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'custom'</span>, <span style="color: #008000; text-decoration-color: #008000">'正在执行 node_llm...'</span><span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'custom'</span>, <span style="color: #008000; text-decoration-color: #008000">'正在查询 北京 今天的天气...'</span><span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'custom'</span>, <span style="color: #008000; text-decoration-color: #008000">'正在执行 node_llm...'</span><span style="font-weight: bold">)</span>
</pre>



### 底层机制

流式处理分为三个阶段：

阶段     | 说明
--------|---
创建队列 | `stream()` 调用 `SyncQueue()` 创建 FIFO 队列，接收运行时写入的 chunk
生产     | 根据 `stream_mode`，在运行时的不同阶段将原始数据写入队列
消费     | 在两处调用 `_output()` 函数，按 FIFO 从队列取出数据 `yield` 给调用者：① `runner.tick()` 交还控制权时；② 超步循环结束后清空收尾

对 `messages` 和 `custom` 等需及时输出的模式，框架启用**等待器**，队列有新数据时立即交还控制权。


## `astream_events`

`astream_events` 用于异步获取图运行过程中产生的 **`Runnable` 标准事件**。它关注的是可执行组件的生命周期、父子调用关系、输入输出和元数据，而不是单纯返回图状态。


**`Runnable`接口**

`Runnable` 是 `LangChain` 与 `LangGraph` 生态的统一可执行对象协议（`langchain_core.runnables`），统一了模型、工具、Agent、节点和编译图等组件的调用方式。

方法                     | 说明
-------------------------|---
`invoke()` / `ainvoke()` | 同步/异步调用
`stream()` / `astream()` | 同步/异步流式执行
`astream_events()`       | 异步获取标准事件
`batch()`                | 批量执行

常见 `Runnable` 组件：`CompiledStateGraph`、`PromptTemplate`、`ChatModel`、`Tool`、`Retriever`、`RunnableSequence`。



**`Runnable`事件**

`Runnable` 执行过程会被框架转换为标准化事件，遵循 `on_<type>_<phase>` 命名规则：

阶段 | 事件后缀   | 含义
---  |-----------|---
开始 | `_start`  | 组件开始执行
中间 | `_stream` | 产生中间结果
结束 | `_end`    | 组件执行结束

类型（`<type>`）可为 `chain`、`chat_model`、`llm`、`tool`、`retriever`、`prompt` 等。并非所有类型都有三种事件——例如工具通常只有 `on_tool_start` 和 `on_tool_end`。


实际运行拿到的 **`Runnable` 事件** 示例如下

```json
{
    'event': 'on_chain_start',
    'data': {
        'input': {
            'initial_state': '初始状态'
        }
    },
    'name': 'LangGraph',
    'tags': [],
    'run_id': '019eeedd-9dfd-7400-b465-6b95f7292333',
    'metadata': {},
    'parent_ids': []
}
```


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rich import print as rprint

class OverAllState(TypedDict):
    initial_state: str
    node_1_output: str
    node_2_output: str

def node_1(state: OverAllState) -> OverAllState:
    return {
        "node_1_output": "节点A的输出"
    }

def node_2(state: OverAllState) -> OverAllState:
    return {
        "node_2_output": "节点B的输出"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", END)

graph = builder.compile()
async for chunk in graph.astream_events(
    {"initial_state": "初始状态"},
    version="v2"
):
    rprint(chunk)

```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_start'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span><span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_start'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'graph:step:1'</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e80d-7c91-b466-613a508c2cf0'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_1'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1:92de86ee-e15d-a03c-7842-0c246962f380'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_stream'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e80d-7c91-b466-613a508c2cf0'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'graph:step:1'</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_1'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1:92de86ee-e15d-a03c-7842-0c246962f380'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'chunk'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_end'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">}</span>, <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e80d-7c91-b466-613a508c2cf0'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'graph:step:1'</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_1'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_1:92de86ee-e15d-a03c-7842-0c246962f380'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_stream'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span><span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'chunk'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">}}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_start'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'graph:step:2'</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e81a-7c43-8b3d-47cb0026c0b4'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_2'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2:0f61fdb5-0d98-c743-9d5e-6c2eb86a966d'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_stream'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e81a-7c43-8b3d-47cb0026c0b4'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'graph:step:2'</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_2'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2:0f61fdb5-0d98-c743-9d5e-6c2eb86a966d'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'chunk'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_end'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}</span>,
        <span style="color: #008000; text-decoration-color: #008000">'input'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span><span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e81a-7c43-8b3d-47cb0026c0b4'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'graph:step:2'</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_node'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_triggers'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'branch:to:node_2'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_path'</span>: <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
        <span style="color: #008000; text-decoration-color: #008000">'langgraph_checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'node_2:0f61fdb5-0d98-c743-9d5e-6c2eb86a966d'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_stream'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span><span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'chunk'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}}}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'event'</span>: <span style="color: #008000; text-decoration-color: #008000">'on_chain_end'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'data'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'initial_state'</span>: <span style="color: #008000; text-decoration-color: #008000">'初始状态'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点A的输出'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'节点B的输出'</span><span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'run_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'01a26b86-e808-7671-aff7-553da6dd04af'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'tags'</span>: <span style="font-weight: bold">[]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'metadata'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'ls_integration'</span>: <span style="color: #008000; text-decoration-color: #008000">'langgraph'</span><span style="font-weight: bold">}</span>,
    <span style="color: #008000; text-decoration-color: #008000">'parent_ids'</span>: <span style="font-weight: bold">[]</span>
<span style="font-weight: bold">}</span>
</pre>



**事件分类**：纵向按生命周期分为 `on_xxx_start`（开始）、`on_xxx_stream`（中间结果）、`on_xxx_end`（结束）；横向按 `Runnable` 类型分为以下事件：

组件类型                 | 事件前缀                        | name 示例
-------------------------|--------------------------------|---
模型                     | `on_chat_model_*` / `on_llm_*` | `'[model name]'`
工具                     | `on_tool_*`（仅 start/end）     | `'some_tool'`
检索器                   | `on_retriever_*`                | `'[retriever name]'`
提示词模板                | `on_prompt_*`                  | `'[template_name]'`
通用（含编译图、普通节点） | `on_chain_*`                   | `'format_docs'` 等

**关键字段**：

字段         | 含义
-------------|----
`event`      | 事件类型
`run_id`     | 当前 Runnable 运行实例的唯一 ID
`name`       | 运行实例名称
`metadata`   | 运行相关元数据
`data`       | 事件输入/输出/中间结果
`parent_ids` | 从根运行实例到父运行实例的 ID 链（最外层 LangGraph 为空，子节点包含父 run_id）
