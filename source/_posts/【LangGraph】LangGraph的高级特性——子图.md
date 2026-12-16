---
title: 【LangGraph】LangGraph的高级特性——子图
date: 2026-12-01 11:44:05
tags:
  - LangGraph
  - 高级特性
  - 子图
---

# 【LangGraph】LangGraph的高级特性——子图

状态图节点中调用另外的状态图或直接将另外的状态图作为其节点则后者为**子图**。

**注意**：为节点命名时特别注意避开 `Mermaid` 关键字，否则拓扑结构渲染可能失败，常见的 `Mermaid` 关键字如下

```python
subgraph
end
graph
flowchart
classDef
```

## 1.1 子图嵌入方式

方式               | 用法                                   | 适用场景          | 通信方式
-------------------|---------------------------------------|-------------------|-------------------
节点函数中调用子图   | 在节点函数内 `subgraph.invoke()`       | 父子图状态完全隔离 | 手动做输入输出映射
子图直接作为父图节点 | `add_node("name", compiled_subgraph)` | 父子图共享状态字段 | 通过共享字段自动通信

### 在节点函数中调用子图

父图和子图状态完全隔离


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rich import print as rprint

# 构建子图
class SubgraphState(TypedDict):
    raw_text: str # 未清洗文本
    stripped_text: str # 去除收尾空格的文本
    punctuated_text: str # 句尾添加句号的文本

def subgraph_strip_node(state: SubgraphState) -> SubgraphState:
    raw_text = state["raw_text"]
    stripped_text = raw_text.strip()

    return {
        "stripped_text": stripped_text
    }

def subgraph_punctuate_node(state: SubgraphState) -> SubgraphState:
    stripped_text = state["stripped_text"]
    punctuated_text = stripped_text + "。"

    return {
        "punctuated_text": punctuated_text
    }

builder = StateGraph(state_schema=SubgraphState)
builder.add_node("subgraph_strip_node", subgraph_strip_node)
builder.add_node("subgraph_punctuate_node", subgraph_punctuate_node)

builder.add_edge(START, "subgraph_strip_node")
builder.add_edge("subgraph_strip_node", "subgraph_punctuate_node")
builder.add_edge("subgraph_punctuate_node", END)

subgraph = builder.compile()




# 构建父图
class ParentState(TypedDict):
    input_text: str # 输入的未清洗的文本
    cleaned_text: str # 清洗后的文本

def call_subgraph(state: ParentState) -> ParentState:
    input_text = state["input_text"]

    res = subgraph.invoke({"raw_text": input_text})
    cleaned_text = res["punctuated_text"]
    return {
        "cleaned_text": cleaned_text
    }

builder = StateGraph(state_schema=ParentState)
builder.add_node("call_subgraph", call_subgraph)

builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

parent_graph = builder.compile()

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))




input_text = "   LangGraph 真有意思        "
res = parent_graph.invoke({"input_text": input_text})
cleaned_text = res["cleaned_text"]
print("=" * 30, "->   原始文本   <-", "=" * 30)
print(input_text)
print("=" * 30, "-> 清洗后的文本 <-", "=" * 30)
print(cleaned_text)

# 查看子图
rprint(list(parent_graph.get_subgraphs()))
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_1_0.png)
    


    ============================== ->   原始文本   <- ==============================
       LangGraph 真有意思        
    ============================== -> 清洗后的文本 <- ==============================
    LangGraph 真有意思。
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[(</span><span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span>, <span style="font-weight: bold">&lt;</span><span style="color: #ff00ff; text-decoration-color: #ff00ff; font-weight: bold">langgraph.graph.state.CompiledStateGraph</span><span style="color: #000000; text-decoration-color: #000000"> object at </span><span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0x0000023217FD6DE0</span><span style="font-weight: bold">&gt;)]</span>
</pre>



在上述代码中，先构建子图`subgraph`，父图`parent_graph`在节点`call_subgraph`中调用子图`subgraph`


**注意**：当前方式的子图信息依赖于 `LangGraph` 对于节点函数代码的解析，解析的关键代码如下

```python
res = subgraph.invoke({"raw_text": input_text})
```

这是推荐的写法，调用子图时最好不要链式调用，否则解析失败，`LangGraph` 可能无法感知子图，这不仅会导致 `display` 渲染时不包含子图的拓扑结构，还会导致启用检查点存储器时，无法查看子图检查点快照。

**错误写法示例如下**

当前案例看不到效果，下文的 `Multi-turn` 案例能看到差别

```python
assistant_response = subgraph.invoke(
    {"messages": messages}
)["messages"][-1].content
```

此时，`LangGraph` 无法感知这里的子图 `subgraph`

**正确写法如下**

```python
subgraph_response = subgraph.invoke(
    {"messages": messages}
)

assistant_response = subgraph_response["messages"][-1].content
```

### 子图直接作为父图的节点


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 定义全局共享状态
class OverAllState(TypedDict):
    raw_text: str # 未清洗文本
    cleaned_text: str # 清洗后的文本

# 构建子图
def subgraph_strip_node(state: OverAllState) -> OverAllState:
    raw_text = state["raw_text"]
    stripped_text = raw_text.strip()

    return {
        "cleaned_text": stripped_text
    }

def subgraph_punctuate_node(state: OverAllState) -> OverAllState:
    cleaned_text = state["cleaned_text"]
    punctuated_text = cleaned_text + "。"

    return {
        "cleaned_text": punctuated_text
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("subgraph_strip_node", subgraph_strip_node)
builder.add_node("subgraph_punctuate_node", subgraph_punctuate_node)

builder.add_edge(START, "subgraph_strip_node")
builder.add_edge("subgraph_strip_node", "subgraph_punctuate_node")
builder.add_edge("subgraph_punctuate_node", END)

subgraph = builder.compile()




# 构建父图
builder = StateGraph(state_schema=OverAllState)
builder.add_node("subgraph_node", subgraph)

builder.add_edge(START, "subgraph_node")
builder.add_edge("subgraph_node", END)

parent_graph = builder.compile()

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))





raw_text = "   LangGraph 真有意思        "
res = parent_graph.invoke({"raw_text": raw_text})
cleaned_text = res["cleaned_text"]
print("=" * 30, "->   原始文本   <-", "=" * 30)
print(raw_text)
print("=" * 30, "-> 清洗后的文本 <-", "=" * 30)
print(cleaned_text)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_4_0.png)
    


    ============================== ->   原始文本   <- ==============================
       LangGraph 真有意思        
    ============================== -> 清洗后的文本 <- ==============================
    LangGraph 真有意思。
    

在上述代码中，先构建子图`subgraph`，在构建父图`parent_graph`时，将子图`subgraph`作为节点`subgraph_node`加入图结构中。

## 1.2 子图持久化

### 1.2.1 查看子图检查点快照


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint

# 构建子图
class SubgraphState(TypedDict):
    raw_text: str # 未清洗文本
    stripped_text: str # 去除收尾空格的文本
    punctuated_text: str # 句尾添加句号的文本

def subgraph_strip_node(state: SubgraphState) -> SubgraphState:
    raw_text = state["raw_text"]
    stripped_text = raw_text.strip()

    return {
        "stripped_text": stripped_text
    }

def subgraph_punctuate_node(state: SubgraphState) -> SubgraphState:
    stripped_text = state["stripped_text"]
    punctuated_text = stripped_text + "。"

    return {
        "punctuated_text": punctuated_text
    }

builder = StateGraph(state_schema=SubgraphState)
builder.add_node("subgraph_strip_node", subgraph_strip_node)
builder.add_node("subgraph_punctuate_node", subgraph_punctuate_node)

builder.add_edge(START, "subgraph_strip_node")
builder.add_edge("subgraph_strip_node", "subgraph_punctuate_node")
builder.add_edge("subgraph_punctuate_node", END)

subgraph = builder.compile()





# 构建父图
class ParentState(TypedDict):
    input_text: str # 输入的未清洗的文本
    cleaned_text: str # 清洗后的文本

def call_subgraph(state: ParentState) -> ParentState:
    input_text = state["input_text"]

    res = subgraph.invoke({"raw_text": input_text})
    cleaned_text = res["punctuated_text"]
    return {
        "cleaned_text": cleaned_text
    }

builder = StateGraph(state_schema=ParentState)
builder.add_node("call_subgraph", call_subgraph)

builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

checkpointer=InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))




input_text = "   LangGraph 真有意思        "
config={"configurable": {"thread_id": "observe_checkpoint_1"}}
res = parent_graph.invoke(
    {"input_text": input_text},
    config=config
)
cleaned_text = res["cleaned_text"]
print("=" * 30, "->   原始文本   <-", "=" * 30)
print(input_text)
print("=" * 30, "-> 清洗后的文本 <-", "=" * 30)
print(cleaned_text)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_7_0.png)
    


    ============================== ->   原始文本   <- ==============================
       LangGraph 真有意思        
    ============================== -> 清洗后的文本 <- ==============================
    LangGraph 真有意思。
    

