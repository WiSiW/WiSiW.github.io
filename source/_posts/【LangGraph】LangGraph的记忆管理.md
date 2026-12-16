---
title: 【LangGraph】LangGraph的记忆管理
date: 2026-12-01 11:44:05
tags:
  - LangGraph
  - 记忆管理
---

# 【LangGraph】LangGraph的记忆管理

`Agent`有三种记忆：

- 短期记忆：通过运行时状态 `State` 访问，并由检查点存储器 `Checkpointer` 保存，它按照 `thread_id` 组织，可以实现线程内的记忆共享。

- 长期记忆：通过长期记忆存储器 `Store` 访问和存储。数据通常按照元组类型的命名空间组织，以键值对的形式存储，提供跨会话的记忆共享。

  - 可以按照命名空间+可选的过滤条件精确检索

  - 也可以通过语义模糊匹配。

- 运行时上下文：通过上下文对象 `Context` 访问，只对本次调用生效，不会被持久化。

  它更适合传递本次运行所需的外部依赖或调用参数，如用户名、模型配置、数据库连接、权限信息等。


`Agent` 底层就是一个简易的 `ReAct` 架构的 `LangGraph` 状态图，所以 `Agent` 的记忆机制本质上就是 `LangGraph` 状态图的记忆机制。

生产环境建议用基于持久化数据库的记忆存储器，如 `PostgresSaver` 和 `PostgresStore`。

## 1.1 短期记忆

只要编译图时启用了 `Checkpointer`，并且调用图时复用同一个 `thread_id`，`LangGraph` 就可以在多次调用之间共享同一会话线程下的状态。

## 1.2 长期记忆

长期记忆存储器在编译图时通过 `store` 参数传递，图节点中可以通过 `Runtime` 对象访问。

本节会在一个案例中同时用到短期记忆和长期记忆，两者均使用 `PostgreSQL` 作为持久化后端——短期记忆通过 `PostgresSaver`，长期记忆通过 `PostgresStore`，数据不会随进程退出而丢失。 




