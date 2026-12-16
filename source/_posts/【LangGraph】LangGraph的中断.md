---
title: 【LangGraph】LangGraph的中断
date: 2026-12-03 11:44:05
tags:
  - LangGraph
  - 中断
---

# 【LangGraph】LangGraph的中断

`LangGraph` 提供了两种中断机制：

- **动态中断**：在图的任意节点中调用 `interrupt()` 函数实现

  它可以放在代码的任意位置，并且可以根据应用逻辑设置条件触发，所以是**动态**的。

  动态中断提供了人机交互接口，使得调用者可以人为干预计算图的运行，**是业务逻辑的一部分**。

- **静态中断**：在编译或调用状态图时通过 `interrupt_before` 和 `interrupt_after` 参数设置断点

  它是在运行前确定的，不能根据业务逻辑条件触发，所以是**静态**的。

  静态中断主要用于调试，**不是业务逻辑的一部分**。


## 1.1 动态中断

### 1.1.1 概述
`LangGraph` 的动态中断机制允许用户在图执行过程中设置暂停点，等待外部输入后再继续执行，提供了人机交互接口。

当中断触发时，`LangGraph` 会通过持久化机制保存当前图状态，并无限期等待直到用户恢复执行。

中断通过在任意图节点中调用 `interrupt()` 函数实现，该函数可以接收任何可 `JSON` 序列化的值，并将该值暴露给调用方。

中断触发后，调用方根据 `interrupt()` 暴露的信息生成反馈，重新调用图时通过 `Command` 将反馈传递给计算图，恢复图的运行。

恢复运行后，调用方通过 `Command` 传递的反馈会作为 `interrupt()` 函数的返回值，参与后续计算。


### 1.1.2 启用中断

1. 配置检查点存储器

2. 设置 `thread_id`

   如果要确保中断后可以恢复执行，就需要保存运行图的完整状态，所以必须**启用可恢复执行**。

3. 在需要中断的位置调用 `interrupt()`

### 1.1.3 恢复中断

满足以下要求：

- 基于相同的配置再次调用计算图

- 将输入替换为 `Command()` 实例即可恢复运行。

`LangGraph` 会从中断节点继续运行，该节点会被再次执行。

通过 `Command` 实例的 `resume` 属性将用户反馈传递给计算图，中断节点重新运行时，传递给 `resume` 属性的值将会作为 `interrupt()` 函数的返回值。

### 1.1.4 常用使用模式

模式             |   功能
---------------- | ---------------------------------------------------------
基础 `HITL` 模式  | 状态图触发一次中断，获取人类输入后继续执行。
多个并行中断      | 多个并行任务分别产生中断，并根据 **中断 `ID`** 接收各自的恢复数据。
审批模式          | 根据人类审批（批准、拒绝或其它处理方式），决定后续执行路径。
审核与编辑模式     | 将模型生成的内容交给人类检查，并允许人类直接修改后继续处理。
工具执行审批模式   | 在调用工具或执行具有副作用的操作之前，由人类确认是否允许执行。
单节点串行中断模式 | 在同一个节点内多次触发中断，上一个中断恢复后才能触发下一个。
人类输入验证模式   | 对人类输入进行校验；当输入不符合要求时，再次中断并要求重新输入。

#### 基础`HITL`模式

状态图触发一次中断，获取人类输入后继续执行。

`HITL(Human In The Loop)` 即**人在环**，是一种经典的人机协同设计模式，它允许计算图在运行过程中暂停，等待人工审批、修正意见或补充信息，然后从暂停位置恢复执行。

调用 `interrupt()` 可以暂停状态图的执行，并等待外部输入后恢复运行。因此它是实现 `HITL` 的核心机制。

不过，仅仅调用 `interrupt()` 并不一定构成 `HITL`。只有当中断后的决策、输入或修改确实由人类完成时，才能称为 `HITL`；如果恢复数据完全由程序自动提供，本质上仍然是普通的中断与恢复机制。



```python
from typing import TypedDict

from langgraph.graph import StateGraph,START,END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint

#1. 声明状态
class OverAllState(TypedDict):
    username:str

#2. 声明节点
def node_1(state:OverAllState)->OverAllState:
    username = interrupt("请输入您的姓名：")
    return {
        "username":username
    }

#3. 构建图
builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1",node_1)
builder.add_edge(START,"node_1")
builder.add_edge("node_1",END)

#4. 想要使用中断 => 必须配置检查点
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable":{"thread_id":"123"}}
interrupt_res = graph.invoke({},config=config)
rprint(interrupt_res)

prompt = interrupt_res['__interrupt__'][0].value
print(prompt)

username = input(prompt)
# 5. 恢复图的中断执行
resume_res = graph.invoke(Command(resume=username),config=config)
rprint(resume_res)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_1_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名：'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'a9c69f948d0999de6eb2eb11941d5fd4'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    请输入您的姓名：
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'wsw'</span><span style="font-weight: bold">}</span>
</pre>



在上述代码中，在节点`node_1`中通过`interrupt()`造成一个中断，通过`['__interrupt__']`获取中断点，如果在节点中未进行中断，会抛出异常`KeyError: '__interrupt__'`。

在获取到`username`后，通过`Command(resume=username)`以及相同的`thread_id`重新注入图中恢复中断执行。

#### 多个并行中断

多个并行任务分别产生中断，并根据 **中断 `ID`** 接收各自的恢复数据。


```python
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint

class OverAllState(TypedDict):
    username: str
    age: int

def node_1(state: OverAllState) -> OverAllState:
    username = interrupt("请输入您的姓名")
    return {
        "username": username
    }

def node_2(state: OverAllState) -> OverAllState:
    age = interrupt("请输入您的年龄")
    return {
        "age": age
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge(START, "node_2")
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}
interrupted_res = graph.invoke({}, config=config)
print('=' * 30, '-> interrupt_res <-', '=' * 30)
rprint(interrupted_res)

# 构建 中断ID -> 恢复指令 的映射
resume_map = {}
for i in interrupted_res['__interrupt__']:
    user_input = input(f"{i.value}: ")
    if "年龄" in i.value:
        resume_map[i.id] = int(user_input)
    else:
        resume_map[i.id] = user_input

resumed_res = graph.invoke(Command(resume=resume_map), config=config)
print('=' * 30, '-> resumed_res <-', '=' * 30)
rprint(resumed_res)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_4_0.png)
    


    ============================== -> interrupt_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'a79ee5ef23ff0e348643d7f194810458'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'cf4799c3945f2516cc3b6a10ef30ed20'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> resumed_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'wsw'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18</span><span style="font-weight: bold">}</span>
</pre>



在上述代码中，`node_1`与`node_2`中各有一个中断，通过`id`进行绑定。
```python
resume_map = {}
for i in interrupted_res['__interrupt__']:
    user_input = input(f"{i.value}: ")
    if "年龄" in i.value:
        resume_map[i.id] = int(user_input)
    else:
        resume_map[i.id] = user_input
```

