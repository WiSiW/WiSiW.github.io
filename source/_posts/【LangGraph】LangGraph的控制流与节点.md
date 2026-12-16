---
title: 【LangGraph】LangGraph的控制流与节点
date: 2026-11-30 11:44:05
tags:
  - LangGraph
  - 控制流
  - 节点
---

# 【LangGraph】LangGraph的控制流与节点

## 1. 控制流

### 1.1 顺序结构

#### 1.1.1 add_edge：添加有向边
在两个节点之间添加一条有向边。


```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from operator import add

class OverAllState(TypedDict):
    logs: Annotated[list[str], add]
    cur_id: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    pre_id = state["cur_id"]
    return {
        "logs": ["node_1 finished"],
        "cur_id": pre_id + ", node_1"
    }

def node_2(state: OverAllState) -> OverAllState:
    pre_id = state["cur_id"]
    return {
        "logs": ["node_2 finished"],
        "cur_id": pre_id + ", node_2"
    }

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)

builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", END)
graph = builder.compile()
print(graph.invoke({"cur_id": "start"}))
```

    {'logs': ['node_1 finished', 'node_2 finished'], 'cur_id': 'start, node_1, node_2'}
    

图的执行流程如下：

```
START -> node_1 -> node_2 -> END
```

其中：

- **`START -> node_1`** 表示图从 `node_1` 开始执行；
- **`node_1 -> node_2`** 表示 `node_1` 执行完成后，继续执行 `node_2`；
- **`node_2 -> END`** 表示 `node_2` 执行完成后，图进入结束状态。

#### 1.1.2 add_sequence
构建一组按顺序执行的节点.传入一个可执行对象列表。LangGraph 会按照列表顺序依次添加节点，并在相邻节点之间自动添加边。默认情况下，函数名会被用作节点名称。


```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from operator import add

class OverAllState(TypedDict):
    logs: Annotated[list[str], add]
    cur_id: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    pre_id = state["cur_id"]
    return {
        "logs": ["node_1 finished"],
        "cur_id": pre_id + ", node_1"
    }

def node_2(state: OverAllState) -> OverAllState:
    pre_id = state["cur_id"]
    return {
        "logs": ["node_2 finished"],
        "cur_id": pre_id + ", node_2"
    }

builder.add_edge(START, "node_1")
builder.add_sequence([node_1, node_2])
builder.add_edge("node_2", END)
graph = builder.compile()
print(graph.invoke({"cur_id": "start"}))
```

    {'logs': ['node_1 finished', 'node_2 finished'], 'cur_id': 'start, node_1, node_2'}
    

其中：
```python
builder.add_sequence([node_1, node_2])
```
等价于：
```python

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)

builder.add_edge("node_1", "node_2")
```

相较于`add_node`和`add_edge`，`add_sequence`更适合于构建简单的线性执行流程。

#### 1.1.3 省略指向`END`的边
LangGraph 中，图的终止并不完全依赖某个真实执行的特殊节点。`END` 并不是运行阶段真正执行的节点**。也就是说，指向 `END` 的边不会像指向普通节点的边那样，触发一个真实的节点任务。它更多用于表达图结构中的“终止语义”：当前路径执行到这里即可结束。因此，在一些简单的线性流程中，即使省略指向`END`的边，最后一个节点执行完成后，如果没有后续节点被触发，图也可以正常结束。


```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from operator import add

class OverAllState(TypedDict):
    logs: Annotated[list[str], add]
    cur_id: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    pre_id = state["cur_id"]
    return {
        "logs": ["node_1 finished"],
        "cur_id": pre_id + ", node_1"
    }

def node_2(state: OverAllState) -> OverAllState:
    pre_id = state["cur_id"]
    return {
        "logs": ["node_2 finished"],
        "cur_id": pre_id + ", node_2"
    }

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)

builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")

graph = builder.compile()
print(graph.invoke({"cur_id": "start"}))
```

    {'logs': ['node_1 finished', 'node_2 finished'], 'cur_id': 'start, node_1, node_2'}
    

上述代码中，没有显示添加指向`END`的边，但图也自然结束。

**注意**：可以省略指向`END`的边，但不代表`END`没有意义。

显示添加可以让图结构更完整，也能更加清晰地表达【流程结束】。尤其是分支、条件跳转、循环推出等场景中，显示指向`END`更有利于阅读与维护。

### 1.2 分支结构

#### 1.2.1 静态分支

- **定义**：节点的下游候选节点 **在图编译阶段就完全确定**，只是运行时根据条件选择哪条边执行。
- 特点：
  - 下游节点集合固定，数量、目标在编译时确定
  - 运行时可选择**一个或多个**下游目标
  - 可以用来做条件分支，但不生成新的节点

##### 1.2.1.1 并行节点
最简单的静态分支形式。当多个节点都从同一个上游节点触发时，它们会在同一个超步被激活。
```python
builder.add_edge(START, "node_1")
builder.add_edge(START, "node_2")
```


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class OverAllState(TypedDict):
    day: str
    weather: str
    news: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "news": "没有新闻。"
    }

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)

builder.add_edge(START, "node_1")
builder.add_edge(START, "node_2")
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

graph = builder.compile()
print(graph.invoke({"day": "20261130"}))

from IPython.display import display

display(graph)
```

    {'day': '20261130'}{'day': '20261130'}
    
    {'day': '20261130', 'weather': '今天是个晴天。', 'news': '没有新闻。'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_10_1.png)
    


上述代码中，`node_1`和`node_2`都由`START`触发，图运行时，二者会在同一个超步中被调度，各自读取当前状态并独立执行。

**注意**：
- 这里的“并行”主要指**调度语义上的并行**；两个节点之间没有先后依赖；
- 它们的输出会在当前**超步**执行完成后统一合并到状态中；
- 如果两个节点写入同一个状态字段，则该字段通常需要配置合适的 **`Reducer`**，否则可能出现状态更新冲突，抛出 **`InvalidUpdateError`** 异常

##### 条件分支
`add_conditional_edges`，用于从某个上游节点出发，根据运行时状态选择下游节点。
```python
def add_conditional_edges(
    self,
    source: str,
    path: Callable[..., Hashable | Sequence[Hashable]]
    | Callable[..., Awaitable[Hashable | Sequence[Hashable]]]
    | Runnable[Any, Hashable | Sequence[Hashable]],
    path_map: dict[Hashable, str] | list[str] | None = None,
) -> Self:
```

参数：
- `source`：条件分支的起始节点；
- `path`：路由规则，表示跳转的目标节点，是一个可执行对象，通常是函数
  - 字符串或特殊对象 **`END`** 表示的单个目标；
  - 字符串或特殊对象 **`END`** 表示的多个目标组成的序列；
- `path_map`：路由规则的返回值到真实节点名之间的映射关系。可以是：
  - 省略，即取默认值 **`None`**，此时 **`path`** 返回值中出现的字符串必须是合法的节点名称。
  - 字典，维护 **`path`** 返回值和真实节点的映射。
  - 列表：`path_map=["node_a", "node_b", "node_c"]`，等价于：` path_map={"node_a": "node_a","node_b": "node_b","node_c": "node_c"}`

###### 不使用`path_map`
如果不传 `path_map`，那么路由函数的返回值通常是图中的节点名称。
```python
def router(state: OverAllState) -> Literal["node_1", "node_2"]: 
    if "诗" in state["content_type"]: 
        return "node_1" 
    return "node_2"
```
此时，`router` 返回的 `"node_1"` 和 `"node_2"` 必须能够直接对应图中已经注册的节点名。




```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

class OverAllState(TypedDict):
    topic: str
    weather: str
    news: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "news": "没有新闻。"
    }

def router(state: OverAllState) -> Literal["node_1", "node_2"]:
    if "天气" in state["topic"]:
        return "node_1"
    return "node_2"

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)

builder.add_conditional_edges(START, router)
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

graph = builder.compile()
print(graph.invoke({"topic": "天气"}))
print(graph.invoke({"topic": "新闻"}))

from IPython.display import display

display(graph)
```

    {'topic': '天气'}
    {'topic': '天气', 'weather': '今天是个晴天。'}
    {'topic': '新闻'}
    {'topic': '新闻', 'news': '没有新闻。'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_13_1.png)
    


**注意**：`__start__`指向`node_1`和`node_2`的线是虚线，这表示节点的跳转是有条件的，不是固定的。

###### 使用`path_map`
不使用节点名，而是返回业务语义更强的标识，可以使用`path_map`进行映射。
```python
def router(state: OverAllState) -> Literal["a", "b"]:
    if "天气" in state["topic"]:
        return "a"
    return "b"

builder.add_conditional_edges(
    START,
    router,
    path_map={
        "a": "node_1",
        "b": "node_2"
    }
)
```
其中`router`返回的`a`和`b`是通过`path_map`映射的节点。


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

class OverAllState(TypedDict):
    topic: str
    weather: str
    news: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "news": "没有新闻。"
    }

def router(state: OverAllState) -> Literal["a", "b"]:
    if "天气" in state["topic"]:
        return "a"
    return "b"

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)

builder.add_conditional_edges(
    START,
    router,
    path_map={
        "a": "node_1",
        "b": "node_2"
    }
)
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

graph = builder.compile()
print(graph.invoke({"topic": "天气"}))
print(graph.invoke({"topic": "新闻"}))

from IPython.display import display

display(graph)
```

    {'topic': '天气'}
    {'topic': '天气', 'weather': '今天是个晴天。'}
    {'topic': '新闻'}
    {'topic': '新闻', 'news': '没有新闻。'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_16_1.png)
    


优势：
- 路由函数可以返回业务含义更清晰的标签；
- 图节点名称可以保持工程化命名；
- 渲染图结构时，边上可以显示路由标签，使图更容易理解。

###### 同时路由至多个节点
`add_conditional_edges`也支持一次路由到多个下游节点。

1. 不使用`path_map`


```python
from typing import TypedDict, Literal, Sequence
from langgraph.graph import StateGraph, START, END

class OverAllState(TypedDict):
    topic: str
    weather: str
    news: str
    daytime: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "news": "没有新闻。"
    }

def node_3(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "daytime": "20261130"
    }

def router(state: OverAllState) -> Sequence[Literal["node_1", "node_2", "node_3"]]:
    if "天气" in state["topic"]:
        return ["node_1", "node_2"]
    return ["node_2", "node_3"]

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)

builder.add_conditional_edges(START, router)
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)
builder.add_edge("node_3", END)

graph = builder.compile()
print(graph.invoke({"topic": "天气"}))
print(graph.invoke({"topic": "新闻"}))

from IPython.display import display

display(graph)
```

    {'topic': '天气'}
    {'topic': '天气'}
    {'topic': '天气', 'weather': '今天是个晴天。', 'news': '没有新闻。'}
    {'topic': '新闻'}
    {'topic': '新闻'}
    {'topic': '新闻', 'news': '没有新闻。', 'daytime': '20261130'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_19_1.png)
    


在图结构中，`node_1`、`node_2`、`node_3`独立于图结构之外。

2. 使用`path_map`
通过`path_map`显式声明映射关系，明确下游节点集合。


```python
from typing import TypedDict, Literal, Sequence
from langgraph.graph import StateGraph, START, END

class OverAllState(TypedDict):
    topic: str
    weather: str
    news: str
    daytime: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "news": "没有新闻。"
    }

def node_3(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "daytime": "20261130"
    }

def router(state: OverAllState) -> Sequence[Literal["a", "b", "c"]]:
    if "天气" in state["topic"]:
        return ["a", "b"]
    return ["a", "c"]

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)

builder.add_conditional_edges(
    START,
    router,
    path_map={
        "a": "node_1",
        "b": "node_2",
        "c": "node_3",
    }
)
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)
builder.add_edge("node_3", END)

graph = builder.compile()
print(graph.invoke({"topic": "天气"}))
print(graph.invoke({"topic": "新闻"}))

from IPython.display import display

display(graph)
```

    {'topic': '天气'}{'topic': '天气'}
    
    {'topic': '天气', 'weather': '今天是个晴天。', 'news': '没有新闻。'}
    {'topic': '新闻'}
    {'topic': '新闻'}
    {'topic': '新闻', 'weather': '今天是个晴天。', 'daytime': '20261130'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_22_1.png)
    


##### defer node execcution
在添加节点时，设置`defer=True`，该节点不会在其被触发后立即执行，而是延迟到常规图运行流程结束后，再在**额外的超步**中触发执行。

适用于：
- 日志记录；
- 审计检查；
- 结果汇总；
- 收尾清理；
- 统一校验前面节点是否已完成。



