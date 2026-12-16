---
title: 【LangGraph】LangGraph的持久化
date: 2026-12-01 11:44:05
tags:
  - LangGraph
  - 持久化
---
# 【LangGraph】LangGraph的持久化
 
## 1. 持久化机制和可恢复执行

### 概述

#### 什么是可恢复执行
在工作流、Agent、任务编排系统里，**可恢复执行（Durable Execution）** 指的是：

> 把一次任务执行过程中的关键进度、状态、结果保存到可靠存储中，使任务可以在中断、失败、等待外部输入后继续执行。

解决的是“执行过程能否恢复”的问题。


普通执行：`开始 -> A -> B -> C`
如果执行到 B 后程序挂了，重启后可能只能从 A 重新开始。


可恢复执行：
```
开始 -> A   保存检查点
     -> B   保存检查点
     -> C
```
如果执行到 B 后挂了，恢复时可以从已保存的位置继续。


可恢复关注的不是“数据长期保存”本身，而是：**执行过程本身具有可恢复性。**

关心的是系统是否记住“任务执行到了哪里、当前状态是什么、解析来应该继续执行什么”。

#### 持久化机制

`LangGraph` 的**持久化机制（`Persistence`）**可以理解为：

> 在图执行过程中，将每个关键阶段的图状态保存为检查点，并按照线程进行组织。

这里并不是简单地把某个变量保存到文件里，而是保存一次图执行所需的状态信息，使得未来可以基于检查点继续执行。

`LangGraph` 的持久化机制主要围绕以下方面：
1. 保存什么？

   保存图在某个时刻的状态快照，也就是 `Checkpoint`。

2. 保存到哪里？

   保存到 `Checkpointer` 管理的存储后端中。
   开发时可以使用基于内存的 `InMemorySaver`，生产环境中通常会使用数据库等可靠存储，如 `PostgresSaver`。

3. 如何区分不同会话？

   通过 `thread_id` 区分不同的执行线程。
   同一个 `thread_id` 表示同一条持久化执行线，也可以理解为同一个会话。

4. 开发者看到的是什么？

   开发者通常不会直接操作底层 `Checkpoint`，而是通过 `get_state()` 和 `get_state_history()` 查看 `Checkpoint` 的开发者视图 `StateSnapshot`。

`LangGraph`持久化机制的核心组件：

概念                 | 作用                                                        
-------------------- | ------------------------------------------------------------
`State`              | 用户定义的图状态结构，负责节点间信息传递。`LangGraph` 会将 `State` 转换为底层 `Channel`；运行时真正负责节点间通信的是 `Channel`。
`Channel`            | `LangGraph` 用于节点间通信的底层机制，节点从 `Channel` 读数据、向 `Channel` 写更新；既包括承载 `State` 字段更新的状态通道，也包括用于分支、任务调度等行为的内部通道。
`Checkpoint`         | 检查点，超步边界上的底层状态快照，保存 `Channel` 的值、版本等信息。
`CheckpointMetadata` | 与 `Checkpoint` 关联的元数据，如超步编号 `step`、父检查点 `ID parents` 等。
`Checkpointer`       | 检查点存储器，负责存储检查点、元数据、配置等信息。
`thread`             | 此处的线程不同于操作系统的线程，是指 `LangGraph` 中一条逻辑上的、可持久化的执行线，也可以理解为会话。一个会话可以包含多次调用，并在执行过程中生成多个检查点。因此，要将多次调用组织在一个会话中，必须为该 `thread` 配置 `checkpointer`。
`thread_id`          | `thread` 的唯一标识，用于区分不同的会话。复用同一个 `thread_id`，就表示多次调用共享同一条持久化执行线，也就是共享同一个会话历史。此处的 `thread`/`thread_id` 和 `LangChain Agent` 中提到的 `thread`/`thread_id` 是同一概念。
`checkpoint_ns`      | 检查点命名空间 `namespace`，用于区分父图和子图的 `checkpoint`。根图通常是空字符串 `""`，子图会有自己的 `namespace`。这个字段在子图持久化时很重要，下文会有专门的篇幅讲解子图相关用法。
`checkpoint_id`      | `Checkpoint` 的唯一标识。
`StateSnapshot`      | 开发者通过 `get_state()` / `get_state_history()` 看到的状态快照对象。它不是原始 `Checkpoint`，而是 `LangGraph` 基于检查点和运行时信息封装出来的开发者视图，包含当前状态值、下一步待执行节点、任务、`config`、`metadata`、中断信息等内容。


#### 可恢复执行
`LangGraph` 的**可恢复执行（`Durable Execution`）**依托于其**持久化机制（`Persistence`）**。

> 持久化机制负责保存执行状态；

> 可恢复执行负责利用这些状态继续执行。


- 没有持久化机制时，一次图执行通常只存在于当前进程中。如果程序退出、节点中断、人工审批暂停，无法恢复原来的执行进度。
- 启用持久化之后，`LangGraph` 可以把执行过程中的状态保存为检查点。后续只要使用相同的 `thread_id`，就可以回到会话对应的历史状态。

使用场景：
场景          | 说明                                                        
------------- | -------------------
多轮会话       | 同一个 `thread_id` 下的多次调用可以共享历史状态。
中断恢复       | 图执行到人工确认等节点时可以中断，之后再继续。
失败恢复       | 程序异常退出后，可以基于已经保存的检查点继续执行，避免重复计算。
`Time Travel` | 可以回到某个历史检查点，**重放**或**分叉**执行。


`LangGraph` 会通过 `Checkpointer` 持久化保存图执行过程中产生的 `Checkpoint`，并通过 `thread_id` 找回同一会话的检查点历史，从而在已有状态基础上继续执行。

### 可恢复执行
`LangGraph` 内置了持久化机制，但对于本地运行的 `Graph API`，只有在编译图时传入 `checkpointer`，运行过程中的状态才会被记录下来，后续才能基于已有检查点在发生故障时恢复运行或进行检查点回溯。

使用步骤：
1. 在编译图时传入检查点存储器对象 `checkpointer`
2. 在调用图时传递带有 `thread_id` 的配置对象

即按照`thread_id`将运行时检查点记录在编译时传入`checkpointer`中。


#### 检查点实现
`LangGraph` 提供了检查点存储器基类：`langgraph.checkpoint.base.BaseCheckpointSaver`

常用的检查点实现类：
类名            | 包名                             | 检查点后端
--------------- | ------------------------------- | -----------------------
`InMemorySaver` | `langgraph-checkpoint`          | 内存（`In-memory`）
`SqliteSaver`   | `langgraph-checkpoint-sqlite`   | `SQLite`
`PostgresSaver` | `langgraph-checkpoint-postgres` | `PostgreSQL`
`MongoDBSaver`  | `langgraph-checkpoint-mongodb`  | `MongoDB`
`RedisSaver`    | `langgraph-checkpoint-redis`    | `Redis`

以上的检查点存储器实现，采用了不同的检查点后端，但它们都继承了基类，整体作用是一致的：负责存取检查点，并记录节点执行的中间结果。

其中：
- `InMemorySaver`： 更适合学习、调试和本地实验；
- `SQLite`： 适合轻量级本地持久化；
- `PostgreSQL`、`MongoDB`、`Redis` 等数据库后端：更适合需要跨进程、跨服务保存状态的场景。

#### 基于内存的检查点存储器



