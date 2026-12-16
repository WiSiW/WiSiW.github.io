---
title: 【LangGraph】LangGraph的工具调用
date: 2026-12-03 11:44:05
tags:
  - LangGraph
  - 工具调用
---

# 【LangGraph】LangGraph的工具调用

## 1.1 工具节点的

工具是 `Agent` 扩展外部能力的重要组件之一。本节以最基础的 **`ReAct` 式工具调用循环**为例，分别介绍手动实现工具节点和使用预构建 `ToolNode` 两种方式。

手动实现有助于理解工具调用的基本流程：模型生成工具调用请求，工具节点根据名称查找并执行工具，再将执行结果封装成与原工具调用对应的 `ToolMessage`。不过，实际项目还需要处理参数校验、异常处理、运行时注入、并行执行以及 `Command` 传播等问题。

`ToolNode` 对这些通用逻辑进行了封装，适合在需要自定义图结构和工具调用流程的场景中使用。

### 手动处理工具调用



```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langchain.messages import HumanMessage, ToolMessage
from langchain.tools import tool
from langchain_ollama import ChatOllama

from loguru import logger

@tool(parse_docstring=True)
def get_weather(city: str) -> str:
    """
    查询指定城市的当日天气

    Args:
        city: 城市名称
    """
    return f"{city} 今天天气不错"

@tool(parse_docstring=True)
def get_news(home_or_abroad: bool) -> str:
    """
    查询国内外新闻

    Args:
        home_or_abroad: 查询国内还是国外新闻，True: 国内新闻，False：国外新闻
    """
    if home_or_abroad:
        return "Kimi 新模型发布"
    return "Anthropic 暂停新模型访问"

tools_by_name = {
    "get_weather": get_weather,
    "get_news": get_news
}
tools = [get_weather, get_news]

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

llm_with_tools = llm.bind_tools(tools=tools)

def node_llm(state: MessagesState) -> MessagesState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def node_tool(state: MessagesState) -> MessagesState:
    last_msg = state['messages'][-1]
    if not last_msg.tool_calls:
        return {}

    tool_msgs = []
    for tool_call in last_msg.tool_calls:
        tool = tools_by_name[tool_call["name"]]
        logger.info("工具 {} 被调用, 对应的 tool_call: {}", tool_call["name"], tool_call)
        tool_res = tool.invoke(tool_call["args"])
        tool_msg = ToolMessage(
            name = tool_call["name"],
            content = tool_res,
            tool_call_id = tool_call["id"]
        )
        tool_msgs.append(tool_msg)

    return {
        "messages": tool_msgs
    }

def router(state: MessagesState) -> Literal["node_tool", END]:
    if state['messages'][-1].tool_calls:
        return "node_tool"
    return END

builder = StateGraph(state_schema=MessagesState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", node_tool)
builder.add_edge(START, "node_llm")
builder.add_conditional_edges("node_llm", router, path_map=["node_tool", END])
builder.add_edge("node_tool", "node_llm")

graph = builder.compile()

from IPython.display import display
display(graph)

res = graph.invoke({"messages": [HumanMessage("今天北京天气如何？国内有哪些新闻")]})
for msg in res['messages']:
    msg.pretty_print()
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E5%B7%A5%E5%85%B7_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E5%B7%A5%E5%85%B7_1_0.png)
    


    [32m2026-12-13 01:42:28.110[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_tool[0m:[36m63[0m - [1m工具 get_weather 被调用, 对应的 tool_call: {'name': 'get_weather', 'args': {'city': '北京'}, 'id': 'bc691f63-e26e-4b88-accc-a47a3d4239ad', 'type': 'tool_call'}[0m
    [32m2026-12-13 01:42:28.112[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_tool[0m:[36m63[0m - [1m工具 get_news 被调用, 对应的 tool_call: {'name': 'get_news', 'args': {'home_or_abroad': True}, 'id': 'e15a6588-8350-40b3-9fff-663b32fddf7d', 'type': 'tool_call'}[0m
    

    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？国内有哪些新闻
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (bc691f63-e26e-4b88-accc-a47a3d4239ad)
     Call ID: bc691f63-e26e-4b88-accc-a47a3d4239ad
      Args:
        city: 北京
      get_news (e15a6588-8350-40b3-9fff-663b32fddf7d)
     Call ID: e15a6588-8350-40b3-9fff-663b32fddf7d
      Args:
        home_or_abroad: True
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气不错
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    Kimi 新模型发布
    ==================================[1m Ai Message [0m==================================
    
    今天北京天气晴朗，适合外出活动。国内新闻方面，Kimi新模型正式发布，该模型在自然语言处理领域展现了强大的能力，成为科技界关注的焦点。
    

**注意**：上述代码按照 `tool_calls` 的顺序串行执行工具，主要用于展示底层流程。`ToolNode` 在同步调用中可通过执行器并行处理多个工具调用，在异步调用中则使用 `asyncio.gather()` 并发执行。

### 用`ToolNode`处理工具调用

手动实现工具节点完成了以下工作：读取最后一条 `AIMessage` 中的 `tool_calls`，根据工具名称查找并执行对应工具，再把执行结果封装成与原工具调用一一对应的 `ToolMessage`。

这种实现适合帮助我们理解工具调用的基本流程，但它只覆盖了最简单的场景。实际项目还需要处理无效工具名、参数校验、异常处理、运行时参数注入、`Command` 传播以及多个工具调用的并行执行等问题。

`LangGraph` 提供了预构建的 `ToolNode`。只需传入工具列表，它便可以完成上述所有操作。


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt.tool_node import ToolNode
from langgraph.graph.message import MessagesState
from langchain.messages import HumanMessage
from langchain.tools import tool
from langchain_ollama import ChatOllama


@tool(parse_docstring=True)
def get_weather(city: str) -> str:
    """
    查询指定城市的当日天气

    Args:
        city: 城市名称
    """
    return f"{city} 今天天气不错"

@tool(parse_docstring=True)
def get_news(home_or_abroad: bool) -> str:
    """
    查询国内外新闻

    Args:
        home_or_abroad: 查询国内还是国外新闻，True: 国内新闻，False：国外新闻
    """
    if home_or_abroad:
        return "Kimi 新模型发布"
    return "Anthropic 暂停新模型访问"

tools = [get_weather, get_news]

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)
llm_with_tools = llm.bind_tools(tools=tools)

def node_llm(state: MessagesState) -> MessagesState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def router(state: MessagesState) -> Literal["node_tool", END]:
    if state['messages'][-1].tool_calls:
        return "node_tool"
    return END

builder = StateGraph(state_schema=MessagesState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", ToolNode(tools=tools))
builder.add_edge(START, "node_llm")
builder.add_conditional_edges("node_llm", router, path_map=["node_tool", END])
builder.add_edge("node_tool", "node_llm")

graph = builder.compile()

from IPython.display import display
display(graph)

res = graph.invoke({"messages": [HumanMessage("今天北京天气如何？国内有哪些新闻？")]})
for msg in res['messages']:
    msg.pretty_print()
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



    <langgraph.graph.state.CompiledStateGraph at 0x1aa473e62a0>


    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？国内有哪些新闻？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (0348c00d-6912-4458-81d3-5d9b7be7f2dc)
     Call ID: 0348c00d-6912-4458-81d3-5d9b7be7f2dc
      Args:
        city: 北京
      get_news (d98a2beb-0b8c-43ff-94e1-a91b90bcf880)
     Call ID: d98a2beb-0b8c-43ff-94e1-a91b90bcf880
      Args:
        home_or_abroad: True
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气不错
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    Kimi 新模型发布
    ==================================[1m Ai Message [0m==================================
    
    今天北京的天气很不错，适合外出活动哦！国内新闻方面，Kimi新模型的发布成为了热议话题，这款模型在多项技术指标上都有显著突破，值得关注。
    

上述代码使用：
```python
tools = [get_weather, get_news]