#### 审批模式

根据人类审批（批准、拒绝或其它处理方式），决定后续执行路径。


```python
from typing import TypedDict, Literal

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph,START,END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver
from langchain_ollama import ChatOllama
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(TypedDict):
    topic:str
    poem:str
    is_approved:bool

def node_approve(state:OverAllState) -> Command[Literal["node_llm", "node_default"]]:
    is_approved = interrupt("是否同意调用模型?")
    goto = "node_llm" if is_approved else "node_default"
    return Command(
        goto=goto,
        update={"is_approved":is_approved}
    )

def node_llm(state:OverAllState) -> OverAllState:
    topic = state["topic"]
    res = llm.invoke([HumanMessage(content=f"帮我写一首关于{topic}主题的七言绝句,只写诗句,不需要赏析")]).content

    return {
        "poem":res
    }

def node_default(state:OverAllState) -> OverAllState:
    return {
        "poem":"请求被拒绝"
    }

builder = StateGraph(state_schema=OverAllState)

builder.add_node("node_approve", node_approve)
builder.add_node("node_llm", node_llm)
builder.add_node("node_default", node_default)
builder.add_edge(START, "node_approve")
builder.add_edge("node_llm", END)
builder.add_edge("node_default", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable":{"thread_id":"234"}}
interrupt_res = graph.invoke({"topic":"菊花"},config=config)
rprint(interrupt_res)

user_approved = input("是否同意调用模型?(y/n)").strip().lower() == 'y'
approved_res = graph.invoke(Command(resume=user_approved),config=config)
rprint(approved_res)

config1 = {"configurable":{"thread_id":"456"}}
interrupt_res = graph.invoke({"topic":"牡丹花"},config=config1)
rprint(interrupt_res)

user_approved = input("是否同意调用模型?(y/n)").strip().lower() == 'y'
approved_res = graph.invoke(Command(resume=user_approved),config=config1)
rprint(approved_res)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_7_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'菊花'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'是否同意调用模型?'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'f8566bdd3a0cb8463f3520f45bc72477'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'菊花'</span>, <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'请求被拒绝'</span>, <span style="color: #008000; text-decoration-color: #008000">'is_approved'</span>: <span style="color: #ff0000; text-decoration-color: #ff0000; font-style: italic">False</span><span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'牡丹花'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'是否同意调用模型?'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'3942e00c2a9047c016eefed8aa7134b6'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'牡丹花'</span>, <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'国色芳华竞吐华\n胭脂揉碎晓烟霞\n不随桃李争春色\n独占东风第一槎'</span>, <span style="color: #008000; text-decoration-color: #008000">'is_approved'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span><span style="font-weight: bold">}</span>
</pre>



在上述代码中，在节点`node_approve`中断，询问`是否同意调用模型?`，用户进行审批。

#### 审批与编辑模式

将模型生成的内容交给人类检查，并允许人类直接修改后继续处理。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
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
    reviewed_poem: str

def node_llm(state: OverAllState) -> OverAllState:
    topic = state['topic']

    res = llm.invoke([HumanMessage(content=f"帮我写一首关于 {topic} 的七言绝句，只给出诗句，不要赏析")]).content
    return {
        "poem": res
    }

def node_review(state: OverAllState) -> OverAllState:
    reviewed_poem = interrupt({
        "instruction": "请审核并修改大模型生成的七言绝句",
        "poem": state['poem']
    })
    return {
        "reviewed_poem": reviewed_poem
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_llm", node_llm)
builder.add_node("node_review", node_review)
builder.add_edge(START, "node_llm")
builder.add_edge("node_llm", "node_review")
builder.add_edge("node_review", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "review_test"}}
interrupted_res = graph.invoke({"topic": "布偶猫"}, config=config)
print('=' * 30, '-> interrupt_res <-', '=' * 30)
rprint(interrupted_res)

print("原始诗句：")
rprint(interrupted_res['__interrupt__'][0].value['poem'])

user_review = input("请审核并修改诗句（直接回车保留原诗）: ")
if not user_review.strip():
    user_review = interrupted_res['__interrupt__'][0].value['poem']
reviewed_res = graph.invoke(Command(resume=user_review), config=config)

print('=' * 30, '-> reviewed_res <-', '=' * 30)
rprint(reviewed_res)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_10_0.png)
    


    ============================== -> interrupt_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'雪魄凝眸映月光  \n云裳轻裹梦悠长  \n依偎最是温柔处  \n一缕呢喃入锦囊'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'instruction'</span>: <span style="color: #008000; text-decoration-color: #008000">'请审核并修改大模型生成的七言绝句'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'雪魄凝眸映月光  \n云裳轻裹梦悠长  \n依偎最是温柔处  \n一缕呢喃入锦囊'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bfde74a454a5983946d96823adbda745'</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    原始诗句：
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace">雪魄凝眸映月光  
云裳轻裹梦悠长  
依偎最是温柔处  
一缕呢喃入锦囊
</pre>



    ============================== -> reviewed_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'布偶猫'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'雪魄凝眸映月光  \n云裳轻裹梦悠长  \n依偎最是温柔处  \n一缕呢喃入锦囊'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'reviewed_poem'</span>: <span style="color: #008000; text-decoration-color: #008000">'已审核'</span>
<span style="font-weight: bold">}</span>
</pre>



在上述代码中，与审批模式不同，这里是能给对已经生成的回答进行编辑。

#### 工具执行审批模式

在调用工具或执行具有副作用的操作之前，由人类确认是否允许执行。


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langgraph.graph.message import MessagesState
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage, ToolMessage
from langchain.tools import tool
from loguru import logger
from langchain_ollama import ChatOllama
from rich import print as rprint


@tool(parse_docstring=True)
def get_weather(city: str) -> str:
    """
    查询指定城市的当日天气

    Args:
        city: 城市名称
    """
    is_approved = interrupt({
        "action": "get_weather",
        "question": "是否同意查询天气？"
    })

    logger.info("is_approved: {}", is_approved)
    if is_approved:
        return f"{city} 今天天气不错"
    else:
        return "用户拒绝查询天气"

tools_by_name = {"get_weather": get_weather}

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

llm_with_tools = llm.bind_tools([get_weather])

def node_llm(state: MessagesState) -> MessagesState:
    messages = state['messages']
    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }

def node_tool(state: MessagesState) -> MessagesState:
    last_msg = state['messages'][-1]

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

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "tool_test"}}
interrupted_res = graph.invoke({"messages": [HumanMessage("今天北京天气如何？")]}, config=config)
print('=' * 30, '-> interrupt_res <-', '=' * 30)
for msg in interrupted_res['messages']:
    msg.pretty_print()
print('=' * 30, '-> interrupt_info <-', '=' * 30)
rprint(interrupted_res['__interrupt__'])

user_approved = input("是否同意查询天气？(y/n): ").strip().lower() == 'y'
approved_res = graph.invoke(Command(resume=user_approved), config=config)
print('=' * 30, '-> approved_res <-', '=' * 30)
for msg in approved_res['messages']:
    msg.pretty_print()

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_13_0.png)
    


    [32m2026-12-11 17:01:50.270[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_tool[0m:[36m57[0m - [1m工具 get_weather 被调用, 对应的 tool_call: {'name': 'get_weather', 'args': {'city': '北京'}, 'id': '2f6f473d-7dae-4d54-bb82-5fa683121e81', 'type': 'tool_call'}[0m
    

    ============================== -> interrupt_res <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (2f6f473d-7dae-4d54-bb82-5fa683121e81)
     Call ID: 2f6f473d-7dae-4d54-bb82-5fa683121e81
      Args:
        city: 北京
    ============================== -> interrupt_info <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'action'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>, <span style="color: #008000; text-decoration-color: #008000">'question'</span>: <span style="color: #008000; text-decoration-color: #008000">'是否同意查询天气？'</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'17a6fdce72254fd99c22b1498145907f'</span>,
        <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



    [32m2026-12-11 17:02:49.430[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_tool[0m:[36m57[0m - [1m工具 get_weather 被调用, 对应的 tool_call: {'name': 'get_weather', 'args': {'city': '北京'}, 'id': '2f6f473d-7dae-4d54-bb82-5fa683121e81', 'type': 'tool_call'}[0m
    [32m2026-12-11 17:02:49.431[0m | [1mINFO    [0m | [36m__main__[0m:[36mget_weather[0m:[36m26[0m - [1mis_approved: True[0m
    

    ============================== -> approved_res <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (2f6f473d-7dae-4d54-bb82-5fa683121e81)
     Call ID: 2f6f473d-7dae-4d54-bb82-5fa683121e81
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气不错
    ==================================[1m Ai Message [0m==================================
    
    看起来今天北京是个好天气，适合外出活动。如果需要出门，建议做好防晒措施哦！
    

在上述代码中，在工具`get_weather`中断询问是否使用该工具。

#### 单节点串行中断模式

在同一个节点内多次触发中断，上一个中断恢复后才能触发下一个。


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from rich import print as rprint

class OverAllState(TypedDict):
    username: str # 姓名
    age: int # 年龄
    gender: Literal["male", "female"] # 性别

def node_get_info(state: OverAllState) -> OverAllState:
    username = interrupt("请输入您的用户名：")
    age = interrupt("请输入您的年龄：")
    gender = interrupt("请输入您的性别：(male/female)")

    return {
        "username": username,
        "age": age,
        "gender": gender
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_get_info", node_get_info)
builder.add_edge(START, "node_get_info")
builder.add_edge("node_get_info", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

config = {"configurable": {"thread_id": "seq_interrupt_test"}}
username_interrupted_res = graph.invoke({}, config=config)
print('=' * 30, '-> username_interrupted_res <-', '=' * 30)
rprint(username_interrupted_res)

user_name = input("请输入您的用户名：")
age_interrupted_res = graph.invoke(Command(resume=user_name), config=config)
print('=' * 30, '-> age_interrupted_res <-', '=' * 30)
rprint(age_interrupted_res)

user_age = input("请输入您的年龄：")
gender_interrupted_res = graph.invoke(Command(resume=int(user_age)), config=config)
print('=' * 30, '-> gender_interrupted_res <-', '=' * 30)
rprint(gender_interrupted_res)

user_gender = input("请输入您的性别：(male/female): ")
resumed_res = graph.invoke(Command(resume=user_gender), config=config)
print('=' * 30, '-> resumed_res <-', '=' * 30)
rprint(resumed_res)
```

    ============================== -> username_interrupted_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的用户名：'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'5b6bc61fcc8a5f344a953445b05e18f6'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> age_interrupted_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄：'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'49b2c27784524b5e96844c7698e376dc'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> gender_interrupted_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的性别：(male/female)'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8132ce412fc5f248a8e2a6e1b20e22e7'</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



    ============================== -> resumed_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'wsw'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18</span>, <span style="color: #008000; text-decoration-color: #008000">'gender'</span>: <span style="color: #008000; text-decoration-color: #008000">'男'</span><span style="font-weight: bold">}</span>