```python
from typing import Final, Tuple
from langgraph.store.postgres import PostgresStore
from rich import print as rprint

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
with PostgresStore.from_conn_string(DB_URL) as store:
    # setup() 创建长期记忆所需的表结构，幂等操作
    store.setup()

    # 命名空间 - 层级结构：("users", "用户名")
    # Final 的作用是告诉静态类型检查器，该变量不应该被重新赋值，但 python 运行时不会阻止重新赋值
    USERS_NS: Final[Tuple[str]] = ("users", )
    PREFERENCES_KEY: Final[str] = "preferences"

    # 三层: (领域, 用户实体)
    # 每个 key 存储该用户的不同类型数据
    namespace1 = (*USERS_NS, "Alice")
    value1 = {
        "course": "计算机组成原理",
        "sports": "跑步",
        "food": "紫光园奶皮子酸奶"
    }

    namespace2 = (*USERS_NS, "Bob")
    value2 = {
        "course": "数字电路与模拟电路",
        "sports": "跑步",
        "food": "奶皮子糖葫芦"
    }

    namespace3 = (*USERS_NS, "Black")
    value3 = {
        "course": "数字电路与模拟电路",
        "sports": "羽毛球",
        "food": "紫光园奶皮子酸奶"
    }

    store.put(namespace1, PREFERENCES_KEY, value1)
    store.put(namespace2, PREFERENCES_KEY, value2)
    store.put(namespace3, PREFERENCES_KEY, value3)

    for item in store.search(USERS_NS):
        rprint(item)

```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Item</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">namespace</span>=<span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'users'</span>, <span style="color: #008000; text-decoration-color: #008000">'Black'</span><span style="font-weight: bold">]</span>, <span style="color: #808000; text-decoration-color: #808000">key</span>=<span style="color: #008000; text-decoration-color: #008000">'preferences'</span>, <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'food'</span>: <span style="color: #008000; text-decoration-color: #008000">'紫光园奶皮子酸奶'</span>, <span style="color: #008000; text-decoration-color: #008000">'course'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'数字电路与模拟电路'</span>, <span style="color: #008000; text-decoration-color: #008000">'sports'</span>: <span style="color: #008000; text-decoration-color: #008000">'羽毛球'</span><span style="font-weight: bold">}</span>, <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-10T11:57:54.306952+08:00'</span>, 
<span style="color: #808000; text-decoration-color: #808000">updated_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-10T11:57:54.306952+08:00'</span>, <span style="color: #808000; text-decoration-color: #808000">score</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Item</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">namespace</span>=<span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'users'</span>, <span style="color: #008000; text-decoration-color: #008000">'Bob'</span><span style="font-weight: bold">]</span>, <span style="color: #808000; text-decoration-color: #808000">key</span>=<span style="color: #008000; text-decoration-color: #008000">'preferences'</span>, <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'food'</span>: <span style="color: #008000; text-decoration-color: #008000">'奶皮子糖葫芦'</span>, <span style="color: #008000; text-decoration-color: #008000">'course'</span>: <span style="color: #008000; text-decoration-color: #008000">'数字电路与模拟电路'</span>, 
<span style="color: #008000; text-decoration-color: #008000">'sports'</span>: <span style="color: #008000; text-decoration-color: #008000">'跑步'</span><span style="font-weight: bold">}</span>, <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-10T11:57:54.259354+08:00'</span>, <span style="color: #808000; text-decoration-color: #808000">updated_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-10T11:57:54.259354+08:00'</span>, 
<span style="color: #808000; text-decoration-color: #808000">score</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="color: #800080; text-decoration-color: #800080; font-weight: bold">Item</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">namespace</span>=<span style="font-weight: bold">[</span><span style="color: #008000; text-decoration-color: #008000">'users'</span>, <span style="color: #008000; text-decoration-color: #008000">'Alice'</span><span style="font-weight: bold">]</span>, <span style="color: #808000; text-decoration-color: #808000">key</span>=<span style="color: #008000; text-decoration-color: #008000">'preferences'</span>, <span style="color: #808000; text-decoration-color: #808000">value</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'food'</span>: <span style="color: #008000; text-decoration-color: #008000">'紫光园奶皮子酸奶'</span>, <span style="color: #008000; text-decoration-color: #008000">'course'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'计算机组成原理'</span>, <span style="color: #008000; text-decoration-color: #008000">'sports'</span>: <span style="color: #008000; text-decoration-color: #008000">'跑步'</span><span style="font-weight: bold">}</span>, <span style="color: #808000; text-decoration-color: #808000">created_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-10T11:57:54.199784+08:00'</span>, 
<span style="color: #808000; text-decoration-color: #808000">updated_at</span>=<span style="color: #008000; text-decoration-color: #008000">'2026-12-10T11:57:54.199784+08:00'</span>, <span style="color: #808000; text-decoration-color: #808000">score</span>=<span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span><span style="font-weight: bold">)</span>
</pre>



在上述代码中，使用 `USERS_NS` 作为顶层命名空间，`store.search(USERS_NS)` 会查询所有以 `("users",)` 开头的记忆数据，返回的每条数据都是一个 `Item` 实例。

**注意**：

1. `namespace` 使用元组是硬性约束，天然表达层级结构。本例使用两层命名空间 `("users", "Alice")`，清晰区分了**领域（`users`）**和**实体（用户名）**，而具体存储什么类型的数据则由 `key` 参数表达（如 `"preferences"`）。

2. `(*USERS_NS, "Alice")` 的写法表示对已有元组进行解包，再拼接新的命名空间片段。

3. `PostgresStore` 将长期记忆持久化到 `PostgreSQL` 中，程序重启后数据不会丢失，适合生产环境。

4. 如果希望支持语义检索，需要在 `Store` 中配置索引和 `embedding` 函数。未配置索引时，`search()` 只能按照命名空间和过滤条件检索。

### 1.2.1 访问长期记忆
通过节点函数中的 `runtime.store` 访问。


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore
from langgraph.graph.message import MessagesState
from langgraph.runtime import Runtime
from langchain.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_ollama import ChatOllama

from loguru import logger

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class OverAllState(MessagesState):
    username: str
    user_input: str
    output: str
    preferences: dict[str, str] # 用户偏好