builder.add_node("node_tool", ToolNode(tools=tools))
```
代替：
```python
tools = [get_weather, get_news]

def node_tool(state: MessagesState) -> MessagesState:
    last_msg = state['messages'][-1]
    if not last_msg.tool_calls:
        return {}

    tool_msgs = []
    for tool_call in last_msg.tool_calls:
        tool = tools_by_name[tool_call["name"]]
        logger.info("工具 {} 被调用, 对应的 tool_call: {}", tool_call["name"], tool_call)
        tool_res = tool.invoke(tool_call["args"])
        tool_msg = ToolMessage(
            name = tool_call["name"],
            content = tool_res,
            tool_call_id = tool_call["id"]
        )
        tool_msgs.append(tool_msg)

    return {
        "messages": tool_msgs
    }
...
builder.add_node("node_tool", node_tool)
```

## 1.2 进阶用法

### `ToolRunTime`

`ToolRuntime` 是专门面向工具调用的运行时对象。

按照官方规范：

- 工具函数中存在名为 `runtime`
- 并且类型标注为 `ToolRuntime` 的参数时

底层运行时会在调用工具前自动注入 `ToolRuntime` 实例。根据源码实现，某些不规范的写法也能注入运行时实例，但并不规范，不推荐。

需要注意，`ToolRuntime` 与图节点中使用的 `langgraph.runtime.Runtime` 并不是同一个类型。前者额外提供了当前图状态、运行配置和工具调用 ID 等工具调用专属信息。

当前版本，`ToolRuntime` 的核心定义如下：

```python
@dataclass
class ToolRuntime(_DirectlyInjectedToolArg, Generic[ContextT, StateT]):
    state: StateT
    context: ContextT
    config: RunnableConfig
    stream_writer: StreamWriter
    tool_call_id: str | None
    store: BaseStore | None