在上述代码中，先构建子图`subgraph`，在父图`parent_graph`的节点`call_subgraph`调用子图`subgraph`。

#### 在父图检查点快照中查看子图信息

获取父图历史检查点列表


```python
histories = list(parent_graph.get_state_history(config=config))
rprint(histories)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span>, <span style="color: #008000; text-decoration-color: #008000">'cleaned_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d16-6dc1-8001-394f7f926ffc'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.141907+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.137908+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618c-bfff-e9b305242cd6'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>
                    <span style="font-weight: bold">}</span>
                <span style="font-weight: bold">}</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'cleaned_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618c-bfff-e9b305242cd6'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.137908+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'853fced5-95cd-03b5-09cb-5275f5540c27'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



在父图的检查点中，超步为 `0` 的快照下的 `tasks` 字段下只有一个任务实例，该任务实例在编号为 `1` 的超步执行，其中的 `state` 字段记录了子图检查点的 `thread_id` 和 `checkpoint_ns`，如下所示：

```python
state={
    'configurable': {
        'thread_id': 'observe_checkpoint_1',
        'checkpoint_ns': 'call_subgraph:9923d4be-9845-576d-785f-5b1d6da9a94f'
    }
}
```

- `thread_id`：整个线程的唯一 `ID`，和父图一致

- `checkpoint_ns`：子图命名空间，格式为

  ```python
  <子图所属父图节点名称>:<子图所属父图任务ID>
  ```

  父图的 `checkpoint_ns` 通常为空字符串，在子图嵌套系统中才使用该字段：

  - 父图的 `checkpoint_ns` 仍未空字符串
  - 子图的 `checkpoint_ns` 遵循以上格式

  当嵌套层级不止一层时，命名空间将会通过 `|` 拼接，具体来说，假设拓扑结构如下：

  ```python
  父图
  └── call_subgraph          # 调用子图 A
      └── call_inner_graph   # 子图 A 调用子图 B
  ```

  那么命名空间为

  ```python
  父图：
  ""
  
  子图 A：
  call_subgraph:<task_id_1>
  
  子图 B：
  call_subgraph:<task_id_1>|call_inner_graph:<task_id_2>
  ```

  依次类推。

#### 在父图检查点快照中展开子图最新快照

##### 获取父图检查点配置

获取超步为 `0` 的快照的配置项


```python
parent_config = histories[-2].config
rprint(parent_config)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



##### 展开子图快照
调用 `get_state()` 时传递带有 `checkpoint_id` 的父图配置，并传递 `subgraphs=True` 即可展开子图快照。


```python
rprint(parent_graph.get_state(config=parent_config, subgraphs=True))
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
    <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span><span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span>,<span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
    <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.137908+00:00'</span>,
    <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618c-bfff-e9b305242cd6'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span>,
            <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span><span style="font-weight: bold">)</span>,
            <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
            <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'stripped_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'punctuated_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span>
                <span style="font-weight: bold">}</span>,
                <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c7-8002-659d67f1fbbd'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                            <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                            <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c7-8002-659d67f1fbbd'</span>
                        <span style="font-weight: bold">}</span>
                    <span style="font-weight: bold">}</span>
                <span style="font-weight: bold">}</span>,
                <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span><span style="font-weight: bold">}}</span>,
                <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.140909+00:00'</span>,
                <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c6-8001-57021100fb88'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                            <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                            <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c6-8001-57021100fb88'</span>
                        <span style="font-weight: bold">}</span>
                    <span style="font-weight: bold">}</span>
                <span style="font-weight: bold">}</span>,
                <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'cleaned_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
    <span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
<span style="font-weight: bold">)</span>
</pre>



#### 获取子图配置，查看完整子图检查点列表

某些场景下，我们希望查看完整的子图检查点快照列表，此时只需要将包含 `thread_id` 和子图命名空间 `checkpoint_ns` 的配置信息传递给 `get_state_history()` 即可实现。

##### 获取子图检查点配置


```python
subgraph_config = histories[-2].tasks[0].state
rprint(subgraph_config)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



##### 查看完整子图检查点快照列表