```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from loguru import logger

class OverAllState(TypedDict):
    day: str
    weather: str
    news: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    print(state)
    return {
        "news": "没有新闻。"
    }

def node_1udit(state: OverAllState) -> OverAllState:
    logger.info(state)

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_1udit", node_1udit, defer=True)

builder.add_edge(START, "node_1")
builder.add_edge(START, "node_2")
builder.add_edge(START, "node_1udit")
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)
builder.add_edge("node_1udit", END)

graph = builder.compile()
print(graph.invoke({"day": "20261130"}))

from IPython.display import display

display(graph)
```

    [32m2026-12-04 03:14:37.056[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_audit[0m:[36m25[0m - [1m{'day': '20261130', 'weather': '今天是个晴天。', 'news': '没有新闻。'}[0m
    

    {'day': '20261130'}
    {'day': '20261130'}
    {'day': '20261130', 'weather': '今天是个晴天。', 'news': '没有新闻。'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_24_2.png)
    


在上述代码中：
- `node_1` 和 `node_2` 是普通节点，在常规流程中被触发；
- `audit_node` 虽然也由 `START` 触发，但由于设置了 `defer=True`，不会立即执行；
- `node_1` 和 `node_2` 都执行完成后，常规运行流程结束，`node_audit` 才会在额外的超步中执行；
- 因此，`node_audit` 中可以读取到 `node_1` 和 `node_1` 已经写入并提交后的状态。


`defer=True` 适合“最后执行”的收尾节点。

它的本质是通过特殊的 `Channel` 控制触发时机：

1. 编译阶段为延迟节点创建 `LastValueAfterFinish` 类型通道；
2. 常规运行阶段该通道可以被写入，但不可用，不会触发下游节点；
3. 常规流程结束后调用通道的 `finish()` 方法；
4. `finish()` 首次生效后将通道标记为可用；
5. 延迟节点在额外超步中被触发执行。


**底层实现机制**

![defer延迟触发机制](data:image/png;base64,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)

1. 编译阶段：使用特殊的`Channel`
   
   1-1. 编译状态图时，为边创建对应的`Channel`

   1-2. 根据节点的`defer`属性创建不同类型的`Channel`，`defer`默认为`False`
    ```python
    self.channels[branch_channel] = (
        LastValueAfterFinish(Any)
        if node.defer
        else EphemeralValue(Any, guard=False)
    )
    ```
    普通节点，边的通道类型是`EphemeralValue`；
    
    `defer=True`的节点，边的通道类型是特殊的`LastValueAfterFinish`
2. 运行阶段：写入但不触发
   
   2-1. 在图运行过程中，每个节点执行完成后，会向其下游边对应的`Channel`写入数据

   2-2. 常规的`Channel`在运行开始后处于可用状态，被写入后记录在`updated_channels`列表中，从而在下一步超步中触发下游节点的执行

   2-3. 但`LastValueAfterFinish`类型的节点起初不可用，首次被写入时不会添加到`updated_channels`列表中，下游节点也不会被触发

3. 结束后：调用`finish()`唤醒延迟节点
   
   3-1. `LangGraph`底层用`trigger_to_nodes`维护了边的`Channel -> 节点`的映射，是一个字典

   3-2. 每个超步结束后，运行时会根据`updated_channels`判断是否还有新的节点需要被触发

   3-3. 如果`updated_channels`和`trigger_to_nodes`的`key`没有交集，说明当前没有新的普通节点需要继续执行，常规运行流程已结束

   3-4. 此时，`LangGraph`运行时会调用所有`Channel`的`finish()`方法

   3-5. 对于普通的`Channel`，`finish()`通常不会产生新的触发效果；但对于`LastValueAfterFinish`类型的通道，首次调用`finish()`时，会将内部的`finished`标记设置为`True`，并返回`True`

   3-6. 一旦`finished=True`，该通道的`is_avaliable()`就会变为`True`

   3-7. 于是，原本被延迟的通道会被加入`updated_channels`，从而在额外的超步中触发对应的`defer`节点

综上所述，`defer=True`触发的边`Channel`为特殊类型`LastValueAfterFinish`，首次写入不触发；常规流程结束后，特殊通道`finish()`；通道变为可用；从而触发延迟节点，在额外超步中执行。

##### 动态分支

- 定义：节点的后续执行路径在 **运行时** 才确定，可以根据当前状态、输入数据或中间结果，动态决定要触发哪些下游任务或跳转到哪个下游节点。
- 特点：
  - 下游执行目标可以在运行时选择；
  - 下游任务数量可以在运行时决定；
  - 可以为同一个下游节点动态创建多个执行任务；
  - 适合实现 Map-Reduce 式动态扇出、多任务并行处理、运行时条件跳转等场景。
  
  需要注意的是，所谓“动态”通常不是指运行时临时创建新的节点定义。节点本身一般仍需要在图编译前注册。动态性主要体现在：**运行时决定触发哪些节点，以及为这些节点创建多少个执行任务**。
- 典型用法：
  - `Send`（动态扇出任务/数据）
  - `Command(goto=...)`（运行时跳转到下游节点）

###### 并行节点
`Send`** 结合 **`add_conditional_edges()`** 使用，可以用于动态扇出任务

扇出（Fan-out）：是指一个上游节点像扇子一样，向外分发出多个下游任务。例如，根据一个主题，同时生成诗、词、笑话三个任务；又如，根据一个列表，为列表中的每个元素动态启动一个处理任务。




```python
from langchain_ollama import ChatOllama
from langchain.messages import HumanMessage
from typing import TypedDict, Literal
from collections.abc import Sequence
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

CONTENT_TYPES = ["weather", "news", "daytime"]

class OverAllState(TypedDict):
    topic: str
    weather: str
    news: str
    daytime: str

class WorkerState(TypedDict):
    """
    node_work的私有状态，只在节点内部可用
    """
    content_type: Literal["weather", "news", "daytime"]
    prompt: str

class InputState(TypedDict):
    topic: str

class OutputState(TypedDict):
    weather: str
    news: str
    daytime: str


# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)


def node_work(state: WorkerState) -> OutputState:
    content_type = state["content_type"]
    prompt = state["prompt"]
    
    content = llm.invoke([HumanMessage(prompt)]).content
    
    return {
        content_type: content
    }

def router(state: InputState) -> Sequence[Send]:
    prompt = "请生成关于 {} 的 {}"
    english2chinese = {
        "weather": "天气",
        "news": "新闻",
        "daytime": "时间"
    }
    
    topic = state["topic"]
    return [
        Send(
            "node_work",
            {
                "content_type": content_type,
                "prompt": prompt.format(topic, english2chinese[content_type])
            }
        ) for content_type in CONTENT_TYPES
    ]

builder = StateGraph(state_schema=OverAllState, input_schema=InputState, output_schema=OutputState)

builder.add_node("node_work", node_work)
builder.add_conditional_edges(
    START,
    router,
    path_map=["node_work"]
)

builder.add_edge("node_work", END)

graph = builder.compile()
print(graph.invoke({"topic": "今天"}))

from IPython.display import display

display(graph)
```

    {'weather': '以下是关于今天（2023年10月5日）的天气信息示例（以北京为例）：\n\n---\n\n**今日天气概况**  \n🌤️ **天气状况**：晴转多云  \n🌡️ **气温**：12°C ~ 22°C  \n🌬️ **风速**：西北风3-4级  \n💧 **湿度**：55%  \n🌧️ **降水概率**：5%  \n\n**详细预报**  \n- **早晨**：晴，气温较低，建议穿外套。  \n- **中午**：多云，气温逐渐升高，适合户外活动。  \n- **傍晚**：局部有小雨，出行请注意携带雨具。  \n\n**温馨提示**  \n1. 白天紫外线较弱，但早晚温差较大，注意保暖。  \n2. 空气质量良好，适合开窗通风。  \n3. 若计划出行，建议关注实时交通和天气更新。  \n\n---\n\n*注：以上为模拟数据，实际天气请以当地气象台或天气App为准。*  \n需要其他地区的天气信息或更详细的预报，请告诉我！ 😊', 'news': '以下是关于**今天**（2023年10月15日）的新闻摘要，涵盖国际、科技、文化、体育等领域：\n\n---\n\n### **国际要闻**\n1. **联合国气候峰会召开**  \n   联合国在纽约召开气候峰会，各国代表就2030年减排目标展开激烈讨论。中国宣布将提前实现碳达峰目标，并呼吁发达国家提供更多资金支持发展中国家的绿色转型。\n\n2. **中东局势紧张升级**  \n   以色列与哈马斯的冲突持续，联合国秘书长古特雷斯呼吁立即停火，并警告局势可能引发更大规模的地区冲突。伊朗表示将加强地区军事部署，局势备受关注。\n\n---\n\n### **科技与创新**\n1. **SpaceX星舰试飞成功**  \n   美国SpaceX公司成功完成星舰（Starship）的首次轨道级试飞，火箭在佛罗里达州进行测试。此次试飞为未来载人登月和火星任务奠定基础。\n\n2. **AI医疗诊断系统获FDA批准**  \n   美国食品药品监督管理局（FDA）批准了一款基于AI的医疗影像诊断系统，可辅助医生快速识别肺癌、乳腺癌等疾病，提升早期诊断效率。\n\n---\n\n### **文化与社会**\n1. **全球电影票房纪录刷新**  \n   电影《奥本海默》（Oppenheimer）连续第12周蝉联北美票房冠军，全球票房突破10亿美元，成为今年最卖座的电影之一。\n\n2. **巴黎时装周开幕**  \n   2024年巴黎时装周于今日拉开帷幕，设计师们以可持续时尚为核心主题，推出环保材料制成的高定服装，呼应全球时尚产业的绿色转型趋势。\n\n---\n\n### **体育动态**\n1. **NBA季前赛激烈对决**  \n   金州勇士队以112-105战胜洛杉矶湖人队，库里砍下32分，成为全场焦点。比赛吸引了大量球迷现场观战，社交媒体上相关话题热度持续攀升。\n\n2. **中国网球公开赛进入正赛**  \n   中国网球公开赛今日进入正赛阶段，纳达尔、阿尔卡拉斯等名将亮相，赛事吸引了全球数亿观众在线观看。\n\n---\n\n### **其他热点**\n- **全球多地遭遇极端天气**  \n  欧洲多国因持续高温发布红色预警，部分地区气温突破40°C，引发山火和干旱风险。气象专家警告，气候变化加剧极端天气频率。\n\n- **SpaceX与NASA合作推进月球基地计划**  \n  美国NASA宣布与SpaceX合作，计划在2025年前建立月球轨道空间站，为未来载人登月和深空探索提供支持。\n\n---\n\n如需更具体的领域信息或深度分析，可进一步补充说明！ 🌍📰', 'daytime': '今天是2023年10月15日，星期日。当前时间（北京时间）为：  \n**15:30**  \n\n如需其他时区的时间或补充信息（如天气、日程提醒等），请告诉我您的需求！'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_29_1.png)
    


在上述代码中，`router()`并没有直接返回一个固定的下游节点名称，而是返回了多个`send`实例:
```python
[
    Send("node_work", { "content_type": "weather", ... })
    Send("node_work", { "content_type": "news", ... })
    Send("node_work", { "content_type": "daytime", ... })
]
```
每个`Send`实例都描述了一次独立的任务分发：
- 分发到哪个下游节点
- 各整个下游节点传入什么私有状态

在运行时会根据每个返回的`send`动态创建三个指向`node_work`的任务。三个任务执行的同一节点函数，但接收的私有状态不同，所以分别生成天气、新闻和日期，这些任务通常会在同一个超步中并行执行。

`Send`构造器：
```python
def __init__(self, /, node: str, arg: Any) -> None:
    """
    Initialize a new instance of the `Send` class.

    Args:
        node: The name of the target node to send the message to.
        arg: The state or message to send to the target node.
    """
    self.node = node
    self.arg = arg
```
参数：
- node：待启动的下游节点名称，必须是已在状态图中注册的合法名称
- arg：传递给下游节点的信息，仅对`node`指向的节点可见，通常应是私有状态。每个 `Send` 实例接收到的 `arg` 是独立的，互不相干。

**注意**：在`path_map`中需要显式声明了可能被路由的下游节点。

因为`Send`的目标和数量可以运行时动态决定，图渲染器无法仅靠运行时返回值提前知道图结构。通过`path_map`声明候选下游节点后，渲染图才能正确展示`START`到`node_work`的条件边关系。

如果多个并行任务写入同一个状态字段，通常需要为该字段定义`reducer`，用于合并多个任务的输出。

###### 条件分支

通过`Command(goto=...)`实现条件分支，与`add_conditional_edges()`相比，`Command`更适合**“状态更新”**和**“控制流跳转”**需求放在同一个节点返回值中的场景。

Command：用于控制图执行的多功能原语，它的构造器可以接受四个参数，并记录在同名类属性中：
- `update`：更新图状态，效果等同于节点直接返回状态更新字典；
- `goto`：指定节点执行完成后的跳转目标，可用于运行时条件分支。当需要同时更新状态并控制跳转时，比单独使用条件边更合适；
- `graph`：存在子图时，用于指定跳转发生在哪一层图中，例如从子图跳转到父图；
- `resume`：用于恢复被中断的图执行，常见于 `human-in-the-loop` 场景。


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command

class OverAllState(TypedDict):
    topic: str
    day: str
    weather: str
    news: str

builder = StateGraph(state_schema=OverAllState)

def node_1(state: OverAllState) -> OverAllState:
    return {
        "weather": "今天是个晴天。"
    }

def node_2(state: OverAllState) -> OverAllState:
    return {
        "news": "没有新闻。"
    }

def router(state: OverAllState) -> Command[Literal["node_1", "node_2", END]]:
    topic = state["topic"]
    
    if topic == "weather":
        return Command(goto="node_1")
    if topic == "news":
        return Command(goto="node_2")
    return Command(goto=END)

builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("router", router)

builder.add_edge(START, "router")
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

graph = builder.compile()
print(graph.invoke({"topic": "weather"}))
print(graph.invoke({"topic": "news"}))
print(graph.invoke({"topic": "daytime"}))

from IPython.display import display

display(graph)
```

    {'topic': 'weather', 'weather': '今天是个晴天。'}
    {'topic': 'news', 'news': '没有新闻。'}
    {'topic': 'daytime'}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_32_1.png)
    


在上述代码中，`router()`节点根据`topic`的值决定下一步跳转目标：
- `topic == ""`：跳转到`node_1`；
- `topic == ""`：跳转到`node_2`；
- 传入非法值时，跳转到`END`，图直接结束。

`router()`使用`Command[Literal["poem_node", "joke_node", END]]`作为返回值的注解。

注解不能限制`goto`只能写这些值，而是为了让LangGraph和类型检查工具知道：这个节点可能跳转到哪些目标。对于图结构渲染来说，这个注解非常重要。如果不声明，渲染出来的图可能无法正确表达`router`节点潜在的跳转关系。

**注意**：如果某个节点使用`Command(goto=...)`控制后续跳转，一般不要再给这个节点添加普通下游边。否则可能同时生效，导致多个下游节点同时触发。



##### 结论

应用场景：

场景     | 典型 API                           | 说明
-------- | --------------------------------- | ---
动态扇出 | `Send` + `add_conditional_edges()` | 运行时创建多个任务，常用于 `Map-Reduce`
动态跳转 | `Command(goto=...)`                | 节点内部根据状态决定跳转目标

区别：
- `Send`：更强调“一个节点动态分发多个任务实例”，解决的是运行时需要启动多个任务实例；
- `Command(goto=...)`：更强调“当前节点执行完后动态跳转到哪个节点”，解决的是当前节点执行完后要去哪里。

**注意**：无论是`Send`还是`Command(goto=...)`，目标节点通常都需要提前注册到图中。所谓“动态”，主要是运行时动态决定任务数量、任务输入或跳转路径，而不是运行时临时创建新的节点。

### 1.3 多分支汇聚：Fan-in
**扇出（Fan-out）**，它是指像打开扇子一样，由一个上游节点分发出多个下游分支。

与之相对，**扇入（Fan-in）**是指像合拢扇子一样，多个上游分支汇聚到同一个下游节点。

**Fan-out** 对应的是“分支结构”，**Fan-in** 对应的是“多分支汇聚结构”。

#### 1.3.1 静态扇入
- **与**：表示两个或多个条件同时满足
- **或**：表示两个或多个条件任意一个满足。

当多个上游分支同时汇入同一个下游节点时，根据触发条件的不同，可以分成两种情况：

- **“与”**触发：上游所有分支全部到达才可触发下游节点
- **“或”**触发：任意一个分支到达，都可以触发下游节点

##### 1.3.2 “与”触发：等待所有上游分支到达
通过`config["metadata"]["langgraph_step"]`获取当前`SuperStep`序号


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START
from langchain_core.runnables import RunnableConfig

from loguru import logger

class EmptyState(TypedDict):
    pass

def node_1(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_1 被触发", cur_step)
    return {}

def node_2(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_2 被触发", cur_step)
    return {}

def node_3(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_3 被触发", cur_step)
    return {}

def node_4(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_4 被触发", cur_step)
    return {}

def node_5(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_5 被触发", cur_step)
    return {}

builder = StateGraph(state_schema=EmptyState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)
builder.add_node("node_4", node_4)
builder.add_node("node_5", node_5)

builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_1", "node_3")
builder.add_edge("node_2", "node_4")
builder.add_edge(["node_3", "node_4"], "node_5")

graph = builder.compile()
graph.invoke({})

from IPython.display import display
display(graph)

```

    [32m2026-12-05 00:05:27.316[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m12[0m - [1mcur_step: 1, node_1 被触发[0m
    [32m2026-12-05 00:05:27.320[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_2[0m:[36m17[0m - [1mcur_step: 2, node_2 被触发[0m
    [32m2026-12-05 00:05:27.323[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_3[0m:[36m22[0m - [1mcur_step: 2, node_3 被触发[0m
    [32m2026-12-05 00:05:27.328[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_4[0m:[36m27[0m - [1mcur_step: 3, node_4 被触发[0m
    [32m2026-12-05 00:05:27.329[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_5[0m:[36m32[0m - [1mcur_step: 4, node_5 被触发[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_35_1.png)
    


在上述代码中：
- `node_1` 在第 1 个超步执行；
- `node_2` 和 `node_3` 在第 2 个超步并行执行；
- `node_4` 在第 3 个超步执行；
- `node_5` 在第 4 个超步执行。

`node_3`虽然在第 2 个超步已经执行结束了，但是`node_5`并不会立刻触发，而是等待`node_4`执行结束，因为在代码中使用的是`builder.add_edge(["node_c", "node_d"], "node_e")`，`node_5`需要等待`node_3`和`node_4`两个上游节点全部完成后，才会触发。

##### 1.3.3 “或”触发：任意上游分支到达即可触发
多个上游分支分别连接到同一个下游节点，但它们之间没有显式的同步等待关系。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START
from langchain_core.runnables import RunnableConfig

from loguru import logger

class EmptyState(TypedDict):
    pass

def node_1(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_1 被触发", cur_step)
    return {}

def node_2(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_2 被触发", cur_step)
    return {}

def node_3(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_3 被触发", cur_step)
    return {}

def node_4(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_4 被触发", cur_step)
    return {}

def node_5(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_5 被触发", cur_step)
    return {}

builder = StateGraph(state_schema=EmptyState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)
builder.add_node("node_4", node_4)
builder.add_node("node_5", node_5)

builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_1", "node_3")
builder.add_edge("node_2", "node_4")

builder.add_edge("node_3", "node_5")
builder.add_edge("node_4", "node_5")

graph = builder.compile()
graph.invoke({})

from IPython.display import display
display(graph)

```

    [32m2026-12-05 05:28:20.586[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m12[0m - [1mcur_step: 1, node_1 被触发[0m
    [32m2026-12-05 05:28:20.589[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_2[0m:[36m17[0m - [1mcur_step: 2, node_2 被触发[0m
    [32m2026-12-05 05:28:20.607[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_3[0m:[36m22[0m - [1mcur_step: 2, node_3 被触发[0m
    [32m2026-12-05 05:28:20.613[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_4[0m:[36m27[0m - [1mcur_step: 3, node_4 被触发[0m
    [32m2026-12-05 05:28:20.613[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_5[0m:[36m32[0m - [1mcur_step: 3, node_5 被触发[0m
    [32m2026-12-05 05:28:20.616[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_5[0m:[36m32[0m - [1mcur_step: 4, node_5 被触发[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_38_1.png)
    


在上述代码中，`node_5`被触发了两次：
- `node_3`在第 2 个超步执行完成后，触发`node_5`在第 3 个超步执行；
- `node_4`在第 3 个超步执行完成后，再次触发`node_5`在第 4 个超步执行。

这是因为使用了两条独立边：
```python
builder.add_edge("node_3", "node_5")
builder.add_edge("node_4", "node_5")
```
`node_3`与`node_4`是分别触发`node_5`，不需要进行等待另一个节点。


**注意**：
```python
builder.add_edge(["node_3", "node_4"], "node_5")
```
与
```python
builder.add_edge("node_3", "node_5")
builder.add_edge("node_4", "node_5")
```
不是等价写法。

#### 1.3.2 动态扇入-MapReduce结构
根据运行时数据，将一个任务拆分为多个子任务，并分别发送给下游节点处理。


`MapReduce`：拆分的多个子任务分别产生中间结果，并在后续通过 `Reducer` 进行合并，也就是重新 **扇入** 到一个下游节点中，最终得到统一的结果

核心阶段：
- `Map`：映射阶段
  
  将输入数据映射为中间结果。

  在 `LangGraph` 中，可以理解为通过 `Send` 将子任务分发给多个 `mapper` 节点实例，每个节点实例独立完成局部计算：将部分输入数据映射为中间结果。
  
- `Reduce`：归约阶段
  
  将多个子任务产生的中间结果进行汇总、合并或聚合，得到最终结果。
  
  在 `LangGraph` 中，通常由一个特定的 `reducer` 节点完成归约：它接收上游 `mapper` 节点实例产生的中间结果，处理后得到计算图的最终输出。


```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from _collections_abc import Sequence
from operator import add
from langchain_core.runnables import RunnableConfig

from loguru import logger

class OverAllState(TypedDict):
    input_values: list[str]
    entries: Annotated[list[tuple[str, int]], add]
    word_counts: dict[str, int]

def router_map(state: OverAllState) -> Sequence[Send]:
    input_values = state["input_values"]

    tasks = []
    for input_value in input_values:
        tasks.append(
            Send(
                "node_mapper",
                {"input_value": input_value}
            )
        )

    return tasks

class MaperInputState(TypedDict):
    input_value: str

def node_mapper(state: MaperInputState, config: RunnableConfig) -> OverAllState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("cur_step: {}, node_mapper 被触发", cur_step)
    
    input_value = state["input_value"]
    words = input_value.split(" ")
    entries = []

    for word in words:
        entries.append((word, 1))

    return {
        "entries": entries
    }

def node_reducer(state: OverAllState) -> OverAllState:
    entries = state["entries"]
    logger.info("reducer entries: {}", entries)

    shuffle_dict = {}

    for k, v in entries:
        if k not in shuffle_dict:
            shuffle_dict[k] = [v]
        else:
            shuffle_dict[k].append(v)

    logger.info("reducer shuffle entries: {}", shuffle_dict)

    reduce_dict = {}

    for k, v in shuffle_dict.items():
        reduce_dict[k] = sum(v)

    return {
        "word_counts": reduce_dict
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_mapper", node_mapper)
builder.add_node("node_reducer", node_reducer)
builder.add_conditional_edges(START, router_map, path_map=["node_mapper"])
builder.add_edge("node_mapper", "node_reducer")
builder.add_edge("node_reducer", END)

graph = builder.compile()
word_counts = graph.invoke(
    {"input_values": [
        "hello world",
        "hello Atguigu",
        "hello LLM"
    ]}
)

print(word_counts)

from IPython.display import display
display(graph)

```

    [32m2026-12-06 02:36:10.604[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_mapper[0m:[36m34[0m - [1mcur_step: 1, node_mapper 被触发[0m
    [32m2026-12-06 02:36:10.607[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_mapper[0m:[36m34[0m - [1mcur_step: 1, node_mapper 被触发[0m
    [32m2026-12-06 02:36:10.608[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_mapper[0m:[36m34[0m - [1mcur_step: 1, node_mapper 被触发[0m
    [32m2026-12-06 02:36:10.633[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_reducer[0m:[36m49[0m - [1mcur_step: 2, node_reducer 被触发[0m
    [32m2026-12-06 02:36:10.634[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_reducer[0m:[36m51[0m - [1mreducer entries: [('hello', 1), ('world', 1), ('hello', 1), ('Atguigu', 1), ('hello', 1), ('LLM', 1)][0m
    [32m2026-12-06 02:36:10.635[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_reducer[0m:[36m61[0m - [1mreducer shuffle entries: {'hello': [1, 1, 1], 'world': [1], 'Atguigu': [1], 'LLM': [1]}[0m
    

    {'input_values': ['hello world', 'hello Atguigu', 'hello LLM'], 'entries': [('hello', 1), ('world', 1), ('hello', 1), ('Atguigu', 1), ('hello', 1), ('LLM', 1)], 'word_counts': {'hello': 3, 'world': 1, 'Atguigu': 1, 'LLM': 1}}
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_41_2.png)
    


在上述代码中，节点`router_map`根据传入的`input_values`通过`Send`动态派发任务，创建多个`node_mapper`实例。

每个`node_mapper`实例负责处理一条输入数据，并输出中间产物：键值对，

随后，下游的`node_reducer`收集所有的中间结果，完成`Shuffle/Group`和最终的`Reduce`聚合。

具体流程如下：

输入`input_values: ["hello world","hello Atguigu","hello LLM"]`，`router_map`根据列表拆分为三个`Send`，动态创建三个`node_mapper`实例并行处理数据，分别是：`"hello world"`、`"hello Atguigu"`、`"hello LLM"`，返回的`entries`分别是：`[('hello', 1), ('world', 1)]`、`[('hello', 1), ('Atguigu', 1)]`、`[('hello', 1), ('LLM', 1)]`，在`node_reducer`中按照单词进行统计，得到结果：`{'word_counts': {'hello': 3, 'world': 1, 'Atguigu': 1, 'LLM': 1}}`

**注意**：`display(graph)` 展示的是节点级计算图，而不是运行时的任务实例图。因此在可视化图中只会看到一个 `mapper_node` 节点；但在实际运行时，`Send` 会根据输入数据动态创建多个 `mapper_node` 任务实例。

真实的任务运行图实际如下：
```mermaid
flowchart TD
    START([__start__])

    START --> M1["mapper_node # task 1"]
    START --> M2["mapper_node # task 2"]
    START --> M3["mapper_node # task 3"]

    M1 --> R["reducer_node task"]
    M2 --> R
    M3 --> R

    R --> END([__end__])
```

### 1.4 循环结构

#### 1.4.1 循环结构的实现
`LangChain Agent`底层运行图架构正是`ReAct`。

`ReAct` 是 `Reason + Action` 的缩写，即“推理 + 行动”架构。其核心思想是：

1. Reason：大模型根据当前消息状态进行推理，判断是否需要调用工具；
2. Action：如果需要调用工具，则生成工具调用请求；
3. Observation：工具执行后，将执行结果以 `ToolMessage` 的形式返回给大模型；
4. Loop：大模型基于新的观察结果继续推理，决定是否继续调用工具；
5. Final Answer**：当大模型不再发起工具调用时，生成最终回答，流程结束。

因此，`ReAct` 本质上是一个典型的 `LLM → Tool → LLM → Tool → ... → LLM` 循环结构。

有两种方式可以实现该循环：
- 静态实现：通过 `add_conditional_edges()` 在图结构中显式定义条件路由；
- 动态实现：通过 `Command(goto=...)` 在节点返回值中触发运行时跳转。

##### 1.4.2 静态实现
所谓“静态实现”，并不是指执行路径完全固定，而是指：**节点的下游候选集合在图编译阶段已经确定，运行时只是从这些候选节点中选择下一步。**


```python
from langchain_ollama import ChatOllama
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langchain.messages import HumanMessage, ToolMessage, SystemMessage
from langchain.tools import tool
from random import randint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool(parse_docstring=True)
def get_weather(city: str="北京"):
    """
    查询指定城市当日天气

    Args:
        city: 城市名称
    """
    return f"{city} 今天天气晴朗，东南风三级，气温 25~30 ℃"

@tool(parse_docstring=True)
def get_news(domain: Literal["AI", "食品安全"]):
    """
    查询特定领域的当日热点

    Args:
        domain: 特定领域
    """
    if domain == "AI":
        return "Anthropic 发布了 Claude Opus-4.8，但通过 API 用中文向它发送“你是谁？”时，大多数情况下返回的却是“Qwen”或“Deepseek”。"
    else:
        return "双汇发展子公司猪肉产品被抽检出抗生素超标37.5倍"

tools = [get_weather, get_news]

model_with_tools = llm.bind_tools(tools=tools)

class OverAllState(MessagesState):
    user_input: str
    final_answer: str

def node_input(state: OverAllState) -> OverAllState:
    return {
        "messages": [HumanMessage(state["user_input"])],
    }

def node_llm(state: OverAllState) -> OverAllState:
    messages = state["messages"]
    ai_msg = model_with_tools.invoke(messages)
    return {
        "messages": [ai_msg],
    }

def node_tool(state: OverAllState) -> OverAllState:
    messages = state["messages"]
    ai_msg = messages[-1]
    tool_calls = ai_msg.tool_calls

    fail_prob = 6 # 失败概率，6表示 60% 概率失败，7 -> 70%，8 -> 80%，依次类推

    for tool_call in tool_calls:
        if tool_call["name"] == "get_weather":
            # 生成 [0, 9] 范围内的随机数
            if randint(0, 9) < fail_prob: # 60% 概率因 “网络波动” 而调用失败
                messages.append(
                    ToolMessage(
                        content="网络波动，调用失败，请重试",
                        tool_call_id=tool_call["id"]
                    )
                )
            else:
                messages.append(get_weather.invoke(tool_call))
        elif tool_call["name"] == "get_news":
            # 生成 [0, 9] 范围内的随机数
            if randint(0, 9) < fail_prob: # 60% 概率因 “网络波动” 而调用失败
                messages.append(
                    ToolMessage(
                        content="网络波动，调用失败，请重试",
                        tool_call_id=tool_call["id"]
                    )
                )
            else:
                messages.append(get_news.invoke(tool_call))
        else:
            messages.append(
                ToolMessage(
                    content="工具名称错误，调用失败，请重试",
                    tool_call_id=tool_call["id"]
                )
            )

    return {
        "messages": messages
    }

def node_output(state: OverAllState) -> OverAllState:
    return {
        "final_answer": state["messages"][-1].content
    }

def router(state: OverAllState) -> Literal["node_tool", "node_output"]:
    messages = state["messages"]
    lst_msg = messages[-1]

    if lst_msg.tool_calls:
        return "node_tool"
    return "node_output"

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_input", node_input)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", node_tool)
builder.add_node("node_output", node_output)

builder.add_edge(START, "node_input")
builder.add_edge("node_input", "node_llm")
builder.add_conditional_edges(
    "node_llm",
    router
)
builder.add_edge("node_tool", "node_llm")
builder.add_edge("node_output", END)

graph = builder.compile()
ai_res = graph.invoke({
    "user_input": "帮我查询杭州当日天气和AI热点",
    "messages": [SystemMessage("如果工具调用失败，必须重新调用直至成功")]
})
food_safety_res = graph.invoke({
    "user_input": "帮我查询当日天气和食品安全相关的热点",
    "messages": [SystemMessage("如果工具调用失败，必须重新调用直至成功")]
})

print('=' * 30, '-> ai_res <-', '=' * 30)
print("user_input: ", ai_res["user_input"])
print("final_answer: ", ai_res["final_answer"])
for msg in ai_res["messages"]:
    msg.pretty_print()

print('=' * 30, '-> food_safety_res <-', '=' * 30)
print("user_input: ", food_safety_res["user_input"])
print("final_answer: ", food_safety_res["final_answer"])
for msg in food_safety_res["messages"]:
    msg.pretty_print()

from IPython.display import display
display(graph)

```

    ============================== -> ai_res <- ==============================
    user_input:  帮我查询杭州当日天气和AI热点
    final_answer:  看起来您遇到了API调用的异常情况。关于模型身份识别问题，这可能与API请求头的语言设置有关。建议检查以下两点：
    1. 确认API请求是否明确指定了模型版本参数
    2. 验证请求头中的Accept-Language字段是否为'en'而非'zh'
    
    需要我帮您重新查询杭州天气和AI热点新闻吗？
    ================================[1m System Message [0m================================
    
    如果工具调用失败，必须重新调用直至成功
    ================================[1m Human Message [0m=================================
    
    帮我查询杭州当日天气和AI热点
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (2a10bf85-c6ae-4bf3-8396-4baaafb227de)
     Call ID: 2a10bf85-c6ae-4bf3-8396-4baaafb227de
      Args:
        city: 杭州
      get_news (e90af299-96b8-4447-b6d6-87a4bc44a029)
     Call ID: e90af299-96b8-4447-b6d6-87a4bc44a029
      Args:
        domain: AI
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (bea10c06-8544-4c3e-972a-1bae36ab94cf)
     Call ID: bea10c06-8544-4c3e-972a-1bae36ab94cf
      Args:
        city: 杭州
      get_news (6334a8ec-ded3-4d7e-88ed-5ad3f73d0cf9)
     Call ID: 6334a8ec-ded3-4d7e-88ed-5ad3f73d0cf9
      Args:
        domain: AI
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    Anthropic 发布了 Claude Opus-4.8，但通过 API 用中文向它发送“你是谁？”时，大多数情况下返回的却是“Qwen”或“Deepseek”。
    ==================================[1m Ai Message [0m==================================
    
    看起来您遇到了API调用的异常情况。关于模型身份识别问题，这可能与API请求头的语言设置有关。建议检查以下两点：
    1. 确认API请求是否明确指定了模型版本参数
    2. 验证请求头中的Accept-Language字段是否为'en'而非'zh'
    
    需要我帮您重新查询杭州天气和AI热点新闻吗？
    ============================== -> food_safety_res <- ==============================
    user_input:  帮我查询当日天气和食品安全相关的热点
    final_answer:  北京今日天气晴朗，东南风3级，气温25~30℃。关于食品安全领域的热点新闻，目前最新通报显示：
    
    **双汇发展子公司猪肉产品被抽检出抗生素超标37.5倍**  
    该批次产品检出氟喹诺酮类抗生素残留量超标，已启动召回程序。建议关注官方通报及后续处理进展，此类问题可能涉及动物用药残留风险，需警惕食品安全隐患。
    ================================[1m System Message [0m================================
    
    如果工具调用失败，必须重新调用直至成功
    ================================[1m Human Message [0m=================================
    
    帮我查询当日天气和食品安全相关的热点
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_news (619e922b-3b95-4bc2-a3a6-2ac718f19552)
     Call ID: 619e922b-3b95-4bc2-a3a6-2ac718f19552
      Args:
        domain: 食品安全
      get_weather (171bc4f6-6239-471e-aaec-19ed414ea2a7)
     Call ID: 171bc4f6-6239-471e-aaec-19ed414ea2a7
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_news (3503e902-e327-4d90-97e7-842578826c99)
     Call ID: 3503e902-e327-4d90-97e7-842578826c99
      Args:
        domain: 食品安全
      get_weather (5e9ef3f3-bcf8-4f96-8e76-4291fc954fe1)
     Call ID: 5e9ef3f3-bcf8-4f96-8e76-4291fc954fe1
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气晴朗，东南风三级，气温 25~30 ℃
    ==================================[1m Ai Message [0m==================================
    
    北京今日天气晴朗，东南风3级，气温25~30℃。关于食品安全领域的热点新闻，我将为您重新查询最新信息：
    Tool Calls:
      get_news (b7567ef0-8abd-4acd-b01e-f73ad51968e3)
     Call ID: b7567ef0-8abd-4acd-b01e-f73ad51968e3
      Args:
        domain: 食品安全
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    双汇发展子公司猪肉产品被抽检出抗生素超标37.5倍
    ==================================[1m Ai Message [0m==================================
    
    北京今日天气晴朗，东南风3级，气温25~30℃。关于食品安全领域的热点新闻，目前最新通报显示：
    
    **双汇发展子公司猪肉产品被抽检出抗生素超标37.5倍**  
    该批次产品检出氟喹诺酮类抗生素残留量超标，已启动召回程序。建议关注官方通报及后续处理进展，此类问题可能涉及动物用药残留风险，需警惕食品安全隐患。
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_44_1.png)
    


在上述代码中，`node_llm`的下游节点是固定的，图结构在编译阶段已经知道`node_llm`可能流向`node_tool`或`node_output`，运行时只负责判断具体走向哪个节点，具体流程如下：
- State：全局变量中存储`user_input``messages`两个参数
  - user_input：存储用户信息
  - message：存储系统信息
- node_input：将输入的`user_input`包装为`HumanMessage`追加入`state.messages`中
- node_llm：将`messages`传入绑定了`tools`的LLM进行处理
- router：根据LLM返回的`message`中的`tool_calls`进行判断
  - 有：跳转至`node_tool`
  - 无：跳转至`node_output`
- node_tool：根据返回的`tool_calls`判断应该采用哪个工具
  - get_weather：查询指定城市当日天气
  - get_news：查询特定领域的当日热点
  - 调用的工具名称错误，`messages`中添加`ToolMessage(content="工具名称错误，调用失败，请重试",tool_call_id=tool_call["id"])`
- node_llm：将`messages`传入绑定了`tools`的LLM进行处理
- node_output：将`state.messages[-1].content`包装为`final_answer`返回

其中循环发生在`llm_node → tool_node → llm_node`，只要LLM持续返回工具调用错误，流程就会不断回到`node_llm`，形成`ReAct`。

**注意**：工具调用失败后重试主要依赖系统提示词`SystemMessage("如果工具调用失败，必须重新调用直至成功")`，将是否重试交由LLM决定，而不是由程序强制保证，因此如果模型在多次工具调用失败后选择停止重试并生成最终回答，运行图不会阻止它。

##### 动态实现
动态路由利用 `Command` 在运行时动态指定下一个要执行的节点。

**动态**指的是：节点在运行时，根据自身的执行结果，直接返回“状态更新 + 下一跳转指令”


```python
from langchain_ollama import ChatOllama
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langgraph.types import Command
from langchain.messages import HumanMessage, ToolMessage, SystemMessage
from langchain.tools import tool
from random import randint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool(parse_docstring=True)
def get_weather(city: str="北京"):
    """
    查询指定城市当日天气

    Args:
        city: 城市名称
    """
    return f"{city} 今天天气晴朗，东南风三级，气温 25~30 ℃"

@tool(parse_docstring=True)
def get_news(domain: Literal["AI", "食品安全"]):
    """
    查询特定领域的当日热点

    Args:
        domain: 特定领域
    """
    if domain == "AI":
        return "Anthropic 发布了 Claude Opus-4.8，但通过 API 用中文向它发送“你是谁？”时，大多数情况下返回的却是“Qwen”或“Deepseek”。"
    else:
        return "双汇发展子公司猪肉产品被抽检出抗生素超标37.5倍"

tools = [get_weather, get_news]

model_with_tools = llm.bind_tools(tools=tools)

class OverAllState(MessagesState):
    user_input: str
    final_answer: str

def node_input(state: OverAllState) -> OverAllState:
    return {
        "messages": [HumanMessage(state["user_input"])],
    }

def node_llm(state: OverAllState) -> Command[Literal["node_tool", "node_output"]]:
    messages = state["messages"]
    ai_msg = model_with_tools.invoke(messages)
    if ai_msg.tool_calls:
        goto = "node_tool"
    else:
        goto = "node_output"
    return Command(
        goto=goto,
        update={
            "messages": [ai_msg],
        }
    )

def node_tool(state: OverAllState) -> OverAllState:
    messages = state["messages"]
    ai_msg = messages[-1]
    tool_calls = ai_msg.tool_calls

    fail_prob = 6 # 失败概率，6表示 60% 概率失败，7 -> 70%，8 -> 80%，依次类推

    for tool_call in tool_calls:
        if tool_call["name"] == "get_weather":
            # 生成 [0, 9] 范围内的随机数
            if randint(0, 9) < fail_prob: # 60% 概率因 “网络波动” 而调用失败
                messages.append(
                    ToolMessage(
                        content="网络波动，调用失败，请重试",
                        tool_call_id=tool_call["id"]
                    )
                )
            else:
                messages.append(get_weather.invoke(tool_call))
        elif tool_call["name"] == "get_news":
            # 生成 [0, 9] 范围内的随机数
            if randint(0, 9) < fail_prob: # 60% 概率因 “网络波动” 而调用失败
                messages.append(
                    ToolMessage(
                        content="网络波动，调用失败，请重试",
                        tool_call_id=tool_call["id"]
                    )
                )
            else:
                messages.append(get_news.invoke(tool_call))
        else:
            messages.append(
                ToolMessage(
                    content="工具名称错误，调用失败，请重试",
                    tool_call_id=tool_call["id"]
                )
            )

    return {
        "messages": messages
    }

def node_output(state: OverAllState) -> OverAllState:
    return {
        "final_answer": state["messages"][-1].content
    }

def router(state: OverAllState) -> Literal["node_tool", "node_output"]:
    messages = state["messages"]
    lst_msg = messages[-1]

    if lst_msg.tool_calls:
        return "node_tool"
    return "node_output"

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_input", node_input)
builder.add_node("node_llm", node_llm)
builder.add_node("node_tool", node_tool)
builder.add_node("node_output", node_output)

builder.add_edge(START, "node_input")
builder.add_edge("node_input", "node_llm")
builder.add_edge("node_tool", "node_llm")
builder.add_edge("node_output", END)

graph = builder.compile()
ai_res = graph.invoke({
    "user_input": "帮我查询杭州当日天气和AI热点",
    "messages": [SystemMessage("如果工具调用失败，必须重新调用直至成功")]
})
food_safety_res = graph.invoke({
    "user_input": "帮我查询当日天气和食品安全相关的热点",
    "messages": [SystemMessage("如果工具调用失败，必须重新调用直至成功")]
})

print('=' * 30, '-> ai_res <-', '=' * 30)
print("user_input: ", ai_res["user_input"])
print("final_answer: ", ai_res["final_answer"])
for msg in ai_res["messages"]:
    msg.pretty_print()

print('=' * 30, '-> food_safety_res <-', '=' * 30)
print("user_input: ", food_safety_res["user_input"])
print("final_answer: ", food_safety_res["final_answer"])
for msg in food_safety_res["messages"]:
    msg.pretty_print()

from IPython.display import display
display(graph)

```

    ============================== -> ai_res <- ==============================
    user_input:  帮我查询杭州当日天气和AI热点
    final_answer:  Anthropic 的 Claude Opus-4.8 模型在中文环境下出现异常响应，可能与以下原因有关：
    
    1. **模型切换错误**：部分 API 调用可能误触发了其他模型（如 Qwen/Deepseek）的响应
    2. **语言适配问题**：中文提示词可能触发了模型的多语言混合响应机制
    3. **API 路由异常**：网络波动可能导致请求路由到非预期的模型实例
    
    建议尝试以下方案：
    - 检查 API 请求头中的 `Accept-Language` 字段设置
    - 确认模型版本号是否为最新（当前最新版本为 4.8.2）
    - 尝试添加明确的模型标识符（如 `model:claude-2.1`）到请求参数
    
    需要我帮您重新调用天气或新闻接口吗？
    ================================[1m System Message [0m================================
    
    如果工具调用失败，必须重新调用直至成功
    ================================[1m Human Message [0m=================================
    
    帮我查询杭州当日天气和AI热点
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (3b158793-50ed-429e-a827-efceecebb0cf)
     Call ID: 3b158793-50ed-429e-a827-efceecebb0cf
      Args:
        city: 杭州
      get_news (6617b885-d95f-46ed-8f0b-e51ff9da44e3)
     Call ID: 6617b885-d95f-46ed-8f0b-e51ff9da44e3
      Args:
        domain: AI
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    Anthropic 发布了 Claude Opus-4.8，但通过 API 用中文向它发送“你是谁？”时，大多数情况下返回的却是“Qwen”或“Deepseek”。
    ==================================[1m Ai Message [0m==================================
    
    Anthropic 的 Claude Opus-4.8 模型在中文环境下出现异常响应，可能与以下原因有关：
    
    1. **模型切换错误**：部分 API 调用可能误触发了其他模型（如 Qwen/Deepseek）的响应
    2. **语言适配问题**：中文提示词可能触发了模型的多语言混合响应机制
    3. **API 路由异常**：网络波动可能导致请求路由到非预期的模型实例
    
    建议尝试以下方案：
    - 检查 API 请求头中的 `Accept-Language` 字段设置
    - 确认模型版本号是否为最新（当前最新版本为 4.8.2）
    - 尝试添加明确的模型标识符（如 `model:claude-2.1`）到请求参数
    
    需要我帮您重新调用天气或新闻接口吗？
    ============================== -> food_safety_res <- ==============================
    user_input:  帮我查询当日天气和食品安全相关的热点
    final_answer:  今日北京天气晴朗，气温25~30℃，东南风三级。关于食品安全热点，目前双汇发展子公司的一款猪肉产品被抽检出抗生素超标37.5倍，具体情况建议关注权威部门后续通报。需要了解更多资讯吗？
    ================================[1m System Message [0m================================
    
    如果工具调用失败，必须重新调用直至成功
    ================================[1m Human Message [0m=================================
    
    帮我查询当日天气和食品安全相关的热点
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_news (1e8453c7-d2c8-4cc3-9bd3-7f16dded21b1)
     Call ID: 1e8453c7-d2c8-4cc3-9bd3-7f16dded21b1
      Args:
        domain: 食品安全
      get_weather (baafdedd-fd19-4de9-8feb-4b1457fed9a4)
     Call ID: baafdedd-fd19-4de9-8feb-4b1457fed9a4
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    双汇发展子公司猪肉产品被抽检出抗生素超标37.5倍
    =================================[1m Tool Message [0m=================================
    
    网络波动，调用失败，请重试
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (ba57c282-0332-4e06-9fbd-a55e7823de89)
     Call ID: ba57c282-0332-4e06-9fbd-a55e7823de89
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气晴朗，东南风三级，气温 25~30 ℃
    ==================================[1m Ai Message [0m==================================
    
    今日北京天气晴朗，气温25~30℃，东南风三级。关于食品安全热点，目前双汇发展子公司的一款猪肉产品被抽检出抗生素超标37.5倍，具体情况建议关注权威部门后续通报。需要了解更多资讯吗？
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_47_1.png)
    


在上述代码中，与**静态路由**的区别在于节点`node_llm`：
```python
def node_llm(state: OverAllState) -> Command[Literal["node_tool", "node_output"]]:
    messages = state["messages"]
    ai_msg = model_with_tools.invoke(messages)
    if ai_msg.tool_calls:
        goto = "node_tool"
    else:
        goto = "node_output"
    return Command(
        goto=goto,
        update={
            "messages": [ai_msg],
        }
    )
```
`node_llm`节点会根据LLM返回结果决定后续流程：
- `ai_message.tool_calls`为空，`goto="node_output"`
- `ai_message.tool_calls`不为空，`goto="node_tool"`
返回值类型为`Command[Literal["tool_node", "output_node"]]`，表明节点返回值是一个`Command`对象，且`goto`字段只能是`node_tool`或`node_output`
将路由逻辑内聚在`node_llm`节点中，不在需要额外定义`router()`函数，也不需要通过`add_conditional_edges()`添加条件边。


##### 区别
静态实现                               | 动态实现
---------- | -------------------------------------- | ---
路由位置   | 路由逻辑在独立的 **`router()`** 函数中 | 路由逻辑写在节点返回值中
图结构表达 | 显式声明条件边，更直观                 | 控制逻辑更内聚，代码更紧凑
适合场景   | 路由规则独立、希望图结构更清晰         | 节点执行结果直接决定下一跳

这两种方式都能实现`ReAct`，本质区别在于**路由逻辑卸载哪里**：
- 静态实现：把路由逻辑放在图定义阶段，基于`add_conditional_edges()`
- 动态实现：把路由逻辑放在节点返回值中，基于`Command(goto=...)`

#### 引入递归限制
在存在循环结构的图中，如果没有合理的停止条件，运行图可能会一直循环执行。为了避免无限循环，`LangGraph` 提供了**递归限制**机制，用于限制单次图运行过程中允许执行的最大 `SuperStep` 数量。

##### 步骤计数器
`recursion_limit` 表示单次图运行过程中允许执行的最大 `SuperStep` 数量。可以在调用运行图时通过 `config` 显式配置：

```python
graph.invoke(input, config={"recursion_limit": 10})
```

**注意**：`recursion_limit`的默认值可能会随着版本、运行环境而变化。


版本变化：

官方文档提到：从 `LangGraph 1.0.6` 开始，`recursion_limit` 默认为 `1000`，本项目运行在 `LangGraph 1.2.24` 版本，实测发现 `recursion_limit` 默认为 `10007`。

默认值：

来源                              | 默认值      | 说明
--------------------------------- | ---------- | ------------
`langchain_core.runnables.config` | `25`    | `RunnableConfig` 中定义的默认值，`LangChain Agent` 运行时生效
`langgraph._internal._config`     | `10000` | `LangGraph` 本地图运行时内部配置中的默认值，自定义 `LangGraph` 图结构时生效
`langgraph_api.utils.config`      | `10011` | `LangGraph API / 服务侧`相关配置中的默认值

对于自定义图结构的 `LangGraph` 运行时，其默认值取自 `langgraph._internal._config`：
```python
DEFAULT_RECURSION_LIMIT = _DefaultRecursionLimit(
    getenv("LANGGRAPH_DEFAULT_RECURSION_LIMIT", "10007")
)
```
所以调试看到的默认值为 `10007`。

在实际开发过程中，通过显示传入`recursion_limit`，避免不同版本、不同运行入口或不同部署方式下默认值不同导致实际运行结果和预期不符。

##### 优雅退出：主动方法（Proactive Approach）
`RemainingSteps` 是 `LangGraph` 提供的特殊托管值，表示**剩余可用步数**，由运行时维护。

`LangGraph` 运行时会根据当前步数和 `recursion_limit` 计算剩余步数，并填充到 `RemainingSteps` 类型的状态字段中。开发者可以在状态中声明一个 `RemainingSteps` 类型的字段，来获取**剩余可用步数**。

借助 `RemainingSteps`，可以在图内部提前判断剩余步数是否充足，并根据剩余步数动态路由。例如，当剩余步数较少时，不再继续循环，而是路由到 `END` 或兜底节点，从而让运行图正常结束。

这种方式是在达到递归限制之前主动处理，因此称为 **主动方法（Proactive Approach）**。




```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.managed import RemainingSteps
from langchain_core.runnables.config import RunnableConfig

from loguru import logger

class OverAllState(TypedDict):
    remaining_steps: RemainingSteps

def loop_node(state: OverAllState, config: RunnableConfig) -> OverAllState:
    cur_step = config["metadata"]["langgraph_step"]
    remaining_steps = state["remaining_steps"]
    logger.info("loop_node, cur_step: {}, remaining_step: {}", cur_step, remaining_steps)

def router(state: OverAllState) -> Literal["loop_node", END]:
    remaining_steps = state["remaining_steps"]
    if remaining_steps < 3:
        logger.info("当前可用超步：{}，已不足2步，终止运行图", remaining_steps)
        return END
    return "loop_node"

builder = StateGraph(state_schema=OverAllState)
builder.add_node("loop_node", loop_node)
builder.add_edge(START, "loop_node")
builder.add_conditional_edges("loop_node", router)

graph = builder.compile()
graph.invoke({}, config={"recursion_limit": 10})

from IPython.display import display
display(graph)
```

    [32m2026-12-07 05:01:44.589[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 1, remaining_step: 9[0m
    [32m2026-12-07 05:01:44.591[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 2, remaining_step: 8[0m
    [32m2026-12-07 05:01:44.593[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 3, remaining_step: 7[0m
    [32m2026-12-07 05:01:44.595[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 4, remaining_step: 6[0m
    [32m2026-12-07 05:01:44.597[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 5, remaining_step: 5[0m
    [32m2026-12-07 05:01:44.599[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 6, remaining_step: 4[0m
    [32m2026-12-07 05:01:44.600[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 7, remaining_step: 3[0m
    [32m2026-12-07 05:01:44.601[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m14[0m - [1mloop_node, cur_step: 8, remaining_step: 2[0m
    [32m2026-12-07 05:01:44.602[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m19[0m - [1m当前可用超步：2，已不足2步，终止运行图[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_51_1.png)
    


##### 异常中断
如果图中存在循环结构，并且运行图在达到停止条件之前耗尽了允许的最大步数，`LangGraph` 会抛出 `GraphRecursionError`。

在图外部捕获该异常，处理递归限制超限的情况。由于这种方式是在异常已经发生之后再处理，因此称为 **被动方法（`Reactive Approach`）**。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.errors import GraphRecursionError
from langchain_core.runnables import RunnableConfig

from loguru import logger

class EmptyState(TypedDict):
    pass

def loop_node(state: EmptyState, config: RunnableConfig) -> EmptyState:
    cur_step = config["metadata"]["langgraph_step"]
    logger.info("loop_node, cur_step: {}", cur_step)

builder = StateGraph(state_schema=EmptyState)
builder.add_node("loop_node", loop_node)
builder.add_edge(START, "loop_node")
builder.add_edge("loop_node", "loop_node")

graph = builder.compile()
try:
    graph.invoke({}, config={"recursion_limit": 10})
except GraphRecursionError as e:
    logger.info("超步数量达到最大限制，抛出异常: {}", e)

from IPython.display import display
display(graph)
```

    [32m2026-12-07 05:02:45.259[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 1[0m
    [32m2026-12-07 05:02:45.261[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 2[0m
    [32m2026-12-07 05:02:45.263[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 3[0m
    [32m2026-12-07 05:02:45.266[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 4[0m
    [32m2026-12-07 05:02:45.267[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 5[0m
    [32m2026-12-07 05:02:45.268[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 6[0m
    [32m2026-12-07 05:02:45.269[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 7[0m
    [32m2026-12-07 05:02:45.270[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 8[0m
    [32m2026-12-07 05:02:45.271[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 9[0m
    [32m2026-12-07 05:02:45.271[0m | [1mINFO    [0m | [36m__main__[0m:[36mloop_node[0m:[36m13[0m - [1mloop_node, cur_step: 10[0m
    [32m2026-12-07 05:02:45.272[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m24[0m - [1m超步数量达到最大限制，抛出异常: Recursion limit of 10 reached without hitting a stop condition. You can increase the limit by setting the `recursion_limit` config key.
    For troubleshooting, visit: https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_53_1.png)
    


**注意**：这种方式虽然可以避免异常导致整个进程崩溃，但图本身已经被异常中断，不能像主动方法那样正常结束。

##### 主动与被动的区别

区别在于：
> 主动方法是在图内部提前处理递归限制；被动方法是在图外部捕获`递归限制异常`。

方法                            | 超限检测     | 处理方法                          | 控制流  
:------------------------------ | :----------- | :------------------------------ | :-------------------
主动(借助 `RemainingSteps`)      | 达到限制之前 | 在图结构内部通过条件路由处理        | 图继续运行，正常结束
被动(捕获 `GraphRecursionError`) | 超出限制之后 | 图结构外部，通过 `try/except` 处理 | 图运行被异常中断



**主动方法的优势：**

- 在图内部实现优雅降级
- 可以将中间状态保存到检查点中
- 通过返回部分结果改善用户体验
- 图可以正常完成，不会抛出异常

**被动方法的优势：**

- 实现更简单
- 不需要修改图的内部逻辑
- 可以集中处理错误

实际开发中，如果循环结构本身是业务逻辑的一部分，例如 **ReAct 循环、多轮反思、自我修正、工具调用重试** 等，更推荐使用主动方法，在图内部提前处理递归限制。

如果只是为了兜底防止无限循环，也可以保留被动方法，在最外层捕获 `GraphRecursionError`，作为最后一道防线。

### 1.5 LangGraph中的边

#### 1.5.1 边的定义与分类
`Edges(边)` 定义了节点之间的依赖关系，决定图如何根据当前状态决定下一步，以及何时停止运行。

主要由以下几个分类：
1. 普通边（Normal Edges）：表示从当前节点直接流转到下一个节点
   `builder.add_edge("node_1", "node_2")`
2. 条件边（Conditional Edges）：表示当前节点执行完成后，调用一个**路由函数**`router()`来决定下一步进入哪个或哪些节点
   `builder.add_conditional_edges("node_a", router)`，`router`会根据当前图的`State`返回下游节点：
   - 一个节点名：下一步进入该节点
   - 多个节点名：这些节点会在下一步超步中并行执行
    
    条件边还可以通过在节点中返回`Command(goto=...)`来实现，两者只是方式不同，但性质和作用完全一致
3. 入口点（Entry Point）：表示图开始运行时，首先执行哪个节点
   `builder.add_edge(START, "node_a")`或者`builder.set_entry_point("node_a")`，两者等价
4. 条件入口点（Conditional Entry Point）：表示图开始运行时，并不固定进入某一个节点，而是先调用一个路由函数，再根据路由结果决定首先执行哪个或哪些节点
   `builder.add_conditional_edges(START, router)`

**注意**：
- 一个节点可以有多个出边。这些出边对应的目标节点会在下一个超步中**并行执行**
- 在实际开发中，同一节点尽量只选择一种路由机制：
  - 要么使用普通边，固定流转
  - 要么使用条件边或`Command(goto=...)`，动态流转
  
- 不要在同一个节点上同时混用普通边和动态路由，否则多个路径可能同时生效，最终导致运行图逻辑混乱。

#### 1.5.2 指向END的终止边
严格来说，**`END`** 不是普通业务节点，而是 **LangGraph 中的特殊终止标记**。当流程流转到 **`END`** 时，表示该路径不再继续执行后续节点。

可以分为两类：
1. 终止点（Finish Point）：表示某个节点执行完成后，图流程结束。本质上是一条以`END`为目标点的普通边。
   `builder.add_edge("node_1", END)`或者`builder.set_finish_point("node_1")`，两者等价。
2. 条件终止点（Conditional Finished Point）：表示图在运行过程中，通过**路由函数**判断是否继续执行后续节点，还是终止当前路径。本质上是一条路由结果中包含`END`的条件边。
   ```python
   def router(state: EmptyState) -> Literal["node_2", END]:
      if state["is_finished"]:
         return END
      return "node_2"

   builder.add_conditional_edges("node_1", router)
   ```



**注意**：
- 在编译后的运行图中，终止边和`END`并没有具体的`channel`和节点与之对应，它们只是**终止标记**，表示运行图的结束
- 终止边的声明可以省略，`LangGraph`运行时会在没有活跃节点时自然终止。但是，为了程序的可读性和图结构可视化渲染器的正常工作，最好显示声明指向`END`的边

### 1.6 Node总结：LangGraph的节点

#### 1.6.1 节点的本质

`LangGraph` 的节点通常是一个可调用对象，最常见的是同步或异步 `Python` 函数：

```python
def sync_node(state: State) -> State:
    ...

async def async_node(state: State) -> State:
    ...
```

除此之外，节点也可以是符合要求的其他可调用对象或 `Runnable` 实例。

从源码实现角度看，节点最终会被转换或包装为可运行对象，并作为 `PregelNode.bound` 保存。


#### 1.6.2 节点函数的完整形态

普通图节点通常使用以下四个参数：

- `state`：输入节点的图状态。`state` 是位置传参，因此参数名称不重要，但通常约定命名为 `state`

- `config`：状态图的运行时配置，它是一个 `RunnableConfig` 实例，底层运行时在节点函数执行前通过关键字传参动态注入。

  可以通过 `config` 访问当前线程的 `thread_id`、超步序号、递归限制等配置信息。如下

  ```python
  config["configurable"]["thread_id"] 
  config["recursion_limit"]
  config["metadata"]
  ```

- `runtime`：状态图的运行时对象，可以通过它访问运行时上下文、长期记忆存储器等信息。底层运行时在节点函数执行前通过关键字传参动态注入。

- `writer`：流式写入器，通常用于自定义流式输出。详见流处理章节。

典型写法如下： 

```python
def node(state: State, config: RunnableConfig, runtime: Runtime[Context]) -> State:
    ...
```

- 编译图时传入 `checkpointer`，并在调用时传入 `config`，可以在节点中通过 `config` 间接访问当前调用的配置信息，如 `thread_id`。
- 编译图时传入 `store` 后，可以在节点中通过 `runtime.store` 访问长期记忆存储器。
- 初始化状态图时传入 `context_schema`，并在调用时传入 `context` 后，可以在节点中通过 `runtime.context` 访问运行时上下文。

#### 1.6.3 节点的触发和执行

##### 1.6.3.1 节点的触发

###### 用户层面

从用户层面看，节点由图中的控制流关系（普通边、条件边和动态控制指令）触发：

- 普通边决定固定的后继节点。
- 条件边根据路由函数的返回值决定后继节点。
  - 可以返回普通节点名称
  - 也可以返回 `Send` 实例，从而动态派发多个并行任务，常用于 `Map-Reduce` 场景。

- `Command.goto` 可以在节点返回时动态指定后继节点。


###### 源码实现

从源码实现角度看，`LangGraph` 会将图状态和节点之间的触发关系组织为通道。

其中，状态字段通常对应状态通道，节点之间的控制流关系则通过触发通道或屏障通道表示。对于普通的单节点触发关系，目标节点通常会订阅如下形式的内部通道：`branch:to:<node_name>`

例如，对于普通边：

```python
builder.add_edge("node_1", "node_2")
```

运行时 `node_1` 的写入器会向以下通道写入数据：

```text
branch:to:node_2
```

而 `node_2` 会将该通道注册为自己的触发通道。

条件边和 `Command.goto` 最终也会根据目标节点生成相应的触发通道写入。`Send` 则会生成动态派发任务所需的 `Send 数据包。

对于多个前驱节点共同汇聚到同一个节点的情况，底层还可能使用类似下面的屏障通道：`join:<node_a>+<node_b>:<node_c>`

用于等待指定的前驱节点全部完成。

当某个节点订阅的触发通道在当前超步中产生新的写入后，该节点会在下一超步被调度。

##### 1.6.3.2 节点的执行

###### 用户层面

从用户层面看，节点执行过程可以理解为：

1. `LangGraph` 从当前图状态中读取节点需要的字段，并构造节点输入。

2. 调用节点函数，执行其业务逻辑。

3. 节点函数返回状态更新、`Command` 或其他受支持的结果。

4. `LangGraph` 将节点返回值转换为状态通道和控制通道的写入条目。

5. 如果当前节点挂载了条件边，则执行条件边路由逻辑，根据包含当前节点更新的状态决定后继节点。

6. 当前超步的所有任务执行完毕后，`LangGraph` 汇总这些写入，并根据各状态字段的 `Reducer` 规则更新图状态。

节点通常只需要返回发生变化的字段，而不需要返回完整状态。例如：

```python
def node_a(state: State) -> State:
    return {"count": state["count"] + 1}
```

其中：

```python
{"count": state["count"] + 1}
```

表示对状态的更新，而不是一份必须包含所有字段的完整状态。

###### 源码实现

从源码实现角度看，**节点业务逻辑**、**状态写入逻辑**和**控制流写入逻辑**会被组合成一个可顺序执行的可运行对象。

编译节点时，`LangGraph` 会创建一个 `PregelNode`。

相关源码位于 `CompiledStateGraph` 类的 `attach_node()` 方法中，如下

```python
self.nodes[key] = PregelNode(
    triggers=[branch_channel],
    # read state keys and managed values
    channels=("__root__" if is_single_input else input_channels),
    # coerce state dict to schema class (eg. pydantic model)
    mapper=mapper,
    # publish to state keys
    writers=[ChannelWrite(write_entries)],
    metadata=node.metadata,
    retry_policy=node.retry_policy,
    cache_policy=node.cache_policy,
    bound=node.runnable,  # type: ignore[arg-type]
)
```

其中：

- `bound`： 保存节点的业务逻辑；
- `writers`： 保存节点执行完成后需要调用的写入器；
- `triggers`： 保存能够触发该节点的通道。

可以近似表示为：

```text
PregelNode
├── bound：节点业务逻辑
├── writers：状态和控制流写入器
└── triggers：能够触发该节点的通道
```

因此，从整体上看，节点执行并不是简单地”调用一个函数并返回结果”，而是：

> 执行业务逻辑，生成状态和控制流写入，并通过目标节点触发通道或动态任务写入，为下一超步生成待调度任务，持续推动计算图运行。


## 2. 节点执行与容错机制
节点执行失败时，如果未做任何处理，可能导致整个运行图执行失败。为了提升运行图的稳定性，处理临时故障、超时、异常恢复以及重复计算等问题，**`LangGraph`** 提供了一系列节点执行与容错机制：重试、超时设置、异常处理和节点缓存。对应关系如下：

| 问题/场景 | 对应机制               | 机制类型         | 说明
| -------- | ---------------------- | --------------- | ------------------------------------------------------------
| 临时故障 | 重试 Retry              | 节点容错机制     | 网络抖动、接口偶发失败、模型服务短暂不可用，可以通过重试机制再次执行节点。
| 超时     | 超时设置 Timeout        | 节点容错机制     | 某个节点执行时间过长，可以通过超时限制避免图运行被长时间阻塞。
| 异常恢复 | 异常处理 Error Handling | 节点容错机制     | 节点抛出异常后，通过异常捕获、兜底逻辑、降级返回、路由到错误处理节点等方式恢复流程。
| 重复计算 | 缓存 Cache              | 节点执行优化机制 | 相同输入反复触发耗时节点，可以通过节点缓存避免重复执行，提高性能。

### 2.1 LangGraph的节点容错机制
三种异常处理机制

- `retries`：重试机制。节点执行失败时，根据重试策略自动重新执行。
- `Timeouts`：超时控制。限制单次节点执行的最大等待时间。
- `Error Handling`：错误处理。重试次数耗尽后，执行特定的异常处理逻辑。

三者的执行顺序如下：

1. 节点开始执行。
2. 如果节点执行超时或抛出异常，本次节点尝试失败。
3. 重试策略 `RetryPolicy` 判断该异常是否需要重试。
4. 如果满足重试条件，并且尚未达到最大尝试次数，则重新执行节点。
5. 如果重试次数耗尽，节点仍然失败，则进入 `error_handler` 错误处理逻辑。
6. 如果没有配置错误处理逻辑，则异常继续向外抛出，可能导致整个图运行失败。


**注意**：
- **重试机制**是当前版本中最常用、最基础的节点容错能力。
- **超时控制** 和 **错误处理** 是较新版本引入的能力，要求 **`langgraph>=1.2`**。

### 2.2 重试机制（retry_policy）

#### 2.2.1 基本用法
重试机制用于处理临时性异常，例如网络抖动、远程服务短暂不可用、API 偶发失败等。

在添加节点时，通过 `retry_policy=` 配置节点的重试策略。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy

from requests.exceptions import HTTPError
from loguru import logger

class EmptyState(TypedDict):
    pass

def node_1(state: EmptyState) -> EmptyState:
    logger.info(f"node_1 运行")
    raise HTTPError("网络连接超时...")

builder = StateGraph(state_schema=EmptyState)
builder.add_node(
    "node_1",
    node_1,
    retry_policy=RetryPolicy(
        max_attempts=3,
        jitter=False
    )
)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", END)

graph = builder.compile()

try:
    graph.invoke({})
except HTTPError as e:
    logger.info("重试次数耗尽: {}", e)

from IPython.display import display
display(graph)

```

    [32m2026-12-07 05:14:58.511[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m12[0m - [1mnode_1 运行[0m
    [32m2026-12-07 05:14:59.014[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m12[0m - [1mnode_1 运行[0m
    [32m2026-12-07 05:15:00.017[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m12[0m - [1mnode_1 运行[0m
    [32m2026-12-07 05:15:00.018[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m32[0m - [1m重试次数耗尽: 网络连接超时...[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_60_1.png)
    


在上述代码中，`max_attempts=3` 表示最多尝试 `3` 次。这 `3` 次包括首次执行，而不是首次失败后的 `3` 次重试。因此，节点总共会被调用 `3` 次。`3` 次全部失败后，异常继续向外抛出。外层的 `try...except` 捕获该异常，并打印日志。

#### 2.2.2 重试策略配置详解
参数               | 类型      | 默认值  | 描述
------------------ | -------- | ------- | :----------------
`max_attempts`     | `int`    | `3`     | 最大尝试次数（包括首次执行）
`initial_interval` | `float`  | `0.5`   | 第一次重试前的等待时间，单位：秒
`backoff_factor`   | `float`  | `2.0`   | 每次重试后等待时间的放大倍数
`max_interval`     | `float`  | `128.0` | 相邻两次重试之间的最大等待时间，单位：秒
`jitter`           | `bool`   | `True`  | 是否为重试间隔添加随机抖动
`retry_on`         | `type[Exception] \| Sequence[type[Exception]] \| Callable[[Exception], bool]` | `default_retry_on` | 哪些异常需要触发重试 

- `max_attempts`：表示最大尝试次数，包括首次执行。
  
  `RetryPolicy(max_attempts=3)`表示
  ```
    第 1 次：首次执行
    第 2 次：第 1 次重试
    第 3 次：第 2 次重试
  ```
  如果第三次仍然失败，则不再继续尝试。

- `initial_interval`：表示第一次重试前的等待时间，单位为秒。
  
  `RetryPolicy(initial_interval=0.5)`

  表示首次失败后，等待 0.5s 再进行第一次重试。

- `backoff_factor`：表示重试间隔的增长倍数。
  
  `RetryPolicy(initial_interval=0.5, backoff_factor=2.0)`，等待时间依次为`0.5s -> 1.0s -> 2.0s -> 4.0s ...`

  默认情况下，`RetryPolicy` 使用指数退避策略：

    ```text
    第一次失败后：等待 initial_interval
    第二次失败后：等待 initial_interval * backoff_factor
    第三次失败后：继续乘以 backoff_factor
    ```

- `max_interval`：表示相邻两次重试之间的最大等待时间。即使指数退避计算出的等待时间继续增长，也不会超过 `max_interval`。
  
  `RetryPolicy(initial_interval=1,backoff_factor=2,max_interval=5)`

  等待时间为：
  ```1s -> 2s -> 4s -> 5s -> 5s ...```，不会超过`5s`

- `jitter`：表示是否为重试间隔添加随机抖动（添加随机数，可正可负）。
  
  `RetryPolicy(jitter=True)`

  在并发场景中，如果大量任务同时失败，并且按照固定间隔同时重试，可能导致服务在某个时间点被大量请求打爆。
  
  加入 jitter 后，不同任务的重试时间会被打散，从而降低瞬时流量峰值。

- `retry_on`：用于设置哪些异常需要触发重试。
  支持三种写法：
  1. 指定单个异常类型
   `RetryPolicy(retry_on=HTTPError)`

   表示只有抛出 `HTTPError` 时才重试。

  2. 指定多个异常类型
   `RetryPolicy(retry_on=(HTTPError, ConnectionError))`

   表示抛出 `HTTPError` 或 `ConnectionError` 时触发重试。

  3. 自定义判断函数
   ```python
    def should_retry(exc: Exception) -> bool:
        return isinstance(exc, HTTPError)

    RetryPolicy(retry_on=should_retry)
    ```
    这种写法最灵活，`should_retry` 接收一个异常实例，返回一个布尔值：
    - 返回 True：表示该异常需要重试。
    - 返回 False：表示该异常不需要重试。



#### 2.2.3 默认重试条件：`default_retry_on`
`retry_on` 的默认值为 `default_retry_on`，是一个可调用对象，它接收一个 `Exception` 实例，并返回一个 `bool` 值：True表示需要重试，False表示不需要重试。

默认情况下，`default_retry_on`会对大多数异常进行重试，但一下异常及其子类通常不会触发重试：
- `ValueError`
- `TypeError`
- `ArithmeticError`
- `ImportError`
- `LookupError`
- `NameError`
- `SyntaxError`
- `RuntimeError`
- `ReferenceError`
- `StopIteration`
- `StopAsyncIteration`
- `OSError`

这些异常通常更像是**代码逻辑错误**、**类型错误**、**语法错误**或**运行时错误**，单纯重试通常没有意义。

对于主流`HTTP`库中的异常，例如，`requests`和`httpx`，默认策略通常只对`5xx`状态码进行重试。原因是：
- `4xx` 通常表示客户端请求错误，例如参数错误、鉴权失败、资源不存在等。
- `5xx` 通常表示服务端异常，例如服务暂时不可用、网关错误、内部服务错误等。

因此，`5xx`更适合通过重试进行恢复。


核心逻辑：
```python
def default_retry_on(exc: Exception) -> bool:
    import httpx
    import requests

    if isinstance(exc, ConnectionError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return 500 <= exc.response.status_code < 600
    if isinstance(exc, requests.HTTPError):
        return 500 <= exc.response.status_code < 600 if exc.response else True
    if isinstance(
        exc,
        (
            ValueError,
            TypeError,
            ArithmeticError,
            ImportError,
            LookupError,
            NameError,
            SyntaxError,
            RuntimeError,
            ReferenceError,
            StopIteration,
            StopAsyncIteration,
            OSError,
        ),
    ):
        return False
    return True
```

### 2.3 超时控制
超时控制用于限制单次节点执行的最大耗时，避免某个节点因为外部服务无响应、网络阻塞或异步任务卡住而长时间不返回。

**注意**：
- 版本要求：要求版本`langgraph==1.1.2`
- 节点类型要求：仅适用于异步节点，即使用`async def`定义的节点

    同步节点一旦开始执行，通常会阻塞当前线程。Python进程缺少一种通用、安全的机制，额可以从外部强行终止正在运行的同步函数；如果强行中断，可能导致资源未释放、锁未释放或副作用处于不一致状态。因此`LangGraph ` 的节点级超时更适合用于异步节点。对于同步节点，应优先在节点内部使用具体库提供的超时参数，例如 `HTTP ` 客户端、数据库驱动或 `SDK` 自带的 `timeout` 配置。

**核心思想**：为单次节点设置超时时间，运行市场超过超时时间，节点运行失败，并抛出异常。

主要通过在添加节点时，设置`timeout=`
```python
from langgraph.types import TimeoutPolicy

builder.add_node(
    "call_model",
    call_model,
    timeout=TimeoutPolicy(run_timeout=60)
)
```
在上述代码中：
1. `call_model` 节点单次执行最多运行 60 秒。
2. 如果超过 60 秒仍未完成，则触发超时。
3. 超时后会抛出 `NodeTimeoutError`。
4. 该异常会交给 `RetryPolicy` 判断是否需要重试。
5. 如果重试次数耗尽，才会进入错误处理逻辑。

`langgraph.types.TimeoutPolicy` 是 `LangGraph（自 v1.2 起引入）`中用于配置节点单次执行超时策略的**数据类**，主要用于防止大模型调用、外部 API 或工具执行无限期卡。

参数：
- `run_timeout(float | timedelta | None)`：超时时间，即单次节点运行的最长时间 ，单位是秒
- `idle_timeout(float | timedelta | None)`：节点没有可观察进展（如写状态、流式输出等）时的最长空闲时间，单位是秒
- `refresh_on(Literal['auto', 'heartbeat'])`：空闲时间的刷新方式，可以是手动刷新或自动刷新。默认为自动刷新，此时写状态、流式输出等都会刷新

### 2.4 错误处理
**注意**：
- 版本要求：要求版本`langgraph==1.2`

**核心思想**：错误处理机制用于在节点最终失败后，执行兜底逻辑。

节点执行失败时，整体顺序如下：

```
节点执行失败
    ↓
是否满足 retry_policy
    ↓
满足则继续重试，直到重试次数耗尽，否则直接进行下一步
    ↓
进入 error_handler
    ↓
执行兜底恢复逻辑
```

主要通过在添加节点时，设置`error_handler=`
```python
from langgraph.types import RetryPolicy

builder.add_node(
    "call_api",
    call_api,
    retry_policy=RetryPolicy(max_attempts=3),
    error_handler=handle_api_error
)
```
在上述代码中：
1. `call_api` 执行失败。
2. `RetryPolicy` 判断是否重试。
3. 最多尝试 `3` 次。
4. `3` 次仍然失败后，调用 `handle_api_error`。
5. `handle_api_error` 可以返回状态更新，也可以通过 `Command` 路由到其他节点。

适用于：
- API 调用失败后返回兜底结果。
- 远程服务失败后切换到备用服务。
- 多步骤业务流程中执行补偿逻辑。
- 不希望整个图因为单个节点失败而直接终止。

### 2.5 节点缓存

节点缓存是指：

> 将节点的历史运行结果保存下来，后续当节点收到相同输入时，不再重复执行节点函数，而是直接返回之前缓存的结果。

主要用于减少重复计算，降低延迟和成本。例如，某个节点内部需要：

- 调用大模型
- 调用外部 API
- 查询远程数据库
- 执行复杂计算
- 进行耗时的数据处理

即如果相同输入会多次出现，那么可以考虑启用节点缓存。

**适用场景**：
1. 节点函数具有确定性：相同输入应当产生相同输出。

   例如：
   ```text
   输入 A -> 输出 B
   再次输入 A -> 仍然输出 B
   ```

2. 节点执行成本较高：如大模型调用、API 请求、复杂计算、耗时查询等。

3. 相同输入会重复出现：如多次调试图、重复执行相同流程、多个分支复用同一中间结果等。

4. 输入能够被缓存键函数稳定处理

   缓存是以 **键值对** 形式存储的，每个缓存都有唯一的 **`Key`**，**缓存键函数** 用于生成唯一键。

   默认情况下，`CachePolicy` 使用 `default_cache_key` 作为缓存键函数。后者基于节点输入调用 `pickle` 库的序列化功能生成**缓存唯一键**。

   使用默认缓存键函数时，建议输入尽量使用简单、稳定、可序列化的数据结构，例如：`str`、`int`、`float`、`bool`、`dict`、`list`、`tuple`

   如果节点输入中包含复杂对象、文件句柄、数据库连接、模型实例、动态对象等，建议自定义 `key_func`，避免缓存 `Key` 不稳定或无法生成。

#### 2.5.1 基本使用

1. 为节点配置`cache_policy`
    ```python
    builder.add_node(
        "node_a",
        node_a,
        cache_policy=CachePolicy(ttl=10)
    )
    ```
2. 编译图时启动缓存后端
    ```python
    graph = builder.compile(cache=InMemoryCache())
    ```

- `CachePolicy`：声明节点是否启用缓存，以及缓存策略是什么
- `InMemoryCache`：声明缓存数据实际保存在哪里

**注意**：需要同时声明，否则缓存不会生效。



```python
import time
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.cache.memory import InMemoryCache
from langgraph.types import CachePolicy

from operator import add
from loguru import logger

class EmptyState(TypedDict):
    user: str
    invoke_counts: Annotated[int, add]

def node_1(state: EmptyState) -> EmptyState:
    logger.info("node_1 被调用, user: {}", state["user"])
    time.sleep(3) # 模拟耗时操作
    logger.info("node_1 耗时操作执行完毕")

    return {
        "invoke_counts": 1
    }

builder = StateGraph(state_schema=EmptyState)
builder.add_node(
    "node_1",
    node_1,
    cache_policy=CachePolicy(ttl=10)
)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", END)

graph = builder.compile(cache=InMemoryCache())
logger.info("首次调用图")
logger.info("运行结果: {}\n\n", graph.invoke({"user": "小明", "invoke_counts": 0}))
logger.info("相同输入再次调用图")
logger.info("运行结果: {}\n\n", graph.invoke({"user": "小明", "invoke_counts": 0}))
logger.info("不同输入再次调用图")
logger.info("运行结果: {}\n\n", graph.invoke({"user": "小花", "invoke_counts": 0}))
logger.info("不同输入再次调用图")
logger.info("运行结果: {}\n\n", graph.invoke({"user": "小花", "invoke_counts": 2}))
time.sleep(10) # 确保第一次调用缓存失效
logger.info("10秒后相同输入再次调用图，此时缓存已失效")
logger.info("运行结果: {}", graph.invoke({"user": "小明", "invoke_counts": 0}))

from IPython.display import display
display(graph)

```

    [32m2026-12-07 16:11:51.581[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m33[0m - [1m首次调用图[0m
    [32m2026-12-07 16:11:51.586[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m15[0m - [1mnode_1 被调用, user: 小明[0m
    [32m2026-12-07 16:11:54.589[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m17[0m - [1mnode_1 耗时操作执行完毕[0m
    [32m2026-12-07 16:11:54.593[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m34[0m - [1m运行结果: {'user': '小明', 'invoke_counts': 1}
    
    [0m
    [32m2026-12-07 16:11:54.594[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m35[0m - [1m相同输入再次调用图[0m
    [32m2026-12-07 16:11:54.597[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m36[0m - [1m运行结果: {'user': '小明', 'invoke_counts': 1}
    
    [0m
    [32m2026-12-07 16:11:54.598[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m37[0m - [1m不同输入再次调用图[0m
    [32m2026-12-07 16:11:54.599[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m15[0m - [1mnode_1 被调用, user: 小花[0m
    [32m2026-12-07 16:11:57.601[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m17[0m - [1mnode_1 耗时操作执行完毕[0m
    [32m2026-12-07 16:11:57.602[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m38[0m - [1m运行结果: {'user': '小花', 'invoke_counts': 1}
    
    [0m
    [32m2026-12-07 16:11:57.603[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m39[0m - [1m不同输入再次调用图[0m
    [32m2026-12-07 16:11:57.604[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m15[0m - [1mnode_1 被调用, user: 小花[0m
    [32m2026-12-07 16:12:00.606[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m17[0m - [1mnode_1 耗时操作执行完毕[0m
    [32m2026-12-07 16:12:00.608[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m40[0m - [1m运行结果: {'user': '小花', 'invoke_counts': 3}
    
    [0m
    [32m2026-12-07 16:12:10.609[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m42[0m - [1m10秒后相同输入再次调用图，此时缓存已失效[0m
    [32m2026-12-07 16:12:10.610[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m15[0m - [1mnode_1 被调用, user: 小明[0m
    [32m2026-12-07 16:12:13.613[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m17[0m - [1mnode_1 耗时操作执行完毕[0m
    [32m2026-12-07 16:12:13.614[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m43[0m - [1m运行结果: {'user': '小明', 'invoke_counts': 1}[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8E%A7%E5%88%B6%E6%B5%81%E4%B8%8E%E8%8A%82%E7%82%B9_66_1.png)
    


在上述代码中，缓存失效时间设置为`cache_policy=CachePolicy(ttl=10)`（10s），在缓存失效前只有相同的输入再次调用图时才会命中缓存，缓存失效后即使输入相同也会失效。

在缓存失效前：
- 相同输入会命中缓存。
- 命中缓存时，节点函数不会再次执行。
- 因此不会打印 `node_1 被调用`。
- 输入不同则不会命中缓存，节点函数仍然会执行。

缓存失效后：
- 即使输入相同，也会再次执行节点函数。
- 执行完成后，会重新写入缓存。


#### 2.5.2 缓存策略配置
缓存策略通过 **`CachePolicy`** 配置
参数       | 描述
---------- | -------------------------------
`key_func` | 根据节点输入生成缓存 `Key` 的函数
`ttl`      | 缓存键值对的存活时间，单位为秒

##### `key_func`
用于根据节点输入生成唯一的缓存 Key。

节点缓存本质上是一个`K-V`缓存：`缓存 Key -> 节点运行结果`

当节点再次执行时，`LangGraph` 会先根据当前输入计算缓存 Key：

- 如果缓存 Key 已存在，并且没有过期，则直接返回缓存结果。
- 如果缓存 Key 不存在，或者已经过期，则正常执行节点函数，并将结果写入缓存。

默认缓存键函数是 `default_cache_key`。

**核心实现**：
```python
def default_cache_key(*args: Any, **kwargs: Any) -> str | bytes:
    """Default cache key function that uses the arguments and keyword arguments to generate a hashable key."""
    import pickle

    # protocol 5 strikes a good balance between speed and size
    return pickle.dumps((_freeze(args), _freeze(kwargs)), protocol=5, fix_imports=False)
```

`default_cache_key()`函数会把节点输入参数经过处理后，使用 `pickle` 序列化为字节序列，并将后者作为缓存 `Key`。

##### `ttl(int | None = None)`

表示缓存的存活时间，有两类值：
- `int`：缓存结果最多保存时间，单位为秒
- `None`：缓存不会因为时间原因自动过期


### 2.5.3 全图默认配置
**注意**：
- 版本要求：要求版本`langgraph==1.2`

**核心思想**：当多个节点都需要配置相同的执行策略时，如果每个节点都重复配置，繁琐且耗时。

通过`set_node_defaults`为所有节点设置默认配置，即**全部默认配置**

参数：
- `retry_policy`
- `timeout`
- `error_handler`
- `cache_policy`


```python
from langgraph.errors import NodeError
from langgraph.types import RetryPolicy, TimeoutPolicy
from langgraph.graph import StateGraph, START, END
from typing import TypedDict
import asyncio


class EmptyState(TypedDict):
    pass

async def node_1(state: EmptyState) -> EmptyState:
    await asyncio.sleep(3) # 模拟耗时操作
    logger.info(f"node_1 运行")

async def node_2(state: EmptyState) -> EmptyState:
    await asyncio.sleep(3) # 模拟耗时操作
    logger.info(f"node_2 运行")

async def default_error_handler(state: EmptyState, error: NodeError) -> EmptyState:
    return {"status": f"handled: {error.error}"}

builder = StateGraph(EmptyState)
builder.set_node_defaults(
    retry_policy=RetryPolicy(max_attempts=3),
    error_handler=default_error_handler,
    timeout=TimeoutPolicy(run_timeout=30),
)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", END)
graph = builder.compile()

res = await graph.ainvoke({})

```

    INFO:__main__:node_1 运行
    INFO:__main__:node_2 运行
    


    The Kernel crashed while executing code in the current cell or a previous cell. 
    

    Please review the code in the cell(s) to identify a possible cause of the failure. 
    

    Click <a href='https://aka.ms/vscodeJupyterKernelCrash'>here</a> for more info. 
    

    View Jupyter <a href='command:jupyter.viewOutput'>log</a> for further details.


### 2.5.4 总结
机制                         | 机制类型         | 作用                     | 当前课程是否重点讲解 
 --------------------------- | --------------- |------------------------- | ---------------------------- 
重试机制 `Retries`            | 节点容错机制     | 节点失败后自动重试        | 是
超时设置 `Timeouts`           | 节点容错机制     | 限制单次节点执行时间      | 否，要求 `langgraph>=1.2`
错误处理 `Error Handling`     | 节点容错机制     | 重试耗尽后执行兜底逻辑    | 否，要求 `langgraph>=1.2`
节点缓存 `Node Cache`         | 节点执行优化机制 | 缓存节点历史运行结果      | 是
全图默认配置 `Graph defaults` | 默认策略配置     | 为所有节点设置默认执行策略 | 否，要求 `langgraph>=1.2`

实际使用时，可以按照以下原则选择：

1. 临时性失败：优先使用 `RetryPolicy`。
2. 外部服务可能卡住：使用 `timeout` 控制单次节点执行时间。
3. 失败后需要兜底恢复：使用 `error_handler`。
4. 相同输入重复执行且成本较高：使用 `CachePolicy`。
5. 多个节点使用相同策略：使用 `set_node_defaults` 统一配置。

其中，**重试机制** 和 **节点缓存** 是本课程的重点。