</pre>



在上述代码中，节点`node_get_info`中进行了多个中断，以获取用户输入的：`username`、`age`、`gender`。


中断恢复时，整个被中断的节点函数都会重新运行。


**注意**：

单个节点中串行地多次调用 `interrupt()` 函数时，检查点存储器会记录历史的 `resume` 信息，`LangGraph` 运行时会读取这些信息，并在 `interrupt()` 函数中维护索引，按照节点内调用 `interrupt()` 函数的顺序，逐个取出历史 `resume` 的值，并将它们作为 `interrupt()` 函数的返回值。

所以，已经被恢复的 `interrupt()` 不会被重复触发。

因此如果要保证历史 `resume` 可以被正确应用，就应保证中断恢复前后的多次 `interrupt()` 相对顺序保持不变。

当历史 `resume` 耗尽后，本次恢复运行时传入的 `resume` 会作为本次中断的返回值，然后节点函数继续运行。

所有中断都触发并恢复后，计算图正常结束。

### 1.1.5 使用规范

#### 不要使用`try/catch`包裹`interrupt()`

中断的触发是通过抛出 `GraphInterrupt` 异常实现的，如果用 `try/catch` 包裹，则底层运行时无法感知断点，不会中断计算图。

**正确用法**

```python
def node_a(state: State):
    # ✅ 正确用法：先打断点，再处理异常
    interrupt("What's your name?")
    try:
        fetch_data()  # 这一步可能失败
    except Exception as e:
        print(e)
    return state
```

**错误用法**

```python
def node_a(state: State):
    # ❌ 错误用法，用 try/catch 包裹 interrupt()，这将会导致 GraphInterrupt 被捕获而无法触发中断
    try:
        interrupt("What's your name?")
        fetch_data()  # 这一步可能失败
    except Exception as e:
        print(e)
    return state
```

#### 不要更改单个节点内`interrupt`的调用顺序

- 中断恢复运行时整个节点函数都会重新运行，而非精确地从断点继续
- 同一节点中存在多个断点时：历史恢复记录被记录在检查点中，并在恢复运行时按顺序加载

一旦中断恢复前后的断点顺序、数量不完全一致，将会导致语义混乱，程序执行结果无法满足预期。


**正确用法**

```python
def node_a(state: State):
    # ✅ 正确用法，断点顺序固定
    name = interrupt("What's your name?")
    age = interrupt("What's your age?")
    city = interrupt("What's your city?")

    return {
        "name": name,
        "age": age,
        "city": city
    }
```