```

- `state`：图状态，短期记忆
- `context`：运行时上下文
- `config`：运行时配置，包含元数据
- `stream_writer`：自定义流式输出写入器
- `tool_call_id`：工具调用 **`ID`**
- `store`：长期记忆

借助 `runtime`，工具可以访问上述所有资源。

### 在工具中更新状态

工具不仅可以返回普通结果，还可以返回 `Command(update=...)`，将业务结果写入图状态。

当工具由模型发起调用时，消息历史中的 `AIMessage.tool_calls` 必须紧跟与之匹配的 `ToolMessage`。

当工具返回普通结果时，`ToolNode` 会帮我们完成运行结果到 `ToolMessage` 的转换，并追加到消息列表。

但工具返回 `Command` 时，上述操作需要开发者完成，此时还应在 `Command.update` 的消息字段中写入对应的 `ToolMessage`。

如果同一轮并行执行的多个工具可能更新同一个普通状态字段，需要为该字段配置合适的归并函数；否则可能出现并发更新冲突。本例中的两个工具分别更新 `weather_res` 和 `news_res`，因此不存在该问题。



```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt.tool_node import ToolNode, ToolRuntime
from langgraph.types import Command
from langgraph.graph.message import MessagesState

from langchain.messages import HumanMessage, ToolMessage
from langchain.tools import tool
from langchain_ollama import ChatOllama

class OverAllState(MessagesState):
    weather_res: str
    news_res: str

@tool(parse_docstring=True)
def get_weather(city: str, runtime: ToolRuntime) -> Command:
    """
    查询指定城市的当日天气

    Args:
        city: 城市名称
    """
    res = f"{city} 今天天气不错"
    tool_call_id = runtime.tool_call_id
    tool_msg = ToolMessage(tool_call_id=tool_call_id, content=res)
    return Command(
        update = {
            "weather_res": res,
            "messages": [tool_msg]
        }
    )

@tool(parse_docstring=True)
def get_news(home_or_abroad: bool, runtime: ToolRuntime) -> Command:
    """
    查询国内外新闻

    Args:
        home_or_abroad: 查询国内还是国外新闻，True: 国内新闻，False：国外新闻
    """
    if home_or_abroad:
        res = "Kimi 新模型发布"
    else:
        res = "Anthropic 暂停新模型访问"
    tool_call_id = runtime.tool_call_id
    tool_msg = ToolMessage(tool_call_id=tool_call_id, content=res)
    return Command(
        update = {
            "news_res": res,
            "messages": [tool_msg]
        }
    )

tools = [get_weather, get_news]

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)
llm_with_tools = llm.bind_tools(tools=tools)

def node_llm(state: OverAllState) -> OverAllState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def router(state: OverAllState) -> Literal["node_tool", END]:
    if state['messages'][-1].tool_calls:
        return "node_tool"
    return END

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", ToolNode(tools=tools))
builder.add_edge(START, "node_llm")
builder.add_conditional_edges("node_llm", router, path_map=["node_tool", END])
builder.add_edge("node_tool", "node_llm")

graph = builder.compile()

from IPython.display import display
display(graph)

res = graph.invoke({"messages": [HumanMessage("今天北京天气如何？国内有哪些新闻？")]})
print('=' * 30, '-> messages <-', '=' * 30)
for msg in res.pop('messages'):
    msg.pretty_print()