def node_check_preferences(state: OverAllState, runtime: Runtime) -> OverAllState:
    # 从短期记忆中获取用户名
    username = state["username"]
    # 获取长期记忆存储器 store
    store = runtime.store

    # 根据用户信息拼接命名空间，查询用户偏好
    namespace = (*USERS_NS, username)
    key = PREFERENCES_KEY
    item = store.get(namespace, key)

    if not item:
        logger.warning("长期记忆中没有 {} 的偏好数据", username)
        return {}

    logger.info("长期记忆中保存的用户偏好: {}", item.value)
    return {
        "preferences": item.value
    }

# 路由函数，如果状态中没有用户偏好，则从长期记忆中查询，否则直接执行模型节点
def router(state: OverAllState) -> Literal["node_check_preferences", "node_llm"]:
    if not state.get("preferences"):
        logger.info("需要从长期记忆中查询用户偏好")
        return "node_check_preferences"
    logger.info("用户偏好已存在，不必查询")
    return "node_llm"

def node_llm(state: OverAllState) -> OverAllState:
    # 长期记忆中未必有用户偏好
    preferences = state.get("preferences", {})
    user_input = state["user_input"]
    human_prompt = (f"这是用户的偏好: \n{preferences}\n"
              f"这是用户的需求: \n{user_input}\n")
    system_prompt = "请根据用户偏好解决用户需求"

    # 获取历史消息列表，如果历史为空则初始化系统提示词
    messages: list[SystemMessage | HumanMessage | AIMessage | ToolMessage] = [
        SystemMessage(content=system_prompt)
    ] if not state.get("messages", []) else state["messages"]

    res = llm.invoke(messages + [HumanMessage(content=human_prompt)])
    output = res.content

    return {
        "messages": messages + [HumanMessage(content=human_prompt), res],
        "output": output
    }