**错误用法**

**1. 可能跳过其中部分断点**

```python
def node_a(state: State):
    # ❌ 错误用法，以状态为条件，可能跳过部分断点
    name = interrupt("What's your name?")

    # 第一次运行到此处时，可能不会触发分支内的断点
    # 恢复时，resume 本应作为 city，但如果分支内断点触发，将被错误地作为 age，导致语义混乱
    if state.get("needs_age"):
        age = interrupt("What's your age?")

    city = interrupt("What's your city?")

    return {"name": name, "city": city}
```

断点以状态为条件，如果中断恢复前后状态发生了变化，断点的顺序和数量可能发生变化，导致语义混乱。

**2. 基于不确定的数据循环，并在其中设置断点**

```python
def node_a(state: State):
    # ❌ 错误用法：基于不确定的数据循环
    # 每次调用时的断点数量可能不同
    results = []
    for item in state.get("dynamic_list", []):  # List might change between runs
        result = interrupt(f"Approve {item}?")
        results.append(result)

    return {"results": results}
```

基于状态中可变的值循环，并在循环中设置断点，如果中断恢复前后状态发生变化，断点数量可能变化，导致语义混乱。

#### 不要在`interrupt()`中传递复杂类型

`LangGraph` 运行时会将 `interrupt()` 函数接收到的参数经过 **`JSON` 序列化** 之后传递给调用者。

如果传递不支持 **`JSON` 序列化** 的复杂类型，如函数，将会抛出异常，如下所示

```json
TypeError: Type is not msgpack serializable: Interrupt
```

**正确用法**

**1. 简单类型**

```python
def node_a(state: State):
    # ✅ 正确用法：传递可以序列化的简单类型数据
    name = interrupt("What's your name?")
    count = interrupt(42)
    approved = interrupt(True)

    return {"name": name, "count": count, "approved": approved}
```

**2. 结构化数据**

```python
def node_a(state: State):
    # ✅ 正确用法：传递仅包含基本数据类型的可序列化字典
    response = interrupt({
        "question": "Enter user details",
        "fields": ["name", "email", "age"],
        "current_values": state.get("user", {})
    })

    return {"user": response}
```

**错误用法**

**1. 函数**

```python
def validate_input(value):
    return len(value) > 0

def node_a(state: State):
    # ❌ 错误用法：传递函数
    # 函数不支持 JSON 序列化
    response = interrupt({
        "question": "What's your name?",
        "validator": validate_input  # 此处会导致失败
    })
    return {"name": response}
```

**2. 类的实例**

```python
class DataProcessor:
    def __init__(self, config):
        self.config = config

def node_a(state: State):
    processor = DataProcessor({"mode": "strict"})

    # ❌ 错误用法：传递类的实例
    # 此处的自定义实例不支持 JSON 序列化
    response = interrupt({
        "question": "Enter data to process",
        "processor": processor  # 这将会导致失败
    })
    return {"result": response}
```

#### 断电之前的副作用操作必须是幂等的

- **副作用操作**：修改了外部环境的操作，如
  - 写数据库
  - 写文件
  - 发送邮件或消息
- **幂等性**：多次执行的结果等价于一次执行。

我们知道，中断恢复时，断点所在的函数会被重复执行，所以，如果断点之前存在不满足幂等性的副作用操作，将会导致多次调用结果不一致。

如：写数据操作不满足幂等性，可能导致写入多条重复记录。

**正确用法**

**1. 在断点之前使用满足幂等性的操作**

```python
def node_a(state: State):
    # ✅ 正确用法：使用幂等的 upsert 操作
    # 多次运行结果一致
    db.upsert_user(
        user_id=state["user_id"],
        status="pending_approval"
    )

    approved = interrupt("Approve this change?")

    return {"approved": approved}
```

**`upsert`** 的语义是：**写入或更新**，如果有相同记录则覆盖更新，否则新增。满足幂等性。

**2. 将副作用操作放在断点之后**

```python
def node_a(state: State):
    # ✅ 正确用法：将副作用操作放在断点之后
    # 确保副作用操作只运行一次
    approved = interrupt("Approve this change?")

    if approved:
        db.create_audit_log(
            user_id=state["user_id"],
            action="approved"
        )

    return {"approved": approved}
```

上述代码将副作用操作置于断点之后，之后中断触发并恢复运行之后，副作用操作才会被执行，后者只会被执行一次。

**3. 将副作用操作和断点置于不同的节点**

```python
def approval_node(state: State):
    # ✅ 正确用法：当前节点只做中断
    approved = interrupt("Approve this change?")

    return {"approved": approved}

def notification_node(state: State):
    # ✅ 正确用法：副作用操作发生在独立的节点中
    # 当前节点独立于中断，所以副作用操作，不会因为中断恢复而重复执行
    if (state.approved):
        send_notification(
            user_id=state["user_id"],
            status="approved"
        )

    return state
```

这种方式更彻底，将中断和副作用操作完全隔离。

**错误用法**

**1. 在断点之前向数据库中新增数据**

```python
def node_a(state: State):
    # ❌ 错误用法：在断点之前向数据库中新增数据
    # 中断恢复会导致数据重复
    audit_id = db.create_audit_log({
        "user_id": state["user_id"],
        "action": "pending_approval",
        "timestamp": datetime.now()
    })

    approved = interrupt("Approve this change?")

    return {"approved": approved, "audit_id": audit_id}
```

**2. 将数据追加到已存在的列表**

```python
def node_a(state: State):
    # ❌ 错误用法：在断点之前向列表追加数据
    # 这将会在中断恢复时导致列表数据重复
    db.append_to_history(state["user_id"], "approval_requested")

    approved = interrupt("Approve this change?")

    return {"approved": approved}
```


### 1.1.6 中断触发和恢复前后的检查点

#### 1.1.6.1 基础`HITL`模式



```python
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint

class OverAllState(TypedDict):
    username: str
    age: int

def node_1(state: OverAllState) -> OverAllState:
    username = interrupt("请输入您的姓名")
    age = interrupt("请输入您的年龄")
    return {
        "username": username,
        "age": age
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_edge(START, "node_1")
builder.add_edge("node_1", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

config = {"configurable": {"thread_id": "123"}}
username_interrupted_res = graph.invoke({}, config=config)
print('=' * 30, '-> username_interrupted_res <-', '=' * 30)
rprint(username_interrupted_res)
username_interrupted_his = list(graph.get_state_history(config=config))
print('=' * 30, '-> username_interrupted_his <-', '=' * 30)
rprint(username_interrupted_his)

age_interrupted_res = graph.invoke(Command(resume="小黄"), config=config)
print('=' * 30, '-> age_interrupted_res <-', '=' * 30)
rprint(age_interrupted_res)
age_interrupted_his = list(graph.get_state_history(config=config))
print('=' * 30, '-> age_interrupted_his <-', '=' * 30)
rprint(age_interrupted_his)

resumed_res = graph.invoke(Command(resume=123), config=config)
print('=' * 30, '-> resumed_res <-', '=' * 30)
rprint(resumed_res)
resumed_his = list(graph.get_state_history(config=config))
print('=' * 30, '-> resumed_his <-', '=' * 30)
rprint(resumed_his)
```

    ============================== -> username_interrupted_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'168a98009cc85f5adda94197a7f7895d'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)]}</span>