print('=' * 30, '-> res without messages <-', '=' * 30)
print(res)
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



    <langgraph.graph.state.CompiledStateGraph at 0x1b7e9b2b6e0>


    ============================== -> messages <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？国内有哪些新闻？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (62560afb-c704-4ae6-86f0-07fecf8dd0ed)
     Call ID: 62560afb-c704-4ae6-86f0-07fecf8dd0ed
      Args:
        city: 北京
      get_news (c6801910-6a97-4914-baeb-a29e66507560)
     Call ID: c6801910-6a97-4914-baeb-a29e66507560
      Args:
        home_or_abroad: True
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气不错
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    Kimi 新模型发布
    ==================================[1m Ai Message [0m==================================
    
    今天北京的天气不错，适合外出活动。国内新闻方面，Kimi新模型正式发布，该模型在多项技术指标上实现了突破，成为近期科技领域的热点话题。
    ============================== -> res without messages <- ==============================
    {'weather_res': '北京 今天天气不错', 'news_res': 'Kimi 新模型发布'}
    

### 工具节点执行与容错机制

`ToolNode` 提供同步工具调用包装器 `wrap_tool_call`，用于在工具执行前后插入自定义逻辑。

它与 `LangChain Agent` 中间件 `wrap_tool_call` 的核心机制相同：接收当前工具调用请求 `request` 和真正执行工具的回调 `execute`，可以选择不调用、调用一次或多次 `execute(request)`，并最终返回 `ToolMessage` 或 `Command`。

因此，`wrap_tool_call` 可以用于重试、缓存、请求改写、短路返回和自定义控制流等场景。异步工具链路还可以使用对应的 `awrap_tool_call`。

此处通过重试和缓存机制的实现，介绍 `wrap_tool_call` 的用法。

#### 重试机制


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt.tool_node import ToolNode
from langgraph.graph.message import MessagesState

from langchain.messages import HumanMessage, ToolMessage
from langchain.tools import tool
from langchain_ollama import ChatOllama

from dataclasses import dataclass
from loguru import logger

import random

@tool(parse_docstring=True)
def get_weather(city: str) -> str:
    """
    查询指定城市的当日天气

    Args:
        city: 城市名称
    """
    # 70% 概率因网络波动而调用失败
    rand_int = random.randint(1,10)
    if rand_int < 8:
        raise ConnectionError("网络波动失败")
    return f"{city} 今天天气不错"

tools = [get_weather]

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)
llm_with_tools = llm.bind_tools(tools=tools)

@dataclass
class UserContext:
    max_attempts: int

def node_llm(state: MessagesState) -> MessagesState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def router(state: MessagesState) -> Literal["node_tool", END]:
    if state['messages'][-1].tool_calls:
        return "node_tool"
    return END

def wrap_tool_call(request, execute):
    max_attempts = request.runtime.context.max_attempts
    tool_call_id = request.runtime.tool_call_id

    tool_msg = ""
    for i in range(max_attempts):
        try:
            tool_msg = execute(request)
            break
        except ConnectionError as e:
            logger.info("工具调用失败，当前调用次数: {}, 调用次数上限: {}, 异常信息: {}", i + 1, max_attempts, e)

    if not tool_msg:
        tool_msg = ToolMessage(
            tool_call_id = tool_call_id,
            content = "调用次数到达上限，调用失败"
        )

    return tool_msg

builder = StateGraph(state_schema=MessagesState, context_schema=UserContext)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", ToolNode(tools=tools, wrap_tool_call=wrap_tool_call))
builder.add_edge(START, "node_llm")
builder.add_conditional_edges("node_llm", router, path_map=["node_tool", END])
builder.add_edge("node_tool", "node_llm")

graph = builder.compile()

from IPython.display import display
display(graph)

res = graph.invoke(
    {"messages": [HumanMessage("今天北京天气如何？")]},
    context = UserContext(max_attempts=3)
)
for msg in res['messages']:
    msg.pretty_print()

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



    <langgraph.graph.state.CompiledStateGraph at 0x1aa48867bf0>


    [32m2026-12-12 23:50:19.501[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m66[0m - [1m工具调用失败，当前调用次数: 1, 调用次数上限: 3, 异常信息: 网络波动失败[0m
    [32m2026-12-12 23:50:19.506[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m66[0m - [1m工具调用失败，当前调用次数: 2, 调用次数上限: 3, 异常信息: 网络波动失败[0m
    [32m2026-12-12 23:50:19.507[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m66[0m - [1m工具调用失败，当前调用次数: 3, 调用次数上限: 3, 异常信息: 网络波动失败[0m
    

    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (afc1ab86-42b3-4980-b5f4-59b5c1ed227c)
     Call ID: afc1ab86-42b3-4980-b5f4-59b5c1ed227c
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    
    调用次数到达上限，调用失败
    ==================================[1m Ai Message [0m==================================
    
    很抱歉，目前无法获取天气信息。建议您稍后再试，或使用天气预报应用/网站查询北京实时天气。需要其他帮助吗？
    

#### 缓存机制


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt.tool_node import ToolNode
from langgraph.graph.message import MessagesState

from langchain.messages import HumanMessage, ToolMessage
from langchain.tools import tool
from langchain_ollama import ChatOllama

from loguru import logger
import json
from dotenv import load_dotenv
load_dotenv(override=True)

@tool(parse_docstring=True)
def get_weather(city: str) -> str:
    """
    查询指定城市的当日天气

    Args:
        city: 城市名称
    """
    return f"{city} 今天天气不错"

tools = [get_weather]

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)
llm_with_tools = llm.bind_tools(tools=tools)

def node_llm(state: MessagesState) -> MessagesState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def router(state: MessagesState) -> Literal["node_tool", END]:
    if state['messages'][-1].tool_calls:
        return "node_tool"
    return END

global_cache = dict()
def wrap_tool_call(request, execute):
    tool_name = request.tool_call["name"]
    tool_args = json.dumps(request.tool_call["args"])
    tool_call_id = request.runtime.tool_call_id

    cache_key = (tool_name, tool_args)
    cache = global_cache.get(cache_key)

    if cache:
        logger.info("{} 调用命中缓存", tool_name)
        tool_msg = ToolMessage(
            tool_call_id = tool_call_id,
            content = cache
        )
    else:
        tool_msg = execute(request)
        logger.info("将 {} 的调用结果写入缓存", tool_name)
        global_cache[cache_key] = tool_msg.content

    return tool_msg

builder = StateGraph(state_schema=MessagesState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", ToolNode(tools=tools, wrap_tool_call=wrap_tool_call))
builder.add_edge(START, "node_llm")
builder.add_conditional_edges("node_llm", router, path_map=["node_tool", END])
builder.add_edge("node_tool", "node_llm")

graph = builder.compile()

from IPython.display import display
display(graph)

print('=' * 30, '-> 第一次调用 - 北京 <-', '=' * 30)
res = graph.invoke({"messages": [HumanMessage("今天北京天气如何？")]})
for msg in res['messages']:
    msg.pretty_print()

print('=' * 30, '-> 第二次调用 - 北京 <-', '=' * 30)
res = graph.invoke({"messages": [HumanMessage("今天北京天气如何？")]})
for msg in res['messages']:
    msg.pretty_print()

print('=' * 30, '-> 第三次调用 - 杭州 <-', '=' * 30)
res = graph.invoke({"messages": [HumanMessage("今天杭州天气如何？")]})
for msg in res['messages']:
    msg.pretty_print()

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



    <langgraph.graph.state.CompiledStateGraph at 0x1aa48867a40>


    ============================== -> 第一次调用 - 北京 <- ==============================
    

    [32m2026-12-13 01:11:34.487[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m65[0m - [1m将 get_weather 的调用结果写入缓存[0m
    

    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (6871dcf0-026a-49a9-8361-9bdc58ac44ba)
     Call ID: 6871dcf0-026a-49a9-8361-9bdc58ac44ba
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气不错
    ==================================[1m Ai Message [0m==================================
    
    今天北京的天气不错，适合外出活动。需要了解具体的温度或湿度情况吗？
    ============================== -> 第二次调用 - 北京 <- ==============================
    

    [32m2026-12-13 01:12:20.136[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m58[0m - [1mget_weather 调用命中缓存[0m
    

    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (b8e29d88-8e3a-4fb2-8e14-b6bc335de216)
     Call ID: b8e29d88-8e3a-4fb2-8e14-b6bc335de216
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    
    北京 今天天气不错
    ==================================[1m Ai Message [0m==================================
    
    看起来今天北京是个好天气，适合外出活动。如果需要出门，记得做好防晒措施哦！
    ============================== -> 第三次调用 - 杭州 <- ==============================
    

    [32m2026-12-13 01:13:20.647[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m65[0m - [1m将 get_weather 的调用结果写入缓存[0m
    

    ================================[1m Human Message [0m=================================
    
    今天杭州天气如何？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (45fda77e-e860-45c6-b981-2795eaa4c2b8)
     Call ID: 45fda77e-e860-45c6-b981-2795eaa4c2b8
      Args:
        city: 杭州
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    杭州 今天天气不错
    ==================================[1m Ai Message [0m==================================
    
    杭州今天天气不错，适合外出活动，记得根据实际情况做好防晒或保暖哦！
    
