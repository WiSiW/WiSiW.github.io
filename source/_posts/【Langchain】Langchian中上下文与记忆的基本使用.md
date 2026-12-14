---
title: 【Langchain】Langchian中上下文与记忆的基本使用
date: 2026-11-25 11:44:05
tags:
  - LangChain
  - Agent
  - 上下文
---

# 【Langchain】Langchian中上下文与记忆的基本使用

## 什么是记忆（Memory）


## 为什么要保存记忆（Memory）


## 如何保存记忆（Memory）

### 上下文工程


### 记忆分类

- 短期记忆
- 长期记忆



#### 短期记忆



##### 基于内存的持久化
InMemorySaver+thread_id


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langchain.messages import HumanMessage

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

checkpointer = InMemorySaver()
config = { "configurable": { "thread_id": "1" } }

agent = create_agent(
    model=llm,
    checkpointer=checkpointer,
)

res1 = agent.invoke(
    {"messages": [HumanMessage("苹果的英文是什么？")]},
    config=config
)

for msg in res1["messages"]:
    msg.pretty_print()

print("第一轮结束", end="\n")

res2 = agent.invoke(
    {"messages": [HumanMessage("西瓜的英文是什么？")]},
    config=config
)

for msg in res2["messages"]:
    msg.pretty_print()

print("第二轮结束", end="\n")

res3 = agent.invoke(
    {"messages": [HumanMessage("我之前问了什么？")]},
    config=config
)

for msg in res3["messages"]:
    msg.pretty_print()