</pre>



    ============================== -> username_interrupted_his <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77d0-6b35-8000-5c3bcb95a442'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.088082+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77ce-6428-bfff-708cde69f8b8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bea31728-6a7a-a59a-db57-9235bd9b5fff'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'168a98009cc85f5adda94197a7f7895d'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'168a98009cc85f5adda94197a7f7895d'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77ce-6428-bfff-708cde69f8b8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.087082+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'686d2dad-f24b-70bb-aa91-f0f9e11fcfe1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



    ============================== -> age_interrupted_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8f325f8c5480b8133f0668ac24838af9'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)]}</span>
</pre>



    ============================== -> age_interrupted_his <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77d0-6b35-8000-5c3bcb95a442'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.088082+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77ce-6428-bfff-708cde69f8b8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bea31728-6a7a-a59a-db57-9235bd9b5fff'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8f325f8c5480b8133f0668ac24838af9'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8f325f8c5480b8133f0668ac24838af9'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77ce-6428-bfff-708cde69f8b8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.087082+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'686d2dad-f24b-70bb-aa91-f0f9e11fcfe1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



    ============================== -> resumed_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">123</span><span style="font-weight: bold">}</span>
</pre>



    ============================== -> resumed_his <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">123</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-7818-64eb-8001-d379b99b2f64'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.117412+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77d0-6b35-8000-5c3bcb95a442'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77d0-6b35-8000-5c3bcb95a442'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.088082+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77ce-6428-bfff-708cde69f8b8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'bea31728-6a7a-a59a-db57-9235bd9b5fff'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8f325f8c5480b8133f0668ac24838af9'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'小黄'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">123</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8f325f8c5480b8133f0668ac24838af9'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5431-77ce-6428-bfff-708cde69f8b8'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:13:13.087082+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'686d2dad-f24b-70bb-aa91-f0f9e11fcfe1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



在上述代码中，`node_1`串行两个中断：
1. 第一次中断

    当前工作流只有一个节点，所以只有一个真正执行用户自定义节点的超步，对应的超步编号为 `1`

    中断触发时，检查点存储器中记录的最新检查点超步为 `0`，中断信息只能和这个超步绑定

    中断信息存了两份：

    - `StateSnapshot` 的 `tasks` 属性下记录的 `PregelTask`** 实例的 `interrupts` 字段记录了当前任务触发的中断信息。

    - `StateSnapshot` 的 `interrupts` 属性记录了当前超步发生的所有中断

    当存在多个并行中断时

    - 中断信息被记录在各自所属任务的 `PregelTask` 实例中
    - 同时也会被汇总在 `StateSnapshot` 的 `tasks` 属性中

2. 第一次恢复

    `checkpoint_id`、任务`id`、中断`id` 和历史检查点完全一致，只是 `Interrupt` 实例的 `value` 属性变成了第二次中断的值。
    
    由此可见，恢复运行时检查点的更新确实是覆盖写入，历史中断信息不会被保留。

    并且，中断恢复时传递的 `resume` 在 `graph.get_state_history()` 时也不可见。

3. 第二次恢复

    两个断点全部恢复运行后，编号为 `1` 的超步终于完成，任务实例的 `result` 被更新，状态被更新，最后一个超步的 `values` 是更新后的状态值，计算图运行完成。

#### 1.1.6.2 多个并行中断触发时的检查点




```python
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint

class OverAllState(TypedDict):
    username: str
    age: int

def node_1(state: OverAllState) -> OverAllState:
    username = interrupt("请输入您的姓名")
    return {
        "username": username
    }

def node_2(state: OverAllState) -> OverAllState:
    age = interrupt("请输入您的年龄")
    return {
        "age": age
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge(START, "node_2")
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}
interrupted_res = graph.invoke({}, config=config)
print('=' * 30, '-> interrupt_res <-', '=' * 30)
rprint(interrupted_res)

rprint(list(graph.get_state_history(config=config)))


resume_map = {}
for i in interrupted_res['__interrupt__']:
    user_input = input(f"{i.value}:")
    if "年龄" in i.value:
        resume_map[i.id] = int(user_input)
    else:
        resume_map[i.id] = user_input

resumed_res = graph.invoke(Command(resume=resume_map),config=config)
rprint(resumed_res)

rprint(list(graph.get_state_history(config=config)))
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_23_0.png)
    


    ============================== -> interrupt_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c6cac325a2a6043ce478df20928a3da1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'559cfb46815d066609d13148c8e435ed'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3445-65c0-8000-665efb57a242'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T16:06:56.285228+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3442-6e95-bfff-6c5e3a60e688'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c3260f79-432f-5e09-12e6-3c8d438aa257'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c6cac325a2a6043ce478df20928a3da1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'2991d0db-430d-77d0-55ad-06fd0623a98c'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'559cfb46815d066609d13148c8e435ed'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c6cac325a2a6043ce478df20928a3da1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'559cfb46815d066609d13148c8e435ed'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3442-6e95-bfff-6c5e3a60e688'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T16:06:56.284226+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'a476885b-ee2b-87b8-9788-4ff2a299e932'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'wsw'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18</span><span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'wsw'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18</span><span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-7068-690e-8001-337169bada40'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T16:07:02.591105+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3445-65c0-8000-665efb57a242'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">()</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3445-65c0-8000-665efb57a242'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T16:06:56.285228+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3442-6e95-bfff-6c5e3a60e688'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c3260f79-432f-5e09-12e6-3c8d438aa257'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c6cac325a2a6043ce478df20928a3da1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'username'</span>: <span style="color: #008000; text-decoration-color: #008000">'wsw'</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'2991d0db-430d-77d0-55ad-06fd0623a98c'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'559cfb46815d066609d13148c8e435ed'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c6cac325a2a6043ce478df20928a3da1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的年龄'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'559cfb46815d066609d13148c8e435ed'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f57ce-3442-6e95-bfff-6c5e3a60e688'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T16:06:56.284226+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'a476885b-ee2b-87b8-9788-4ff2a299e932'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



在上述代码中，节点`node_1`和`node_2`中各有一个中断，两个节点在同一个超步中并行触发，因此中断信息被放在列表中返回。

从历史检查点中可知，编号为 `1` 的超步执行时中断触发，此时检查点后端中存储的最新的超步编号为 `0`，因此中断信息记录在超步 `0` 的 `StateSnapshot` 实例中。

- 快照实例的 `interrupts` 属性记录了并行触发的两个中断的信息。

#### 1.1.6.3 同一个超步部分任务触发中断时的检查点


```python
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import InMemorySaver
from rich import print as rprint