builder = StateGraph(state_schema=OverAllState)
builder.add_node("node_check_preferences", node_check_preferences)
builder.add_node("node_llm", node_llm)
builder.add_conditional_edges(START, router, path_map=["node_check_preferences", "node_llm"])
builder.add_edge("node_check_preferences", "node_llm")
builder.add_edge("node_llm", END)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URL = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"
# 编译时传递短期记忆和长期记忆存储器（均使用 PostgreSQL）
with PostgresSaver.from_conn_string(DB_URL) as checkpointer, PostgresStore.from_conn_string(DB_URL) as store:
    checkpointer.setup()
    graph = builder.compile(checkpointer=checkpointer, store=store)
    from IPython.display import display
    display(graph)

    config = {"configurable": {"thread_id": "345"}}
    res = graph.invoke({"username": "Alice", "user_input": "我有点无聊，和我聊聊天吧"}, config=config)

    print('=' * 30, '->  <-', '=' * 30)
    print(res)

    # 第二次调用：复用同一个 thread_id，观察短期记忆缓存效果
    new_res = graph.invoke({"user_input": "推荐一下酸奶"}, config=config)
    new_messages = new_res.pop("messages")
    print('=' * 30, '->  <-', '=' * 30)
    print(new_res)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E8%AE%B0%E5%BF%86%E7%AE%A1%E7%90%86_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E8%AE%B0%E5%BF%86%E7%AE%A1%E7%90%86_4_0.png)
    


    [32m2026-12-10 12:10:04.267[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m50[0m - [1m需要从长期记忆中查询用户偏好[0m
    [32m2026-12-10 12:10:04.283[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_check_preferences[0m:[36m42[0m - [1m长期记忆中保存的用户偏好: {'food': '紫光园奶皮子酸奶', 'course': '计算机组成原理', 'sports': '跑步'}[0m
    [32m2026-12-10 12:10:50.273[0m | [1mINFO    [0m | [36m__main__[0m:[36mrouter[0m:[36m52[0m - [1m用户偏好已存在，不必查询[0m
    

    ============================== ->  <- ==============================
    {'messages': [SystemMessage(content='请根据用户偏好解决用户需求', additional_kwargs={}, response_metadata={}, id='d81c8137-b13b-466b-a16b-c32c43084276'), HumanMessage(content="这是用户的偏好: \n{'food': '紫光园奶皮子酸奶', 'course': '计算机组成原理', 'sports': '跑步'}\n这是用户的需求: \n我有点无聊，和我聊聊天吧\n", additional_kwargs={}, response_metadata={}, id='3fac23b4-e383-494f-b5aa-4547eb279ea9'), AIMessage(content='最近天气不错，适合出去跑跑步，你平时都跑多远啊？我最近在学计算机组成原理，感觉处理器和内存的关系特别有意思，你要是对硬件感兴趣的话，我们可以聊聊。对了，你喝紫光园奶皮子酸奶的时候，有没有发现它和普通酸奶的区别？我总觉得它奶香更浓郁一些。', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-12-10T04:10:50.1653943Z', 'done': True, 'done_reason': 'stop', 'total_duration': 45865817500, 'load_duration': 280302900, 'prompt_eval_count': 68, 'prompt_eval_duration': 908135000, 'eval_count': 288, 'eval_duration': 44662133000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a25e24-de81-7950-9171-63813c18f928-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 68, 'output_tokens': 288, 'total_tokens': 356})], 'username': 'Alice', 'user_input': '我有点无聊，和我聊聊天吧', 'output': '最近天气不错，适合出去跑跑步，你平时都跑多远啊？我最近在学计算机组成原理，感觉处理器和内存的关系特别有意思，你要是对硬件感兴趣的话，我们可以聊聊。对了，你喝紫光园奶皮子酸奶的时候，有没有发现它和普通酸奶的区别？我总觉得它奶香更浓郁一些。', 'preferences': {'food': '紫光园奶皮子酸奶', 'course': '计算机组成原理', 'sports': '跑步'}}
    ============================== ->  <- ==============================
    {'username': 'Alice', 'user_input': '推荐一下酸奶', 'output': '你平时喝紫光园奶皮子酸奶的时候，有没有发现它和普通酸奶的区别？我总觉得它奶香更浓郁一些。最近我在学计算机组成原理，感觉处理器和内存的关系特别有意思，你要是对硬件感兴趣的话，我们可以聊聊。对了，跑步后喝酸奶补充能量，感觉特别适合运动后的恢复，你平时都跑多远啊？', 'preferences': {'food': '紫光园奶皮子酸奶', 'course': '计算机组成原理', 'sports': '跑步'}}
    

在上述代码中，总共调用了两次，运行流程如下：
1. 第一次调用时
   - 状态中还没有 `preferences`，路由函数`router()`会直接路由至 节点`node_check_preferences`。
   - 节点`node_check_preferences` 从长期记忆存储器中读取用户偏好。读取到的偏好会写入图状态，成为当前会话线程中的短期记忆。
   - 后续节点可以直接从状态中读取 `preferences`。

2. 第二次调用
   
   由于在同一个`width`并且复用了`thread_id`，因此可以查看短期记忆，状态已经包含`username`、`preferences`、`messages`以及第一轮调用生成的`output`，因此路由函数`router()`会直接判断`logger.info("用户偏好已存在，不必查询")`，路由至`node_llm`，不会去访问长期记忆存储器`store`。


 
 以上是短期记忆与长期记忆协作的典型模式：
 > 第一次调用从长期记忆中读取数据，并写入短期记忆；后续同一会话线程内优先复用短期记忆，避免重复查询长期记忆。

### 1.3 运行时上下文

如当前登录用户、请求来源、调用方标识等信息不适合放入图状态（图状态会被持久化并在同一会话中跨调用共享），通过**运行时上下文（Runtime Context）**传递。

**特点**：仅对本次调用生效，不会被持久化，也不会在同一会话的下一次调用中自动恢复。

**使用方式**：

1. 初始化状态图时，使用 `context_schema` 定义上下文类型。
2. 调用图时通过 `context` 参数传入上下文对象。
3. 节点或路由函数中通过 `runtime.context` 访问上下文。


```python
from dataclasses import dataclass
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import MessagesState
from langgraph.runtime import Runtime
from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama

from loguru import logger

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 1. 定义运行时上下文类型
@dataclass
class UserContext:
    username: str
    membership_level: str  # "普通用户" / "VIP"

# 2. 定义图状态
class OverAllState(MessagesState):
    user_input: str
    output: str

# 3. 定义节点：通过 runtime.context 访问运行时上下文
def node_llm(state: OverAllState, runtime: Runtime[UserContext]) -> OverAllState:
    runtime_context = runtime.context

    if runtime_context:
        username = runtime_context.username
        level = runtime_context.membership_level
        logger.info(f"当前用户: {username}, 会员等级: {level}")

        if level == "VIP":
            system_prompt = f"你是高级客服助理。当前VIP用户是{username}，请使用尊称'您'，语气热情周到，回复末尾加上'🎖️VIP专属服务'。"
        else:
            system_prompt = f"你是普通客服助理。当前用户是{username}，请友好简洁地回复。"
    else:
        logger.warning("运行时上下文为空，使用默认风格")
        system_prompt = "你是客服助理，请友好简洁地回复。"

    user_input = state["user_input"]
    messages = state.get("messages", [])
    response = llm.invoke(
        [HumanMessage(content=system_prompt)] +
        messages +
        [HumanMessage(content=user_input)]
    )

    return {
        "messages": [response],
        "output": response.content
    }

# 4. 构建图，传入 context_schema
builder = StateGraph(state_schema=OverAllState, context_schema=UserContext)
builder.add_node("node_llm", node_llm)
builder.add_edge(START, "node_llm")
builder.add_edge("node_llm", END)

graph = builder.compile()

# === 第一次调用：传入运行时上下文（VIP用户） ===
print("=" * 30, "第一次调用：VIP用户", "=" * 30)
config = {"configurable": {"thread_id": "0002"}}
res = graph.invoke(
    {"user_input": "你好，帮我查一下最近有什么优惠活动"},
    config=config,
    context=UserContext(username="Alice", membership_level="VIP")
)

print(f"output: {res['output']}")
print()

# === 第二次调用：不传运行时上下文 ===
print("=" * 30, "第二次调用：不传上下文", "=" * 30)
res2 = graph.invoke(
    {"user_input": "再帮我看看有没有新品"},
    config=config
)

print(f"output: {res2['output']}")

from IPython.display import display
display(graph)

```

    [32m2026-12-11 01:40:31.990[0m | [1mINFO    [0m | [36m__main__[0m:[36mnode_llm[0m:[36m35[0m - [1m当前用户: Alice, 会员等级: VIP[0m
    

    ============================== 第一次调用：VIP用户 ==============================
    

    [32m2026-12-11 01:41:04.923[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mnode_llm[0m:[36m42[0m - [33m[1m运行时上下文为空，使用默认风格[0m
    

    output: 您好，Alice！感谢您对我们品牌的信任与支持！近期我们为VIP用户特别推出了【尊享礼遇】活动，您可享满300减50元的专属优惠，同时积分可兑换限量周边礼品哦~（活动详情可私信我为您发送专属链接）不知您近期有心仪的商品吗？我可为您推荐搭配优惠的购物清单呢！🎖️VIP专属服务
    
    ============================== 第二次调用：不传上下文 ==============================
    output: 您好！请问您想了解哪个品类的新品呢？我可以为您查询并推荐最新上架的产品哦~
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E8%AE%B0%E5%BF%86%E7%AE%A1%E7%90%86_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E8%AE%B0%E5%BF%86%E7%AE%A1%E7%90%86_7_4.png)
    


在上述代码中，总共进行了两次调用，具体详情如下：
1. 第一次调用
   
   传入`context=UserContext(username="Alice", membership_level="VIP")`，节点`node_llm`通过 `runtime.context` 访问运行时上下文获取`username`与`membership_level`，生成VIP风格的回复。

2. 第二次调用
   
   第二次调用虽然在`config`中配置了相同的`thread_id`，但没有传入`context`。此时节点`node_llm`获取到的`runtime.context`为`None`，进入默认风格分支。


从运行结果可知，运行时上下文仅对当前调用生效，不会被持久化。即使使用相同的`thread_id`，下一次调用也不会自动继承上一次的上下文。



#### 适用场景

适合放入运行时上下文           | 不适合（应放入图状态）
---------------------------- | --------------------------
当前登录用户信息               | 需要在多轮对话间共享的数据
请求来源（Web / API / 小程序） | 需要在检查点中恢复的执行进度
调用方标识、Trace ID          | 需要跨调用持久化的业务数据
本次调用的功能开关             | 节点间需要传递的计算结果