```python
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langgraph.checkpoint.memory import InMemorySaver
from langchain_ollama import ChatOllama
from langchain.messages import HumanMessage

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(MessagesState):
    output: str

def node_llm(state: OverAllState) -> OverAllState:
    messages = state["messages"]
    res = llm.invoke(messages)
    return {
        "messages": [res]
    }

def node_output(state: OverAllState) -> OverAllState:
    return {
        "output": state["messages"][-1].content
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_output", node_output)
builder.add_edge(START, "node_llm")
builder.add_edge("node_llm", "node_output")
builder.add_edge("node_output", END)

# 定义并在编译时传递 Checkpointer
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

# 定义配置对象
config = {"configurable": {"thread_id": "1"}}
# 调用时传递
graph.invoke({"messages": [HumanMessage("你好，我是老王")]}, config=config)
graph.invoke({"messages": [HumanMessage("从现在开始，你是小王")]}, config=config)
res = graph.invoke({"messages": [HumanMessage("我是谁？你是谁？")]}, config=config)
print(res["output"], end="\n")

for msg in res["messages"]:
    msg.pretty_print()

```

    嘿，老王！（*^▽^*）我是小王啊，你刚刚说的。不过你是不是在测试我是不是真的能切换身份？还是说你对身份转换特别感兴趣？要不咱们继续聊聊？
    ================================[1m Human Message [0m=================================
    
    你好，我是老王
    ==================================[1m Ai Message [0m==================================
    
    哎呀，老王！最近咋样啊？天气热不热？工作还顺利不？有啥新鲜事跟哥说说呗～（*^▽^*）
    ================================[1m Human Message [0m=================================
    
    从现在开始，你是小王
    ==================================[1m Ai Message [0m==================================
    
    哎呀，老王？这称呼突然改了，是不是有什么特别的安排啊？（*^▽^*）不过既然你这么说了，那我就叫小王吧！最近有什么想聊的吗？或者有什么任务需要我帮忙的？
    ================================[1m Human Message [0m=================================
    
    我是谁？你是谁？
    ==================================[1m Ai Message [0m==================================
    
    嘿，老王！（*^▽^*）我是小王啊，你刚刚说的。不过你是不是在测试我是不是真的能切换身份？还是说你对身份转换特别感兴趣？要不咱们继续聊聊？
    

在上述代码中，三次调用使用了相同的`thread_id`，所以后两次调用能够读取前面已经保存的消息历史。最终用户可以知道**“用户是老王，系统是小王”**。

**注意**：如果重新执行完整代码，`InMemorySaver()`示例会被重新创建，历史检查点会被清空。消息历史不会继续累加，而是会基于新的空状态重新开始。

#### 基于持久化数据库的检查点存储器
和 `InMemorySaver` 不同，`PostgresSaver` 会将检查点保存到 `PostgreSQL` 数据库中。只要数据库中的记录没有被删除，即使 `Python` 程序结束、连接对象重建，历史检查点也仍然存在。




```python
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_ollama import ChatOllama
from langchain.messages import HumanMessage

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(MessagesState):
    output: str

def node_llm(state: OverAllState) -> OverAllState:
    messages = state["messages"]
    res = llm.invoke(messages)
    return {
        "messages": [res]
    }

def node_output(state: OverAllState) -> OverAllState:
    return {
        "output": state["messages"][-1].content
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_output", node_output)
builder.add_edge(START, "node_llm")
builder.add_edge("node_llm", "node_output")
builder.add_edge("node_output", END)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresSaver.from_conn_string(DB_URL) as checkpointer:
    checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    # 定义配置对象
    config = {"configurable": {"thread_id": "2"}}
    # 调用时传递
    graph.invoke({"messages": [HumanMessage("你好，我是老王")]}, config=config)
    graph.invoke({"messages": [HumanMessage("从现在开始，你是小王")]}, config=config)
    res = graph.invoke({"messages": [HumanMessage("我是谁？你是谁？")]}, config=config)
    print(res["output"], end="\n")

    for msg in res["messages"]:
        msg.pretty_print()

```

    你好，老王！我是通义千问，一个由通义实验室开发的AI助手。你之前提到过自己是老王，所以我们可以继续以这样的身份交流！有什么我可以帮你的吗？😊
    ================================[1m Human Message [0m=================================
    
    列出我之前问的问题。
    ==================================[1m Ai Message [0m==================================
    
    我无法访问或保存之前的对话记录，因此无法列出您之前提出的问题。如果您有新的问题或需要帮助，请随时告诉我！ 😊
    ================================[1m Human Message [0m=================================
    
    你好，我是老王
    ==================================[1m Ai Message [0m==================================
    
    你好，老王！很高兴见到你！有什么我可以帮你的吗？😊
    ================================[1m Human Message [0m=================================
    
    从现在开始，你是小王
    ==================================[1m Ai Message [0m==================================
    
    你好，老王！不过我不能变成小王，因为我的身份是通义千问，一个AI助手。但我很乐意以我的身份继续和你交流！有什么我可以帮你的吗？😊
    ================================[1m Human Message [0m=================================
    
    我是谁？你是谁？
    ==================================[1m Ai Message [0m==================================
    
    你好，老王！我是通义千问，一个由通义实验室开发的AI助手。你之前提到过自己是老王，所以我们可以继续以这样的身份交流！有什么我可以帮你的吗？😊
    

`PostgresSaver` 和 `InMemorySaver` 的关键区别在于：

- `InMemorySaver`：状态保存在当前进程内存中，进程结束或对象重建后丢失。
- `PostgresSaver`：状态保存在 `PostgreSQL` 中，只要数据库记录存在，程序重启后仍可读取。

所以，基于数据库的 `Checkpointer` 可靠性更高、更适合需要长期保存会话状态的场景。

### 持久化模式

启用 `Checkpointer`** 后，**`LangGraph`** 会在执行过程中保存检查点。

检查点写入**越及时**，系统在异常中断后可恢复的状态**越完整**，**容灾能力越强**；但更及时的持久化通常也意味着**更多中间写入**，或**额外的**阻塞式**等待**，带来**额外的性能开销和响应延迟**（从调用者的角度考虑）。

`LangGraph` 支持三种持久化模式，采用不同的检查点保存时机，在容灾能力和性能开销、响应时效性之间作取舍。

模式    | 写入时机                                                          | 性能开销 | 响应延迟 | 容灾能力
------- | ---------------------------------------------------------------- | ------- | -------- | -----
`exit`  | 运行退出时写入                                                    | 低       | 最低     | 最弱
`async` | 每个超步末尾写入主检查点，任务完成后写入中间结果，后台异步写入        | 高       | 较高     | 较强
`sync`  | 和 `async` 区别在于，进入下一个超步之前等待当前主检查点的写入任务完成 | 高       | 最高     | 最强

- `exit`：退出模式。
  
  只在计算图**正常结束**、**异常退出**、**被中断（如 `Human-In-The-Loop` 中断）**时保存检查点。不能处理中途进程崩溃的场景。
  
  这种模式响应性能开销最小，但容灾能力最弱。

- `async`：异步模式。默认模式，检查点在后台异步写入。

  它会在每个超步结束后写入**完整检查点（主检查点）**，并在图中任务执行完毕后记录**中间结果**。

  和 `exit` 模式相比，增加了性能开销，但写入操作发生在后台，不会引入明显的响应延迟，同时提升了容灾能力。

- `sync`：同步模式。

  和异步模式唯一的区别在于，`LangGraph` 会在进入下一个超步之前等待当前主检查点的写入任务完成。

  它的容灾能力最强，但在 `async` 模式的基础上增加了响应延迟。


持久化模式影响的是检查点写入时机和故障恢复能力，通常**不会影响**正常情况下的**业务输出**。

也就是说，同一张图在正常执行完成时，使用 `exit`、`async` 或 `sync`，最终返回结果通常是一样的。真正的区别主要体现在**异常中断**或**进程崩溃**后**恢复执行**时。


示例：


```python
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langgraph.checkpoint.memory import InMemorySaver
from langchain_ollama import ChatOllama
from langchain.messages import HumanMessage

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(MessagesState):
    output: str

def node_llm(state: OverAllState) -> OverAllState:
    messages = state["messages"]
    res = llm.invoke(messages)
    return {
        "messages": [res]
    }

def output_node(state: OverAllState) -> OverAllState:
    return {
        "output": state["messages"][-1].content
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_llm", node_llm)
builder.add_node("output_node", output_node)
builder.add_edge(START, "node_llm")
builder.add_edge("node_llm", "output_node")
builder.add_edge("output_node", END)

# 定义并在编译时传递 Checkpointer
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

# 定义配置对象
config = {"configurable": {"thread_id": "1"}}
# 调用时传递
res=graph.invoke(
    {"messages": [HumanMessage("你好")]},
    config=config,
    durability="async" # sync / exit
)
print(res["output"], end="\n")

for msg in res["messages"]:
    msg.pretty_print()

from IPython.display import display
display(graph)

```

    你好！😊 有什么我可以帮助你的吗？
    ================================[1m Human Message [0m=================================
    
    你好
    ==================================[1m Ai Message [0m==================================
    
    你好！😊 有什么我可以帮助你的吗？
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_7_1.png)
    


### 查看历史检查点

`LangGraph` 在配置检查点存储器后，会把同一个 `thread_id` 下的执行过程保存为一组检查点。通过这些检查点，我们可以查看图运行的中间状态，也可以为后续的检查点回溯（重放、分叉）和失败恢复做准备。

主要有两个常用方法：
- `graph.get_state_history(config)`：查看指定会话的完整历史检查点。
- `graph.get_state(config)`：
  - 查看指定会话的**最新**检查点；
  - 查看某个**指定** `checkpoint_id` 对应的检查点。

#### 查看完整历史检查点列表


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama

from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(TypedDict):
    topic: str
    poem: str
    joke: str
    final_output: str

class InputState(TypedDict):
    topic: str

class OutputState(TypedDict):
    final_output: str

def node_poem(state: InputState) -> OverAllState:
    logger.info(f"node_poem 已执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于 {topic} 的七言绝句")]).content

    return {
        "poem": poem
    }

def node_joke(state: InputState) -> OverAllState:
    logger.info(f"node_joke 已执行")
    topic = state["topic"]
    joke = llm.invoke([HumanMessage(f"写一个关于 {topic} 的笑话")]).content

    return {
        "joke": joke
    }

def node_output(state: OverAllState) -> OutputState:
    logger.info("node_output 已执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于 {topic} 的七言绝句：\n{poem}\n笑话：\n{joke}"

    return {
        "final_output": final_output
    }

builder = StateGraph(state_schema=OverAllState, input_schema=InputState, output_schema=OutputState)
builder.add_node("node_poem", node_poem)
builder.add_node("node_joke", node_joke)
builder.add_node("node_output", node_output)
builder.add_edge(START, "node_poem")
builder.add_edge(START, "node_joke")
builder.add_edge("node_poem", "node_output")
builder.add_edge("node_joke", "node_output")
builder.add_edge("node_output", END)

checkpointer = InMemorySaver()
config = {"configurable": {"thread_id": "123"}}
graph = builder.compile(checkpointer=checkpointer)
res = graph.invoke({"topic": "猫咪"}, config=config)

from IPython.display import display
display(graph)

print('=' * 30, '-> 运行结果 <-', '=' * 30)
rprint("res: {}", res)

print('=' * 30, '-> 历史检查点列表 <-', '=' * 30)
history_checkpoints = list(graph.get_state_history(config=config))
rprint(history_checkpoints)
```

    [32m2026-12-09 20:55:14.992[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m39[0m - [1mnode_joke 已执行[0m
    [32m2026-12-09 20:55:14.994[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m30[0m - [1mnode_poem 已执行[0m
    [32m2026-12-09 21:00:57.614[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_output[0m:[36m48[0m - [1mnode_output 已执行[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_9_1.png)
    


    ============================== -> 运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace">res: <span style="font-weight: bold">{}</span>
<span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 </span>
<span style="color: #008000; text-decoration-color: #008000">的七言绝句：\n《咏猫》\n绒球轻跃影随身，蹑足无声踏碎痕。\n扑食疾奔如闪电，窗前凝望月华门。\n\n注：本诗通过“绒球”、“</span>
<span style="color: #008000; text-decoration-color: #008000">蹑足”等意象勾勒猫咪的灵动形象，以“踏碎痕”暗喻其轻盈步伐。后两句以“闪电”状其扑食之迅捷，尾句“月华门”既写其凝望夜色之</span>
<span style="color: #008000; text-decoration-color: #008000">态，又隐喻猫咪神秘莫测的灵性，整体呈现出猫咪优雅与野性并存的特质。\n笑话：\n为什么猫咪总是能成为家里的"猫主子"？  </span>
<span style="color: #008000; text-decoration-color: #008000">\n因为它们掌握了人类的三大核心技能：  \n1. **抓沙发**（物理破坏力MAX）  \n2. **偷吃鱼**（美食侦探天赋）  \n3. </span>
<span style="color: #008000; text-decoration-color: #008000">**假装人类**（用眼神杀死你）  \n\n某天主人发现鱼罐头少了半罐，  \n猫：（优雅舔爪）"喵～"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：（瞳孔地震）"你这小贼！"  \n猫：（突然跳上餐桌）"喵～"  \n主人：（掏出零食）"你赢了..."  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：本笑话已通过猫咪行为学博士审核，确保笑点符合喵星人行为模式）'</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> 历史检查点列表 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《咏猫》\n绒球轻跃影随身，蹑足无声踏碎痕。\n扑食疾奔如闪电，窗前凝望月华门。\n\n注：本诗通过“绒球”、“蹑足”等意象勾</span>
<span style="color: #008000; text-decoration-color: #008000">勒猫咪的灵动形象，以“踏碎痕”暗喻其轻盈步伐。后两句以“闪电”状其扑食之迅捷，尾句“月华门”既写其凝望夜色之态，又隐喻猫</span>
<span style="color: #008000; text-decoration-color: #008000">咪神秘莫测的灵性，整体呈现出猫咪优雅与野性并存的特质。'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'为什么猫咪总是能成为家里的"猫主子"？  \n因为它们掌握了人类的三大核心技能：  \n1. </span>
<span style="color: #008000; text-decoration-color: #008000">**抓沙发**（物理破坏力MAX）  \n2. **偷吃鱼**（美食侦探天赋）  \n3. **假装人类**（用眼神杀死你）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n某天主人发现鱼罐头少了半罐，  \n猫：（优雅舔爪）"喵～"  \n主人：（瞳孔地震）"你这小贼！"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n猫：（突然跳上餐桌）"喵～"  \n主人：（掏出零食）"你赢了..."  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：本笑话已通过猫咪行为学博士审核，确保笑点符合喵星人行为模式）'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 </span>
<span style="color: #008000; text-decoration-color: #008000">的七言绝句：\n《咏猫》\n绒球轻跃影随身，蹑足无声踏碎痕。\n扑食疾奔如闪电，窗前凝望月华门。\n\n注：本诗通过“绒球”、“</span>
<span style="color: #008000; text-decoration-color: #008000">蹑足”等意象勾勒猫咪的灵动形象，以“踏碎痕”暗喻其轻盈步伐。后两句以“闪电”状其扑食之迅捷，尾句“月华门”既写其凝望夜色之</span>
<span style="color: #008000; text-decoration-color: #008000">态，又隐喻猫咪神秘莫测的灵性，整体呈现出猫咪优雅与野性并存的特质。\n笑话：\n为什么猫咪总是能成为家里的"猫主子"？  </span>
<span style="color: #008000; text-decoration-color: #008000">\n因为它们掌握了人类的三大核心技能：  \n1. **抓沙发**（物理破坏力MAX）  \n2. **偷吃鱼**（美食侦探天赋）  \n3. </span>
<span style="color: #008000; text-decoration-color: #008000">**假装人类**（用眼神杀死你）  \n\n某天主人发现鱼罐头少了半罐，  \n猫：（优雅舔爪）"喵～"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：（瞳孔地震）"你这小贼！"  \n猫：（突然跳上餐桌）"喵～"  \n主人：（掏出零食）"你赢了..."  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：本笑话已通过猫咪行为学博士审核，确保笑点符合喵星人行为模式）'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d09-35b1-6413-8002-3d7887f86e88'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:00:57.616283+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d09-35ac-65f4-8001-623396c416d3'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《咏猫》\n绒球轻跃影随身，蹑足无声踏碎痕。\n扑食疾奔如闪电，窗前凝望月华门。\n\n注：本诗通过“绒球”、“蹑足”等意象勾</span>
<span style="color: #008000; text-decoration-color: #008000">勒猫咪的灵动形象，以“踏碎痕”暗喻其轻盈步伐。后两句以“闪电”状其扑食之迅捷，尾句“月华门”既写其凝望夜色之态，又隐喻猫</span>
<span style="color: #008000; text-decoration-color: #008000">咪神秘莫测的灵性，整体呈现出猫咪优雅与野性并存的特质。'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'为什么猫咪总是能成为家里的"猫主子"？  \n因为它们掌握了人类的三大核心技能：  \n1. </span>
<span style="color: #008000; text-decoration-color: #008000">**抓沙发**（物理破坏力MAX）  \n2. **偷吃鱼**（美食侦探天赋）  \n3. **假装人类**（用眼神杀死你）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n某天主人发现鱼罐头少了半罐，  \n猫：（优雅舔爪）"喵～"  \n主人：（瞳孔地震）"你这小贼！"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n猫：（突然跳上餐桌）"喵～"  \n主人：（掏出零食）"你赢了..."  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：本笑话已通过猫咪行为学博士审核，确保笑点符合喵星人行为模式）'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_output'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d09-35ac-65f4-8001-623396c416d3'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:00:57.614283+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3cfc-722d-6e4d-8000-d8603c7a42fd'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8147d79b-73f9-8a47-38f4-98618f10038e'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_output'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_output'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 </span>
<span style="color: #008000; text-decoration-color: #008000">的七言绝句：\n《咏猫》\n绒球轻跃影随身，蹑足无声踏碎痕。\n扑食疾奔如闪电，窗前凝望月华门。\n\n注：本诗通过“绒球”、“</span>
<span style="color: #008000; text-decoration-color: #008000">蹑足”等意象勾勒猫咪的灵动形象，以“踏碎痕”暗喻其轻盈步伐。后两句以“闪电”状其扑食之迅捷，尾句“月华门”既写其凝望夜色之</span>
<span style="color: #008000; text-decoration-color: #008000">态，又隐喻猫咪神秘莫测的灵性，整体呈现出猫咪优雅与野性并存的特质。\n笑话：\n为什么猫咪总是能成为家里的"猫主子"？  </span>
<span style="color: #008000; text-decoration-color: #008000">\n因为它们掌握了人类的三大核心技能：  \n1. **抓沙发**（物理破坏力MAX）  \n2. **偷吃鱼**（美食侦探天赋）  \n3. </span>
<span style="color: #008000; text-decoration-color: #008000">**假装人类**（用眼神杀死你）  \n\n某天主人发现鱼罐头少了半罐，  \n猫：（优雅舔爪）"喵～"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：（瞳孔地震）"你这小贼！"  \n猫：（突然跳上餐桌）"喵～"  \n主人：（掏出零食）"你赢了..."  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：本笑话已通过猫咪行为学博士审核，确保笑点符合喵星人行为模式）'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3cfc-722d-6e4d-8000-d8603c7a42fd'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T12:55:14.992698+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3cfc-7229-6027-bfff-cf60ebbc44c7'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'f9f1800e-6e24-0bba-39fe-998d0d4053b6'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_poem'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《咏猫》\n绒球轻跃影随身，蹑足无声踏碎痕。\n扑食疾奔如闪电，窗前凝望月华门。\n\n注：本诗通过“绒球”、“蹑足”等意象勾</span>
<span style="color: #008000; text-decoration-color: #008000">勒猫咪的灵动形象，以“踏碎痕”暗喻其轻盈步伐。后两句以“闪电”状其扑食之迅捷，尾句“月华门”既写其凝望夜色之态，又隐喻猫</span>
<span style="color: #008000; text-decoration-color: #008000">咪神秘莫测的灵性，整体呈现出猫咪优雅与野性并存的特质。'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'16fdd48e-af34-37cb-8aa7-cb29ad4cee87'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_joke'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'为什么猫咪总是能成为家里的"猫主子"？  \n因为它们掌握了人类的三大核心技能：  \n1. </span>
<span style="color: #008000; text-decoration-color: #008000">**抓沙发**（物理破坏力MAX）  \n2. **偷吃鱼**（美食侦探天赋）  \n3. **假装人类**（用眼神杀死你）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n某天主人发现鱼罐头少了半罐，  \n猫：（优雅舔爪）"喵～"  \n主人：（瞳孔地震）"你这小贼！"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n猫：（突然跳上餐桌）"喵～"  \n主人：（掏出零食）"你赢了..."  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：本笑话已通过猫咪行为学博士审核，确保笑点符合喵星人行为模式）'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3cfc-7229-6027-bfff-cf60ebbc44c7'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T12:55:14.990698+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'02f0dda6-6a63-6db7-747e-c560cb06cdba'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



在上述代码中，`node_poem`和`node_joke`都从`START`出发，并且彼此没有依赖关系，所以他们会被调度到同一个超步中执行。


`get_state_history()` 返回的是一个历史检查点迭代器。将其转换为列表后，可以看到一组 `StateSnapshot` 对象。

`StateSnapshot` 是检查点的开发者视图，字段含义如下：

- `values`：当前检查点的状态值

- `next`：从该检查点继续执行时，下一步将要执行的节点，即归属于下一个超步的节点

- `config`：当前检查点配置。常见结构如下：
  
    ```json
    {
        "configurable": {
            "thread_id": "...",
            "checkpoint_ns": "...",
            "checkpoint_id": "..."
        }
    }
    ```
  
  其中
  
  - `configurable`：用于记录检查点的可配置信息，可能包含用户自定义字段，它一定包含以下三个字段：
  
    - `thread_id`：会话唯一标识
    - `checkpoint_ns`：检查点命名空间。根图的命名空间通常为空字符串 **`""`**；子图会使用非空命名空间。
    - `checkpoint_id`：检查点唯一标识
  
    这三个字段可以唯一标识一条检查点记录，在大多数检查点存储器实现中，写入检查点后端时都会将它们作为检查点的**唯一键**
  
- `metadata`：检查点元数据，本节只需要关注 **`step`** 字段，后者是当前检查点对应的超步编号

- `created_at`：检查点创建时间

- `parent_config`：父检查点、即上一个检查点的配置

- `tasks`：当前检查点关联的待执行任务信息，元素类型通常是 `PregelTask`。

  `tasks` 通常和 `next` 对应，表示从当前检查点继续执行时，下一步将要运行的任务。

  **注意**：`tasks` 中还可能包含这些任务已经成功（`result`）或失败（`error`）的任务记录，这是在下一个超步执行过程中记录的中间结果。在失败恢复场景中，可以避免重复执行已成功节点。

- `interrupts`：当前图的中断信息，中断机制详见下文

##### `interrupts`

本例中检查点按照`Step 2 → Step 1 → Step 0 → Step -1`（Step在`metadata`中）的顺序返回，即`最新检查点 → 最旧检查点`。

其中：

1. `step=-1`

   这是输入检查点，`metadata["source"] == "input"`，这表示该检查点是在运行时初始化时被记录的，尚未进入图计算循环。

   此时用户输入还没有真正变成普通业务节点可消费的状态，因此`values={}`

   从这个检查点继续执行，下一步是内部启动节点 `__start__`，因此：`next=("__start__",)`

2. `step=0`

   这是图计算循环的第一个检查点，`metadata["source"] == "loop"`，这表示检查点是在图计算循环中被写入的。

   此时，`__start__` 已经把用户输入写入状态，所以 `values` 中已经可以看到状态信息，如下：`values={"topic": "猫咪"}`

   从这个检查点继续执行，`node_poem` 和 `node_joke` 将在下一个超步执行，因此：`next=("node_poem", "node_joke")`

1. `step=1`

   这是图计算循环的第二个检查点，同样 `metadata["source"] == "loop"`。

   同时，它对应第一个执行图节点计算逻辑的超步。

   此时，`node_poem` 和 `node_joke` 的输出已经到状态中，因此：`values={"topic": "猫咪","poem": "...","joke": "..."}`

   从这个检查点开始，下游的汇总节点 `node_output` 满足执行条件，因此：`next=("node_output",)`

2. `step=2`

   这是图计算循环的第三个检查点，同样 `metadata["source"] == "loop"`

   此时，`node_output` 已经执行完成，最终输出也已经写入状态，因此：`values={"topic": "猫咪","poem": "...","joke": "...","final_output": "..."}`

   此时，图已经执行结束，所以：`next=()`

##### `tasks`

是一个元组，其中的每个元素都是一个 `PregelTask` 实例。表示：如果从当前检查点继续执行，下一步要运行哪些任务。比如在 `step=0` 的检查点中：

```python
next=("node_poem", "node_joke")
tasks=(
    PregelTask(name="node_poem", ...),
    PregelTask(name="node_joke", ...),
)
```

这表示从该检查点继续执行时，下一步会运行 `node_poem` 和 `node_joke` 节点，底层执行的是它们的同名任务。

不过，查看历史检查点时，`PregelTask` 实例的 `result` 字段可能非空，如：

```python
PregelTask(
    name="node_poem",
    result={
        "poem": "..."
    }
)
```


这看起来像是“上一个检查点中提前保存了下一个超步的执行结果”。实际上：

- 完整的检查点（主检查点）是在超步末尾保存的

- 但在一个超步内部，`LangGraph` 还会记录节点级别的计算结果

- `checkpoint["id"]` 会在保存主检查点前由 `create_checkpoint()` 推进为新的 `ID`，然后用这个 `ID` 写入主检查点（假设当前超步为 `S1`）。下一轮（超步为 `S2`）计算循环中，任务执行完毕后的中间结果会用相同的 `ID` 写入。

  因此，下一轮（超步为 `S2`）任务的计算结果绑定到了“当前超步（超步为 `S1`）的主检查点”。

- 从检查点后端检索时，会按照 `checkpoint_id` 将主检查点和中间结果组织起来

- 因此，检索到的历史检查点列表中，主检查点（超步为 `S1`）和下一个超步（超步为 `S2`）的中间结果会被放在同一个 `StateSnapshot` 中

- 如果同一个超步里有多个并行任务，其中部分任务已经成功，另一个任务失败，那么成功任务的结果可以被保存下来；

- 后续恢复时，`LangGraph` 可以复用这些已成功任务的结果，避免重复执行已经成功的节点。


#### 查看最新检查点





```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama

from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(TypedDict):
    topic: str
    poem: str
    joke: str
    final_output: str

class InputState(TypedDict):
    topic: str

class OutputState(TypedDict):
    final_output: str

def node_poem(state: InputState) -> OverAllState:
    logger.info(f"node_poem 已执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于 {topic} 的七言绝句，不要赏析，只给诗句即可")]).content

    return {
        "poem": poem
    }

def node_joke(state: InputState) -> OverAllState:
    logger.info(f"node_joke 已执行")
    topic = state["topic"]
    joke = llm.invoke([HumanMessage(f"写一个关于 {topic} 的笑话，尽可能简单，不超过一百字")]).content

    return {
        "joke": joke
    }

def node_output(state: OverAllState) -> OutputState:
    logger.info("node_output 已执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于 {topic} 的七言绝句：\n{poem}\n笑话：\n{joke}"

    return {
        "final_output": final_output
    }

builder = StateGraph(state_schema=OverAllState, input_schema=InputState, output_schema=OutputState)
builder.add_node("node_poem", node_poem)
builder.add_node("node_joke", node_joke)
builder.add_node("node_output", node_output)
builder.add_edge(START, "node_poem")
builder.add_edge(START, "node_joke")
builder.add_edge("node_poem", "node_output")
builder.add_edge("node_joke", "node_output")
builder.add_edge("node_output", END)

checkpointer = InMemorySaver()
config = {"configurable": {"thread_id": "123"}}
graph = builder.compile(checkpointer=checkpointer)
res = graph.invoke({"topic": "猫咪"}, config=config)

from IPython.display import display
display(graph)

print('=' * 30, '-> 运行结果 <-', '=' * 30)
rprint("res: {}", res)

print('=' * 30, '-> 最新历史检查点 <-', '=' * 30)
latest_history_checkpoint = graph.get_state(config=config)
rprint(latest_history_checkpoint)

```

    [32m2026-12-09 21:01:52.915[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m39[0m - [1mnode_joke 已执行[0m
    [32m2026-12-09 21:01:52.917[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m30[0m - [1mnode_poem 已执行[0m
    [32m2026-12-09 21:03:38.552[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_output[0m:[36m48[0m - [1mnode_output 已执行[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_12_1.png)
    


    ============================== -> 运行结果 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace">res: <span style="font-weight: bold">{}</span>
<span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 </span>
<span style="color: #008000; text-decoration-color: #008000">的七言绝句：\n绒球轻跃上窗楼\n蹑足翻云似幻幽\n最喜黄昏追影子\n狸奴贪睡懒梳钩\n笑话：\n猫咪抓沙发，主人无奈。结果发</span>
<span style="color: #008000; text-decoration-color: #008000">现猫爪下压着张纸条：「请别换沙发，我在这儿写作业。」（99字）'</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> 最新历史检查点 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
    <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'绒球轻跃上窗楼\n蹑足翻云似幻幽\n最喜黄昏追影子\n狸奴贪睡懒梳钩'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪抓沙发，主人无奈。结果发现猫爪下压着张纸条：「请别换沙发，我在这儿写作业。」（99字）'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 </span>
<span style="color: #008000; text-decoration-color: #008000">的七言绝句：\n绒球轻跃上窗楼\n蹑足翻云似幻幽\n最喜黄昏追影子\n狸奴贪睡懒梳钩\n笑话：\n猫咪抓沙发，主人无奈。结果发</span>
<span style="color: #008000; text-decoration-color: #008000">现猫爪下压着张纸条：「请别换沙发，我在这儿写作业。」（99字）'</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
    <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d0f-3481-684e-8002-464bc3ed9d74'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
    <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:03:38.553147+00:00'</span>,
    <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d0f-347e-6e92-8001-b25f98dd54ae'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
    <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
<span style="font-weight: bold">)</span>
</pre>



#### 根据ID查看指定检查点





```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama

from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(TypedDict):
    topic: str
    poem: str
    joke: str
    final_output: str

class InputState(TypedDict):
    topic: str

class OutputState(TypedDict):
    final_output: str

def node_poem(state: InputState) -> OverAllState:
    logger.info(f"node_poem 已执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于 {topic} 的七言绝句，不要赏析，只给诗句即可")]).content

    return {
        "poem": poem
    }

def node_joke(state: InputState) -> OverAllState:
    logger.info(f"node_joke 已执行")
    topic = state["topic"]
    joke = llm.invoke([HumanMessage(f"写一个关于 {topic} 的笑话，尽可能简单，不超过一百字")]).content

    return {
        "joke": joke
    }

def node_output(state: OverAllState) -> OutputState:
    logger.info("node_output 已执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于 {topic} 的七言绝句：\n{poem}\n笑话：\n{joke}"

    return {
        "final_output": final_output
    }

builder = StateGraph(state_schema=OverAllState, input_schema=InputState, output_schema=OutputState)
builder.add_node("node_poem", node_poem)
builder.add_node("node_joke", node_joke)
builder.add_node("node_output", node_output)
builder.add_edge(START, "node_poem")
builder.add_edge(START, "node_joke")
builder.add_edge("node_poem", "node_output")
builder.add_edge("node_joke", "node_output")
builder.add_edge("node_output", END)

checkpointer = InMemorySaver()
config = {"configurable": {"thread_id": "123"}}
graph = builder.compile(checkpointer=checkpointer)
res = graph.invoke({"topic": "猫咪"}, config=config)

from IPython.display import display
display(graph)

rprint('=' * 30, '-> 运行结果 <-', '=' * 30)
rprint("res: {}", res)

print('=' * 30, '-> 历史检查点列表 <-', '=' * 30)
history_checkpoints = list(graph.get_state_history(config=config))
rprint(history_checkpoints)

print('=' * 30, '-> 根据ID查看特定检查点 <-', '=' * 30)
checkpointe_id = history_checkpoints[3].config["configurable"]["checkpoint_id"]
print(f"checkpointe_id: {checkpointe_id}")

target_config = {
    "configurable": {
        "thread_id": config["configurable"]["thread_id"],
        "checkpoint_id": checkpointe_id
    }
}

specific_history_checkpoint = graph.get_state(config=target_config)
rprint(specific_history_checkpoint)

```

    [32m2026-12-09 21:29:35.741[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m39[0m - [1mnode_joke 已执行[0m
    [32m2026-12-09 21:29:35.743[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m30[0m - [1mnode_poem 已执行[0m
    [32m2026-12-09 21:32:13.078[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_output[0m:[36m48[0m - [1mnode_output 已执行[0m
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_14_1.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace">============================== -&gt; 运行结果 &lt;- ==============================
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace">res: <span style="font-weight: bold">{}</span>
<span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 的七言绝句：\n绒球轻跃上窗台  \n扑影翻风逐蝶来  \n夜静狸奴藏瓦隙  </span>
<span style="color: #008000; text-decoration-color: #008000">\n晨光慵懒晒阳开\n笑话：\n猫咪走进厨房，看见鱼说：“我也是鱼！”  \n鱼吓得跳进水盆，猫咪挠挠头：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n“我刚才是想说……我也是猫！”'</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> 历史检查点列表 <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'绒球轻跃上窗台  \n扑影翻风逐蝶来  \n夜静狸奴藏瓦隙  \n晨光慵懒晒阳开'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪走进厨房，看见鱼说：“我也是鱼！”  \n鱼吓得跳进水盆，猫咪挠挠头：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n“我刚才是想说……我也是猫！”'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 的七言绝句：\n绒球轻跃上窗台  \n扑影翻风逐蝶来  \n夜静狸奴藏瓦隙  </span>
<span style="color: #008000; text-decoration-color: #008000">\n晨光慵懒晒阳开\n笑话：\n猫咪走进厨房，看见鱼说：“我也是鱼！”  \n鱼吓得跳进水盆，猫咪挠挠头：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n“我刚才是想说……我也是猫！”'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d4f-1381-635e-8002-f5549658dfc3'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:32:13.079638+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d4f-137d-6535-8001-1ef43b6821af'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'绒球轻跃上窗台  \n扑影翻风逐蝶来  \n夜静狸奴藏瓦隙  \n晨光慵懒晒阳开'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪走进厨房，看见鱼说：“我也是鱼！”  \n鱼吓得跳进水盆，猫咪挠挠头：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n“我刚才是想说……我也是猫！”'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_output'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d4f-137d-6535-8001-1ef43b6821af'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:32:13.078046+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d49-36ff-6b78-8000-253996123afd'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'d7c0886f-36b8-0139-3af3-a0b8cbcffb6b'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_output'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_output'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: <span style="color: #008000; text-decoration-color: #008000">'关于 猫咪 的七言绝句：\n绒球轻跃上窗台  \n扑影翻风逐蝶来  \n夜静狸奴藏瓦隙  </span>
<span style="color: #008000; text-decoration-color: #008000">\n晨光慵懒晒阳开\n笑话：\n猫咪走进厨房，看见鱼说：“我也是鱼！”  \n鱼吓得跳进水盆，猫咪挠挠头：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n“我刚才是想说……我也是猫！”'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d49-36ff-6b78-8000-253996123afd'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:29:35.740197+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d49-36fd-6470-bfff-d1b000a500a0'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'7dd20a14-6c81-86c1-f369-170662b53f73'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_poem'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'绒球轻跃上窗台  \n扑影翻风逐蝶来  \n夜静狸奴藏瓦隙  \n晨光慵懒晒阳开'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'d740de35-5869-3e97-a67d-01b7bd7ebe90'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_joke'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪走进厨房，看见鱼说：“我也是鱼！”  \n鱼吓得跳进水盆，猫咪挠挠头：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n“我刚才是想说……我也是猫！”'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d49-36fd-6470-bfff-d1b000a500a0'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:29:35.739198+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'599a3e52-6910-6219-8dfb-1df3d1a72a8a'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



    ============================== -> 根据ID查看特定检查点 <- ==============================
    checkpointe_id: 1f1f3d49-36fd-6470-bfff-d1b000a500a0
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
    <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
    <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>, <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3d49-36fd-6470-bfff-d1b000a500a0'</span><span style="font-weight: bold">}}</span>,
    <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
    <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T13:29:35.739198+00:00'</span>,
    <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
    <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'599a3e52-6910-6219-8dfb-1df3d1a72a8a'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
            <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
            <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
            <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
    <span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
<span style="font-weight: bold">)</span>
</pre>



在上述的代码中，先获取完整检查点列表，然后获取其中某个检查点的`checkpoint_id`，结合`thread_id`，调用`get_state()`获取它对应的快照。

### 使用场景

#### 多轮对话

#### 中断恢复

#### 失败后恢复运行

任务失败的原因可能是偶发的外部因素，如：**网络波动**、**秘钥过期**、**第三方服务异常**；也可能是**程序自身的BUG**。

要在失败后基于历史检查点恢复运行，需要满足以下条件：

1. 启用检查点存储器
   - 如果是 `InMemorySaver`，不要重建检查点存储器对象，否则历史检查点丢失，无法恢复
   - 如果希望跨进程、服务重启后仍可恢复，应使用基于 `SQLite`、`Postgres` 等持久化检查点后端的存储器
2. 再次运行时用 `None` 作为计算图的状态输入
3. 传递的配置信息应包含 `thread_id` 而不能包含 `checkpoint_id`

此时，`LangGraph` 会根据 `thread_id` 从 `checkpointer` 读取该会话的最新检查点，并从该检查点继续推进。

如果某个超步中有多个并行任务，其中一部分任务成功，另一部分任务失败，那么已经成功完成的任务结果会作为 `pending_writes` 被保存。恢复运行时，已经成功完成的任务不会重复执行。

##### 模拟失败


```python
from typing import TypedDict

from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import StateGraph,START,END
from loguru import logger

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

#1. 声明状态
class OverAllState(TypedDict):
    topic:str
    poem:str
    joke:str
    final_output:str

#1.1 输入状态
class InputState(TypedDict):
    topic:str

#1.2 输出状态
class OutputState(TypedDict):
    final_output:str

topics = ["布偶猫","狸花猫","金渐层"]
topic_index = 0

#2. 定义节点
def node_change_topic(state:InputState)->OverAllState:
    global topic_index
    logger.info("topic_index:{}",topic_index)
    sub_topic = topics[topic_index]
    topic_index += 1
    topic_index %= len(topics)

    return {
        "topic":f"{state["topic"]}:{sub_topic}"
    }

#2.1 同一个超步的位置 成功运行的节点
def node_poem(state:OverAllState) -> OverAllState:
    logger.info("node_poem正在执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于{topic}主题的七言绝句")]).content
    return {
        "poem":poem
    }

import  time
#2.2 同一个超步的位置 运行失败的节点
def node_joke(state:OverAllState) -> OverAllState:
    logger.info("node_joke正在执行")
    topic = state["topic"]
    time.sleep(5)
    raise Exception("人为抛异常")
    joke = llm.invoke([HumanMessage(f"写一首关于{topic}主题的笑话")]).content
    return {
        "joke":joke
    }

def node_output(state:OverAllState) -> OutputState:
    logger.info("node_output正在执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于{topic}的七言绝句:{poem}\n 笑话:{joke}\n"
    return {
        "final_output":final_output
    }

#3. 构建图
builder = StateGraph(state_schema=OverAllState,input_schema=InputState,output_schema=OutputState)

#3.1 添加节点
builder.add_node("node_change_topic",node_change_topic)
builder.add_node("node_poem",node_poem)
builder.add_node("node_joke",node_joke)
builder.add_node("node_output",node_output)

#3.2 添加边
builder.add_edge(START,"node_change_topic")
builder.add_edge("node_change_topic","node_poem")
builder.add_edge("node_change_topic","node_joke")
builder.add_edge("node_poem","node_output")
builder.add_edge("node_joke","node_output")
builder.add_edge("node_output",END)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresSaver.from_conn_string(DB_URL) as checkpointer:
    #5. 第一次使用PostgresSaver作为检查点 需要调用方法 setup()
    checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    from IPython.display import display
    display(graph)

    config = {
        "configurable":{
            "thread_id":"0001"
        }
    }

    res = graph.invoke({"topic":"猫"},config=config)
    print(res)


```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_17_0.png)
    


    [32m2026-12-10 02:11:03.634[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_change_topic[0m:[36m37[0m - [1mtopic_index:0[0m
    [32m2026-12-10 02:11:03.637[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m58[0m - [1mnode_joke正在执行[0m
    [32m2026-12-10 02:11:03.641[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m48[0m - [1mnode_poem正在执行[0m
    


    ---------------------------------------------------------------------------

    Exception                                 Traceback (most recent call last)

    Cell In[4], line 110
        106             "thread_id":"0001"
        107         }
        108     }
        109 
    --> 110     res = graph.invoke({"topic":"猫"},config=config)
        111     print(res)
        112 
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:4025, in Pregel.invoke(self, input, config, context, stream_mode, print_mode, output_keys, interrupt_before, interrupt_after, durability, control, version, **kwargs)
       4022             chunks.append(chunk)
       4023 else:
       4024     # v1: collect interrupts from updates stream
    -> 4025     for chunk in self.stream(
       4026         input,
       4027         config,
       4028         context=context,
       4029         stream_mode=(
       4030             ["updates", "values"] if stream_mode == "values" else stream_mode
       4031         ),
       4032         print_mode=print_mode,
       4033         output_keys=output_keys,
       4034         interrupt_before=interrupt_before,
       4035         interrupt_after=interrupt_after,
       4036         durability=durability,
       4037         control=control,
       4038         **kwargs,
       4039     ):
       4040         if stream_mode == "values":
       4041             if len(chunk) == 2:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:3084, in Pregel.stream(self, input, config, context, stream_mode, print_mode, output_keys, interrupt_before, interrupt_after, durability, control, subgraphs, debug, version, **kwargs)
       3082 for task in loop.match_cached_writes():
       3083     loop.put_writes(task.id, task.writes, cached=True)
    -> 3084 for _ in runner.tick(
       3085     [t for t in loop.tasks.values() if not t.writes],
       3086     timeout=self.step_timeout,
       3087     get_waiter=get_waiter,
       3088     schedule_task=loop.accept_push,
       3089 ):
       3090     # emit output
       3091     yield from _output(
       3092         stream_mode,
       3093         print_mode,
       (...)   3099         _state_mapper,
       3100     )
       3101 loop.after_tick()
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_runner.py:350, in PregelRunner.tick(self, tasks, reraise, timeout, retry_policy, get_waiter, schedule_task)
        348 # panic on failure or timeout
        349 try:
    --> 350     _panic_or_proceed(
        351         futures.done.union(f for f, t in futures.items() if t is not None),
        352         panic=reraise,
        353         handled_exception_ids=self._handled_exception_ids,
        354         handled_futures=handled_futures,
        355     )
        356 except Exception as exc:
        357     if tb := exc.__traceback__:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_runner.py:702, in _panic_or_proceed(futs, timeout_exc_cls, panic, handled_exception_ids, handled_futures)
        700                 interrupts.append(exc)
        701             elif fut not in SKIP_RERAISE_SET:
    --> 702                 raise exc
        703 # raise combined interrupts
        704 if interrupts:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_executor.py:88, in BackgroundExecutor.done(self, task)
         86 """Remove the task from the tasks dict when it's done."""
         87 try:
    ---> 88     task.result()
         89 except GraphBubbleUp:
         90     # This exception is an interruption signal, not an error
         91     # so we don't want to re-raise it on exit
         92     self.tasks.pop(task)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\concurrent\futures\_base.py:449, in Future.result(self, timeout)
        447     raise CancelledError()
        448 elif self._state == FINISHED:
    --> 449     return self.__get_result()
        451 self._condition.wait(timeout)
        453 if self._state in [CANCELLED, CANCELLED_AND_NOTIFIED]:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\concurrent\futures\_base.py:401, in Future.__get_result(self)
        399 if self._exception:
        400     try:
    --> 401         raise self._exception
        402     finally:
        403         # Break a reference cycle with the exception in self._exception
        404         self = None
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\concurrent\futures\thread.py:59, in _WorkItem.run(self)
         56     return
         58 try:
    ---> 59     result = self.fn(*self.args, **self.kwargs)
         60 except BaseException as exc:
         61     self.future.set_exception(exc)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_retry.py:637, in run_with_retry(task, retry_policy, configurable)
        635     task.writes.clear()
        636     # run the task
    --> 637     return task.proc.invoke(task.input, config)
        638 except ParentCommand as exc:
        639     ns: str = config[CONF][CONFIG_KEY_CHECKPOINT_NS]
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\_internal\_runnable.py:794, in RunnableSeq.invoke(self, input, config, **kwargs)
        792     # run in context
        793     with set_config_context(config, run) as context:
    --> 794         input = context.run(step.invoke, input, config, **kwargs)
        795 else:
        796     input = step.invoke(input, config)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\_internal\_runnable.py:479, in RunnableCallable.invoke(self, input, config, **kwargs)
        477         run_manager.on_chain_end(ret)
        478 else:
    --> 479     ret = self.func(*args, **kwargs)
        480 if self.recurse and isinstance(ret, Runnable):
        481     return ret.invoke(input, config)
    

    Cell In[4], line 61, in node_joke(state)
         57 def node_joke(state:OverAllState) -> OverAllState:
         58     logger.info("node_joke正在执行")
         59     topic = state["topic"]
         60     time.sleep(5)
    ---> 61     raise Exception("人为抛异常")
         62     joke = llm.invoke([HumanMessage(f"写一首关于{topic}主题的笑话")]).content
         63     return {
         64         "joke":joke
    

    Exception: 人为抛异常

    During task with name 'node_joke' and id 'bd6d57b3-b3d2-6b6e-c55e-9b1e698352e2'


在上述代码中，在节点`node_joke`中抛出异常`raise Exception("人为抛异常")`，从而模拟图执行失败的场景。



##### 查看历史检查点列表


```python
from typing import TypedDict

from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import StateGraph,START,END
from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

#1. 声明状态
class OverAllState(TypedDict):
    topic:str
    poem:str
    joke:str
    final_output:str

#1.1 输入状态
class InputState(TypedDict):
    topic:str

#1.2 输出状态
class OutputState(TypedDict):
    final_output:str

topics = ["布偶猫","狸花猫","金渐层"]
topic_index = 0

#2. 定义节点
def node_change_topic(state:InputState)->OverAllState:
    global topic_index
    logger.info("topic_index:{}",topic_index)
    sub_topic = topics[topic_index]
    topic_index += 1
    topic_index %= len(topics)

    return {
        "topic":f"{state["topic"]}:{sub_topic}"
    }

#2.1 同一个超步的位置 成功运行的节点
def node_poem(state:OverAllState) -> OverAllState:
    logger.info("node_poem正在执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于{topic}主题的七言绝句")]).content
    return {
        "poem":poem
    }

import  time
#2.2 同一个超步的位置 运行失败的节点
def node_joke(state:OverAllState) -> OverAllState:
    logger.info("node_joke正在执行")
    topic = state["topic"]
    time.sleep(5)
    raise Exception("人为抛异常")
    joke = llm.invoke([HumanMessage(f"写一首关于{topic}主题的笑话")]).content
    return {
        "joke":joke
    }

def node_output(state:OverAllState) -> OutputState:
    logger.info("node_output正在执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于{topic}的七言绝句:{poem}\n 笑话:{joke}\n"
    return {
        "final_output":final_output
    }

#3. 构建图
builder = StateGraph(state_schema=OverAllState,input_schema=InputState,output_schema=OutputState)

#3.1 添加节点
builder.add_node("node_change_topic",node_change_topic)
builder.add_node("node_poem",node_poem)
builder.add_node("node_joke",node_joke)
builder.add_node("node_output",node_output)

#3.2 添加边
builder.add_edge(START,"node_change_topic")
builder.add_edge("node_change_topic","node_poem")
builder.add_edge("node_change_topic","node_joke")
builder.add_edge("node_poem","node_output")
builder.add_edge("node_joke","node_output")
builder.add_edge("node_output",END)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresSaver.from_conn_string(DB_URL) as checkpointer:
    #5. 第一次使用PostgresSaver作为检查点 需要调用方法 setup()
    # checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    from IPython.display import display
    display(graph)

    config = {
        "configurable":{
            "thread_id":"0001"
        }
    }

    # res = graph.invoke({"topic":"猫"},config=config)
    # print(res)
    state_history = list(graph.get_state_history(config=config))
    rprint(state_history)
    

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_20_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫:布偶猫'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3fbe-5685-6652-8001-fced6f584a1a'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:11:03.635720+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3fbe-5680-6588-8000-67343c9b3bde'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6092cbff-4ad8-4961-6aa4-623781a3fbfd'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_poem'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《布偶吟》\n雪魄凝眸映月华，蓝晶眸子似琉璃。\n轻摇尾韵随风舞，慵懒娇姿醉岁华。\n\n注：我的诗通过“雪魄凝眸”、“蓝晶</span>
<span style="color: #008000; text-decoration-color: #008000">眸子”等意象，描绘布偶猫特有的银白色毛发与湛蓝眼睛。后两句以“轻摇尾韵”、“慵懒娇姿”展现其优雅慵懒的神态，末句“醉岁华”</span>
<span style="color: #008000; text-decoration-color: #008000">既暗喻猫的长寿传说，又寄托了人们对这份纯真美好的永恒眷恋。'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bd6d57b3-b3d2-6b6e-c55e-9b1e698352e2'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_joke'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #008000; text-decoration-color: #008000">"Exception('人为抛异常')"</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_change_topic'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3fbe-5680-6588-8000-67343c9b3bde'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:11:03.633652+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3fbe-567d-6e72-bfff-bd509d5c4c29'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'7ec19eda-b394-eade-e682-81f9fc7079a2'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_change_topic'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_change_topic'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫:布偶猫'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0001'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3fbe-567d-6e72-bfff-bd509d5c4c29'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:11:03.632651+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'489ad211-5470-937f-1732-8792390039c0'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



在上述代码中，因为数据保存在`postgres`中，因此可以从检查点历史中查看失败记录，了解当前超步相关任务的执行情况：
- `node_poem` 执行成功，结果记录在 `result` 字段中。
- `node_joke` 执行失败，`result` 为空，异常信息记录在 `error` 字段中。

`node_poem` 和 `node_joke` 属于同一个超步。虽然 `node_joke` 失败了，但 `node_poem` 已成功，其计算结果会被持久化机制保存下来。因此，后续恢复运行时，`node_poem` 不会重复执行。

##### 修复bug之后恢复运行


```python
from typing import TypedDict

from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import StateGraph,START,END
from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

#1. 声明状态
class OverAllState(TypedDict):
    topic:str
    poem:str
    joke:str
    final_output:str

#1.1 输入状态
class InputState(TypedDict):
    topic:str

#1.2 输出状态
class OutputState(TypedDict):
    final_output:str

topics = ["布偶猫","狸花猫","金渐层"]
topic_index = 0

#2. 定义节点
def node_change_topic(state:InputState)->OverAllState:
    global topic_index
    logger.info("topic_index:{}",topic_index)
    sub_topic = topics[topic_index]
    topic_index += 1
    topic_index %= len(topics)

    return {
        "topic":f"{state["topic"]}:{sub_topic}"
    }

#2.1 同一个超步的位置 成功运行的节点
def node_poem(state:OverAllState) -> OverAllState:
    logger.info("node_poem正在执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于{topic}主题的七言绝句")]).content
    return {
        "poem":poem
    }

#2.2 同一个超步的位置 运行失败的节点
def node_joke(state:OverAllState) -> OverAllState:
    logger.info("node_joke正在执行")
    topic = state["topic"]
    joke = llm.invoke([HumanMessage(f"写一首关于{topic}主题的笑话")]).content
    return {
        "joke":joke
    }

def node_output(state:OverAllState) -> OutputState:
    logger.info("node_output正在执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于{topic}的七言绝句:{poem}\n 笑话:{joke}\n"
    return {
        "final_output":final_output
    }

#3. 构建图
builder = StateGraph(state_schema=OverAllState,input_schema=InputState,output_schema=OutputState)

#3.1 添加节点
builder.add_node("node_change_topic",node_change_topic)
builder.add_node("node_poem",node_poem)
builder.add_node("node_joke",node_joke)
builder.add_node("node_output",node_output)

#3.2 添加边
builder.add_edge(START,"node_change_topic")
builder.add_edge("node_change_topic","node_poem")
builder.add_edge("node_change_topic","node_joke")
builder.add_edge("node_poem","node_output")
builder.add_edge("node_joke","node_output")
builder.add_edge("node_output",END)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresSaver.from_conn_string(DB_URL) as checkpointer:
    #5. 第一次使用PostgresSaver作为检查点 需要调用方法 setup()
    checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    from IPython.display import display
    display(graph)

    config = {
        "configurable":{
            "thread_id":"0001"
        }
    }

    res = graph.invoke(None,config=config)
    rprint(res)
    

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_23_0.png)
    


    [32m2026-12-10 02:15:28.318[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m58[0m - [1mnode_joke正在执行[0m
    [32m2026-12-10 02:18:03.733[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_output[0m:[36m69[0m - [1mnode_output正在执行[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'关于猫:布偶猫的七言绝句:《布偶吟》\n雪魄凝眸映月华，蓝晶眸子似琉璃。\n轻摇尾韵随风舞，慵懒娇姿醉岁华。\n\n注：我的</span>
<span style="color: #008000; text-decoration-color: #008000">诗通过“雪魄凝眸”、“蓝晶眸子”等意象，描绘布偶猫特有的银白色毛发与湛蓝眼睛。后两句以“轻摇尾韵”、“慵懒娇姿”展现其优雅</span>
<span style="color: #008000; text-decoration-color: #008000">慵懒的神态，末句“醉岁华”既暗喻猫的长寿传说，又寄托了人们对这份纯真美好的永恒眷恋。\n </span>
<span style="color: #008000; text-decoration-color: #008000">笑话:当然可以！以下是几个关于布偶猫的幽默笑话，结合了它们的特征和日常趣事：\n\n---\n\n**1. 梳毛奇遇记**  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：“布偶，来让我给你梳毛吧！”  \n布偶猫（优雅地甩尾巴）：“你确定要碰我的毛？我可是会‘毛发风暴’的！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人（颤抖着掏出梳子）：“我…我带了防风打火机！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（眯眼）：“哼，你还是先学会用梳子吧，不然我直接变成‘毛球炸弹’。”\n\n---\n\n**2. 眼睛的误会**  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：“布偶，你的眼睛怎么在黑暗里发光？是夜视能力吗？”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（骄傲地昂头）：“当然！我可是‘蓝宝石夜视猫’，晚上能看清老鼠的内脏！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人（翻白眼）：“……你其实是被猫薄荷熏晕了。”\n\n---\n\n**3. 名字的烦恼**  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫：“我叫‘布偶’，但你叫我‘毛球’，太不尊重了！”  \n主人：“你明明就是个毛球啊！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（甩尾巴）：“那你要叫我‘优雅的布偶’，不然我明天就去领养中心改名——‘毛球·布偶’！”\n\n---\n\n**4. 食物的执着**</span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：“布偶，别盯着鱼干看了，你已经吃够了！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（用爪子扒拉鱼干）：“你不懂，这是‘布偶专属鱼干’，只有我才能解开它的魔法封印……啊，终于拆开了！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n主人：“……你拆的是鱼干包装，不是诅咒。”\n\n---\n\n**5. 行为艺术**  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫：“我决定表演‘猫的哲学’——用尾巴画圆，用爪子写诗，用眼神诠释孤独。”  \n主人：“那你现在在干嘛？”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（盯着窗外）：“在思考……为什么人类总把‘布偶’和‘软绵绵’联系在一起。”\n\n---\n\n希望这些笑话能让您会心一笑！😺</span>
<span style="color: #008000; text-decoration-color: #008000">\n'</span>
<span style="font-weight: bold">}</span>
</pre>



**注意**：
- 重新编译计算图时，仍然使用原来的 `checkpointer` 对象。
- 恢复运行时，输入参数传入 `None`，并且配置中只传入 `thread_id`。

在运行结果中：
- `node_joke` 被重新执行。
- `node_output` 被执行。
- `node_poem` 没有被重新执行。

#### Time Travel

**检查点回溯**，是指基于某个历史检查点，重新执行后续流程，或者在该检查点基础上修改状态并创建新的执行分支。

有两种形式，根据是否更改历史状态区分：

- `Replay`：检查点重放，回到某个历史检查点，沿着原先的执行路径重新执行后续节点。
- `Fork`：检查点分叉，回到某个历史检查点，修改状态，从该位置创建一条新的执行分支。

共同点：检查点之前的节点不会重新执行，检查点之后的节点会重新执行。

区别：
- `Replay` 不修改历史状态；
- `Fork` 会基于历史检查点应用新的状态更新，并创建新的检查点分支。

##### Replay

`Replay` 模式和失败恢复很接近，但二者的触发方式和语义不同。

- 失败恢复通常基于最新检查点继续运行，配置中只包含 `thread_id`，不包含 `checkpoint_id`。

- `Replay` 则是显式传入某个历史检查点的配置，配置中包含 `checkpoint_id`。`LangGraph` 会据此从该历史检查点开始重放后续步骤。

**注意**：`Replay` 不是简单读取历史缓存，而是重新执行该检查点之后的节点。

因此，检查点之后的 `LLM 调用、API 请求、工具调用、中断` 等都会重新触发，最终结果可能和原始结果不同。


```python
from typing import TypedDict

from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import StateGraph,START,END
from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

#1. 声明状态
class OverAllState(TypedDict):
    topic:str
    poem:str
    joke:str
    final_output:str

#1.1 输入状态
class InputState(TypedDict):
    topic:str

#1.2 输出状态
class OutputState(TypedDict):
    final_output:str

topics = ["布偶猫","狸花猫","金渐层"]
topic_index = 0

#2. 定义节点
def node_change_topic(state:InputState)->OverAllState:
    global topic_index
    logger.info("topic_index:{}",topic_index)
    sub_topic = topics[topic_index]
    topic_index += 1
    topic_index %= len(topics)

    return {
        "topic":f"{state["topic"]}:{sub_topic}"
    }

#2.1 同一个超步的位置 成功运行的节点
def node_poem(state:OverAllState) -> OverAllState:
    logger.info("node_poem正在执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于{topic}主题的七言绝句")]).content
    return {
        "poem":poem
    }

#2.2 同一个超步的位置 运行失败的节点
def node_joke(state:OverAllState) -> OverAllState:
    logger.info("node_joke正在执行")
    topic = state["topic"]
    joke = llm.invoke([HumanMessage(f"写一首关于{topic}主题的笑话")]).content
    return {
        "joke":joke
    }

def node_output(state:OverAllState) -> OutputState:
    logger.info("node_output正在执行")
    topic = state["topic"]
    poem = state["poem"]
    joke = state["joke"]
    final_output = f"关于{topic}的七言绝句:{poem}\n 笑话:{joke}\n"
    return {
        "final_output":final_output
    }

#3. 构建图
builder = StateGraph(state_schema=OverAllState,input_schema=InputState,output_schema=OutputState)

#3.1 添加节点
builder.add_node("node_change_topic",node_change_topic)
builder.add_node("node_poem",node_poem)
builder.add_node("node_joke",node_joke)
builder.add_node("node_output",node_output)

#3.2 添加边
builder.add_edge(START,"node_change_topic")
builder.add_edge("node_change_topic","node_poem")
builder.add_edge("node_change_topic","node_joke")
builder.add_edge("node_poem","node_output")
builder.add_edge("node_joke","node_output")
builder.add_edge("node_output",END)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresSaver.from_conn_string(DB_URL) as checkpointer:
    #5. 第一次使用PostgresSaver作为检查点 需要调用方法 setup()
    checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    from IPython.display import display
    display(graph)

    config = {
        "configurable":{
            "thread_id":"0002"
        }
    }

    res = graph.invoke({"topic":"猫咪"},config=config)
    rprint(res)
    
    history_checkpoints = list(graph.get_state_history(config=config))
    rprint(history_checkpoints)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_26_0.png)
    


    [32m2026-12-10 02:33:55.601[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_change_topic[0m:[36m38[0m - [1mtopic_index:0[0m
    [32m2026-12-10 02:33:55.603[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m58[0m - [1mnode_joke正在执行[0m
    [32m2026-12-10 02:33:55.606[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m49[0m - [1mnode_poem正在执行[0m
    [32m2026-12-10 02:37:36.432[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_output[0m:[36m66[0m - [1mnode_output正在执行[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'关于猫咪:布偶猫的七言绝句:《布偶猫》\n雪魄凝眸映月光，银纱轻拂梦悠扬。\n慵随云影闲庭步，布偶柔情似水长。\n\n注：我</span>
<span style="color: #008000; text-decoration-color: #008000">的创作思路是通过意象描绘布偶猫的特质。首句“雪魄凝眸”以雪的洁白喻其毛色，以“凝眸”点睛，暗合其标志性蓝眼睛。次句“银纱</span>
<span style="color: #008000; text-decoration-color: #008000">轻拂”既写毛发如银纱般柔亮，又暗喻其慵懒习性。后两句以“云影”“闲庭”营造悠然意境，尾句“布偶柔情”直点品种名，以“似水长”</span>
<span style="color: #008000; text-decoration-color: #008000">呼应其温顺性格，形成动静相宜的审美空间。\n 笑话:《布偶猫的烦恼》  \n主人：“小布，来让我给你梳毛吧！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“喵——（炸毛）你确定要碰我的仙女下颌吗？”  \n主人：“这可是你最喜欢的蓝眼睛专属护理！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“（突然打滚）等等！我的毛发是丝绸，不是你家的拖把！”\n\n（注：结合布偶猫蓝眼睛、长毛易打结的特征，用拟人化</span>
<span style="color: #008000; text-decoration-color: #008000">对话制造反差幽默，最后以“丝绸 vs 拖把”的夸张比喻强化笑点。）\n'</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪:布偶猫'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《布偶猫》\n雪魄凝眸映月光，银纱轻拂梦悠扬。\n慵随云影闲庭步，布偶柔情似水长。\n\n注：我的创作思路是通过意象描绘布</span>
<span style="color: #008000; text-decoration-color: #008000">偶猫的特质。首句“雪魄凝眸”以雪的洁白喻其毛色，以“凝眸”点睛，暗合其标志性蓝眼睛。次句“银纱轻拂”既写毛发如银纱般柔亮</span>
<span style="color: #008000; text-decoration-color: #008000">，又暗喻其慵懒习性。后两句以“云影”“闲庭”营造悠然意境，尾句“布偶柔情”直点品种名，以“似水长”呼应其温顺性格，形成动静</span>
<span style="color: #008000; text-decoration-color: #008000">相宜的审美空间。'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'《布偶猫的烦恼》  \n主人：“小布，来让我给你梳毛吧！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“喵——（炸毛）你确定要碰我的仙女下颌吗？”  \n主人：“这可是你最喜欢的蓝眼睛专属护理！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“（突然打滚）等等！我的毛发是丝绸，不是你家的拖把！”\n\n（注：结合布偶猫蓝眼睛、长毛易打结的特征，用拟人化</span>
<span style="color: #008000; text-decoration-color: #008000">对话制造反差幽默，最后以“丝绸 vs 拖把”的夸张比喻强化笑点。）'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'关于猫咪:布偶猫的七言绝句:《布偶猫》\n雪魄凝眸映月光，银纱轻拂梦悠扬。\n慵随云影闲庭步，布偶柔情似水长。\n\n注：我</span>
<span style="color: #008000; text-decoration-color: #008000">的创作思路是通过意象描绘布偶猫的特质。首句“雪魄凝眸”以雪的洁白喻其毛色，以“凝眸”点睛，暗合其标志性蓝眼睛。次句“银纱</span>
<span style="color: #008000; text-decoration-color: #008000">轻拂”既写毛发如银纱般柔亮，又暗喻其慵懒习性。后两句以“云影”“闲庭”营造悠然意境，尾句“布偶柔情”直点品种名，以“似水长”</span>
<span style="color: #008000; text-decoration-color: #008000">呼应其温顺性格，形成动静相宜的审美空间。\n 笑话:《布偶猫的烦恼》  \n主人：“小布，来让我给你梳毛吧！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“喵——（炸毛）你确定要碰我的仙女下颌吗？”  \n主人：“这可是你最喜欢的蓝眼睛专属护理！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“（突然打滚）等等！我的毛发是丝绸，不是你家的拖把！”\n\n（注：结合布偶猫蓝眼睛、长毛易打结的特征，用拟人化</span>
<span style="color: #008000; text-decoration-color: #008000">对话制造反差幽默，最后以“丝绸 vs 拖把”的夸张比喻强化笑点。）\n'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff9-aca0-6a7e-8003-c5000e1d1474'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">3</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:37:36.433830+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff9-ac9b-67de-8002-3e793656f8be'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪:布偶猫'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《布偶猫》\n雪魄凝眸映月光，银纱轻拂梦悠扬。\n慵随云影闲庭步，布偶柔情似水长。\n\n注：我的创作思路是通过意象描绘布</span>
<span style="color: #008000; text-decoration-color: #008000">偶猫的特质。首句“雪魄凝眸”以雪的洁白喻其毛色，以“凝眸”点睛，暗合其标志性蓝眼睛。次句“银纱轻拂”既写毛发如银纱般柔亮</span>
<span style="color: #008000; text-decoration-color: #008000">，又暗喻其慵懒习性。后两句以“云影”“闲庭”营造悠然意境，尾句“布偶柔情”直点品种名，以“似水长”呼应其温顺性格，形成动静</span>
<span style="color: #008000; text-decoration-color: #008000">相宜的审美空间。'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'《布偶猫的烦恼》  \n主人：“小布，来让我给你梳毛吧！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“喵——（炸毛）你确定要碰我的仙女下颌吗？”  \n主人：“这可是你最喜欢的蓝眼睛专属护理！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“（突然打滚）等等！我的毛发是丝绸，不是你家的拖把！”\n\n（注：结合布偶猫蓝眼睛、长毛易打结的特征，用拟人化</span>
<span style="color: #008000; text-decoration-color: #008000">对话制造反差幽默，最后以“丝绸 vs 拖把”的夸张比喻强化笑点。）'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_output'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff9-ac9b-67de-8002-3e793656f8be'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:37:36.431715+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff1-729e-604c-8001-664f861d31a8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'0cbb6174-42a3-fe43-8996-2d2bae85b1f8'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_output'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_output'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'关于猫咪:布偶猫的七言绝句:《布偶猫》\n雪魄凝眸映月光，银纱轻拂梦悠扬。\n慵随云影闲庭步，布偶柔情似水长。\n\n注：我</span>
<span style="color: #008000; text-decoration-color: #008000">的创作思路是通过意象描绘布偶猫的特质。首句“雪魄凝眸”以雪的洁白喻其毛色，以“凝眸”点睛，暗合其标志性蓝眼睛。次句“银纱</span>
<span style="color: #008000; text-decoration-color: #008000">轻拂”既写毛发如银纱般柔亮，又暗喻其慵懒习性。后两句以“云影”“闲庭”营造悠然意境，尾句“布偶柔情”直点品种名，以“似水长”</span>
<span style="color: #008000; text-decoration-color: #008000">呼应其温顺性格，形成动静相宜的审美空间。\n 笑话:《布偶猫的烦恼》  \n主人：“小布，来让我给你梳毛吧！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“喵——（炸毛）你确定要碰我的仙女下颌吗？”  \n主人：“这可是你最喜欢的蓝眼睛专属护理！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“（突然打滚）等等！我的毛发是丝绸，不是你家的拖把！”\n\n（注：结合布偶猫蓝眼睛、长毛易打结的特征，用拟人化</span>
<span style="color: #008000; text-decoration-color: #008000">对话制造反差幽默，最后以“丝绸 vs 拖把”的夸张比喻强化笑点。）\n'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪:布偶猫'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff1-729e-604c-8001-664f861d31a8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:33:55.602644+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff1-7299-6226-8000-2085fa294ef6'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'86f376b1-9433-dfaa-91f7-c1a42047f842'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_poem'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《布偶猫》\n雪魄凝眸映月光，银纱轻拂梦悠扬。\n慵随云影闲庭步，布偶柔情似水长。\n\n注：我的创作思路是通过意象描绘布</span>
<span style="color: #008000; text-decoration-color: #008000">偶猫的特质。首句“雪魄凝眸”以雪的洁白喻其毛色，以“凝眸”点睛，暗合其标志性蓝眼睛。次句“银纱轻拂”既写毛发如银纱般柔亮</span>
<span style="color: #008000; text-decoration-color: #008000">，又暗喻其慵懒习性。后两句以“云影”“闲庭”营造悠然意境，尾句“布偶柔情”直点品种名，以“似水长”呼应其温顺性格，形成动静</span>
<span style="color: #008000; text-decoration-color: #008000">相宜的审美空间。'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'ae42d584-e081-f00d-25bb-85e72705123b'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_joke'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_joke'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'《布偶猫的烦恼》  \n主人：“小布，来让我给你梳毛吧！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“喵——（炸毛）你确定要碰我的仙女下颌吗？”  \n主人：“这可是你最喜欢的蓝眼睛专属护理！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n小布：“（突然打滚）等等！我的毛发是丝绸，不是你家的拖把！”\n\n（注：结合布偶猫蓝眼睛、长毛易打结的特征，用拟人化</span>
<span style="color: #008000; text-decoration-color: #008000">对话制造反差幽默，最后以“丝绸 vs 拖把”的夸张比喻强化笑点。）'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_change_topic'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff1-7299-6226-8000-2085fa294ef6'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:33:55.600643+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff1-7296-6b21-bfff-18aaa04b53e4'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'1aa1efc4-344a-2a23-b2c0-3943781c1aea'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_change_topic'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_change_topic'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪:布偶猫'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0002'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f3ff1-7296-6b21-bfff-18aaa04b53e4'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T18:33:55.599644+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'0233444c-2a16-7215-8883-f53cb051f995'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫咪'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



###### 重放
通过`get_state_history()`按照时间倒序获取检查点历史列表：

```
history_checkpoints[0] -> 最终完成后的检查点
						next=()
history_checkpoints[1] -> node_output 执行前的检查点
						next=('node_output',)
history_checkpoints[2] -> node_poem、node_joke 执行前的检查点
						next=('node_poem', 'node_joke')
history_checkpoints[3] -> node_change_topic 执行前的检查点
						next=('node_change_topic',)
history_checkpoints[4] -> __start__ 执行前的输入检查点
						next=('__start__',)
```

接下里从写诗写笑话开始重放，选择`next=('node_poem', 'node_joke')`的检查点开始。
```python
for checkpoint in history_checkpoints:
	if checkpoint.next == ('node_poem', 'node_joke'):
		new_checkpoint = checkpoint
		break
res = graph.invoke(None,config=new_checkpoint.config)
print(res)
```


```python
from langgraph.checkpoint.postgres import PostgresSaver
from rich import print as rprint

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresSaver.from_conn_string(DB_URL) as checkpointer:
    #5. 第一次使用PostgresSaver作为检查点 需要调用方法 setup()
    checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer)

    from IPython.display import display
    display(graph)

    config = {
        "configurable":{
            "thread_id":"0002"
        }
    }
    
    history_checkpoints = list(graph.get_state_history(config=config))
    
    for checkpoint in history_checkpoints:
        if checkpoint.next == ('node_poem', 'node_joke'):
            new_checkpoint = checkpoint
            break
    
    res = graph.invoke(None,config=new_checkpoint.config)
    rprint(res)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_28_0.png)
    


    [32m2026-12-10 02:43:16.346[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m58[0m - [1mnode_joke正在执行[0m
    [32m2026-12-10 02:43:16.350[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m49[0m - [1mnode_poem正在执行[0m
    [32m2026-12-10 02:46:03.907[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_output[0m:[36m66[0m - [1mnode_output正在执行[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'final_output'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'关于猫咪:布偶猫的七言绝句:《咏布偶猫》\n雪魄凝眸映月明，云裳轻舞伴风行。\n慵懒贪眠常欲睡，布偶名传四海惊。\n\n注：</span>
<span style="color: #008000; text-decoration-color: #008000">我的诗通过“雪魄凝眸”描绘布偶猫的蓝眼睛和银白色毛发，“云裳轻舞”形容其柔软的毛发随风飘动。后两句以“慵懒贪眠”展现其性</span>
<span style="color: #008000; text-decoration-color: #008000">格特征，末句“布偶名传四海惊”点明品种的知名度，整体通过意象叠加和动静结合，呈现布偶猫的优雅与独特魅力。\n </span>
<span style="color: #008000; text-decoration-color: #008000">笑话:《布偶猫的哲学》  \n主人：“布偶，你的毛发像蒲公英，该去理发了！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（闭眼转圈）：“不，我选择做一只会飞的毛线团——毕竟，风是免费的梳子。”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n主人：“你又把沙发咬出爱心形状了！”  \n布偶猫（舔爪）：“这是艺术，人类。你看，每一道齿痕都是梵高的星夜。”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n主人：“快吃鱼！你已经三天没进食了！”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n布偶猫（优雅甩尾）：“不，我正在练习‘优雅地饿’——这是布偶猫的终极境界，连猫薄荷都嫉妒我的气质。”  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n（注：布偶猫以蓝眼睛、长毛和温顺著称，笑话融合了其外貌特征与拟人化行为，用夸张比喻制造反差幽默。）\n'</span>
<span style="font-weight: bold">}</span>
</pre>



从上述代码执行结果可知，`node_change_topic`没有重新执行，是从`node_poem`和`node_joke`重新执行。

##### Fork

`Fork` 依赖状态图的 `update_state()` 方法

```python
change_input_config = graph.update_state(
    config=before_router_config.config,
    values={"user_input": "帮我写一个关于布偶猫的笑话"},
    as_node=START
)
```

参数：
- `config`：历史检查点的配置信息，通常包含 `thread_id`、`checkpoint_ns` 和 `checkpoint_id`。`LangGraph` 会据此检索历史检查点

- `values`：要应用到该检查点上的状态更新

- `as_node`：指定这次状态更新应当被视为哪个节点产生的输出。

  `LangGraph` 会按照该节点的写入逻辑，将 `values` 写入状态通道，并据此决定后续从哪些节点继续执行。

  基于分叉检查点运行时，并不是重新执行 `as_node` 本身，而是从它的后继节点继续推进

  如 `START` 所属超步编号为 `0`，则恢复时从编号为 `1` 的超步开始运行。

**注意**：`update_state()` 不会修改原来的历史检查点，而是基于某个历史检查点创建一个新的检查点。这个新检查点相当于一条新的执行分支。


```python
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, START, END
from langchain.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langchain_ollama import ChatOllama
from loguru import logger
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)


class OverAllState(TypedDict):
    username: str
    user_input: str
    output: str

class StructuredOutputState(TypedDict):
    topic: Annotated[str, "主题"]
    mode: Annotated[Literal["poem", "joke"], "模式"]

llm_with_structure = llm.with_structured_output(schema=StructuredOutputState)

def node_router(state: OverAllState) -> StructuredOutputState:
    logger.info("路由节点已执行")
    user_input = state["user_input"]
    res = llm_with_structure.invoke(
        [
            HumanMessage(user_input)
        ]
    )
    logger.info("路由结果-res: {}", res)

    return res

def router(state: StructuredOutputState) -> Literal["node_poem", "node_joke", "node_default"]:
    logger.info("路由函数已执行")
    if state["mode"] == "poem":
        logger.info("路由至 node_poem 节点")
        return "node_poem"
    elif state["mode"] == "joke":
        logger.info("路由至 node_joke 节点")
        return "node_joke"

    logger.info("路由至兜底节点")
    return "node_default"

def node_poem(state: StructuredOutputState) -> OverAllState:
    logger.info(f"node_poem 已执行")
    topic = state["topic"]
    poem = llm.invoke([HumanMessage(f"写一首关于 {topic} 的七言绝句，不要赏析，只给诗句即可")]).content

    return {
        "output": poem
    }

def node_joke(state: StructuredOutputState) -> OverAllState:
    logger.info(f"node_joke 已执行")
    topic = state["topic"]
    joke = llm.invoke([HumanMessage(f"写一个关于 {topic} 的笑话，尽可能简单，不超过一百字")]).content

    return {
        "output": joke
    }

def node_default(state: StructuredOutputState) -> OverAllState:
    logger.info(f"node_default 已执行")

    return {
        "output": "无法处理的任务类型"
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_router", node_router)
builder.add_node("node_poem", node_poem)
builder.add_node("node_joke", node_joke)
builder.add_node("node_default", node_default)

builder.add_edge(START, "node_router")
builder.add_conditional_edges(
    "node_router",
    router,
    path_map=["node_poem", "node_joke", "node_default"]
)
builder.add_edge("node_poem", END)
builder.add_edge("node_joke", END)
builder.add_edge("node_default", END)

checkpointer = InMemorySaver()
config = {"configurable": {"thread_id": "0003"}}
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

res = graph.invoke({
    "username": "小黄",
    "user_input": "帮我写一首关于布偶猫的七言绝句"
}, config=config)
print(res)

history_checkpoints = list(graph.get_state_history(config=config))
rprint(history_checkpoints)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E6%8C%81%E4%B9%85%E5%8C%96_31_0.png)
    


    [32m2026-12-10 03:01:46.993[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_router[0m:[36m29[0m - [1m路由节点已执行[0m
    [32m2026-12-10 03:03:07.429[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_router[0m:[36m36[0m - [1m路由结果-res: {'topic': '布偶猫', 'mode': 'poem'}[0m
    [32m2026-12-10 03:03:07.430[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m41[0m - [1m路由函数已执行[0m
    [32m2026-12-10 03:03:07.432[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m43[0m - [1m路由至 node_poem 节点[0m
    [32m2026-12-10 03:03:07.435[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_poem[0m:[36m53[0m - [1mnode_poem 已执行[0m
    

    {'username': '小黄', 'user_input': '帮我写一首关于布偶猫的七言绝句', 'output': '蓝眸似水映晴空，软爪轻摇雪色蓬。\n依偎人怀温似玉，轻风拂面梦中逢。'}
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一首关于布偶猫的七言绝句'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="color: #008000; text-decoration-color: #008000">'蓝眸似水映晴空，软爪轻摇雪色蓬。\n依偎人怀温似玉，轻风拂面梦中逢。'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'mode'</span>: <span style="color: #008000; text-decoration-color: #008000">'poem'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f4035-9d3e-6389-8002-f26ffde42667'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T19:04:25.433383+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f4032-b564-6298-8001-c6c5340ffff6'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一首关于布偶猫的七言绝句'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'mode'</span>: <span style="color: #008000; text-decoration-color: #008000">'poem'</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f4032-b564-6298-8001-c6c5340ffff6'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T19:03:07.434869+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63c-6c6e-8000-7918ea2e8ded'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8cbc0590-3046-ac94-58eb-9758fce239dd'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_poem'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_poem'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="color: #008000; text-decoration-color: #008000">'蓝眸似水映晴空，软爪轻摇雪色蓬。\n依偎人怀温似玉，轻风拂面梦中逢。'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一首关于布偶猫的七言绝句'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_router'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63c-6c6e-8000-7918ea2e8ded'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T19:01:46.992958+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63a-656c-bfff-3537c1c5e3c2'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bf2d8a68-26bc-9276-d246-28799f71aaf8'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_router'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_router'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫'</span>, <span style="color: #008000; text-decoration-color: #008000">'mode'</span>: <span style="color: #008000; text-decoration-color: #008000">'poem'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63a-656c-bfff-3537c1c5e3c2'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T19:01:46.991959+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'7c969c52-df45-d6ea-b3e3-1567a1388cae'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一首关于布偶猫的七言绝句'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



接下来从`node_router`节点之前开始分叉，当前用户输入已经写入状态。

获取检查点：


```python
for h in history_checkpoints:
    if h.next == ('node_router',):
        before_router_checkpoint = h

        rprint(before_router_checkpoint)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
    <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一首关于布偶猫的七言绝句'</span><span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_router'</span>,<span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63c-6c6e-8000-7918ea2e8ded'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
    <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T19:01:46.992958+00:00'</span>,
    <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63a-656c-bfff-3537c1c5e3c2'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bf2d8a68-26bc-9276-d246-28799f71aaf8'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_router'</span>,
            <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_router'</span><span style="font-weight: bold">)</span>,
            <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
            <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫'</span>, <span style="color: #008000; text-decoration-color: #008000">'mode'</span>: <span style="color: #008000; text-decoration-color: #008000">'poem'</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
    <span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
<span style="font-weight: bold">)</span>
</pre>



有两个方案从这个检查点分叉：
- 修改输入，让 `node_router` 重新执行。
- 直接伪造 `node_router` 的输出，从而跳过 `node_router`。

###### 修改输入，重新执行`node_router`


```python
change_input_config = graph.update_state(
    config=before_router_checkpoint.config,
    values={"user_input": "帮我写一个关于布偶猫的笑话"},
    as_node=START
)
rprint(change_input_config)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f404d-ac82-6fb5-8001-3858661a04ea'</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



上述代码中通过将 `as_node` 设置为 `START`，把这次状态更新视为 `START` 的输出。

因此，后续运行时会从 `START` 的后继节点继续推进，也就是重新执行 `router_node`。

执行 `update_state()` 后会返回一个新的配置，其中包含新的 `checkpoint_id`。这个新的 `checkpoint_id` 不同于原有历史检查点，说明 `update_state()` 创建了一个新的检查点分支。

**注意**：`update_state()` 返回的是新检查点的配置，不是新状态本身。

新的状态已经被记录在检查点后端，运行时生效。可以执行以下代码查看新建的检查点快照：


```python
rprint(graph.get_state(change_input_config))
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
    <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一个关于布偶猫的笑话'</span><span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_router'</span>,<span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f404d-ac82-6fb5-8001-3858661a04ea'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'update'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
    <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-09T19:15:11.279506+00:00'</span>,
    <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f402f-b63c-6c6e-8000-7918ea2e8ded'</span>
        <span style="font-weight: bold">}</span>
    <span style="font-weight: bold">}</span>,
    <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'b1fdd9a8-6162-1f4c-d9f9-a0421f00da47'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_router'</span>,
            <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_router'</span><span style="font-weight: bold">)</span>,
            <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
            <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
            <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
        <span style="font-weight: bold">)</span>,
    <span style="font-weight: bold">)</span>,
    <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
<span style="font-weight: bold">)</span>
</pre>



重新运行继续之后的操作：


```python
res = graph.invoke(None, change_input_config)
rprint(res)
```

    [32m2026-12-10 03:19:42.760[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_router[0m:[36m29[0m - [1m路由节点已执行[0m
    [32m2026-12-10 03:20:46.295[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_router[0m:[36m36[0m - [1m路由结果-res: {'topic': '布偶猫笑话', 'mode': 'joke'}[0m
    [32m2026-12-10 03:20:46.295[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m41[0m - [1m路由函数已执行[0m
    [32m2026-12-10 03:20:46.296[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m46[0m - [1m路由至 node_joke 节点[0m
    [32m2026-12-10 03:20:46.299[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_joke[0m:[36m62[0m - [1mnode_joke 已执行[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一个关于布偶猫的笑话'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫盯着冰块看："你家猫是冰块吗？"  \n"是布偶猫！蓝到能制冷！"  \n"那它怎么还咕噜咕噜叫？"  </span>
<span style="color: #008000; text-decoration-color: #008000">\n"因为它把冰块当猫粮了！"（99字）'</span>
<span style="font-weight: bold">}</span>
</pre>



从上述代码的执行结果可知：
- `user_input`从之前的`帮我写一首关于布偶猫的七言绝句`变为`帮我写一个关于布偶猫的笑话`，而`username`没有被更新，仍然保持原值，可知，只修改了`State`。
- `node_router`开始的节点全部执行，新的输入为`None`，因此`mode`识别为`joke`，后续进入`node_joke`

###### 伪造`node_router`输出，跳过`node_router`


```python
skip_router_config = graph.update_state(
    config=before_router_checkpoint.config,
    values={"topic": "狸花猫", "mode": "笑话"},
    as_node="node_router"
)
rprint(skip_router_config)
```

    [32m2026-12-10 03:28:45.829[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m41[0m - [1m路由函数已执行[0m
    [32m2026-12-10 03:28:45.830[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m49[0m - [1m路由至兜底节点[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
        <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0003'</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
        <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f406c-04ac-6e98-8001-fe6b381db5be'</span>
    <span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



上述代码把 `{"topic": "狸花猫", "mode": "笑话"}` 当作 `node_router` 的输出。因此，后续运行时，`router_node` 本身不会被重新执行，从它的后继节点继续推进。

由于 `router_node` 挂载了条件边：
```python
builder.add_conditional_edges(
    "router_node",
    router,
    path_map=["node_poem", "node_joke", "node_default"]
)
```

所以当 `update_state()` 把 `values` 视为 `router_node` 的输出时，条件路由函数 `router` 也会根据这次更新后的状态计算后续分支。

这里把 `mode` 设置为 `"笑话"`，`router` 函数命中兜底分支 `node_default`。


```python
res = graph.invoke(None, skip_router_config)
rprint(res)
```

    [32m2026-12-10 03:33:52.617[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_default[0m:[36m71[0m - [1mnode_default 已执行[0m
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'user_input'</span>: <span style="color: #008000; text-decoration-color: #008000">'帮我写一首关于布偶猫的七言绝句'</span>, <span style="color: #008000; text-decoration-color: #008000">'output'</span>: <span style="color: #008000; text-decoration-color: #008000">'无法处理的任务类型'</span><span style="font-weight: bold">}</span>
</pre>



这种方式常用于测试场景。例如：

- 跳过不稳定的大模型路由节点。
- 手动指定路由结果，测试不同分支。
- 修改历史状态，验证后续节点能否正常运行。
- 基于同一个历史检查点探索多条可能的执行路径。

不过在正式业务流程中，应谨慎使用这种方式。因为它是在伪造某个节点的输出，如果伪造的状态不符合后续节点的预期，可能导致逻辑混乱，甚至抛出运行时异常。