class OverAllState(TypedDict):
    username: str
    age: int

def node_1(state: OverAllState) -> OverAllState:
    username = interrupt("请输入您的姓名")
    return {
        "username": username
    }

def node_2(state: OverAllState) -> OverAllState:
    age = 12
    return {
        "age": age
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_edge(START, "node_1")
builder.add_edge(START, "node_2")
builder.add_edge("node_1", END)
builder.add_edge("node_2", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}
interrupted_res = graph.invoke({}, config=config)
print('=' * 30, '-> interrupt_res <-', '=' * 30)
rprint(interrupted_res)

rprint(list(graph.get_state_history(config=config)))
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_26_0.png)
    


    ============================== -> interrupt_res <- ==============================
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">12</span>,
    <span style="color: #008000; text-decoration-color: #008000">'__interrupt__'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'87ddd55d472e58365fb311b66f81aac1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">[</span>
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'node_1'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5436-1994-69d1-8000-568f70370ac5'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'loop'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">0</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:15:17.424584+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5436-1992-62b8-bfff-e8292667fb2c'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6004a84a-39d1-fd1d-5ccb-3b255b5f36c2'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_1'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_1'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
                    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'87ddd55d472e58365fb311b66f81aac1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
                <span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
            <span style="font-weight: bold">)</span>,
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6632109d-53f8-46a4-1ab0-94a943c084e8'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'node_2'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'node_2'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">12</span><span style="font-weight: bold">}</span>
            <span style="font-weight: bold">)</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Interrupt</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="color: #008000; text-decoration-color: #008000">'请输入您的姓名'</span>, <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'87ddd55d472e58365fb311b66f81aac1'</span>, <span style="color: #808000; text-decoration-color: #808000">response_schema</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">)</span>,
    <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">StateSnapshot</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">values</span>=<span style="font-weight: bold">{}</span>,
        <span style="color: #808000; text-decoration-color: #808000">next</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,<span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">config</span>=<span style="font-weight: bold">{</span>
            <span style="color: #008000; text-decoration-color: #008000">'configurable'</span>: <span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'thread_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'123'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_ns'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span>,
                <span style="color: #008000; text-decoration-color: #008000">'checkpoint_id'</span>: <span style="color: #008000; text-decoration-color: #008000">'1f1f5436-1992-62b8-bfff-e8292667fb2c'</span>
            <span style="font-weight: bold">}</span>
        <span style="font-weight: bold">}</span>,
        <span style="color: #808000; text-decoration-color: #808000">metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'source'</span>: <span style="color: #008000; text-decoration-color: #008000">'input'</span>, <span style="color: #008000; text-decoration-color: #008000">'step'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">-1</span>, <span style="color: #008000; text-decoration-color: #008000">'parents'</span>: <span style="font-weight: bold">{}}</span>,
        <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-11T09:15:17.423583+00:00'</span>,
        <span style="color: #808000; text-decoration-color: #808000">parent_config</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
        <span style="color: #808000; text-decoration-color: #808000">tasks</span>=<span style="font-weight: bold">(</span>
            <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">PregelTask</span><span style="font-weight: bold">(</span>
                <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'eb6752e6-44e1-e7d3-3052-b47311e6fcaa'</span>,
                <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'__start__'</span>,
                <span style="color: #808000; text-decoration-color: #808000">path</span>=<span style="font-weight: bold">(</span><span style="color: #008000; text-decoration-color: #008000">'__pregel_pull'</span>, <span style="color: #008000; text-decoration-color: #008000">'__start__'</span><span style="font-weight: bold">)</span>,
                <span style="color: #808000; text-decoration-color: #808000">error</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>,
                <span style="color: #808000; text-decoration-color: #808000">state</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #808000; text-decoration-color: #808000">result</span>=<span style="font-weight: bold">{}</span>
            <span style="font-weight: bold">)</span>,
        <span style="font-weight: bold">)</span>,
        <span style="color: #808000; text-decoration-color: #808000">interrupts</span>=<span style="font-weight: bold">()</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">]</span>
</pre>



在上述代码中，节点`node_1`与`node_2`并行执行，但只有`node_1`中存在中断，同一个超步中：

- 发生中断的任务，其中断信息被记录在任务实例和快照的 `interrupts` 字段中
- 未触发中断的任务正常结束，其结果被记录在任务实例的 `result` 字段中

底层负责执行节点逻辑的是超步的第二阶段，如果存在多个并行任务，则会将任务提交到线程池，在独立的线程中运行，负责执行第二阶段的 `PregelRunner` 实例会收集提交后的 `future` 对象，并等待所有任务完成。

当中断触发时，对应的线程会抛出 `GraphInterrupt`，对应的 `future` 对象会收集异常。

`PregelRunner` 实例在 `future` 对应的任务完成后，收集中断信息或任务执行结果，写入检查点存储器。

所以一个超步中某个任务触发中断，不会导致其它并行任务的终止，正常运行的任务结果、中断任务的中断信息都被记录在检查点后端。

## 1.2 静态断点

它是在状态图编译或调用时设置的，不会在运行时动态触发，不属于业务逻辑，所以称为 **静态** 断点。

动态断点提供了接收人类反馈的接口，而静态断点只是暂停计算图的运行，不能向调用者传递信息，也不能接收调用者的反馈。

### 1.2.1 用法说明

1. 静态断点也需要基于检查点恢复，所以必须配置检查点，启用可恢复运行机制。

2. 计算图会在 `interrupt_before` 指定的节点执行之前产生中断，暂停计算

3. 计算图会在 `interrupt_after` 指定的节点执行之后产生中断，暂停计算

4. 计算图运行到断点位置会中断，和动态断点不同的是，它会在超步边界而非内部中断。

   断点前的超步：三个阶段全部完成；断点后的超步：三个阶段都没有开始。

5. 静态断点不会返回任何中断信息，只会将当前最新的状态返回。

   因此，我们可以用静态断点查看每个超步边界的中间状态。

6. 传入相同的配置并将 `None` 作为输入，再次调用计算图，会从断点位置继续运行。

7. 支持在两个阶段设置静态断点

   - 状态图编译时

     ```python
     graph = builder.compile(
         checkpointer=checkpointer,
         interrupt_before=["node_1", "node_2"],
         interrupt_after=["node_1", "node_2"]
     )
     ```

   - 计算图调用时

     ```python
     first_res = graph.invoke(
         {},
         config=config,
         interrupt_before=["node_1", "node_2"],
         interrupt_after=["node_1", "node_2"]
     )
     ```

   断点都是在运行时生效，计算图调用时设置的断点优先级更高。

   如果调用时传入的断点列表不为空，则会覆盖编译时配置。