```python
rprint(list(parent_graph.get_state_history(config=subgraph_config)))
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span>,
            <span style="color: #008000; text-decoration-color: #008000">'stripped_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'punctuated_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c7-8002-659d67f1fbbd'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c7-8002-659d67f1fbbd'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span><span style="font-weight: bold">}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.140909+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c6-8001-57021100fb88'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c6-8001-57021100fb88'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span>, <span style="color: #008000; text-decoration-color: #008000">'stripped_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'subgraph_punctuate_node'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c6-8001-57021100fb88'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d14-66c6-8001-57021100fb88'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span><span style="font-weight: bold">}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.140909+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d11-6fb5-8000-4b5e113cc013'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d11-6fb5-8000-4b5e113cc013'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'2aea7db6-004b-1886-0384-7801e36f1a66'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'subgraph_punctuate_node'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'subgraph_punctuate_node'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'punctuated_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'subgraph_strip_node'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d11-6fb5-8000-4b5e113cc013'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d11-6fb5-8000-4b5e113cc013'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span><span style="font-weight: bold">}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.139909+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0f-68ae-bfff-c2ddef18c4b5'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0f-68ae-bfff-c2ddef18c4b5'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'39fddf38-228a-1b47-e0c3-824ae1b9f24b'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'subgraph_strip_node'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'subgraph_strip_node'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'stripped_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'observe_checkpoint_1'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0f-68ae-bfff-c2ddef18c4b5'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_map'</span>: <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'call_subgraph:1b517145-5ded-20c3-f4b8-d779dac90d4d'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0f-68ae-bfff-c2ddef18c4b5'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">''</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f7cc0-4d0d-618d-8000-dc8689c28ad0'</span><span style="font-weight: bold">}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-14T14:38:25.138910+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'d6864117-3d0c-a18e-cdc3-aa3e6fc8c0ea'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



**注意**：
- 上述快照的命名空间都不是空字符串，且保持一致，全部属于同一个子图

- **`metadata['parents']`** 记录了父检查点的信息，格式为

  **`<父检查点命名空间>:<父检查点ID>`**

- **`config['configurable']['checkpoint_map']`** 记录了父图和当前子图检查点命名空间和 **`ID`** 的映射关系，包含两个条目，格式如下

  ```python
  <父图检查点命名空间>:<父图检查点ID>,
  <当前子图检查点命名空间>:<当前子图检查点ID>
  ```

### 1.2.2 持久化策略
本节讨论的持久化策略以**父图启用检查点存储器**为前提。子图支持三种策略：

策略                    | 编译参数                    | 检查点保存 | 中断恢复 | 多轮记忆
------------------------|----------------------------|-----------|---------|---------
`Per-invocation`（默认） | `checkpointer=None` 或省略 | ✓         | ✓       | ✗（同 thread_id 再次调用不加载历史）
`Per-thread`            | `checkpointer=True`        | ✓         | ✓       | ✓（同 thread_id 调用加载历史）
`Stateless`             | `checkpointer=False`       | ✗         | ✗       | ✗

> **三种策略的唯一区别在于子图编译时的 `checkpointer` 参数**，其余代码完全相同。下面按场景组织，每个场景展示一份完整代码，策略切换只需修改一行。

#### 1.2.2.1 中断

子图节点中使用 `interrupt()` 中断执行，等待用户输入后恢复。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver

from loguru import logger
from rich import print as rprint

# 定义全局共享状态
class OverAllState(TypedDict):
    raw_text: str # 未清洗文本
    cleaned_text: str # 清洗后的文本

# 构建子图
def subgraph_strip_node(state: OverAllState) -> OverAllState:
    logger.info("子图 subgraph_strip_node 节点执行了")
    raw_text = state["raw_text"]
    stripped_text = raw_text.strip()

    return {
        "cleaned_text": stripped_text
    }

def subgraph_punctuate_node(state: OverAllState) -> OverAllState:
    logger.info("子图 subgraph_punctuate_node 节点执行了")
    cleaned_text = state["cleaned_text"]
    punctuation = interrupt("您希望在句尾添加的标点符号是？[。/，/！/？/；]")
    punctuation1 = interrupt("您希望在句尾添加的标点符号是？[。/，/！/？/；]")
    punctuated_text = cleaned_text + punctuation + punctuation1

    return {
        "cleaned_text": punctuated_text
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("subgraph_strip_node", subgraph_strip_node)
builder.add_node("subgraph_punctuate_node", subgraph_punctuate_node)

builder.add_edge(START, "subgraph_strip_node")
builder.add_edge("subgraph_strip_node", "subgraph_punctuate_node")
builder.add_edge("subgraph_punctuate_node", END)

# ==================================================
# 【策略切换点】只需修改这一行
subgraph = builder.compile()  # Per-invocation（默认）
# subgraph = builder.compile(checkpointer=True)   # Per-thread
# subgraph = builder.compile(checkpointer=False)  # Stateless（中断不可用）
# ==================================================






# 构建父图
builder = StateGraph(state_schema=OverAllState)
builder.add_node("subgraph_node", subgraph)

builder.add_edge(START, "subgraph_node")
builder.add_edge("subgraph_node", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))





raw_text = "   LangGraph 真有意思        "
config = {"configurable": {"thread_id": "123"}}
# 首次调用
interrupted_res = parent_graph.invoke(
    {"raw_text": raw_text},
    config=config
)
print("=" * 30, "->   中断信息   <-", "=" * 30)
rprint(interrupted_res)

# 恢复调用
parent_graph.invoke(
    Command(resume="！"),
    config=config
)
res = parent_graph.invoke(
    Command(resume="！"),
    config=config
)

rprint(res)

cleaned_text = res["cleaned_text"]
print("=" * 30, "->   原始文本   <-", "=" * 30)
print(raw_text)
print("=" * 30, "-> 清洗后的文本 <-", "=" * 30)
print(cleaned_text)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_22_0.png)
    


    [32m2026-12-14 14:32:09.214[0m | [1mINFO    [0m | [36m__main__[0m:[36msubgraph_strip_node[0m:[36m16[0m - [1m子图 subgraph_strip_node 节点执行了[0m
    [32m2026-12-14 14:32:09.215[0m | [1mINFO    [0m | [36m__main__[0m:[36msubgraph_punctuate_node[0m:[36m25[0m - [1m子图 subgraph_punctuate_node 节点执行了[0m
    ============================== ->   中断信息   <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span>,
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'您希望在句尾添加的标点符号是？[。/，/！/？/；]'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'eaebb70a16d7a6eb4883e1517b065d46'</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    [32m2026-12-14 14:32:09.221[0m | [1mINFO    [0m | [36m__main__[0m:[36msubgraph_punctuate_node[0m:[36m25[0m - [1m子图 subgraph_punctuate_node 节点执行了[0m
    [32m2026-12-14 14:32:09.225[0m | [1mINFO    [0m | [36m__main__[0m:[36msubgraph_punctuate_node[0m:[36m25[0m - [1m子图 subgraph_punctuate_node 节点执行了[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'raw_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'   LangGraph 真有意思        '</span>, <span style="color: #008000; text-decoration-color: #008000">'cleaned_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思！！'</span><span style="font-weight: bold">}</span>
</pre>



    ============================== ->   原始文本   <- ==============================
       LangGraph 真有意思        
    ============================== -> 清洗后的文本 <- ==============================
    LangGraph 真有意思！！
    

在上述代码中，先构建子图`subgraph`，在子图节点`subgraph_punctuate_node`中有两个中断`punctuation`和`punctuation1`。父图`parent_graph`将子图`subgraph`作为节点`subgraph_node`添加。


策略差异：三种策略下中断机制行为一致，`Per-invocation` 和 `Per-thread` 均支持中断恢复，`Stateless` 不支持中断。

策略                  | 编译参数                                          | 中断
----------------------|--------------------------------------------------|-----
Per-invocation（默认） | `subgraph = builder.compile()`                   | ✅
Per-thread            | `subgraph = builder.compile(checkpointer=True)`  | ✅
Stateless             | `subgraph = builder.compile(checkpointer=False)` | ❌

#### 1.2.2.2 多轮对话

父图多次调用子图进行 LLM 对话，验证子图是否保留历史消息。

##### 默认`Per-invocation`，无记忆


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

from langchain.messages import HumanMessage, SystemMessage, AIMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

import sys
from loguru import logger
# 删除 Loguru 默认的 stderr sink
logger.remove()
# 重新添加支持颜色的 sink
logger.add(sys.stdout, colorize=True)


# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)



# 构建子图
def llm_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    logger.info("=" * 30)
    logger.info("调用子图的 llm_node 节点，当前的 messages: ")
    for index, message in enumerate(messages, start=1):
        logger.opt(colors=True).info(
            "\n<cyan><bold>[消息 {}]</bold></cyan>\n"
            "<yellow>类型：</yellow><magenta>{}</magenta>\n"
            "<yellow>内容：</yellow><green>{}</green>",
            index,
            message.type,
            message.content
        )
    logger.info("=" * 30)

    response = llm.invoke(input=messages)
    ai_msg = AIMessage(content=response.content)

    return {
        "messages": [ai_msg]
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("llm_node", llm_node)
builder.add_edge(START, "llm_node")
builder.add_edge("llm_node", END)

# ==================================================
# 【策略切换点】只需修改这一行
subgraph = builder.compile()  # Per-invocation（默认）：无记忆
# subgraph = builder.compile(checkpointer=True)   # Per-thread：有记忆
# ==================================================






# 构建父图
class OverAllState(TypedDict):
    user_input: str # 用户提问
    assistant_response: str # 助手回答

def call_subgraph(state: OverAllState) -> OverAllState:
    user_input = state["user_input"]

    messages = [
        SystemMessage("尽可能用简短的语言回答"),
        HumanMessage(user_input)
    ]
    subgraph_response = subgraph.invoke(
        {"messages": messages}
    )

    assistant_response = subgraph_response["messages"][-1].content

    return {
        "assistant_response": assistant_response
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("call_subgraph", call_subgraph)
builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))





config = {"configurable": {"thread_id": "multi-turn-demo"}}

first_invoke = parent_graph.invoke(
    {"user_input": "我是老王，从现在开始，你是小王"},
    config = config
)
print("=" * 30, "-> 第一次调用 <-", "=" * 30)
rprint(first_invoke)

second_invoke = parent_graph.invoke(
    {"user_input": "我是谁？你是谁？"},
    config = config
)
print("=" * 30, "-> 第二次调用 <-", "=" * 30)
rprint(second_invoke)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_25_0.png)
    


    [32m2026-12-14 13:58:15.121[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m27[0m - [1m==============================[0m
    [32m2026-12-14 13:58:15.122[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m28[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-14 13:58:15.123[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m尽可能用简短的语言回答[0m[1m[0m
    [32m2026-12-14 13:58:15.125[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m我是老王，从现在开始，你是小王[0m[1m[0m
    [32m2026-12-14 13:58:15.126[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m38[0m - [1m==============================[0m
    ============================== -> 第一次调用 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'我是老王，从现在开始，你是小王'</span>, <span style="color: #008000; text-decoration-color: #008000">'assistant_response'</span>: <span style="color: #008000; text-decoration-color: #008000">'小王在线，老王您有什么吩咐？'</span><span style="font-weight: bold">}</span>
</pre>



    [32m2026-12-14 13:58:57.424[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m27[0m - [1m==============================[0m
    [32m2026-12-14 13:58:57.425[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m28[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-14 13:58:57.425[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m尽可能用简短的语言回答[0m[1m[0m
    [32m2026-12-14 13:58:57.426[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m我是谁？你是谁？[0m[1m[0m
    [32m2026-12-14 13:58:57.426[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m38[0m - [1m==============================[0m
    ============================== -> 第二次调用 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'我是谁？你是谁？'</span>, <span style="color: #008000; text-decoration-color: #008000">'assistant_response'</span>: <span style="color: #008000; text-decoration-color: #008000">'你：你是使用我的人。  \n我：我是通义千问，一个AI助手。'</span><span style="font-weight: bold">}</span>
</pre>



上述代码中，使用默认`Per-invocation`，构建图时使用`subgraph = builder.compile()`，第二次调用时重构子图的`messages`，无法获知第一次调用时传递的信息。`Per-invocation`模式无法在子图中进行多轮对话。

##### `Per-thread`模式，有记忆


```python
subgraph = builder.compile(checkpointer=True)   # Per-thread：有记忆