print("第三轮结束", end="\n")
```

    ================================[1m Human Message [0m=================================
    
    苹果的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “苹果”的英文翻译根据具体语境有所不同：
    
    1. **水果**：  
       英文是 **apple**（发音：/ˈæpəl/）。  
       例句：*I like to eat apples.*（我喜欢吃苹果。）
    
    2. **品牌**：  
       苹果公司（Apple Inc.）的英文是 **Apple**（首字母大写）。  
       例句：*She works at Apple.*（她在苹果公司工作。）
    
    3. **其他用法**：  
       - **Apple tree**（苹果树）  
       - **Apple juice**（苹果汁）  
       - **Apple pie**（苹果派）  
    
    如果需要更具体的解释，可以进一步说明！ 😊
    第一轮结束
    ================================[1m Human Message [0m=================================
    
    苹果的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “苹果”的英文翻译根据具体语境有所不同：
    
    1. **水果**：  
       英文是 **apple**（发音：/ˈæpəl/）。  
       例句：*I like to eat apples.*（我喜欢吃苹果。）
    
    2. **品牌**：  
       苹果公司（Apple Inc.）的英文是 **Apple**（首字母大写）。  
       例句：*She works at Apple.*（她在苹果公司工作。）
    
    3. **其他用法**：  
       - **Apple tree**（苹果树）  
       - **Apple juice**（苹果汁）  
       - **Apple pie**（苹果派）  
    
    如果需要更具体的解释，可以进一步说明！ 😊
    ================================[1m Human Message [0m=================================
    
    西瓜的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “西瓜”的英文是 **watermelon**（发音：/ˈwɔːtərˌmelən/）。  
    例句：*I love eating watermelon in summer.*（我喜欢夏天吃西瓜。）
    
    ### 补充说明：
    1. **watermelon** 是专指“西瓜”，而 **melon** 通常泛指“瓜类”（如哈密瓜、甜瓜等），但具体到西瓜，必须用 **watermelon**。
    2. **发音提示**：可以拆分为 **water + melon**，类似“水+瓜”的意思。
    
    如果需要其他相关词汇（如“哈密瓜”“甜瓜”等），也可以告诉我哦！ 😊
    第二轮结束
    ================================[1m Human Message [0m=================================
    
    苹果的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “苹果”的英文翻译根据具体语境有所不同：
    
    1. **水果**：  
       英文是 **apple**（发音：/ˈæpəl/）。  
       例句：*I like to eat apples.*（我喜欢吃苹果。）
    
    2. **品牌**：  
       苹果公司（Apple Inc.）的英文是 **Apple**（首字母大写）。  
       例句：*She works at Apple.*（她在苹果公司工作。）
    
    3. **其他用法**：  
       - **Apple tree**（苹果树）  
       - **Apple juice**（苹果汁）  
       - **Apple pie**（苹果派）  
    
    如果需要更具体的解释，可以进一步说明！ 😊
    ================================[1m Human Message [0m=================================
    
    西瓜的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “西瓜”的英文是 **watermelon**（发音：/ˈwɔːtərˌmelən/）。  
    例句：*I love eating watermelon in summer.*（我喜欢夏天吃西瓜。）
    
    ### 补充说明：
    1. **watermelon** 是专指“西瓜”，而 **melon** 通常泛指“瓜类”（如哈密瓜、甜瓜等），但具体到西瓜，必须用 **watermelon**。
    2. **发音提示**：可以拆分为 **water + melon**，类似“水+瓜”的意思。
    
    如果需要其他相关词汇（如“哈密瓜”“甜瓜”等），也可以告诉我哦！ 😊
    ================================[1m Human Message [0m=================================
    
    我之前问了什么？
    ==================================[1m Ai Message [0m==================================
    
    你之前问过两个问题：  
    1. **苹果的英文是什么？**  
    2. **西瓜的英文是什么？**  
    
    需要我帮你整理更多内容吗？ 😊
    第三轮结束
    

##### 基于外部存储介质的持久化
使用PostgreSQL作为持久化器

###### docker安装PostgreSQL

1. 拉取镜像：
```
docker pull postgres
```

2. 运行镜像
```
docker run -it --name postgres --restart always -e TZ='Asia/Shanghai' -e POSTGRES_PASSWORD='abc123' -e ALLOW_IP_RANGE=0.0.0.0/0 -v D:/postgres/data:/var/lib/postgresql -p 55435:5432 -d postgres
```

3. 进入镜像：
```
docker exec -it XXXXXX bash
```

4. 切换root用户为postgresql：
```
su postgres
```

5. 登录：
```
psql -U postgres -W
```
之后输入密码

6. 创建新用户：
```
create user test with password 'test';            # 创建数据库新用户
CREATE DATABASE langchain_db OWNER test;                # 创建用户数据库
GRANT ALL PRIVILEGES ON DATABASE langchain_db TO test;  # 将 testdb 数据库的所有权限都赋予 test
\q                                                # 使用命令 \q 退出 psql
```


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langgraph.checkpoint.postgres import PostgresSaver
from langchain.messages import HumanMessage

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URI = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"

with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
    # 初始化PostpreSQL数据库
    checkpointer.setup()

    agent = create_agent(
        model=llm,
        checkpointer=checkpointer,
    )

    config = { "configurable": { "thread_id": "1" } }

    # res1 = agent.invoke(
    #     {"messages": [HumanMessage("苹果的英文是什么？")]},
    #     config=config
    # )

    # for msg in res1["messages"]:
    #     msg.pretty_print()

    # print("第一轮结束", end="\n")

    # res2 = agent.invoke(
    #     {"messages": [HumanMessage("西瓜的英文是什么？")]},
    #     config=config
    # )

    # for msg in res2["messages"]:
    #     msg.pretty_print()

    # print("第二轮结束", end="\n")

    res3 = agent.invoke(
        {"messages": [HumanMessage("列出所有回答。")]},
        config=config
    )

    for msg in res3["messages"]:
        msg.pretty_print()

    print("第三轮结束", end="\n")
```

    ================================[1m Human Message [0m=================================
    
    苹果的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “苹果”的英文翻译根据具体语境有所不同：
    
    1. **水果苹果**：  
       英文是 **apple**（小写），例如：  
       - "I ate an apple."（我吃了一个苹果。）
    
    2. **苹果公司（Apple Inc.）**：  
       英文是 **Apple**（首字母大写），例如：  
       - "Apple is a tech company."（苹果是一家科技公司。）
    
    如果需要更具体的解释或例句，可以进一步补充哦！ 😊
    ================================[1m Human Message [0m=================================
    
    西瓜的英文是什么？
    ==================================[1m Ai Message [0m==================================
    
    “西瓜”的英文是 **watermelon**（小写），通常用于指水果。例如：  
    - "I love eating watermelon in summer."（我喜欢在夏天吃西瓜。）  
    
    如果是专有名词（如品牌或特定名称），通常不需要大写，但“watermelon”本身没有这种用法。  
    如果需要更具体的解释或例句，可以告诉我哦！ 😊
    ================================[1m Human Message [0m=================================
    
    我之前问了什么？
    ==================================[1m Ai Message [0m==================================
    
    你之前问过两个问题：  
    1. **“苹果的英文是什么？”**  
       - 回答：**apple**（水果）或 **Apple**（公司）。  
    
    2. **“西瓜的英文是什么？”**  
       - 回答：**watermelon**（水果）。  
    
    需要我帮你整理更多对话内容吗？ 😊
    ================================[1m Human Message [0m=================================
    
    列出我之前问的问题。
    ==================================[1m Ai Message [0m==================================
    
    你之前问过的问题如下：  
    
    1. **“苹果的英文是什么？”**  
    2. **“西瓜的英文是什么？”**  
    
    需要我帮你整理更多内容吗？ 😊
    ================================[1m Human Message [0m=================================
    
    列出所有回答。
    ==================================[1m Ai Message [0m==================================
    
    以下是截至目前你提出的所有问题及对应的回答整理：
    
    ---
    
    ### **1. 问题：苹果的英文是什么？**  
    **回答：**  
    - **水果苹果**：英文是 **apple**（小写），例如：  
      - "I ate an apple."（我吃了一个苹果。）  
    - **苹果公司（Apple Inc.）**：英文是 **Apple**（首字母大写），例如：  
      - "Apple is a tech company."（苹果是一家科技公司。）  
    
    ---
    
    ### **2. 问题：西瓜的英文是什么？**  
    **回答：**  
    - **西瓜**：英文是 **watermelon**（小写），通常用于指水果，例如：  
      - "I love eating watermelon in summer."（我喜欢在夏天吃西瓜。）  
    
    ---
    
    ### **3. 问题：我之前问了什么？**  
    **回答：**  
    - 你之前问过的问题包括：  
      1. “苹果的英文是什么？”  
      2. “西瓜的英文是什么？”  
    
    ---
    
    ### **4. 问题：列出我之前问的问题。**  
    **回答：**  
    - 你之前问过的问题：  
      1. “苹果的英文是什么？”  
      2. “西瓜的英文是什么？”  
    
    ---
    
    ### **5. 问题：列出所有回答。**  
    **回答：**  
    - 以上即为所有问题及对应的回答。  
    
    ---
    
    需要进一步补充或调整内容吗？ 😊
    第三轮结束
    

**注意**：如果`thread_id`一致，则能从数据库中获取到之前的消息。

#### 上下文管理

##### 消息裁剪

##### 消息删除

##### 摘要

##### 自定义过滤

### 长期记忆

#### 什么是长期记忆
长期记忆记录的是用户特定或应用级别的数据，任何会话都可以随时访问，即跨会话记忆。

#### 类型
Memory  Type | 存什么
Semantic（语义记忆） | 事实
Episodic（情景记忆） | 经验
Procedural（程序性记忆） | 规则/做事方法

- Semantic Memory（语义记忆）
  即“事实类记忆”，记录事实/用户偏好/概念，如：
  - 用户喜欢简洁回答
  - 用户常用中文
  - 某个公司属于哪个行业
- Episodic Memory（情景记忆）
  即“经验类记忆”，记录Agent过去执行的动作，如：
  - 过去某个任务是怎么成功的
  - 某种用户输入下，怎样回答效果最好
- Procedural Memory（程序性记忆）
  即“规则/做事方法”，如
  - Agent的系统提示词
  - Agent的工作流程
  - 工具调用规则

#### 架构

#### 如何使用长期记忆
- put() ：负责写入
- get() ：负责读取
- search() ：负责检索

##### 写入与读取

###### 基于InmemoryStore


```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()

namespace = ("Users")
user_id = "user-1"
username = "小明"
store.put(namespace, user_id, {"name": username})
print(store.get(namespace, user_id))

namespace2 = ("Role",)
role_id = "role-1"
rolename = "管理员"
store.put(namespace2, role_id, {"name": rolename})
print(store.get(namespace2, role_id))

store.put(namespace2, role_id, {"name": rolename+"1"})
print(store.get(namespace2, role_id))
```

    Item(namespace=['Users'], key='user-1', value={'name': '小明'}, created_at='2026-11-29T07:23:54.945649+00:00', updated_at='2026-11-29T07:23:54.945649+00:00')
    Item(namespace=['Role'], key='role-1', value={'name': '管理员1'}, created_at='2026-11-29T07:23:54.945649+00:00', updated_at='2026-11-29T07:23:54.945649+00:00')
    

**注意**：`InMemoryStore`每次`put`都会创建一个新的`Item`对象，是覆盖式，无论`namespace`和`key`是否相同，所以`create_at`和`update_at`始终是一致的。

###### 基于PostgreStore


```python
from langgraph.store.postgres import PostgresStore

namespace = ("Users")
user_id = "user-1"
username = "小明"

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URI = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"

with PostgresStore.from_conn_string(DB_URI) as store:
    store.setup()
    store.put(namespace, user_id, {"name": username})
    print(store.get(namespace, user_id))
```

    Item(namespace=['Users'], key='user-1', value={'name': '小明'}, created_at='2026-11-29T15:29:49.184554+08:00', updated_at='2026-11-29T15:30:26.987709+08:00')
    

**注意**：`PostgresStore`更新数据是`update`而非覆盖式，因此`create_at`固定，为`Item`的创建事件，而`update_at`为更新时间，二者可能不同。

##### 检索
参数：
- namespace_prefix：命名空间前缀，在该前缀下搜索。
- query：语义检索时用于查询的自然语言。
- filter：过滤条件，value中的键值对组合，见下文举例。
- limit：可以返回item的最大条数，效果等同于SQL中的limit。
- offset：返回结果之前跳过的item数量。
- refresh_ttl：同上。

返回值：
- 匹配的 SearchItem 列表，并额外携带匹配分数等检索元信息。

数据准备：


```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()

namespace1 = ("users", "Alice", "memories")
key1 = 'preferences'
value1 = {
    "course": "计算机组成原理",
    "sports": "跑步",
    "food": "紫光园奶皮子酸奶"
}

namespace2 = ("users", "Bob", "memories")
key2 = 'preferences'
value2 = {
    "course": "数字电路与模拟电路",
    "sports": "跑步",
    "food": "奶皮子糖葫芦"
}

namespace3 = ("users", "Black", "memories")
key3 = 'preferences'
value3 = {
    "course": "数字电路与模拟电路",
    "sports": "羽毛球",
    "food": "紫光园奶皮子酸奶"
}

store.put(namespace1, key1, value1)
store.put(namespace2, key2, value2)
store.put(namespace3, key3, value3)
```

###### 根据namespace前缀检索


```python
for item in store.search(("users",)):
    print(item)
```

    Item(namespace=['users', 'Alice', 'memories'], key='preferences', value={'course': '计算机组成原理', 'sports': '跑步', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    Item(namespace=['users', 'Bob', 'memories'], key='preferences', value={'course': '数字电路与模拟电路', 'sports': '跑步', 'food': '奶皮子糖葫芦'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    Item(namespace=['users', 'Black', 'memories'], key='preferences', value={'course': '数字电路与模拟电路', 'sports': '羽毛球', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    


```python
for item in store.search(("users", "Alice")):
    print(item)
```

    Item(namespace=['users', 'Alice', 'memories'], key='preferences', value={'course': '计算机组成原理', 'sports': '跑步', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    

###### 根据filter过滤


```python
for item in store.search(("users",), filter={"food": "紫光园奶皮子酸奶"}):
    print(item)
```

    Item(namespace=['users', 'Alice', 'memories'], key='preferences', value={'course': '计算机组成原理', 'sports': '跑步', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    Item(namespace=['users', 'Black', 'memories'], key='preferences', value={'course': '数字电路与模拟电路', 'sports': '羽毛球', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    


```python
for item in store.search(("users",), filter={"sports": "跑步"}):
    print(item)
```

    Item(namespace=['users', 'Alice', 'memories'], key='preferences', value={'course': '计算机组成原理', 'sports': '跑步', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    Item(namespace=['users', 'Bob', 'memories'], key='preferences', value={'course': '数字电路与模拟电路', 'sports': '跑步', 'food': '奶皮子糖葫芦'}, created_at='2026-11-29T11:00:03.619644+00:00', updated_at='2026-11-29T11:00:03.619644+00:00', score=None)
    

###### 按照语义检索

自定义嵌入函数：


```python
from langgraph.store.memory import InMemoryStore

# 自定义嵌入函数
def embed(text: list[str]) -> list[list[float]]:
    return [[1.0] * 6 for _ in range(len(text))]

index_config = {
    "embed": embed,
    "dims": 6,
    "fields": ["$", "course"]
}

store = InMemoryStore(
    index = index_config
)

namespace1 = ("users", "Alice", "memories")
key1 = 'preferences'
value1 = {
    "course": "计算机组成原理",
    "sports": "跑步",
    "food": "紫光园奶皮子酸奶"
}

namespace2 = ("users", "Bob", "memories")
key2 = 'preferences'
value2 = {
    "course": "数字电路与模拟电路",
    "sports": "跑步",
    "food": "奶皮子糖葫芦"
}

namespace3 = ("users", "Black", "memories")
key3 = 'preferences'
value3 = {
    "course": "数字电路与模拟电路",
    "sports": "羽毛球",
    "food": "紫光园奶皮子酸奶"
}

store.put(namespace1, key1, value1)
store.put(namespace2, key2, value2)
store.put(namespace3, key3, value3)

# 查看嵌入向量
from pprint import pprint
pprint(store._vectors)
```

    defaultdict(<function InMemoryStore.__init__.<locals>.<lambda> at 0x0000022E22A26C00>,
                {('users', 'Alice', 'memories'): defaultdict(<class 'dict'>,
                                                             {'preferences': {'$': [1.0,
                                                                                    1.0,
                                                                                    1.0,
                                                                                    1.0,
                                                                                    1.0,
                                                                                    1.0],
                                                                              'course': [1.0,
                                                                                         1.0,
                                                                                         1.0,
                                                                                         1.0,
                                                                                         1.0,
                                                                                         1.0]}}),
                 ('users', 'Black', 'memories'): defaultdict(<class 'dict'>,
                                                             {'preferences': {'$': [1.0,
                                                                                    1.0,
                                                                                    1.0,
                                                                                    1.0,
                                                                                    1.0,
                                                                                    1.0],
                                                                              'course': [1.0,
                                                                                         1.0,
                                                                                         1.0,
                                                                                         1.0,
                                                                                         1.0,
                                                                                         1.0]}}),
                 ('users', 'Bob', 'memories'): defaultdict(<class 'dict'>,
                                                           {'preferences': {'$': [1.0,
                                                                                  1.0,
                                                                                  1.0,
                                                                                  1.0,
                                                                                  1.0,
                                                                                  1.0],
                                                                            'course': [1.0,
                                                                                       1.0,
                                                                                       1.0,
                                                                                       1.0,
                                                                                       1.0,
                                                                                       1.0]}})})
    

查看指定向量：


```python
from pprint import pprint
pprint(store._vectors[('users', 'Alice', 'memories')]['preferences']['$'])
```

    [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    

嵌入模型：


```python
from langgraph.store.memory import InMemoryStore
from langchain_ollama.embeddings import OllamaEmbeddings

embedding_model = OllamaEmbeddings(
    model="qwen3-embedding:8b",
    base_url="http://127.0.0.1:11434",
)
index_config = {
    "embed": embedding_model,
    "dims": 3072,
    "fields": ["$"]
}
store = InMemoryStore(
    index = index_config
)
namespace1 = ("users", "Alice", "memories")
key1 = 'preferences'
value1 = {
    "course": "计算机组成原理",
    "sports": "跑步",
    "food": "紫光园奶皮子酸奶"
}
namespace2 = ("users", "Bob", "memories")
key2 = 'preferences'
value2 = {
    "course": "数字电路与模拟电路",
    "sports": "跑步",
    "food": "奶皮子糖葫芦"
}
namespace3 = ("users", "Black", "memories")
key3 = 'preferences'
value3 = {
    "course": "数字电路与模拟电路",
    "sports": "羽毛球",
    "food": "紫光园奶皮子酸奶"
}
store.put(namespace1, key1, value1)
store.put(namespace2, key2, value2)
store.put(namespace3, key3, value3)

for item in store.search(("users", ), query="数电模电"):
    print(item)
```

    Item(namespace=['users', 'Black', 'memories'], key='preferences', value={'course': '数字电路与模拟电路', 'sports': '羽毛球', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T12:37:28.806076+00:00', updated_at='2026-11-29T12:37:28.806076+00:00', score=0.6086057843848646)
    Item(namespace=['users', 'Bob', 'memories'], key='preferences', value={'course': '数字电路与模拟电路', 'sports': '跑步', 'food': '奶皮子糖葫芦'}, created_at='2026-11-29T12:37:27.302870+00:00', updated_at='2026-11-29T12:37:27.302870+00:00', score=0.5900099961922881)
    Item(namespace=['users', 'Alice', 'memories'], key='preferences', value={'course': '计算机组成原理', 'sports': '跑步', 'food': '紫光园奶皮子酸奶'}, created_at='2026-11-29T12:37:25.158582+00:00', updated_at='2026-11-29T12:37:25.158582+00:00', score=0.4878606489393185)
    

#### 在Agent中的使用

##### 在工具中使用

###### InMemoryStore


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent, AgentState
from langchain.tools import tool, ToolRuntime
from langgraph.store.memory import InMemoryStore
from langchain.messages import SystemMessage, HumanMessage
from typing import Required
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class CustomState(AgentState):
    day_time: Required[str]

@tool(parse_docstring=True)
def set_weather(city: str, detail: str, runtime: ToolRuntime) -> str:
    """天气保存工具

    Args:
        city (str): 城市名称
        detail (str): 天气详情

    Returns:
        str: 保存结果
    """
    item = runtime.store.get(("weather",), runtime.state["day_time"])
    data = item.value if item else {}
    data[city] = detail
    runtime.store.put(("weather",), runtime.state["day_time"], data)
    return "saved"

@tool(parse_docstring=True)
def get_weather(runtime: ToolRuntime) -> str:
    """天气查询工具

    Returns:
        str: 天气查询结果
    """
    item = runtime.store.get(("weather",), runtime.state["day_time"])
    return str(item.value) if item else "unknow"

store = InMemoryStore()

agent = create_agent(
    model=llm,
    tools=[get_weather, set_weather],
    store=store,
    state_schema=CustomState,
    system_prompt="你是一个天气问答助手，查询到天气后记录，再次查询时尝试用工具检索"
)

res1 = agent.invoke(
    {
        "messages": [
            HumanMessage("北京今天是晴天。"),
        ],
        "day_time": "今天"
    }
)

rprint(res1)

res2 = agent.invoke(
    {
        "messages": [
            HumanMessage("南京今天是晴天。"),
        ],
        "day_time": "今天"
    }
)

rprint(res2)

res3 = agent.invoke(
    {
        "messages": [
            HumanMessage("北京今天是什么天气。"),
        ],
        "day_time": "今天"
    }
)

rprint(res3)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'81e9771e-a95c-4b38-90b8-a76a50cfdadd'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:31:17.9749763Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">51663089000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">289547900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">248194000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">262</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">51048707000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227ed-cf86-7d51-81f6-8d98d7fa5378-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span>, <span style="color: #008000; text-decoration-color: #008000">'detail'</span>: <span style="color: #008000; text-decoration-color: #008000">'晴天'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'51250336-a4c6-433b-947a-5efbd901bd3b'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">262</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">463</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'saved'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'df5b6022-7d12-424b-9311-13b06519e410'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'51250336-a4c6-433b-947a-5efbd901bd3b'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京的天气信息已保存为晴天。需要查询其他城市的天气吗？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:32:26.6784968Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">68696769600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">317372300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">476041000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">353</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">67876210000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227ee-995b-7f53-b47c-20eabb1daba2-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">353</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">592</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'day_time'</span>: <span style="color: #008000; text-decoration-color: #008000">'今天'</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'南京今天是晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'e8070caa-2ac6-43c6-9432-42f29c730b52'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:33:34.2761735Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">67577663900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">325137400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">185066000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">342</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">67009672000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227ef-a5c9-70b3-b085-be3f290cae9e-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'南京'</span>, <span style="color: #008000; text-decoration-color: #008000">'detail'</span>: <span style="color: #008000; text-decoration-color: #008000">'晴天'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'43145f21-54fd-4073-9408-7718ada9cf65'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">342</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">543</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'saved'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'ad569193-45f1-4349-8f38-092a073ebd2a'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'43145f21-54fd-4073-9408-7718ada9cf65'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'南京今天的天气情况已记录为晴天。如果您需要查询其他城市的天气，请告诉我城市名称。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:35:21.6681873Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">107386046100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">415094000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">288306000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">545</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">106606184000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227f0-adc9-7152-934b-de6bcd7f2020-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">545</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">784</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'day_time'</span>: <span style="color: #008000; text-decoration-color: #008000">'今天'</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是什么天气。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'818946de-d08f-43ce-80d9-e9515b421718'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:36:05.2824318Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">43593541200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">414902100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">216910000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">212</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">42892390000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227f2-5157-76c3-bf81-2a7c2aff3882-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'084a5278-508a-4616-b91a-3f082468036f'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">200</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">212</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">412</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"{'北京': '晴天', '南京': '晴天'}"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'48a5ed46-cc1a-4a15-b0aa-810c24e9e0af'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'084a5278-508a-4616-b91a-3f082468036f'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:36:23.8414029Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18551909900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">332839600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">245</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">487785000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">97</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">17706382000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227f2-fba8-7381-b389-1db84a0b2ef2-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">245</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">97</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">342</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'day_time'</span>: <span style="color: #008000; text-decoration-color: #008000">'今天'</span>
<span style="font-weight: bold">}</span>
</pre>



###### PostgresStore


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent, AgentState
from langchain.tools import tool, ToolRuntime
from langgraph.store.postgres import PostgresStore
from langchain.messages import HumanMessage
from typing import Required
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class CustomState(AgentState):
    day_time: Required[str]

@tool(parse_docstring=True)
def set_weather(city: str, detail: str, runtime: ToolRuntime) -> str:
    """天气保存工具

    Args:
        city (str): 城市名称
        detail (str): 天气详情

    Returns:
        str: 保存结果
    """
    item = runtime.store.get(("weather",), runtime.state["day_time"])
    data = item.value if item else {}
    data[city] = detail
    runtime.store.put(("weather",), runtime.state["day_time"], data)
    return "saved"

@tool(parse_docstring=True)
def get_weather(runtime: ToolRuntime) -> str:
    """天气查询工具

    Returns:
        str: 天气查询结果
    """
    item = runtime.store.get(("weather",), runtime.state["day_time"])
    return str(item.value) if item else "unknow"

# 格式：postgresql://用户名:密码@主机:端口/数据库名?sslmode=disable
DB_URI = "postgresql://postgres:abc123@localhost:55435/langchain_db?sslmode=disable"

with PostgresStore.from_conn_string(DB_URI) as store:
    store.setup()
    agent = create_agent(
        model=llm,
        tools=[get_weather, set_weather],
        store=store,
        state_schema=CustomState,
        system_prompt="你是一个天气问答助手，查询到天气后记录，再次查询时尝试用工具检索"
    )

    res1 = agent.invoke(
        {
            "messages": [
                HumanMessage("北京今天是晴天。"),
            ],
            "day_time": "今天"
        }
    )

    rprint(res1)

    res2 = agent.invoke(
        {
            "messages": [
                HumanMessage("南京今天是晴天。"),
            ],
            "day_time": "今天"
        }
    )

    rprint(res2)

    res3 = agent.invoke(
        {
            "messages": [
                HumanMessage("北京今天是什么天气。"),
            ],
            "day_time": "今天"
        }
    )

    rprint(res3)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c7315cec-eefb-46e3-82af-e528288f3a3c'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:42:59.4479842Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">45903531300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">334230700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1055383000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">219</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">44505218000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227f8-9a27-70d3-9d78-d762582a1e40-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span>, <span style="color: #008000; text-decoration-color: #008000">'detail'</span>: <span style="color: #008000; text-decoration-color: #008000">'晴天'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2bd5f982-fd34-4d4c-88bf-8de3303ccc8e'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">219</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">420</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'saved'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'02918f66-d37f-4d23-a55a-3e76f9fc98ac'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'2bd5f982-fd34-4d4c-88bf-8de3303ccc8e'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天的天气已经记录为晴天。需要我为您查询其他城市的天气吗？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:43:56.9065982Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">57342435400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">330835800</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">464239000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">238</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">56517465000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227f9-4deb-7eb0-9420-d6b6f051bd26-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">238</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">477</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'day_time'</span>: <span style="color: #008000; text-decoration-color: #008000">'今天'</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'南京今天是晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'398e6fdc-ed6e-47e3-a5b6-6e18c3228a58'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:45:17.1962583Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">80269855500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">346330300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1189036000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">352</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">78701326000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227fa-2dfd-7c02-b4fa-680f487e3fe2-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'南京'</span>, <span style="color: #008000; text-decoration-color: #008000">'detail'</span>: <span style="color: #008000; text-decoration-color: #008000">'晴天'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b39e7912-e914-401e-a4b3-dfbf413c6ff5'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">201</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">352</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">553</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'saved'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'set_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6a57efac-ef0f-4b23-a1d3-5c8b9414ddd7'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'b39e7912-e914-401e-a4b3-dfbf413c6ff5'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'南京今天的天气是晴天，阳光明媚，适合外出活动哦！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:45:40.8085536Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">23556500700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">275653000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">470403000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">135</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22776559000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227fb-67c3-7862-a525-fa07d99c51c4-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">239</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">135</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">374</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'day_time'</span>: <span style="color: #008000; text-decoration-color: #008000">'今天'</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是什么天气。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c6f14f24-d874-470a-8bc0-2653d8f8c015'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:46:00.1534216Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">19326129000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">294875500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">966768000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">108</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">18058863000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227fb-c3da-7703-b217-6920dadaf799-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'f731cd30-0e9c-482f-9966-49330215b149'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">200</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">108</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">308</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"{'北京': '晴天', '南京': '晴天'}"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'dbb264a7-6108-4020-85f0-9aa355e53642'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'f731cd30-0e9c-482f-9966-49330215b149'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-29T15:46:16.905259Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">16742990300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">302010000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">245</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">500305000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">97</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">15934448000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a227fc-0f61-7f63-9da5-e9e4b527f872-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">245</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">97</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">342</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'day_time'</span>: <span style="color: #008000; text-decoration-color: #008000">'今天'</span>
<span style="font-weight: bold">}</span>
</pre>



##### 在中间件中使用

###### Node-style hooks中访问
通过`runtime.context`访问上下文对象。


```python
from langchain_ollama import ChatOllama
from dataclasses import dataclass
from typing import Any
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, AgentState, hook_config
from langchain.messages import AIMessage
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from loguru import logger

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

store = InMemoryStore()

namespace = ("users", "credits")
key1 = '小赵'
value1 = {
    "tokens_credit_left": 2000,
    "user_level": 5
}
key2 = '小钱'
value2 = {
    "tokens_credit_left": 50,
    "user_level": 5
}
key3 = '小孙'
value3 = {
    "tokens_credit_left": 10,
    "user_level": 5
}
store.put(namespace, key1, value1)
store.put(namespace, key2, value2)
store.put(namespace, key3, value3)

@dataclass
class UserContext:
    username: str

class CheckCredit(AgentMiddleware):
    @hook_config(can_jump_to=["end"])
    def before_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        store = runtime.store
        context = runtime.context
        username = context.username
        credit = store.get(namespace, username)
        if not credit:
            return {
                "jump_to": "end",
                "messages": AIMessage("您尚未注册~")
            }
        if credit.value["tokens_credit_left"] < 1000:
            return {
                "jump_to": "end",
                "messages": AIMessage(f"{username}额度不足，请充值")
            }
        return None

    def after_model(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        store = runtime.store
        context = runtime.context
        username = context.username
        credit = store.get(namespace, username)
        usage_metadata = state["messages"][-1].usage_metadata
        token_usage = usage_metadata["input_tokens"] + usage_metadata["output_tokens"] * 6
        credit.value["tokens_credit_left"] -= token_usage
        # 更新长期记忆
        store.put(namespace, username, credit.value)
        return None

    def after_agent(self, state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
        store = runtime.store
        context = runtime.context
        username = context.username
        item = store.get(namespace, username)
        credit = item.value["tokens_credit_left"]
        logger.info(f"{username} 当前剩余额度：{credit}")
        return None

agent = create_agent(
    model= llm,
    middleware=[CheckCredit()],
    store=store,
    context_schema=UserContext
)
response1 = agent.invoke(
    {"messages": ["1+1=？"]},
    context=UserContext(username="小赵")
)
print("=" * 30, '-> 小赵 <-', '=' * 30)
for msg in response1["messages"]:
    msg.pretty_print()

response2 = agent.invoke(
    {"messages": ["你能做什么？"]},
    context=UserContext(username="小钱")
)
print("=" * 30, '-> 小钱 <-', '=' * 30)

for msg in response2["messages"]:
    msg.pretty_print()
```

    [32m2026-11-30 04:59:02.705[0m | [1mINFO    [0m | [36m__main__[0m:[36mafter_agent[0m:[36m81[0m - [1m小赵 当前剩余额度：-307[0m
    [32m2026-11-30 04:59:02.712[0m | [1mINFO    [0m | [36m__main__[0m:[36mafter_agent[0m:[36m81[0m - [1m小钱 当前剩余额度：50[0m
    

    ============================== -> 小赵 <- ==============================
    ================================[1m Human Message [0m=================================
    
    1+1=？
    ==================================[1m Ai Message [0m==================================
    
    1+1=2。这是基础算术中的加法运算结果。在标准的十进制数系中，1加1等于2。如果有其他数学体系或上下文（如模运算、集合论等）需要探讨，可以进一步说明！ 😊
    ============================== -> 小钱 <- ==============================
    ================================[1m Human Message [0m=================================
    
    你能做什么？
    ==================================[1m Ai Message [0m==================================
    
    小钱额度不足，请充值
    

###### wrap-style hooks中访问

wrap_model_call

通过 context 中记录的用户身份信息调整暴露给模型的工具集。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ModelResponse, ModelRequest
from langchain.messages import AIMessage
from langchain.tools import tool
from langgraph.store.memory import InMemoryStore
from dataclasses import dataclass
from typing import Callable
from loguru import logger

namespace = ("users", "credits")
key1 = '小赵'
value1 = {
    "tokens_left": 3000, # 剩余大模型token额度
    "get_weather": "yes", # 是否认证天气查询服务
    "get_news": "no" # 是否认证网络爬虫服务，用于查询新闻
}
key2 = '小钱'
value2 = {
    "tokens_left": 2000, # 剩余大模型token额度
    "get_weather": "no", # 是否认证天气查询服务
    "get_news": "yes" # 是否认证网络爬虫服务，用于查询新闻
}
key3 = '小孙'
value3 = {
    "tokens_left": 3000, # 剩余大模型token额度
    "get_weather": "yes", # 是否认证天气查询服务
    "get_news": "yes" # 是否认证网络爬虫服务，用于查询新闻
}

store = InMemoryStore()

store.put(namespace, key1, value1)
store.put(namespace, key2, value2)
store.put(namespace, key3, value3)

@tool
def get_weather(city: str) -> str:
    """天气查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 天气查询结果
    """
    return city + "是个晴天。"

@tool()
def get_news():
    """查询当日新闻"""
    return "美伊尚未达成停战协议"

@dataclass
class UserContext:
    username: str

class CheckCredit(AgentMiddleware):
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        context = request.runtime.context
        store = request.runtime.store
        value = store.get(namespace, context.username).value
        tools = []
        for tool in request.tools:
            tool_name = tool.name
            if value[tool_name] == "yes":
                tools.append(tool)
            else:
                logger.warning(f"{context.username} 无权调用 {tool_name}")
        # 更改调用请求携带的工具集，仅本次生效
        request = request.override(tools=tools)
        return handler(request)

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

agent = create_agent(
    model=llm,
    middleware=[CheckCredit()],
    tools=[get_weather, get_news],
    store=store,
    context_schema=UserContext
)
response1 = agent.invoke(
    {"messages": ["今天北京天气如何，有哪些新闻？"]},
    context=UserContext(username="小赵")
)
print("=" * 30, '-> 小赵 <-', '=' * 30)
for msg in response1["messages"]:
    msg.pretty_print()

response2 = agent.invoke(
    {"messages": ["今天北京天气如何，有哪些新闻？"]},
    context=UserContext(username="小钱")
)
print("=" * 30, '-> 小钱 <-', '=' * 30)
for msg in response2["messages"]:
    msg.pretty_print()

response3 = agent.invoke(
    {"messages": ["今天北京天气如何，有哪些新闻？"]},
    context=UserContext(username="小孙")
)
print("=" * 30, '-> 小孙 <-', '=' * 30)
for msg in response3["messages"]:
    msg.pretty_print()
```

    [32m2026-11-30 05:10:40.974[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mwrap_model_call[0m:[36m73[0m - [33m[1m小赵 无权调用 get_news[0m
    [32m2026-11-30 05:11:16.031[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mwrap_model_call[0m:[36m73[0m - [33m[1m小赵 无权调用 get_news[0m
    [32m2026-11-30 05:11:58.431[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mwrap_model_call[0m:[36m73[0m - [33m[1m小钱 无权调用 get_weather[0m
    

    ============================== -> 小赵 <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何，有哪些新闻？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (c47b033f-aa14-487c-95ae-cc85b364321b)
     Call ID: c47b033f-aa14-487c-95ae-cc85b364321b
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京是个晴天。
    ==================================[1m Ai Message [0m==================================
    
    北京今天是晴天，天气不错哦！不过目前没有获取到新闻信息，建议您稍后再次询问或者通过其他渠道了解最新新闻~
    

    [32m2026-11-30 05:12:38.960[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mwrap_model_call[0m:[36m73[0m - [33m[1m小钱 无权调用 get_weather[0m
    

    ============================== -> 小钱 <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何，有哪些新闻？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_news (8caba05c-bbbb-4d0f-a906-75160eaf7fb3)
     Call ID: 8caba05c-bbbb-4d0f-a906-75160eaf7fb3
      Args:
        date: today
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    美伊尚未达成停战协议
    ==================================[1m Ai Message [0m==================================
    
    今天北京的天气情况我暂时无法提供，但为您查询到以下新闻：美伊尚未达成停战协议。建议您使用天气预报应用或访问气象局官网获取北京实时天气信息。
    ============================== -> 小孙 <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何，有哪些新闻？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (5cd58b64-7867-4558-a1b0-0fcdac900ea2)
     Call ID: 5cd58b64-7867-4558-a1b0-0fcdac900ea2
      Args:
        city: 北京
      get_news (e2d03b1a-86e8-4824-8370-9025cca50c1e)
     Call ID: e2d03b1a-86e8-4824-8370-9025cca50c1e
      Args:
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京是个晴天。
    =================================[1m Tool Message [0m=================================
    Name: get_news
    
    美伊尚未达成停战协议
    ==================================[1m Ai Message [0m==================================
    
    今天北京的天气是晴天，阳光明媚哦！关于新闻，目前有一条当日热点：美伊两国尚未达成停战协议，局势仍处于紧张状态。需要了解更多细节可以随时告诉我~
    

wrap_tool_call


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ModelResponse, ModelRequest, ToolCallRequest
from langchain.messages import AIMessage, ToolMessage
from langchain.tools import tool
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command
from dataclasses import dataclass
from typing import Callable, Any
from loguru import logger

namespace = ("users", "credits")
key1 = '小赵'
value1 = {
    "tokens_left": 3000, # 剩余大模型token额度
    "get_weather": "yes", # 是否认证天气查询服务
    "get_news": "no" # 是否认证网络爬虫服务，用于查询新闻
}
key2 = '小钱'
value2 = {
    "tokens_left": 2000, # 剩余大模型token额度
    "get_weather": "no", # 是否认证天气查询服务
    "get_news": "yes" # 是否认证网络爬虫服务，用于查询新闻
}
key3 = '小孙'
value3 = {
    "tokens_left": 3000, # 剩余大模型token额度
    "get_weather": "yes", # 是否认证天气查询服务
    "get_news": "yes" # 是否认证网络爬虫服务，用于查询新闻
}

store = InMemoryStore()

store.put(namespace, key1, value1)
store.put(namespace, key2, value2)
store.put(namespace, key3, value3)

# 工具额度消耗
CREDIT_MAP = {
    "get_weather": 10,
    "get_news": 20
}

@tool
def get_weather(city: str) -> str:
    """天气查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 天气查询结果
    """
    return city + "是个晴天。"

@tool()
def get_news():
    """查询当日新闻"""
    return "美伊尚未达成停战协议"

@dataclass
class UserContext:
    username: str

class CheckCredit(AgentMiddleware):
    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        context = request.runtime.context
        store = request.runtime.store
        value = store.get(namespace, context.username).value
        tools = []
        for tool in request.tools:
            tool_name = tool.name
            if value[tool_name] == "yes":
                tools.append(tool)
            else:
                logger.warning(f"{context.username} 无权调用 {tool_name}")
        # 更改调用请求携带的工具集，仅本次生效
        request = request.override(tools=tools)
        return handler(request)

class ToolGuard(AgentMiddleware):
    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command[Any]],
    ) -> ToolMessage | Command[Any]:
        store = request.runtime.store
        context = request.runtime.context
        username = context.username
        value = store.get(namespace, username).value
        tool_name = request.tool.name
        # 本次调用花费
        credits_cost = CREDIT_MAP.get(tool_name)
        # 剩余额度
        credits_left = value["tokens_left"]
        if credits_left < credits_cost:
            logger.warning(f"{username} 额度不足，{tool_name} 调用失败！")
            return Command(
                update={
                    "messages": [
                        ToolMessage(
                            content="额度不足，无法调用工具，请充值~",
                            tool_call_id=request.runtime.tool_call_id
                        )
                    ]
                }
            )
        # 更新剩余额度
        credits_left -= credits_cost
        value["tokens_left"] = credits_left
        store.put(namespace, username, value)
        logger.info(f"{username} 调用 {tool_name} 花费 {credits_cost}，剩余额度 {credits_left}")
        logger.info(f"{username} 状态已更新，当前状态 {store.get(namespace, username).value}")
        return handler(request)

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

agent = create_agent(
    model=llm,
    middleware=[CheckCredit(), ToolGuard()],
    tools=[get_weather, get_news],
    store=store,
    context_schema=UserContext
)
response = agent.invoke(
    {"messages": ["今天北京天气如何，有哪些新闻？"]},
    context=UserContext(username="小赵")
)
print("=" * 30, '-> 小赵 <-', '=' * 30)
for msg in response["messages"]:
    msg.pretty_print()
```

    [32m2026-11-30 14:43:49.295[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mwrap_model_call[0m:[36m80[0m - [33m[1m小赵 无权调用 get_news[0m
    [32m2026-11-30 14:44:20.569[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m116[0m - [1m小赵 调用 get_weather 花费 10，剩余额度 2990[0m
    [32m2026-11-30 14:44:20.571[0m | [1mINFO    [0m | [36m__main__[0m:[36mwrap_tool_call[0m:[36m117[0m - [1m小赵 状态已更新，当前状态 {'tokens_left': 2990, 'get_weather': 'yes', 'get_news': 'no'}[0m
    [32m2026-11-30 14:44:20.573[0m | [33m[1mWARNING [0m | [36m__main__[0m:[36mwrap_model_call[0m:[36m80[0m - [33m[1m小赵 无权调用 get_news[0m
    

    ============================== -> 小赵 <- ==============================
    ================================[1m Human Message [0m=================================
    
    今天北京天气如何，有哪些新闻？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (dc9feb42-fd8f-4f67-8496-c4c7641ab8aa)
     Call ID: dc9feb42-fd8f-4f67-8496-c4c7641ab8aa
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京是个晴天。
    ==================================[1m Ai Message [0m==================================
    
    今天北京的天气是晴天，记得出门可以适当防晒哦！关于新闻部分，我暂时没有获取实时新闻的功能，建议您查看新闻网站或使用专门的新闻应用获取最新资讯。其他问题欢迎随时问我！
    