### 1.2.2 底层原理
1. 编译时设置的静态断点保存在编译图的 `interrupt_before_nodes` 和 `interrupt_after_nodes` 中。

   运行时采用调用参数优先、编译配置兜底的规则。

   调用时传入非空节点列表会完全覆盖编译配置，而 `None` 或空列表会回退到编译配置。

2. `interrupt_before` 在超步的第一阶段：当前超步的任务列表计算完成后、节点任务开始执行前进行检查。

   - 如果检查点中的状态和上一次静态断点或图的初始状态相比，产生了变化
   - 并且当前超步的任务列表和 `interrupt_before` 列表存在交集

   则抛出 `GraphInterrupt`。

3. `interrupt_after` 在超步的第三阶段：当前超步的任务全部执行完成、写入应用到通道并创建检查点之后进行检查。

   - 如果检查点中的状态和上一次静态断点或图的初始状态相比，产生了变化
   - 并且当前超步的任务列表和 `interrupt_after` 列表存在交集

   则抛出 `GraphInterrupt`。

4. 如果存在这样的拓扑图

   ```
   node_1 -> node_2
   ```

   那么在 **`node_1` 之后** 和 **`node_2` 之前** 设置断点只会中断一次。

   因为二者对应同一个超步边界，如果同时配置：

   - `node_1` 的 `after` 先触发；

   - 恢复运行时检查点中记录的上次断点可见状态会被更新，和最新状态保持一致

   - 而产生中断之前已经保存了检查点，恢复运行时会从 `node_2` 的超步开始
   - `node_2` 的超步第一阶段，检查点和上次静态断点相比，没有变化，所以不会中断
   - 因此，**`node_1` 之后** 和 **`node_2` 之前** 设置断点只会中断一次

### 1.2.3 使用

#### 1.2.3.1 编译时设置断点

##### 顺序结构设置断点


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from loguru import logger

class OverAllState(TypedDict):
    final_res: str

def node_1(state: OverAllState) -> OverAllState:
    logger.info("node_1 被执行")
    return {
        "final_res": "node_1 运行的中间结果"
    }

def node_2(state: OverAllState) -> OverAllState:
    logger.info("node_2 被执行")
    return {
        "final_res": "node_2 运行的中间结果"
    }

def node_3(state: OverAllState) -> OverAllState:
    logger.info("node_3 被执行")
    return {
        "final_res": "node_3 运行的中间结果"
    }


builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)

builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", "node_3")
builder.add_edge("node_3", END)

checkpointer = InMemorySaver()
graph = builder.compile(
    checkpointer=checkpointer,
    interrupt_before=["node_1", "node_2"],
    interrupt_after=["node_1", "node_2"]
)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}

logger.info("{}-> 第一次执行 <-{}", "=" * 10, "=" * 10)
first_res = graph.invoke({}, config=config)
logger.info("第一次执行结果：{}", first_res)

logger.info("{}-> 第二次执行 <-{}", "=" * 10, "=" * 10)
second_res = graph.invoke(None, config=config)
logger.info("第二次执行结果：{}", second_res)

logger.info("{}-> 第三次执行 <-{}", "=" * 10, "=" * 10)
third_res = graph.invoke(None, config=config)
logger.info("第三次执行结果：{}", third_res)

logger.info("{}-> 第四次执行 <-{}", "=" * 10, "=" * 10)
final_res = graph.invoke(None, config=config)
logger.info("第四次执行结果：{}", final_res)