```

    [32m2026-12-14 23:43:40.230[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m29[0m - [1m==============================[0m
    [32m2026-12-14 23:43:40.231[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-14 23:43:40.232[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m尽可能用简短的语言回答[0m[1m[0m
    [32m2026-12-14 23:43:40.234[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m我是老王，从现在开始，你是小王[0m[1m[0m
    [32m2026-12-14 23:43:40.234[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m40[0m - [1m==============================[0m
    ============================== -> 第一次调用 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'我是老王，从现在开始，你是小王'</span>, <span style="color: #008000; text-decoration-color: #008000">'assistant_response'</span>: <span style="color: #008000; text-decoration-color: #008000">'小王明白啦，老王！有什么需要帮忙的吗？'</span><span style="font-weight: bold">}</span>
</pre>



    [32m2026-12-14 23:44:06.160[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m29[0m - [1m==============================[0m
    [32m2026-12-14 23:44:06.160[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-14 23:44:06.161[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m尽可能用简短的语言回答[0m[1m[0m
    [32m2026-12-14 23:44:06.161[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m我是老王，从现在开始，你是小王[0m[1m[0m
    [32m2026-12-14 23:44:06.162[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 3][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mai[0m[1m
    [33m内容：[0m[1m[32m小王明白啦，老王！有什么需要帮忙的吗？[0m[1m[0m
    [32m2026-12-14 23:44:06.162[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 4][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m尽可能用简短的语言回答[0m[1m[0m
    [32m2026-12-14 23:44:06.163[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m32[0m - [1m
    [36m[1m[消息 5][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m我是谁？你是谁？[0m[1m[0m
    [32m2026-12-14 23:44:06.163[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m40[0m - [1m==============================[0m
    ============================== -> 第二次调用 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'我是谁？你是谁？'</span>, <span style="color: #008000; text-decoration-color: #008000">'assistant_response'</span>: <span style="color: #008000; text-decoration-color: #008000">'你是老王，我是小王。'</span><span style="font-weight: bold">}</span>
</pre>



> **策略差异**

策略                  | 编译参数                                         | 多轮记忆
----------------------|-------------------------------------------------|---------------------
Per-invocation（默认） | `subgraph = builder.compile()`                  | ❌ 每次调用状态重置
Per-thread            | `subgraph = builder.compile(checkpointer=True)` | ✅ 跨调用状态连续

#### 1.2.2.3 多次调用同一子图

父图的一个节点内循环多次调用同一子图。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

from langchain.messages import HumanMessage, SystemMessage, AIMessage
from langchain_ollama import ChatOllama

import sys
from loguru import logger
logger.remove()
logger.add(sys.stdout, colorize=True)

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 构建子图
def llm_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    logger.info("=" * 30)
    logger.info("调用子图的 llm_node 节点，当前的 messages: ")
    for index, message in enumerate(messages, start=1):
        logger.opt(colors=True).info(
            "\n<cyan><bold>[消息 {}]</bold></cyan>\n"
            "<yellow>类型：</yellow><magenta>{}</magenta>\n"
            "<yellow>内容：</yellow><green>{}</green>",
            index,
            message.type,
            message.content
        )
    logger.info("=" * 30)
    response = llm.invoke(input=messages)
    ai_msg = AIMessage(content=response.content)

    return {
        "messages": [ai_msg]
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("llm_node", llm_node)
builder.add_edge(START, "llm_node")
builder.add_edge("llm_node", END)

# ==================================================
# 【策略切换点】只需修改这一行
subgraph = builder.compile()  # Per-invocation（默认）：每次调用状态隔离
# subgraph = builder.compile(checkpointer=True)   # Per-thread：历史相互干扰
# ==================================================



# 构建父图
class OverAllState(TypedDict):
    user_inputs: list[str] # 用户提问
    assistant_responses: str # 助手回答

def call_subgraph(state: OverAllState) -> OverAllState:
    user_inputs = state["user_inputs"]

    assistant_responses = []
    for user_input in user_inputs:
        subgraph_response = subgraph.invoke(
            {
                "messages": [
                    SystemMessage("用最简短的话回答用户的提问"),
                    HumanMessage(user_input)
                ]
            }
        )
        assistant_response = subgraph_response["messages"][-1].content
        assistant_responses.append(assistant_response)

    return {
        "assistant_responses": assistant_responses
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("call_subgraph", call_subgraph)
builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)



config = {"configurable": {"thread_id": "multi-call-same-demo"}}

first_response = parent_graph.invoke(
    {
        "user_inputs": [
            "5*5等于几",
            "10*10等于几"
        ]
    },
    config = config
)
print("=" * 30, "-> 第一次运行结果 <-", "=" * 30)
print(first_response)

second_response = parent_graph.invoke(
    {
        "user_inputs": [
            "再+1呢?",
            "再+10000呢?"
        ]
    },
    config = config
)
print("=" * 30, "-> 第二次运行结果 <-", "=" * 30)
print(second_response)

from IPython.display import display, Image
display(
    Image(
        parent_graph
        .get_graph(xray=True)
        .draw_mermaid_png()
    )
)

```

    [32m2026-12-13 23:21:39.155[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m27[0m - [1m==============================[0m
    [32m2026-12-13 23:21:39.156[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m28[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-13 23:21:39.156[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话回答用户的提问[0m[1m[0m
    [32m2026-12-13 23:21:39.156[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m5*5等于几[0m[1m[0m
    [32m2026-12-13 23:21:39.157[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m38[0m - [1m==============================[0m
    [32m2026-12-13 23:22:13.605[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m27[0m - [1m==============================[0m
    [32m2026-12-13 23:22:13.606[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m28[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-13 23:22:13.607[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话回答用户的提问[0m[1m[0m
    [32m2026-12-13 23:22:13.607[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m10*10等于几[0m[1m[0m
    [32m2026-12-13 23:22:13.608[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m38[0m - [1m==============================[0m
    ============================== -> 第一次运行结果 <- ==============================
    {'user_inputs': ['5*5等于几', '10*10等于几'], 'assistant_responses': ['25', '100']}
    [32m2026-12-13 23:23:14.715[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m27[0m - [1m==============================[0m
    [32m2026-12-13 23:23:14.716[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m28[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-13 23:23:14.717[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话回答用户的提问[0m[1m[0m
    [32m2026-12-13 23:23:14.717[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m再+1呢?[0m[1m[0m
    [32m2026-12-13 23:23:14.718[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m38[0m - [1m==============================[0m
    [32m2026-12-13 23:24:08.733[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m27[0m - [1m==============================[0m
    [32m2026-12-13 23:24:08.734[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m28[0m - [1m调用子图的 llm_node 节点，当前的 messages: [0m
    [32m2026-12-13 23:24:08.734[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话回答用户的提问[0m[1m[0m
    [32m2026-12-13 23:24:08.735[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m30[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m再+10000呢?[0m[1m[0m
    [32m2026-12-13 23:24:08.735[0m | [1mINFO    [0m | [36m__main__[0m:[36mllm_node[0m:[36m38[0m - [1m==============================[0m
    ============================== -> 第二次运行结果 <- ==============================
    {'user_inputs': ['再+1呢?', '再+10000呢?'], 'assistant_responses': ['请提供更多信息，以便我准确回答。', '请提供当前数值或具体情境，以便计算。']}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_30_1.png)
    


在上述代码中，父图在节点`call_subgraph`多次调用子图`subgraph`进行问答。

每次调用子图时 `messages` 状态都是独立的。`Per-invocation`模式适用于父图中多次调用同一子图的场景，调用间互不干扰。

**Per-thread 模式**（改为 `builder.compile(checkpointer=True)`）：同一节点内的多次子图调用，历史按调用位置独立——即第一次子图调用的历史是连续的，第二次子图调用的历史也是连续的，但两次之间独立。**如果调用顺序发生变化，检查点历史会相互干扰。

#### 1.2.2.4 多次调用不同子图

父图的一个节点内调用两个不同的子图。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

from langchain.messages import HumanMessage, SystemMessage, AIMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

import sys
from loguru import logger
logger.remove()
logger.add(sys.stdout, colorize=True)

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# ==================================================
# 【策略切换点】两个子图的编译参数
# ==================================================

# 构建水果子图
def fruit_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    logger.info("=" * 30)
    logger.info("调用水果子图的 fruit_node 节点，当前的 messages: ")
    for index, message in enumerate(messages, start=1):
        logger.opt(colors=True).info(
            "\n<cyan><bold>[消息 {}]</bold></cyan>\n"
            "<yellow>类型：</yellow><magenta>{}</magenta>\n"
            "<yellow>内容：</yellow><green>{}</green>",
            index,
            message.type,
            message.content
        )
    logger.info("=" * 30)
    response = llm.invoke(input=messages)
    ai_msg = AIMessage(content=response.content)

    return {
        "messages": [ai_msg]
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("fruit_node", fruit_node)
builder.add_edge(START, "fruit_node")
builder.add_edge("fruit_node", END)

fruit_subgraph = builder.compile(checkpointer=True)




# 构建蔬菜子图
def vegetable_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    logger.info("=" * 30)
    logger.info("调用蔬菜子图的 vegetable_node 节点，当前的 messages: ")
    for index, message in enumerate(messages, start=1):
        logger.opt(colors=True).info(
            "\n<cyan><bold>[消息 {}]</bold></cyan>\n"
            "<yellow>类型：</yellow><magenta>{}</magenta>\n"
            "<yellow>内容：</yellow><green>{}</green>",
            index,
            message.type,
            message.content
        )
    logger.info("=" * 30)
    response = llm.invoke(input=messages)
    ai_msg = AIMessage(content=response.content)

    return {
        "messages": [ai_msg]
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("vegetable_node", vegetable_node)
builder.add_edge(START, "vegetable_node")
builder.add_edge("vegetable_node", END)

vegetable_subgraph = builder.compile(checkpointer=True)




# 构建父图
class OverAllState(TypedDict):
    fruit: str # 水果
    vegetable: str # 蔬菜

    fruit_introduction: str # 水果介绍
    vegetable_introduction: str # 蔬菜介绍

def call_subgraph(state: OverAllState) -> OverAllState:
    fruit = state["fruit"]
    vegetable = state["vegetable"]

    fruit_messages = [
        SystemMessage("用最简短的话介绍用户输入的水果"),
        HumanMessage(fruit)
    ]

    vegetable_messages = [
        SystemMessage("用最简短的话介绍用户输入的蔬菜"),
        HumanMessage(vegetable)
    ]

    fruit_response = fruit_subgraph.invoke({"messages": fruit_messages})
    vegetable_response = vegetable_subgraph.invoke({"messages": vegetable_messages})

    fruit_introduction = fruit_response["messages"][-1].content
    vegetable_introduction = vegetable_response["messages"][-1].content

    return {
        "fruit_introduction": fruit_introduction,
        "vegetable_introduction": vegetable_introduction
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("call_subgraph", call_subgraph)
builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))





config = {"configurable": {"thread_id": "multi-call-diff-demo"}}

first_response = parent_graph.invoke(
    {
        "fruit": "桑葚",
        "vegetable": "西兰苔"
    },
    config = config
)
print("=" * 30, "-> 第一次运行结果 <-", "=" * 30)
rprint(first_response)

second_response = parent_graph.invoke(
    {
        "fruit": "香蕉",
        "vegetable": "西兰花"
    },
    config = config
)
print("=" * 30, "-> 第二次运行结果 <-", "=" * 30)
rprint(second_response)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_33_0.png)
    


    [32m2026-12-15 00:05:44.072[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m28[0m - [1m==============================[0m
    [32m2026-12-15 00:05:44.073[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m调用水果子图的 fruit_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:05:44.073[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的水果[0m[1m[0m
    [32m2026-12-15 00:05:44.073[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m桑葚[0m[1m[0m
    [32m2026-12-15 00:05:44.074[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m39[0m - [1m==============================[0m
    [32m2026-12-15 00:06:31.912[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m60[0m - [1m==============================[0m
    [32m2026-12-15 00:06:31.913[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m61[0m - [1m调用蔬菜子图的 vegetable_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:06:31.913[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的蔬菜[0m[1m[0m
    [32m2026-12-15 00:06:31.914[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m西兰苔[0m[1m[0m
    [32m2026-12-15 00:06:31.914[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m71[0m - [1m==============================[0m
    ============================== -> 第一次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'fruit'</span>: <span style="color: #008000; text-decoration-color: #008000">'桑葚'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable'</span>: <span style="color: #008000; text-decoration-color: #008000">'西兰苔'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'fruit_introduction'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'桑葚是桑树果实，紫黑或红润多汁，甜中带酸，富含维生素与抗氧化物，清热润燥，但性寒，脾胃虚寒者慎食。'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable_introduction'</span>: <span style="color: #008000; text-decoration-color: #008000">'西兰苔是西兰花的嫩茎，口感脆嫩微苦，富含维生素C和膳食纤维。'</span>
<span style="font-weight: bold">}</span>
</pre>



    [32m2026-12-15 00:07:45.955[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m28[0m - [1m==============================[0m
    [32m2026-12-15 00:07:45.956[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m调用水果子图的 fruit_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:07:45.957[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的水果[0m[1m[0m
    [32m2026-12-15 00:07:45.957[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m桑葚[0m[1m[0m
    [32m2026-12-15 00:07:45.958[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 3][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mai[0m[1m
    [33m内容：[0m[1m[32m桑葚是桑树果实，紫黑或红润多汁，甜中带酸，富含维生素与抗氧化物，清热润燥，但性寒，脾胃虚寒者慎食。[0m[1m[0m
    [32m2026-12-15 00:07:45.958[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 4][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的水果[0m[1m[0m
    [32m2026-12-15 00:07:45.959[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m31[0m - [1m
    [36m[1m[消息 5][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m香蕉[0m[1m[0m
    [32m2026-12-15 00:07:45.959[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m39[0m - [1m==============================[0m
    [32m2026-12-15 00:08:57.909[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m60[0m - [1m==============================[0m
    [32m2026-12-15 00:08:57.910[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m61[0m - [1m调用蔬菜子图的 vegetable_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:08:57.911[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的蔬菜[0m[1m[0m
    [32m2026-12-15 00:08:57.912[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m西兰苔[0m[1m[0m
    [32m2026-12-15 00:08:57.913[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 3][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mai[0m[1m
    [33m内容：[0m[1m[32m西兰苔是西兰花的嫩茎，口感脆嫩微苦，富含维生素C和膳食纤维。[0m[1m[0m
    [32m2026-12-15 00:08:57.913[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 4][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的蔬菜[0m[1m[0m
    [32m2026-12-15 00:08:57.915[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m63[0m - [1m
    [36m[1m[消息 5][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m西兰花[0m[1m[0m
    [32m2026-12-15 00:08:57.915[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m71[0m - [1m==============================[0m
    ============================== -> 第二次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'fruit'</span>: <span style="color: #008000; text-decoration-color: #008000">'香蕉'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable'</span>: <span style="color: #008000; text-decoration-color: #008000">'西兰花'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'fruit_introduction'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'香蕉是热带水果，黄或紫皮，软糯香甜，富含钾、维生素B6和膳食纤维，可直接食用或制作甜点，注意熟透更甜。'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable_introduction'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'西兰花是十字花科植物的花蕾，口感清脆，富含维生素C、膳食纤维和抗氧化物质，常用于炒、蒸或做沙拉。'</span>
<span style="font-weight: bold">}</span>
</pre>



在上述代码中，父图在节点`call_subgraph`中分别调用子图`fruit_subgraph`与`vegetable_subgraph`。

**注意**：子图的调用是通过顺序调用，一旦调用顺序发生变化，检查点历史也会发生错乱。

#### 1.2.2.5 独立节点调用不同子图

为每个子图准备独立的父图节点，这样它们的命名空间是各自的节点名，完全独立。


```python
from typing import TypedDict, Literal
from collections.abc import Sequence
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver

from langchain.messages import HumanMessage, SystemMessage, AIMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

import sys
from loguru import logger
logger.remove()
logger.add(sys.stdout, colorize=True)


# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 构建水果子图
def fruit_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    logger.info("=" * 30)
    logger.info("调用水果子图的 fruit_node 节点，当前的 messages: ")
    for index, message in enumerate(messages, start=1):
        logger.opt(colors=True).info(
            "\n<cyan><bold>[消息 {}]</bold></cyan>\n"
            "<yellow>类型：</yellow><magenta>{}</magenta>\n"
            "<yellow>内容：</yellow><green>{}</green>",
            index,
            message.type,
            message.content
        )
    logger.info("=" * 30)
    response = llm.invoke(input=messages)
    ai_msg = AIMessage(content=response.content)

    return {
        "messages": [ai_msg]
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("fruit_node", fruit_node)
builder.add_edge(START, "fruit_node")
builder.add_edge("fruit_node", END)

fruit_subgraph = builder.compile(checkpointer=True)

# 构建蔬菜子图
def vegetable_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    logger.info("=" * 30)
    logger.info("调用蔬菜子图的 vegetable_node 节点，当前的 messages: ")
    for index, message in enumerate(messages, start=1):
        logger.opt(colors=True).info(
            "\n<cyan><bold>[消息 {}]</bold></cyan>\n"
            "<yellow>类型：</yellow><magenta>{}</magenta>\n"
            "<yellow>内容：</yellow><green>{}</green>",
            index,
            message.type,
            message.content
        )
    logger.info("=" * 30)
    response = llm.invoke(input=messages)
    ai_msg = AIMessage(content=response.content)

    return {
        "messages": [ai_msg]
    }

builder = StateGraph(state_schema=MessagesState)
builder.add_node("vegetable_node", vegetable_node)
builder.add_edge(START, "vegetable_node")
builder.add_edge("vegetable_node", END)

vegetable_subgraph = builder.compile(checkpointer=True)





# 构建父图
class OverAllState(TypedDict):
    fruit: str # 水果
    vegetable: str # 蔬菜

    fruit_introduction: str # 水果介绍
    vegetable_introduction: str # 蔬菜介绍

def call_fruit_subgraph(state: OverAllState) -> OverAllState:
    fruit = state["fruit"]

    fruit_messages = [
        SystemMessage("用最简短的话介绍用户输入的水果"),
        HumanMessage(fruit)
    ]

    fruit_response = fruit_subgraph.invoke({"messages": fruit_messages})
    fruit_introduction = fruit_response["messages"][-1].content

    return {
        "fruit_introduction": fruit_introduction
    }

def call_vegetable_subgraph(state: OverAllState) -> OverAllState:
    vegetable = state["vegetable"]

    vegetable_messages = [
        SystemMessage("用最简短的话介绍用户输入的蔬菜"),
        HumanMessage(vegetable)
    ]

    vegetable_response = vegetable_subgraph.invoke({"messages": vegetable_messages})
    vegetable_introduction = vegetable_response["messages"][-1].content

    return {
        "vegetable_introduction": vegetable_introduction
    }

def router(state: OverAllState) -> Sequence[Literal["call_fruit_subgraph", "call_vegetable_subgraph", END]]:
    next_nodes = []
    if state.get("fruit"):
        next_nodes.append("call_fruit_subgraph")
    if state.get("vegetable"):
        next_nodes.append("call_vegetable_subgraph")
    if not next_nodes:
        next_nodes.append(END)
    return next_nodes

builder = StateGraph(state_schema=OverAllState)
builder.add_node("call_fruit_subgraph", call_fruit_subgraph)
builder.add_node("call_vegetable_subgraph", call_vegetable_subgraph)

builder.add_conditional_edges(START, router, path_map=["call_fruit_subgraph", "call_vegetable_subgraph", END])
builder.add_edge("call_fruit_subgraph", END)
builder.add_edge("call_vegetable_subgraph", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(
    Image(
        parent_graph
        .get_graph(xray=True)
        .draw_mermaid_png()
    )
)



config = {"configurable": {"thread_id": "independent-nodes-demo"}}

first_response = parent_graph.invoke(
    {
        "fruit": "桑葚",
        "vegetable": "西兰苔"
    },
    config = config
)
print("=" * 30, "-> 第一次运行结果 <-", "=" * 30)
rprint(first_response)

second_response = parent_graph.invoke(
    {
        "fruit": "香蕉",
        "vegetable": "西兰花"
    },
    config = config
)
print("=" * 30, "-> 第二次运行结果 <-", "=" * 30)
rprint(second_response)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_36_0.png)
    


    [32m2026-12-15 00:46:18.197[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m26[0m - [1m==============================[0m
    [32m2026-12-15 00:46:18.199[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m55[0m - [1m==============================[0m
    [32m2026-12-15 00:46:18.200[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m27[0m - [1m调用水果子图的 fruit_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:46:18.202[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m56[0m - [1m调用蔬菜子图的 vegetable_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:46:18.202[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的水果[0m[1m[0m
    [32m2026-12-15 00:46:18.203[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的蔬菜[0m[1m[0m
    [32m2026-12-15 00:46:18.204[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m桑葚[0m[1m[0m
    [32m2026-12-15 00:46:18.204[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m西兰苔[0m[1m[0m
    [32m2026-12-15 00:46:18.205[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m37[0m - [1m==============================[0m
    [32m2026-12-15 00:46:18.206[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m66[0m - [1m==============================[0m
    ============================== -> 第一次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'fruit'</span>: <span style="color: #008000; text-decoration-color: #008000">'桑葚'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable'</span>: <span style="color: #008000; text-decoration-color: #008000">'西兰苔'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'fruit_introduction'</span>: <span style="color: #008000; text-decoration-color: #008000">'桑葚是桑树果实，紫黑或红，甜多汁，富含维生素和抗氧化物，直接食用或加工皆宜。'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable_introduction'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'西兰苔是十字花科植物，为西兰花的嫩茎，口感脆嫩，常用于炒制或凉拌，富含维生素C和膳食纤维。'</span>
<span style="font-weight: bold">}</span>
</pre>



    [32m2026-12-15 00:47:55.052[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m26[0m - [1m==============================[0m
    [32m2026-12-15 00:47:55.058[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m27[0m - [1m调用水果子图的 fruit_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:47:55.059[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的水果[0m[1m[0m
    [32m2026-12-15 00:47:55.060[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m桑葚[0m[1m[0m
    [32m2026-12-15 00:47:55.059[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m55[0m - [1m==============================[0m
    [32m2026-12-15 00:47:55.061[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 3][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mai[0m[1m
    [33m内容：[0m[1m[32m桑葚是桑树果实，紫黑或红，甜多汁，富含维生素和抗氧化物，直接食用或加工皆宜。[0m[1m[0m
    [32m2026-12-15 00:47:55.069[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 4][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的水果[0m[1m[0m
    [32m2026-12-15 00:47:55.070[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m29[0m - [1m
    [36m[1m[消息 5][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m香蕉[0m[1m[0m
    [32m2026-12-15 00:47:55.071[0m | [1mINFO    [0m | [36m__main__[0m:[36mfruit_node[0m:[36m37[0m - [1m==============================[0m
    [32m2026-12-15 00:47:55.068[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m56[0m - [1m调用蔬菜子图的 vegetable_node 节点，当前的 messages: [0m
    [32m2026-12-15 00:47:55.084[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 1][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的蔬菜[0m[1m[0m
    [32m2026-12-15 00:47:55.086[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 2][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m西兰苔[0m[1m[0m
    [32m2026-12-15 00:47:55.088[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 3][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mai[0m[1m
    [33m内容：[0m[1m[32m西兰苔是十字花科植物，为西兰花的嫩茎，口感脆嫩，常用于炒制或凉拌，富含维生素C和膳食纤维。[0m[1m[0m
    [32m2026-12-15 00:47:55.089[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 4][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35msystem[0m[1m
    [33m内容：[0m[1m[32m用最简短的话介绍用户输入的蔬菜[0m[1m[0m
    [32m2026-12-15 00:47:55.090[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m58[0m - [1m
    [36m[1m[消息 5][0m[1m[36m[0m[1m
    [33m类型：[0m[1m[35mhuman[0m[1m
    [33m内容：[0m[1m[32m西兰花[0m[1m[0m
    [32m2026-12-15 00:47:55.092[0m | [1mINFO    [0m | [36m__main__[0m:[36mvegetable_node[0m:[36m66[0m - [1m==============================[0m
    ============================== -> 第二次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'fruit'</span>: <span style="color: #008000; text-decoration-color: #008000">'香蕉'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable'</span>: <span style="color: #008000; text-decoration-color: #008000">'西兰花'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'fruit_introduction'</span>: <span style="color: #008000; text-decoration-color: #008000">'香蕉是香蕉树果实，黄熟软糯，甜味浓郁，富含钾和维生素C，直接食用或加工皆宜。'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'vegetable_introduction'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'西兰花是十字花科植物的花蕾，口感清脆，常用于炒、蒸或凉拌，富含维生素C、膳食纤维和抗氧化物质。'</span>
<span style="font-weight: bold">}</span>
</pre>



在上述代码中，父图分别在节点`call_fruit_subgraph``fruit_subgraph`中调用子图，在节点`call_vegetable_subgraph`中调用子图`vegetable_subgraph`。

每个子图都有独立的父图节点，命名空间为各自的节点名，完全隔离，是在`Per-thread` 模式下多次调用不同子图的推荐做法。

#### 1.2.2.6 Stateless模式

子图完全无状态，不保存检查点，中断和多轮对话均不适用。适用于纯计算、无需追踪历史的场景。


```python
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint




# 构建子图
class SubgraphState(TypedDict):
    raw_text: str
    clean_texts: Annotated[list[str], add]

def strip_node(state: SubgraphState) -> SubgraphState:
    raw_text = state["raw_text"]
    clean_text = raw_text.strip()

    return {
        "clean_texts": [clean_text]
    }

builder = StateGraph(state_schema=SubgraphState)
builder.add_node("strip_node", strip_node)
builder.add_edge(START, "strip_node")
builder.add_edge("strip_node", END)

# ==================================================
# 【策略切换点】只需修改这一行
subgraph = builder.compile(checkpointer=False)  # Stateless：无检查点
# subgraph = builder.compile(checkpointer=True)   # Per-thread：有状态（对比用）
# ==================================================




# 构建父图
class ParentState(TypedDict):
    input_texts: list[str]
    output_texts: Annotated[list[str], add]

def call_subgraph(state: ParentState) -> ParentState:
    input_texts = state["input_texts"]

    output_texts = []
    for input_text in input_texts:
        res = subgraph.invoke({"raw_text": input_text})
        output_texts += res["clean_texts"]

    return {
        "output_texts": output_texts
    }

builder = StateGraph(state_schema=ParentState)
builder.add_node("call_subgraph", call_subgraph)
builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))



config = {"configurable": {"thread_id": "stateless-demo"}}

first_response = parent_graph.invoke(
    {
        "input_texts": ["  LangGraph 真有意思 ", "  我喜欢 LangChain "]
    },
    config = config
)
print("=" * 30, "-> 第一次运行结果 <-", "=" * 30)
rprint(first_response)

second_response = parent_graph.invoke(
    {
        "input_texts": ["  Hello, LangGraph  ", "  Hello, LangChain "]
    },
    config = config
)
print("=" * 30, "-> 第二次运行结果 <-", "=" * 30)
rprint(second_response)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_39_0.png)
    


    ============================== -> 第一次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'input_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'  LangGraph 真有意思 '</span>, <span style="color: #008000; text-decoration-color: #008000">'  我喜欢 LangChain '</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'output_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>, <span style="color: #008000; text-decoration-color: #008000">'我喜欢 LangChain'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> 第二次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'input_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'  Hello, LangGraph  '</span>, <span style="color: #008000; text-decoration-color: #008000">'  Hello, LangChain '</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'output_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>, <span style="color: #008000; text-decoration-color: #008000">'我喜欢 LangChain'</span>, <span style="color: #008000; text-decoration-color: #008000">'Hello, LangGraph'</span>, <span style="color: #008000; text-decoration-color: #008000">'Hello, LangChain'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



从图结构中可以看出，子图节点没有展开子图拓扑——无状态模式的子图内部状态不可访问。


```python
subgraph = builder.compile(checkpointer=True)   # Per-thread：有状态（对比用）
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_41_0.png)
    


    ============================== -> 第一次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'input_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'  LangGraph 真有意思 '</span>, <span style="color: #008000; text-decoration-color: #008000">'  我喜欢 LangChain '</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'output_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>, <span style="color: #008000; text-decoration-color: #008000">'我喜欢 LangChain'</span><span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> 第二次运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'input_texts'</span>: <span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'  Hello, LangGraph  '</span>, <span style="color: #008000; text-decoration-color: #008000">'  Hello, LangChain '</span><span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'output_texts'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'我喜欢 LangChain'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'Hello, LangGraph'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'我喜欢 LangChain'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'Hello, LangChain'</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



`Per-thread` 模式下第二次调用结果出现了重复（子图的历史 `clean_texts` 被累积），拓扑结构中也展开了子图。`Stateless` 不会累积历史，每次调用都是干净的。

#### 1.2.2.7 `Per-invocation`和`Per-thread`的设计哲学

默认子图检查点命名空间为 `<节点名称>:<任务ID>`。两种模式的核心差异在于对 `<任务ID>` 的处理：

维度         | `Per-invocation`                      | `Per-thread`
-------------|--------------------------------------|----------------------------------
命名空间      | `<节点名称>:<任务ID>`                 | `<节点名称>`（去掉 `:<任务ID>`）
设计意图      | `<任务ID>` 每次不同 → 每次调用状态独立 | `<节点名称>` 不变 → 跨多次调用状态连续
同节点多次调用 | `:<任务ID>\|1`, `:<任务ID>\|2` …     | `\|1`, `\|2` …
注意事项      | —                                    | 调用顺序变化会导致检查点历史相互干扰；`get_state_history()` 存在 Bug，父图检查点仍记录 `:<任务ID>` 格式，需额外处理


#### 1.2.2.8 总结
特性               | `Per-invocation (default)` | `Per-thread`      | `Stateless`
------------------ | ------------- ------------ | ----------------- | ---------------
`checkpointer=`    | `None`                     | `True`            | `False`
中断               | ✅                         | ✅                | ❌
多轮对话           | ❌                         | ✅                | ❌
多次调用不同子图    | ✅                         | ⚠️最好通过节点隔离 | ✅
多次调用相同子图    | ✅                         | ❌子图历史相互干扰 | ✅
观测子图检查点快照  | ⚠️可以观测，但每次调用独立   | ✅                | ❌

## 1.3 子图流式运行

在父图调用 `stream` 时传递 `subgraphs=True` 即可，这样父图和子图的流数据都会汇入同一个流队列，再通过命名空间区分来源。

**注意**：`subgraphs=True` 是在原有父图流数据的基础上，额外加入子图内部产生的流数据，并不会用子图数据替代父图数据。它会同时流式返回父图和所有子图的输出。

### 1.3.1 `chunk`格式

格式： `(namespace, stream_mode, data)`

此处的命名空间不同于检查点命名空间，是流处理内部专门用于区分父图和子图流数据的字段。

我们通过模式为 `updates` 的简单案例查看数据格式


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rich import print as rprint

# 构建子图
class SubgraphState(TypedDict):
    raw_text: str # 未清洗文本
    stripped_text: str # 去除收尾空格的文本
    punctuated_text: str # 句尾添加句号的文本

def subgraph_strip_node(state: SubgraphState) -> SubgraphState:
    raw_text = state["raw_text"]
    stripped_text = raw_text.strip()

    return {
        "stripped_text": stripped_text
    }

def subgraph_punctuate_node(state: SubgraphState) -> SubgraphState:
    stripped_text = state["stripped_text"]
    punctuated_text = stripped_text + "。"

    return {
        "punctuated_text": punctuated_text
    }

builder = StateGraph(state_schema=SubgraphState)
builder.add_node("subgraph_strip_node", subgraph_strip_node)
builder.add_node("subgraph_punctuate_node", subgraph_punctuate_node)

builder.add_edge(START, "subgraph_strip_node")
builder.add_edge("subgraph_strip_node", "subgraph_punctuate_node")
builder.add_edge("subgraph_punctuate_node", END)

subgraph = builder.compile()



# 构建父图
class ParentState(TypedDict):
    input_text: str # 输入的未清洗的文本
    cleaned_text: str # 清洗后的文本

def call_subgraph(state: ParentState) -> ParentState:
    input_text = state["input_text"]

    res = subgraph.invoke({"raw_text": input_text})
    cleaned_text = res["punctuated_text"]
    return {
        "cleaned_text": cleaned_text
    }

builder = StateGraph(state_schema=ParentState)
builder.add_node("call_subgraph", call_subgraph)

builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

parent_graph = builder.compile()

from IPython.display import display, Image
display(Image(parent_graph.get_graph(xray=True).draw_mermaid_png()))




input_text = "   LangGraph 真有意思        "
for chunk in parent_graph.stream(
    {"input_text": input_text},
    subgraphs=True,
    stream_mode=["updates"]
):
    rprint(chunk)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_45_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'call_subgraph:cc7c901d-7877-dd32-9e31-7791a8a78b3c'</span>,<span style="font-weight: bold">)</span>,
    <span style="color: #008000; text-decoration-color: #008000">'updates'</span>,
    <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'subgraph_strip_node'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'stripped_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思'</span><span style="font-weight: bold">}}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(</span>
    <span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'call_subgraph:cc7c901d-7877-dd32-9e31-7791a8a78b3c'</span>,<span style="font-weight: bold">)</span>,
    <span style="color: #008000; text-decoration-color: #008000">'updates'</span>,
    <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'subgraph_punctuate_node'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'punctuated_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span><span style="font-weight: bold">}}</span>
<span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">(()</span>, <span style="color: #008000; text-decoration-color: #008000">'updates'</span>, <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'call_subgraph'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'cleaned_text'</span>: <span style="color: #008000; text-decoration-color: #008000">'LangGraph 真有意思。'</span><span style="font-weight: bold">}})</span>
</pre>



流数据命名空间规则：

来源              | 命名空间                      | 备注
------------------|------------------------------|--------------------
父图               | `()`（空元组）               |
子图（常规）       | `(<父图节点名>:<父图任务ID>,)` |
子图（Per-thread） | `(<父图节点名>,)`             | 与检查点命名空间一致

### 1.3.2 多轮对话消息流处理


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 构建子图
class SubgraphState(MessagesState):
    system_prompt: SystemMessage

def llm_mode(state: SubgraphState) -> SubgraphState:
    system_prompt = state["system_prompt"]
    messages = state["messages"]

    response = llm.invoke([system_prompt] + messages)
    return {
        "messages": [response]
    }

builder = StateGraph(state_schema=SubgraphState)
builder.add_node("llm_mode", llm_mode)
builder.add_edge(START, "llm_mode")
builder.add_edge("llm_mode", END)

subgraph = builder.compile(checkpointer=True)

# 构建父图
class ParentState(TypedDict):
    user_input: str
    assistant_response: str

def call_subgraph(state: ParentState) -> ParentState:
    user_input = state["user_input"]

    response = subgraph.invoke(
        {
            "system_prompt": SystemMessage("你是个善解人意的助手"),
            "messages": [HumanMessage(user_input)]
        }
    )

    assistant_response = response["messages"][-1].content

    return {
        "assistant_response": assistant_response
    }

builder = StateGraph(state_schema=ParentState)
builder.add_node("call_subgraph", call_subgraph)
builder.add_edge(START, "call_subgraph")
builder.add_edge("call_subgraph", END)

checkpointer = InMemorySaver()
parent_graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display, Image
display(
    Image(
        parent_graph
        .get_graph(xray=True)
        .draw_mermaid_png()
    )
)

config = {"configurable": {"thread_id": "subgraph_stream_test"}}

print("\n", "=" * 30, "-> 第一次运行结果 <-", "=" * 30)
# chunk 形如
# (('call_subgraph',), 'messages', (AIMessageChunk(content='', additional_kwargs={}, response_metadata={'model_provider': 'deepseek'}, id='lc_run--019efd65-c54e-7012-912e-29ff4f84328e', tool_calls=[], invalid_tool_calls=[], tool_call_chunks=[]), {'thread_id': 'subgraph_stream_test', 'langgraph_step': 1, 'langgraph_node': 'llm_mode', 'langgraph_triggers': ('branch:to:llm_mode',), 'langgraph_path': ('__pregel_pull', 'llm_mode'), 'langgraph_checkpoint_ns': 'call_subgraph|llm_mode:55577c3e-22da-877a-c77b-f16bdbcd2c6c', 'checkpoint_ns': 'call_subgraph:9c469391-f094-1c1b-c5d7-6578f1603151', 'ls_provider': 'deepseek', 'ls_model_name': 'deepseek-v4-flash', 'ls_model_type': 'chat', 'ls_temperature': None}))
for chunk in parent_graph.stream(
    {
        "user_input": "花儿为什么这样红？"
    },
    config=config,
    subgraphs=True,
    stream_mode=["messages"]
):
    print(chunk[2][0].content, end="", flush=True)

print("\n", "=" * 30, "-> 第二次运行结果 <-", "=" * 30)
for chunk in parent_graph.stream(
    {
        "user_input": "刚才我们聊了什么？"
    },
    config=config,
    subgraphs=True,
    stream_mode=["messages"]
):
    print(chunk[2][0].content, end="", flush=True)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_48_0.png)
    


    
     ============================== -> 第一次运行结果 <- ==============================
    啊，你问得真美！花儿之所以红，是因为它们体内藏着神奇的“颜料”呢。就像我们画画用的颜料一样，花儿也有自己的“颜料库”——比如花青素和类胡萝卜素，它们就像魔法师一样，把花儿染成红、紫、黄等各种颜色。
    
    不过，花儿的红可不是随便来的哦！在大自然里，红色是一种“求偶信号”呢。比如玫瑰的红，是为了吸引蜜蜂和蝴蝶来帮忙传粉；而有些花的红，其实是“保护色”，比如毒蘑菇的红，就是警告小动物们别吃我！
    
    你是不是看到某朵特别红的花，心里有什么感触呀？或者你是在想某个特别的人？花儿的红，有时候也像人心一样，藏着千变万化的故事呢。要不要和我分享一下你看到的那朵红花？
     ============================== -> 第二次运行结果 <- ==============================
    啊，我们刚刚聊到了花儿为什么是红色的呢！我跟你分享了花儿体内那些神奇的“颜料”——花青素和类胡萝卜素，它们就像魔法师一样，让花儿呈现出红、紫、黄等各种颜色。我还提到红色在大自然中的意义，比如吸引传粉者，或者作为保护色来警告小动物们。
    
    你是不是看到某朵特别红的花，心里有什么感触呀？或者你是在想某个特别的人？花儿的红，有时候也像人心一样，藏着千变万化的故事呢。要不要和我分享一下你看到的那朵红花？

在实际运行中，运行结果是逐`token`返回。

## 1.4 子图动态路由

在子图中可以通过 `Command` 动态路由到父图节点，只要将参数 `graph` 的值设置为 `Command.PARENT`


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from loguru import logger

# ==================== 子图 ====================
class SubState(TypedDict):
    data: str

def sub_node(state: SubState) -> Command:
    """子图节点：执行后动态路由回父图的 parent_router"""
    logger.info("[子图] sub_node 执行")
    return Command(
        update={"data": state["data"] + " → 子图"},
        goto="node_2",       # 路由到父图节点
        graph=Command.PARENT,       # 指定目标为父图
    )

sub_builder = StateGraph(state_schema=SubState)
sub_builder.add_node("sub_node", sub_node)
sub_builder.add_edge(START, "sub_node")
sub_graph = sub_builder.compile()



# ==================== 父图 ====================
class ParentState(TypedDict):
    data: str

def node_1(state: ParentState) -> ParentState:
    print("[父图] node_1 执行")
    return {"visited_a": True}

def node_2(state: ParentState) -> ParentState:
    print("[父图] node_2 执行")
    return {"visited_b": True}

parent_builder = StateGraph(state_schema=ParentState)
parent_builder.add_node(
    "sub_graph", sub_graph
)

parent_builder.add_node("node_1", node_1)
parent_builder.add_node("node_2", node_2)
parent_builder.add_edge(START, "sub_graph")
parent_builder.add_edge("node_1", "node_2")
parent_builder.add_edge("node_2", END)
parent_graph = parent_builder.compile()

from IPython.display import display
display(parent_graph)



result = parent_graph.invoke({"data": "初始"})
print(f"\n最终结果: {result}")
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_51_0.png)
    


    [32m2026-12-15 01:08:55.097[0m | [1mINFO    [0m | [36m__main__[0m:[36msub_node[0m:[36m12[0m - [1m[子图] sub_node 执行[0m
    [父图] node_2 执行
    
    最终结果: {'data': '初始 → 子图'}
    

在上述代码中，子图`sub_graph`作为动态路由进行路由。


**注意**：

1. 子图通过 `Command(goto="parent_router", graph=Command.PARENT)` 将执行流动态路由回父图的指定节点

2. 子图返回值类型注解不能用 `Command[Literal["parent_router"]]` 的形式，因为子图并不知道父图节点，静态类型校验会报错

   ```python
   ValueError: Found edge ending at unknown node `parent_router`
   ```

3. 添加子图节点时通过 `destinations` 声明下游节点，便于渲染图结构时正确描绘拓扑关系

   ```python
   builder.add_node(
       "sub_graph", sub_graph,
       destinations=("parent_router",)
   )
   ```

   不加 `destinations` 不会影响动态路由，只是渲染的图结构不能正确描绘拓扑。


添加`destinations=("node_2",)`：


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command
from loguru import logger

# ==================== 子图 ====================
class SubState(TypedDict):
    data: str

def sub_node(state: SubState) -> Command:
    """子图节点：执行后动态路由回父图的 parent_router"""
    logger.info("[子图] sub_node 执行")
    return Command(
        update={"data": state["data"] + " → 子图"},
        goto="node_2",       # 路由到父图节点
        graph=Command.PARENT,       # 指定目标为父图
    )

sub_builder = StateGraph(state_schema=SubState)
sub_builder.add_node("sub_node", sub_node)
sub_builder.add_edge(START, "sub_node")
sub_graph = sub_builder.compile()



# ==================== 父图 ====================
class ParentState(TypedDict):
    data: str

def node_1(state: ParentState) -> ParentState:
    print("[父图] node_1 执行")
    return {"visited_a": True}

def node_2(state: ParentState) -> ParentState:
    print("[父图] node_2 执行")
    return {"visited_b": True}

parent_builder = StateGraph(state_schema=ParentState)
parent_builder.add_node(
    "sub_graph", sub_graph,
    destinations=("node_2",)
)

parent_builder.add_node("node_1", node_1)
parent_builder.add_node("node_2", node_2)
parent_builder.add_edge(START, "sub_graph")
parent_builder.add_edge("node_1", "node_2")
parent_builder.add_edge("node_2", END)
parent_graph = parent_builder.compile()

from IPython.display import display
display(parent_graph)



result = parent_graph.invoke({"data": "初始"})
print(f"\n最终结果: {result}")
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E5%AD%90%E5%9B%BE_53_0.png)
    


    [32m2026-12-15 01:09:00.461[0m | [1mINFO    [0m | [36m__main__[0m:[36msub_node[0m:[36m12[0m - [1m[子图] sub_node 执行[0m
    [父图] node_2 执行
    
    最终结果: {'data': '初始 → 子图'}
    