logger.info("{}-> 完毕 <-{}", "=" * 10, "=" * 10)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_29_0.png)
    


    [32m2026-12-11 17:15:34.326[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m51[0m - [1m==========-> 第一次执行 <-==========[0m
    [32m2026-12-11 17:15:34.329[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m53[0m - [1m第一次执行结果：None[0m
    [32m2026-12-11 17:15:34.330[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m55[0m - [1m==========-> 第二次执行 <-==========[0m
    [32m2026-12-11 17:15:34.331[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m11[0m - [1mnode_1 被执行[0m
    [32m2026-12-11 17:15:34.333[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m57[0m - [1m第二次执行结果：{'final_res': 'node_1 运行的中间结果'}[0m
    [32m2026-12-11 17:15:34.333[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m59[0m - [1m==========-> 第三次执行 <-==========[0m
    [32m2026-12-11 17:15:34.334[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_2[0m:[36m17[0m - [1mnode_2 被执行[0m
    [32m2026-12-11 17:15:34.335[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m61[0m - [1m第三次执行结果：{'final_res': 'node_2 运行的中间结果'}[0m
    [32m2026-12-11 17:15:34.336[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m63[0m - [1m==========-> 第四次执行 <-==========[0m
    [32m2026-12-11 17:15:34.336[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_3[0m:[36m23[0m - [1mnode_3 被执行[0m
    [32m2026-12-11 17:15:34.338[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m65[0m - [1m第四次执行结果：{'final_res': 'node_3 运行的中间结果'}[0m
    [32m2026-12-11 17:15:34.338[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m67[0m - [1m==========-> 完毕 <-==========[0m
    

在上述代码中，设置了多个断点`interrupt_before=["node_1", "node_2"],interrupt_after=["node_1", "node_2"]`，这表示在节点`node_1`和`node_2`的之前和之后都设置了断点。

##### 存在并行节点时设置断点


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from loguru import logger

class OverAllState(TypedDict):
    final_res: str

def node_1(state: OverAllState) -> OverAllState:
    logger.info("node_1 被执行")
    return {
        "final_res": "node_1 运行的中间结果"
    }

def node_2(state: OverAllState) -> OverAllState:
    logger.info("node_2 被执行")
    return {
        "final_res": "node_2 运行的中间结果"
    }

def node_3(state: OverAllState) -> OverAllState:
    logger.info("node_3 被执行")
    return {
        "final_res": "node_3 运行的中间结果"
    }

def node_4(state: OverAllState) -> OverAllState:
    logger.info("node_4 被执行")
    return {}

def node_5(state: OverAllState) -> OverAllState:
    logger.info("node_5 被执行")
    return {}

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)
builder.add_node("node_4", node_4)
builder.add_node("node_5", node_5)

builder.add_edge(START, "node_1")
builder.add_edge(START, "node_4")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_4", "node_5")
builder.add_edge(["node_2", "node_5"], "node_3")
builder.add_edge("node_3", END)

checkpointer = InMemorySaver()
graph = builder.compile(
    checkpointer=checkpointer,
    interrupt_before=["node_1", "node_2"],
    interrupt_after=["node_1", "node_2"]
)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}

logger.info("{}-> 第一次执行 <-{}", "=" * 10, "=" * 10)
first_res = graph.invoke({}, config=config)
logger.info("第一次执行结果：{}", first_res)

logger.info("{}-> 第二次执行 <-{}", "=" * 10, "=" * 10)
second_res = graph.invoke(None, config=config)
logger.info("第二次执行结果：{}", second_res)

logger.info("{}-> 第三次执行 <-{}", "=" * 10, "=" * 10)
third_res = graph.invoke(None, config=config)
logger.info("第三次执行结果：{}", third_res)

logger.info("{}-> 第四次执行 <-{}", "=" * 10, "=" * 10)
final_res = graph.invoke(None, config=config)
logger.info("第四次执行结果：{}", final_res)

logger.info("{}-> 完毕 <-{}", "=" * 10, "=" * 10)
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_32_0.png)
    


    [32m2026-12-11 17:15:50.587[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m62[0m - [1m==========-> 第一次执行 <-==========[0m
    [32m2026-12-11 17:15:50.590[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m64[0m - [1m第一次执行结果：None[0m
    [32m2026-12-11 17:15:50.591[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m66[0m - [1m==========-> 第二次执行 <-==========[0m
    [32m2026-12-11 17:15:50.593[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m11[0m - [1mnode_1 被执行[0m
    [32m2026-12-11 17:15:50.595[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_4[0m:[36m29[0m - [1mnode_4 被执行[0m
    [32m2026-12-11 17:15:50.600[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m68[0m - [1m第二次执行结果：{'final_res': 'node_1 运行的中间结果'}[0m
    [32m2026-12-11 17:15:50.600[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m70[0m - [1m==========-> 第三次执行 <-==========[0m
    [32m2026-12-11 17:15:50.602[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_2[0m:[36m17[0m - [1mnode_2 被执行[0m
    [32m2026-12-11 17:15:50.605[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_5[0m:[36m33[0m - [1mnode_5 被执行[0m
    [32m2026-12-11 17:15:50.611[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m72[0m - [1m第三次执行结果：{'final_res': 'node_2 运行的中间结果'}[0m
    [32m2026-12-11 17:15:50.611[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m74[0m - [1m==========-> 第四次执行 <-==========[0m
    [32m2026-12-11 17:15:50.613[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_3[0m:[36m23[0m - [1mnode_3 被执行[0m
    [32m2026-12-11 17:15:50.615[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m76[0m - [1m第四次执行结果：{'final_res': 'node_3 运行的中间结果'}[0m
    [32m2026-12-11 17:15:50.616[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m78[0m - [1m==========-> 完毕 <-==========[0m
    

在上述代码中，设置了多个断点`interrupt_before=["node_1", "node_2"],interrupt_after=["node_1", "node_2"]`，这表示在节点`node_1`和`node_2`的之前和之后都设置了断点。

其中，`node_1`与`node_4`属于一个超步，`node_2`与`node_5`属于一个超步。

但只在`node_1`与`node_2`前后设置了断电，但它们的并行节点也被中断了。

#### 1.2.4.2 调用时设置断点

调用时的断点配置只对本次调用生效。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from loguru import logger

class OverAllState(TypedDict):
    final_res: str

def node_1(state: OverAllState) -> OverAllState:
    logger.info("node_1 被执行")
    return {
        "final_res": "node_1 运行的中间结果"
    }

def node_2(state: OverAllState) -> OverAllState:
    logger.info("node_2 被执行")
    return {
        "final_res": "node_2 运行的中间结果"
    }

def node_3(state: OverAllState) -> OverAllState:
    logger.info("node_3 被执行")
    return {
        "final_res": "node_3 运行的中间结果"
    }


builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_1", node_1)
builder.add_node("node_2", node_2)
builder.add_node("node_3", node_3)

builder.add_edge(START, "node_1")
builder.add_edge("node_1", "node_2")
builder.add_edge("node_2", "node_3")
builder.add_edge("node_3", END)

checkpointer = InMemorySaver()
graph = builder.compile(
    checkpointer=checkpointer
)

from IPython.display import display
display(graph)

config = {"configurable": {"thread_id": "123"}}

logger.info("{}-> 第一次执行 <-{}", "=" * 10, "=" * 10)
first_res = graph.invoke(
    {},
    config=config,
    interrupt_before=["node_1", "node_2"],
    interrupt_after=["node_1", "node_2"]
)
logger.info("第一次执行结果：{}", first_res)

logger.info("{}-> 第二次执行 <-{}", "=" * 10, "=" * 10)
second_res = graph.invoke(
    None,
    config=config,
    interrupt_before=["node_1", "node_2"],
    interrupt_after=["node_1", "node_2"]
)
logger.info("第二次执行结果：{}", second_res)

logger.info("{}-> 第三次执行 <-{}", "=" * 10, "=" * 10)
third_res = graph.invoke(
    None,
    config=config,
    interrupt_before=["node_1", "node_2"],
    interrupt_after=["node_1", "node_2"]
)
logger.info("第三次执行结果：{}", third_res)

logger.info("{}-> 第四次执行 <-{}", "=" * 10, "=" * 10)
final_res = graph.invoke(
    None,
    config=config,
    interrupt_before=["node_1", "node_2"],
    interrupt_after=["node_1", "node_2"]
)
logger.info("第四次执行结果：{}", final_res)

logger.info("{}-> 完毕 <-{}", "=" * 10, "=" * 10)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E4%B8%AD%E6%96%AD_35_0.png)
    


    [32m2026-12-11 17:15:58.475[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m49[0m - [1m==========-> 第一次执行 <-==========[0m
    [32m2026-12-11 17:15:58.478[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m56[0m - [1m第一次执行结果：None[0m
    [32m2026-12-11 17:15:58.479[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m58[0m - [1m==========-> 第二次执行 <-==========[0m
    [32m2026-12-11 17:15:58.480[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_1[0m:[36m11[0m - [1mnode_1 被执行[0m
    [32m2026-12-11 17:15:58.482[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m65[0m - [1m第二次执行结果：{'final_res': 'node_1 运行的中间结果'}[0m
    [32m2026-12-11 17:15:58.483[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m67[0m - [1m==========-> 第三次执行 <-==========[0m
    [32m2026-12-11 17:15:58.484[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_2[0m:[36m17[0m - [1mnode_2 被执行[0m
    [32m2026-12-11 17:15:58.485[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m74[0m - [1m第三次执行结果：{'final_res': 'node_2 运行的中间结果'}[0m
    [32m2026-12-11 17:15:58.486[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m76[0m - [1m==========-> 第四次执行 <-==========[0m
    [32m2026-12-11 17:15:58.486[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_3[0m:[36m23[0m - [1mnode_3 被执行[0m
    [32m2026-12-11 17:15:58.488[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m83[0m - [1m第四次执行结果：{'final_res': 'node_3 运行的中间结果'}[0m
    [32m2026-12-11 17:15:58.488[0m | [1mINFO    [0m | [36m__main__[0m:[36m<module>[0m:[36m85[0m - [1m==========-> 完毕 <-==========[0m
    
