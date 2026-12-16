---
title: 【Langchain】Langchian中Agent的基本使用
date: 2026-11-25 11:44:05
tags:
  - LangChain
  - LLM
  - Agent
---

# 【Langchain】Langchian中Agent的基本使用

## 一、什么是Agent
一种以`LLM为推理与决策核心`，结合`记忆`、`工具调用`与`环境交互`能力，能够进行`规划决策`并`执行复杂任务`以达成目标的软件系统。

关键能力：
- 理解用户问题
- 拆解任务
- 判断是否需要工具
- 判断调用哪些工具
- 利用工具结果生成回答or推进任务

## 1.1 核心组件
Agent由模型（LLM）、规划（Planning）、记忆（Memory）、工具调用（Tool Use / Action） 以及 感知与执行循环（Perception & Agent Loop） 协同构成。

1. 模型（LLM / 大脑）
  - 核心职责：负责理解目标、推理分析上下文、决定下一步操作，并生成工具调用参数或最终回复。
  - 关键作用：把静态的“问答模型”变成能做决策的调度中心。
2. 规划（Planning）
  - 目标拆解：把复杂任务拆成可执行的小步骤（如思维链 CoT、思维树 ToT 或结构化计划输出）。
  - 动态调整与反思：结合 ReAct（推理 + 行动）或反思机制（Reflection），根据工具返回结果纠错、调整下一步计划。
3. 记忆（Memory）
  - 短期记忆：保存当前对话上下文、中间推理过程与任务状态。
  - 长期记忆：借助向量数据库、RAG 检索或持久化存储，跨会话记住用户偏好、历史经验与外部知识。
4. 工具与行动（Tools & Action）
  - 能力扩展：通过函数调用（Function Calling）、API、代码执行器、文件/数据库读写或 MCP（模型上下文协议）接入外部系统。
  - 真实落地：把模型的决策转化为实际动作，并将执行结果回传给模型继续判断。
5. 感知与运行循环（Perception & Agent Loop）
  - 感知输入：接收文本、图像/语音、结构化数据、环境状态和工具返回结果。
  - 执行闭环：由 Agent Loop（或编排/运行框架）驱动“感知/理解 → 规划/选工具 → 执行 → 反馈”持续循环，直到达成目标或触发终止/权限护栏。

## 1.2 Agent的创建
### 1.2.1 模型的使用


```python
from langchain_ollama import ChatOllama
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 线上LLM调用
# llm = init_chat_model(
#     model="deepseek-v4-flash",
#     model_provider="deepseek",
#     base_url: "https://platform.deepseek.com",
#     api_key: "XXX",
# )

agent = create_agent(
    model=llm,
    system_prompt="你是一个问答助手"
)

res = agent.invoke({
    "messages": [{ "role": "user", "content": "你能干什么？" }]
})

for m in res["messages"]:
    m.pretty_print()
```

    ================================[1m Human Message [0m=================================
    
    你能干什么？
    ==================================[1m Ai Message [0m==================================
    
    你好！我是一个问答助手，可以帮你做很多事情，比如：
    
    1. **回答问题**：无论是生活常识、科学知识、文化历史还是其他领域的问题，我都可以提供解答。
    2. **提供信息**：帮你查找资料、总结知识点，或解释复杂概念。
    3. **多语言支持**：支持中英文互译，还能用其他语言交流（比如日语、法语等）。
    4. **学习与教学**：帮你学习新技能，比如编程、数学、语言等，或解答作业难题。
    5. **逻辑推理与分析**：解决需要逻辑思考的问题，比如数学题、谜语或策略分析。
    6. **代码生成**：用Python、JavaScript等语言写代码，或调试程序。
    7. **数学计算**：计算复杂数学问题，比如微积分、概率或代数。
    8. **创意写作**：帮你写故事、诗歌、剧本，或 brainstorm 创意点子。
    9. **数据分析**：整理数据、做图表，或分析趋势。
    10. **娱乐互动**：玩文字游戏、讲笑话，或陪你聊天解闷。
    
    如果你有任何问题或需要帮助，随时告诉我！ 😊
    

### 1.2.2 设置Agent名称

创建Agent时，指定其名称，用于在`Multi-Agent`场景中用于区分不同的Agent。
使用场景：
1. 流式输出归因
   在流式输出中，标识当前输出内容来自哪个Agent
2. 消息身份标记
   系统在`会话记录`、`执行过程`、`审计日志`、`前端消息角色`中能够明确识别生成者
3. 调试与trace可读性
   帮助开发者快速判断当前执行的是哪个Agent
4. 组件化封装
   在模块注册、运行监控、日志归档和能力复用时保持一致的身份标识
5. 运行时身份标识
   作为运行时展示标识
   


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

agent = create_agent(
    model=llm,
    name="chat_assistant",
    system_prompt="你是一个问答助手"
)

res = agent.invoke({
    "messages": [{ "role": "user", "content": "你能干什么？" }]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你能干什么？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'0a5691b6-370b-4a80-a7ed-776c132fabc8'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好！我是一个大型语言模型，可以为你提供多种帮助，包括但不限于：\n\n1. **回答问题**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">解答各种领域的知识性问题（科学、文化、技术、生活等）。\n   - 提供学习建议、生活技巧、逻辑推理等。\n\n2. </span>
<span style="color: #008000; text-decoration-color: #008000">**创作与表达**  \n   - 撰写文章、故事、诗歌、剧本等创意内容。\n   - </span>
<span style="color: #008000; text-decoration-color: #008000">帮助修改文案、优化表达，或生成对话、邮件等。\n\n3. **学习与辅助**  \n   - 解释复杂概念，提供学习资源推荐。\n   - </span>
<span style="color: #008000; text-decoration-color: #008000">协助编程（如生成代码、调试逻辑）或数学问题解答。\n\n4. **多语言支持**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">支持中文、英文、日文、韩文等多种语言的交流与创作。\n\n5. **逻辑与分析**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">帮助分析问题、制定计划，或进行数据推理。\n\n6. **娱乐与互动**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">闲聊、讲笑话、推荐书籍/电影，或扮演角色进行对话。\n\n**注意**：我的知识截止于2024年4月，且不存储个人数据，所有对话</span>
<span style="color: #008000; text-decoration-color: #008000">内容均遵循隐私保护原则。  \n如果你有任何问题或需要帮助，随时告诉我！ 😊'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T14:40:41.3148694Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">83581961100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">275885600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1673208000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">471</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">81569792000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'chat_assistant'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21325-8ce2-7fa2-af23-870550b15963-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">471</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">493</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



输出的AIMessage中会返回`name`参数

### 1.2.3 Agent调用
#### 同步调用`invoke()`
阻塞程序执行直到返回最终结果
- 输入：`{"messages": [{ "role": "", "content" }]}`
- 输出：完整的消息列表，在返回结果的`messages`字段的值


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

agent = create_agent(
    model=llm,
    system_prompt="你是一个问答助手"
)

res = agent.invoke({
    "messages": [{ "role": "user", "content": "你能干什么？" }]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你能干什么？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'e2f04374-2b17-4ecd-941a-0907348243bd'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好！我是一个多功能的问答助手，可以为你提供以下帮助：\n\n1. **解答问题**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">回答各种领域的知识性问题（科学、文化、生活等）。\n   - 提供逻辑分析、推理和解决方案。\n\n2. **多语言支持**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">支持中文、英文、日文、韩文等多种语言的交流。\n\n3. **学习与创作**  \n   - 帮助学习新知识，整理思路。\n   - </span>
<span style="color: #008000; text-decoration-color: #008000">协助写作（如文章、故事、邮件等）。\n\n4. **代码与技术**  \n   - 提供编程帮助（Python、Java、JavaScript等）。\n   - </span>
<span style="color: #008000; text-decoration-color: #008000">解释技术概念，调试逻辑问题。\n\n5. **生活实用**  \n   - 推荐书籍、电影、音乐。\n   - </span>
<span style="color: #008000; text-decoration-color: #008000">提供旅行建议、健康小贴士等。\n\n6. **工具调用**  \n   - 整合外部工具（如计算器、单位换算、天气查询等）。\n\n7. </span>
<span style="color: #008000; text-decoration-color: #008000">**实时信息**  \n   - 提供新闻、时事动态（需联网支持）。\n\n8. **隐私保护**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">严格保密用户信息，不存储对话内容。\n\n如果你有任何问题或需要帮助，随时告诉我！ 😊'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T12:52:31.8597838Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">72989299600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">302499700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">422486000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">423</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">72236921000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212c2-b0d4-70d3-9c98-9e835d8474e5-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">423</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">445</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



**注意**：`SystemMessage`的设置的不同位置会导致不同的返回结果，上面`SystemMessage`是在创建Agent的时候传入，最后返回值中不会返回。但如果是在`invoke`中传入，则会在返回值中返回。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

agent = create_agent(
    model=llm,
)

res = agent.invoke({
    "messages": [
        { "role": "system", "content": "你是一个问答助手" },
        { "role": "user", "content": "你能干什么？" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">SystemMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你是一个问答助手'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'5610dc76-ea17-495f-8e4f-7546177fc325'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你能干什么？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'f5746ec8-e7bd-4cce-b10d-a8beb8f0eeb3'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你好！我是一个大型语言模型，可以为你提供多种帮助，包括但不限于：\n\n1. **回答问题**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">解答各种领域的知识性问题（科学、文化、技术、生活等）。\n   - 提供事实性信息或解释概念。\n\n2. **创作与表达**  \n   </span>
<span style="color: #008000; text-decoration-color: #008000">- 撰写文章、故事、诗歌、剧本等创意内容。\n   - 帮助修改和润色文字（如论文、邮件、文案等）。\n\n3. **逻辑与推理**  </span>
<span style="color: #008000; text-decoration-color: #008000">\n   - 解决数学、编程、逻辑谜题等。\n   - 提供分析思路或优化方案。\n\n4. **多语言支持**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">支持多种语言的交流与翻译（如中、英、日、韩等）。\n\n5. **日常协助**  \n   - </span>
<span style="color: #008000; text-decoration-color: #008000">提供建议（如学习方法、时间管理、旅行规划等）。\n   - 生成对话或角色扮演（如模拟客服、朋友聊天等）。\n\n6. </span>
<span style="color: #008000; text-decoration-color: #008000">**代码与技术**  \n   - 协助编写或解释代码（多种编程语言）。\n   - </span>
<span style="color: #008000; text-decoration-color: #008000">解释技术原理或调试思路。\n\n**注意**：我的训练数据截止于2024年10月，可能无法覆盖最新动态。同时，我无法处理涉及隐私</span>
<span style="color: #008000; text-decoration-color: #008000">、安全或法律咨询的敏感问题。如果你有任何需求，欢迎随时告诉我！ 😊'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T12:57:34.9776074Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">75735359600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">301706500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">400847000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">438</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">74975946000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212c7-4628-7e73-b521-ce410facdc9a-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">438</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">460</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



## 二、Agent绑定工具

Agent支持`静态`和`动态`绑定工具，动态绑定需要使用`中间件`。
### 2.1 静态绑定工具

#### 内置工具
[Langchain内置工具](https://docs.langchain.com/oss/python/integrations/tools)

### 绑定自定义工具


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_weather(city: str) -> str:
    """天气查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 天气查询结果
    """
    return city + "是个晴天。"

agent = create_agent(
    model=llm,
    tools=[get_weather]
)

res = agent.invoke({
    "messages": [
        { "role": "system", "content": "你是一个天气问答助手" },
        { "role": "user", "content": "今天北京的天气如何？" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">SystemMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你是一个天气问答助手'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'9d169ade-3db3-41f0-b686-acd598a35a0c'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气如何？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6743bdb5-c83c-48c5-9c38-50e9154fbe76'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:07:24.1064583Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">15223106000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">280708000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">168</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">289169000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">82</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">14625718000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212d1-2fd0-7d01-b1eb-81acabb0750a-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'dd380972-73b3-4239-ae97-0ba3c78a8200'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">168</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">82</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">250</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京是个晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'4d0c81ac-2412-4f6c-9087-4c38f07557c7'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'dd380972-73b3-4239-ae97-0ba3c78a8200'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是晴天，天气晴朗，适合外出活动。记得防晒哦！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:07:47.2003284Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">23084867300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">319292600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">204</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">521753000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">131</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22237005000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212d1-6b51-70e2-ac22-c811d30a594e-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">204</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">131</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">335</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



**打印调用路径**：


```python
from IPython.display import Image, display

display(Image(agent.get_graph().draw_mermaid_png()))
```


    
![png](/images/%E3%80%90Langchain%E3%80%91Langchian%E4%B8%ADAgent%E7%9A%84%E5%9F%BA%E6%9C%AC%E4%BD%BF%E7%94%A8_files/%E3%80%90Langchain%E3%80%91Langchian%E4%B8%ADAgent%E7%9A%84%E5%9F%BA%E6%9C%AC%E4%BD%BF%E7%94%A8_12_0.png)
    


#### 绑定内置工具

[TavilySearch搜索工具](https://www.tavily.com)


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain_tavily import TavilySearch
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

web_search = TavilySearch(
    tavily_api_key="tvly-4aGbK9-N8NCfMgVhHKVJSjBSKCX8zt4txR63kDxHwfKB7KXRW",
    max_results=2
)

agent = create_agent(
    model=llm,
    tools=[web_search]
)

res = agent.invoke({
    "messages": [
        { "role": "system", "content": "你是一个天气问答助手" },
        { "role": "user", "content": "今天北京的天气如何？" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">SystemMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你是一个天气问答助手'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'772b643f-63c0-46e4-ade3-c1a28cb398d9'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气如何？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'5e04515d-ab53-482e-a715-67e97208685c'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:38:53.8495057Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">56835836200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">284180600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1436</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">5913421000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">247</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">50568037000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212ed-6313-7fa2-b943-fec5bc8e0791-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'tavily_search'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'query'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京天气'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'3f631b8a-c8de-49da-a918-663e613bfdb9'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1436</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">247</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1683</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'{"query": "北京天气", "follow_up_questions": null, "answer": null, "images": [], "results": </span>
<span style="color: #008000; text-decoration-color: #008000">[{"url": "https://tianqi.so.com/weather", "title": "【北京天气预报】北京天气预报7天,10天,15天_全国天气网", </span>
<span style="color: #008000; text-decoration-color: #008000">"content": "&lt;!--THE END--&gt;\\n\\n- 周日 (12-06)阴-5/1℃西南风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周一 </span>
<span style="color: #008000; text-decoration-color: #008000">(12-07)晴转阴-4/2℃北风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周二 (12-08)阴转多云-10/-1℃东北风 3-5级\\n\\n&lt;!--THE </span>
<span style="color: #008000; text-decoration-color: #008000">END--&gt;\\n\\n- 周三 (12-09)晴-10/-3℃西北风 微风\\n\\n15日天气\\n\\n今日天气\\n\\n明日天气\\n\\n天气：晴 </span>
<span style="color: #008000; text-decoration-color: #008000">9℃\\n\\n体感：6℃\\n\\n风向：南风\\n\\n风力：2级\\n\\n气压：1007\\n\\n湿度：26%\\n\\n日出：07:11\\n\\n日落：16:51\\n</span>
<span style="color: #008000; text-decoration-color: #008000">\\n11时\\n\\n14时\\n\\n15时\\n\\n17时\\n\\n18时\\n\\n20时\\n\\n21时\\n\\n23时\\n\\n南风\\n\\n2级\\n\\n东北风\\n\\n</span>
<span style="color: #008000; text-decoration-color: #008000">微风\\n\\n北风\\n\\n天气：多云\\n\\n温度：2~13℃\\n\\n风向：西南风\\n\\n风力：微风\\n\\n00时\\n\\n02时\\n\\n03时\\n\</span>
<span style="color: #008000; text-decoration-color: #008000">\n05时\\n\\n06时\\n\\n08时\\n\\n09时\\n\\n西南风\\n\\n天气条件极不易诱发过敏，可放心外出，享受生活。\\n\\n建议着厚</span>
<span style="color: #008000; text-decoration-color: #008000">外套加毛衣等服装。年老体弱者宜着大衣、呢外套加羊毛衫。\\n\\n较适合垂钓，但天气稍凉，会对垂钓产生一定的影响。 [...] </span>
<span style="color: #008000; text-decoration-color: #008000">9\\n\\n空气 良南风 2级\\n\\n- 今天 (11-25)晴转多云-1/10℃东北风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 明天 </span>
<span style="color: #008000; text-decoration-color: #008000">(11-26)多云2/13℃西南风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周五 (11-27)晴转多云-1/10℃西北风 微风\\n\\n&lt;!--THE </span>
<span style="color: #008000; text-decoration-color: #008000">END--&gt;\\n\\n- 周六 (11-28)晴-1/9℃西南风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周日 (11-29)晴1/12℃南风 微风\\n\\n&lt;!--THE </span>
<span style="color: #008000; text-decoration-color: #008000">END--&gt;\\n\\n- 周一 (11-30)晴1/13℃南风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周二 (12-01)晴-1/12℃北风 微风\\n\\n&lt;!--THE </span>
<span style="color: #008000; text-decoration-color: #008000">END--&gt;\\n\\n- 周三 (12-02)阴0/9℃东风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周四 (12-03)阵雨转阴0/8℃东南风 </span>
<span style="color: #008000; text-decoration-color: #008000">微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周五 (12-04)阴转雨夹雪0/8℃东风 微风\\n\\n&lt;!--THE END--&gt;\\n\\n- 周六 </span>
<span style="color: #008000; text-decoration-color: #008000">(12-05)阴-5/2℃北风 微风\\n\\n&lt;!--THE END--&gt; [...] </span>
<span style="color: #008000; text-decoration-color: #008000">昼夜温差很大，易发生感冒，请注意适当增减衣服，加强自我防护避免感冒。\\n\\n属中等强度紫外线辐射天气，外出时建议涂擦S</span>
<span style="color: #008000; text-decoration-color: #008000">PF高于15、PA+的防晒护肤品...\\n\\n较适宜洗车，未来一天无雨，风力较小，擦洗一新的汽车至少能保持一天。\\n\\n天气较好</span>
<span style="color: #008000; text-decoration-color: #008000">，无雨水困扰，较适宜进行各种运动，但因气温较低，在户外运动请注意增...\\n\\n天气较好，您在出门的时候无须带雨伞。\\n\</span>
<span style="color: #008000; text-decoration-color: #008000">\n限行时间：7:00-20:00（工作日）。限行范围：五环路以内道路（不含五...\\n\\n昼夜温差较大，较易发生感冒，请适当增减衣</span>
<span style="color: #008000; text-decoration-color: #008000">服。体质较弱的朋友请注意防护。\\n\\n天气较好，不会降水，因此您可放心出门，无须带雨伞。", "score": 0.75328517, </span>
<span style="color: #008000; text-decoration-color: #008000">"raw_content": null, "id": "fb9ddc-00"}, {"url": "https://weather.yahoo.com/cn/beijing/beijing", "title": "Beijing,</span>
<span style="color: #008000; text-decoration-color: #008000">CN Weather Forecast, Conditions, and Maps – Yahoo Weather", "content": "Powered by\\n\\nAccuweather </span>
<span style="color: #008000; text-decoration-color: #008000">logo\\n\\nChina\\n\\n# Beijing\\n\\n32°\\n\\nRealFeel® 32°\\n\\nMostly Sunny today with a high of 47°F and a low of</span>
<span style="color: #008000; text-decoration-color: #008000">22°F.\\n\\nH\\n\\n47°\\n\\nL\\n\\n22°\\n\\n7:09 AM\\n\\n4:53 PM\\n\\n## Next 8 days\\n\\n100%\\n\\n1 </span>
<span style="color: #008000; text-decoration-color: #008000">in+/hr\\n\\n50%\\n\\n0.5 in/hr\\n\\nPrecipitation\\n\\nChance\\n\\nRate\\n\\nWind\\n\\nMPH\\n\\n## </span>
<span style="color: #008000; text-decoration-color: #008000">Conditions\\n\\nHumidity\\n\\nVery dry · 35%\\n\\nAir quality\\n\\nGood · 67 UAQI\\n\\nPeak UV tomorrow\\n\\nLow · </span>
<span style="color: #008000; text-decoration-color: #008000">2 UV\\n\\nPressure\\n\\nHigh\\n\\nVisibility\\n\\nLow\\n\\nMoon\\n\\nWaxing gibbous\\n\\nSource: Includes air </span>
<span style="color: #008000; text-decoration-color: #008000">quality data from Google\\n\\nA folded map with a location pin marking a spot", "score": 0.7490872, "raw_content": </span>
<span style="color: #008000; text-decoration-color: #008000">null, "id": "642436-01"}], "response_time": 0.9, "request_id": "11ab4639-83f9-46ba-af96-e9f3c3bb4708"}'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'tavily_search'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'af39bb53-4ca6-48f5-9378-82f08534060f'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'3f631b8a-c8de-49da-a918-663e613bfdb9'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气情况如下：\n\n**实时天气**  \n- 天气：晴转多云  \n- 温度：-1℃ ~ 10℃  \n- </span>
<span style="color: #008000; text-decoration-color: #008000">风力：东北风 3-5级  \n- 湿度：26%  \n- 紫外线：中等强度，建议使用SPF15+防晒霜  \n\n**今日提示**  \n1. </span>
<span style="color: #008000; text-decoration-color: #008000">**穿衣建议**：昼夜温差大，需注意保暖，建议穿厚外套或毛衣。  \n2. </span>
<span style="color: #008000; text-decoration-color: #008000">**出行建议**：天气较好，无雨，可放心外出，无需带伞。  \n3. **健康提示**：空气良，但注意保暖以防感冒。  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n**未来几天趋势**  \n- 周一（12-07）晴转阴，气温-4℃ ~ 2℃  \n- 周二（12-08）阴转多云，气温-10℃ ~ -1℃  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n如需更详细的小时级预报或生活建议，可以进一步查询哦！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:40:53.6751859Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">117370465100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">275599300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2894</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">6597068000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">461</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">110460750000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212ee-4aae-7192-ac07-dddf48c1a2f0-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">2894</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">461</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">3355</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



#### 绑定多个工具

##### 未定义工具，获取不到信息


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_weather(city: str) -> str:
    """天气查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 天气查询结果
    """
    return city + "是个晴天。"

res = agent.invoke({
    "messages": [
        { "role": "system", "content": "你是一个问答助手" },
        { "role": "user", "content": "今天北京的天气如何？有什么新闻？" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">SystemMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你是一个问答助手'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'ca7a625c-7efb-48a7-8125-eec4be14eba5'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气如何？有什么新闻？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'a0d868a5-5f8a-4a0f-8abc-ec688a7af135'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:51:19.6255667Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">28587687200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">325557500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">169</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1119920000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">153</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">26873770000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212f9-329b-7f23-a80e-4ebe0a5b4407-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'f7a37fa3-fcec-4e54-82d9-daacba1fccef'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">169</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">153</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">322</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京是个晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'84f6b455-aec3-490f-8691-988b33084393'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'f7a37fa3-fcec-4e54-82d9-daacba1fccef'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京今天是晴天，天气晴朗，适合外出活动。不过目前没有新闻查询工具，无法提供最新的新闻资讯，建议</span>
<span style="color: #008000; text-decoration-color: #008000">您查看新闻网站或新闻应用获取最新消息。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:51:53.2556705Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">33623045100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">303121400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">205</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">469816000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">183</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">32843940000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212f9-a24d-79a0-ac5d-b2f934200d84-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">205</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">183</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">388</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



##### 定义新闻查询工具
定义了新闻查询工具，Agent会去调用


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_weather(city: str) -> str:
    """天气查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 天气查询结果
    """
    return city + "是个晴天。"

@tool
def get_news(city: str) -> str:
    """新闻查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 城市相关新闻
    """
    return city + "人咬狗。"

agent = create_agent(
    model=llm,
    tools=[get_weather, get_news]
)

res = agent.invoke({
    "messages": [
        { "role": "system", "content": "你是一个问答助手" },
        { "role": "user", "content": "今天北京的天气如何？有什么新闻？" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">SystemMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'你是一个问答助手'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'95724f42-94df-4930-a211-6c0f6e819ec7'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气如何？有什么新闻？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c07c20b5-626a-409c-9f18-b53f0e0cbb95'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:55:11.5450973Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">26305557400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">277546400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">231</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">826562000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">144</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">25169859000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212fc-c575-7f83-b929-6d4733d1a35e-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'527af535-a444-4220-af02-79e859496bf9'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_news'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'54b9d7b3-ebfd-4a50-ab1d-870aac0bcec3'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">231</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">144</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">375</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京是个晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8ad0e405-53b7-414f-884b-14f0bc16e7ae'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'527af535-a444-4220-af02-79e859496bf9'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京人咬狗。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_news'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'4cfdb0ba-2bfa-40c2-a55b-423eb7b9b6a3'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'54b9d7b3-ebfd-4a50-ab1d-870aac0bcec3'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气是晴天，阳光明媚，适合外出活动。关于新闻，目前北京发生了一件有趣的事情——“北京人</span>
<span style="color: #008000; text-decoration-color: #008000">咬狗”，这可能是一则当地发生的趣闻或突发事件，建议关注权威媒体获取更多细节。需要我帮你查询更具体的信息吗？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T13:55:56.0325923Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">44477492000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">301605000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">295</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">527730000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">250</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">43642784000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a212fd-2c3f-7ac1-b820-2b56b8d61062-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">295</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">250</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">545</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



*注意*：工具太多会产生混淆，一般2-5个工具最佳。

#### 工具调用流程

Langchain中的Agent本质上是经典的ReAct结构：一个具备`思考-行动-观察`不断循环的自主工作者。
```
用户问题 → AI思考 → 调用工具 → 观察结果 → 继续思考 → ... → 最终结果
```

当用户提出一个复杂需求时，Agent会先理解任务、规划步骤、使用合适的工具（如网络搜索、查询数据库等）获取信息，Agent会在一个循环中`反复调用模型和工具`，直到某次模型输出中`不再包含工具调用`则结束，最后综合所有信息给出最终答案。

以一个复杂问题“当前国内面积最大的省是哪个并计算占比”为例：
1. 输入解析与初始推理
   - 输入：“当前国内面积最大的省是哪个并计算占比”
   - 推理：LLM经过分析后认为：要知道国内面积最大的省，需要查询国内所有省的面积，需要使用搜素工具。
2. 第一次行动与观察
   - 行动：Agent调用`search_area`工具，参数为`中国`
   - 观察：工具返回结果：总面积约960万平方千米\n新疆维吾尔自治区：约 166.00 万平方公里\n西藏自治区：约 122.84 万平方公里\n内蒙古自治区：约 118.30 万平方公里...
3. 迭代推理
   - 推理：LLM根据搜索结果分析：新疆维吾尔自治区的面积最大为166.00 万平方公里，国内的总面积约960万平方千米，现在需要进行计算才能回答用户的问题
4. 第二次行动与观察
   - 行动：Agent调用`calculate_percent`工具，参数为`numerator: 166, denominator: 960`
   - 观察：工具返回结果：占比为`17.3%`
5. 最终输出
   - 推理：LLM综合所有信息后认为：已获取所需信息，可以生成最终答案
   - 行动：模型生成最终答案，不再调用工具

##### 重试机制
在工具调用结果不满足要求时，自主重试


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

flag = 0

@tool
def get_weather(city: str) -> str:
    """天气查询工具

    Args:
        city (str): 城市名称

    Returns:
        str: 天气查询结果
    """
    global flag
    flag+=1
    if flag < 3:
        return "TEMP_UNAVAILABLE: 天气服务咱不可用，请稍后重试！"
    return city + "是个晴天。"

agent = create_agent(
    model=llm,
    tools=[get_weather]
)

res = agent.invoke({
    "messages": [
        { "role": "system", "content": """
         你是一个天气问答助手。
         当工具返回以'TEMP_UNAVAILABLE:'开头的结果时，说明是临时故障，不要立即放弃；你应该再次调用同一个工具，最多重试3次。
         如果 3 次后仍失败，再向用户说明服务暂时不可用。
         """ },
        { "role": "user", "content": "今天北京的天气如何？" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">SystemMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"\n         你是一个天气问答助手。\n         </span>
<span style="color: #008000; text-decoration-color: #008000">当工具返回以'TEMP_UNAVAILABLE:'开头的结果时，说明是临时故障，不要立即放弃；你应该再次调用同一个工具，最多重试3次。\</span>
<span style="color: #008000; text-decoration-color: #008000">n         如果 3 次后仍失败，再向用户说明服务暂时不可用。\n         "</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'916b2fbd-5a05-4c84-a267-fa2cff8e0caa'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气如何？'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'88e0baeb-c72a-49c0-8794-95c17061d998'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T14:33:12.6180095Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">31309284900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">279003300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">227</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">410654000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">173</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">30579770000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2131f-805a-72f2-a4f6-b913141a81e7-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b907e66b-fc70-4f59-a0ab-9acb295b8618'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">227</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">173</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">400</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'TEMP_UNAVAILABLE: 天气服务咱不可用，请稍后重试！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'9d0d863a-4fa9-42d9-b468-2aef76426b83'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'b907e66b-fc70-4f59-a0ab-9acb295b8618'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T14:33:36.37296Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">23747890400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">325625900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">276</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">523758000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">125</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">22892299000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2131f-faaf-7e22-994c-c88e46abb835-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'4c8b0d27-403f-43a5-bb41-f4fedc4752f5'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">276</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">125</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">401</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'TEMP_UNAVAILABLE: 天气服务咱不可用，请稍后重试！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'e34bce2d-054d-4381-8862-46204c13a239'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'4c8b0d27-403f-43a5-bb41-f4fedc4752f5'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T14:34:03.3381342Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">26958719500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">313722300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">325</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">579316000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">149</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">26059379000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21320-5779-7692-a1bc-d5f7f946cc50-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'city'</span>: <span style="color: #008000; text-decoration-color: #008000">'北京'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'a87602bd-4dbb-47e5-b89f-a1728daf7065'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">325</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">149</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">474</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'北京是个晴天。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'get_weather'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'d26c166b-f3b6-463f-8984-d6dd5d827bc6'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'a87602bd-4dbb-47e5-b89f-a1728daf7065'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'今天北京的天气晴朗，适合外出活动，记得防晒哦！'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T14:34:31.8397616Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">28494626400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">309845100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">361</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">455375000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">154</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">27721616000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21320-c0cf-7e93-9cf6-6f518fcc4706-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">361</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">154</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">515</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>
<span style="font-weight: bold">}</span>
</pre>



模型前两次调用失败，第三次获取结果。

上述代码只是演示，实际使用中使用`config.recursion_limit`进行设置。


```python
agent.invoke({"messages": []}, config={ "recursion_limit": 3})
```

### 2.2 动态绑定工具


```python

```

## 三、结构化输出
通过`response_format`设置期望的输出模式（Schema）。当LLM生成结构化数据时，系统会自动捕获、验证并将结果存储在Agent状态的`structured_response`中。

`response_format`支持四种不同的策略设置方式：

### 3.1 ProviderStrategy


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ProviderStrategy
from pydantic import BaseModel, Field
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """输出信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")
    job: str = Field(description="工作")

agent = create_agent(
    model=llm,
    response_format=ProviderStrategy(UserInfoModel)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'51e898ca-d960-479e-a12f-123a2d05ff08'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'{\n  "name": "小明",\n  "age": "",\n  "job": "AI应用工程师"\n}'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T15:29:46.1098752Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">52900963400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">301089900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">269</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1187282000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">26</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">5046534000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21352-f3d3-7aa3-ac6c-887cc7ebb269-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">269</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">26</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">295</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">OutputInfo</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>, <span style="color: #808000; text-decoration-color: #808000">job</span>=<span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



### 3.2 ToolStrategy


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")
    job: str = Field(description="工作")

@tool
def get_job_info(job: str) -> str:
    """工作信息查询工具。当大模型发现给定的上下文中缺少必要的工作信息，需要去互联网上查询时，才会调用这个工具。

    Args:
        job (str): 工作名称

    Returns:
        str: 工作信息查询结果
    """
    return f"未查询到关于{job}的信息。"

agent = create_agent(
    model=llm,
    tools=[get_job_info],
    response_format=ToolStrategy(UserInfoModel)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8469a358-fc2b-4439-a7af-ff1bb009b36c'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'{\n  "name": "小明",\n  "age": "27",\n  "job": "AI应用工程师"\n}'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:23:37.4346481Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">61875788300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">416031400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">262</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">184939000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">326</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">61212143000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a213f1-fc22-7173-b83c-95e901cd2c3c-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">262</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">326</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">588</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>
<span style="font-weight: bold">}</span>
</pre>



ToolStrategy通过`Function Calling`实现结构化输出，所有在消息列表中会追加一条ToolMessage，但是实际上并没有实际的工具执行，是一条伪消息。

配置参数：
```python
class ToolStrategy(Generic[SchemaT]):
    schema: type[SchemaT]
    tool_message_content: str | None
    handle_errors: Union[bool, str, type[Exception], tuple[type[Exception],
    ...], Callable[[Exception], str]]
```
- schema（必需）：支持`Pydantic`、`TypedDict`、`JSON Schema`、`数据类（@dataclass）`，同时支持联合数据类型`Union[类型1,类型2]`
- tool_message_content（可选）：用于定义生成结构化输出时，会话历史中记录的提示信息。默认使用展示输出数据的标准响应语句。
- handle_erors（可选）：用于指定数据校验失败时的重试策略，默认`True`

#### 结构化数据：Schema

##### Pydantic类型


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")
    job: str = Field(description="工作")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(UserInfoModel)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'d585ad7c-cbac-485f-954b-e8fa32fa6bc5'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:27:15.6880484Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">56073751300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">278123500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">171</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">701274000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">309</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">55069356000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a213f5-675c-7a72-b405-10532eb1a667-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'6632c669-5525-4f58-aaf4-30412198da9d'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">171</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">309</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">480</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: name='小明' age='27岁' job='AI应用工程师'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'43e6bbf6-6620-4741-b730-fe7d6f2f166c'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'6632c669-5525-4f58-aaf4-30412198da9d'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27岁'</span>, <span style="color: #808000; text-decoration-color: #808000">job</span>=<span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



##### TypedDict


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from langchain.agents.structured_output import ToolStrategy
from typing import TypedDict, Annotated
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(TypedDict):
    """人员信息"""
    name: Annotated[str, ..., "姓名"]
    age: Annotated[str, ..., "年龄"]
    job: Annotated[str, ..., "工作"]

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(UserInfoModel)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c2866cb0-7df7-4f4b-bce0-e8e3a2d41a10'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:26:17.3869806Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">48861192500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">282740700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">159</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">886671000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">273</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">47659445000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a213f4-9fcb-7333-abe4-b90967e8a348-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'2ba164dd-7500-4859-a039-6d7dca241650'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">159</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">273</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">432</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: {'name': '小明', 'age': '27', 'job': 'AI应用工程师'}"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'89310122-a329-433a-8586-3ddeb122a8a7'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'2ba164dd-7500-4859-a039-6d7dca241650'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



##### jsonschema


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

json_schema = {
    "title": "UserInfoModel",
    "description": "人员信息",
    "type": "object",
    "properties": {
        "name": {
            "description": "姓名",
            "type": "string"
        },
        "age": {
            "description": "年龄",
            "type": "string"
        },
        "job": {
            "description": "工作",
            "type": "string"
        },
    },
    "required": [
        "name",
        "age",
        "job"
    ]
}

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(json_schema)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'3a54282f-a8d2-477a-b4e0-37e1dc2d276a'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:30:56.2577977Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">40914916200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">325013200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">171</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">387784000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">233</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">40141390000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a213f9-002c-7af1-9bb6-55b127efec7b-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'da2bc805-9710-4f69-9426-494154261d08'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">171</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">233</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">404</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: {'job': 'AI应用工程师', 'name': '小明', 'age': '27岁'}"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'2871e2b4-65b6-48c9-913a-5ad1194d7346'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'da2bc805-9710-4f69-9426-494154261d08'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



##### @dataclass


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from dataclasses import dataclass
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@dataclass
class UserInfoModel(TypedDict):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")
    job: str = Field(description="工作")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(UserInfoModel)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'e78865f6-fa22-494f-8eae-f937f3989be8'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:33:46.4978311Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">45906432500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">287234800</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">159</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">369121000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">252</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">45189625000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a213fb-85ad-7223-8917-6e2669019297-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'8536cac0-9c5c-4a75-bb2c-b0180ba955ac'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">159</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">252</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">411</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: {'name': '小明', 'age': '27', 'job': 'AI应用工程师'}"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'635e3a91-9b18-45e9-a337-fb0d697e0ab4'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'8536cac0-9c5c-4a75-bb2c-b0180ba955ac'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>
<span style="font-weight: bold">}</span>
</pre>



##### 多schema联合模式


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from typing import Union
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

class JobInfoModel(BaseModel):
    """工作详情"""
    job_name: str = Field(description="工作名称")
    job_detail: str = Field(description="工作描述")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(Union[UserInfoModel, JobInfoModel])
)
rprint(agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
}))
rprint(agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：AI应用工程师是将大模型与 AI 算法能力落地到实际产品、业务流程与系统架构中的工程角色，侧重应用开发与场景实现，而非从零训练底层大模型。" }
    ]
}))
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'81e51317-5bcf-46de-8cd7-c53babb03b79'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:56:32.3342257Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">58603684100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">280568500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1061473000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">334</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">57222109000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21410-2b60-7d92-ac46-00bb3d7e9c2c-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'8dbf1339-0389-47ec-bf50-7d9aaabad223'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'job_detail'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'5c69275c-d63a-48be-898c-acd75c3af469'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">334</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">552</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'Error: Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) </span>
<span style="color: #008000; text-decoration-color: #008000">when only one is expected.\n Please fix your mistakes.'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'4f235cc0-02d3-4879-bc7d-a61f2cc3a9c2'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'8dbf1339-0389-47ec-bf50-7d9aaabad223'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'Error: Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) </span>
<span style="color: #008000; text-decoration-color: #008000">when only one is expected.\n Please fix your mistakes.'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c54258e5-5f7f-457a-ab6a-355638a82303'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'5c69275c-d63a-48be-898c-acd75c3af469'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:59:10.5523928Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">158213173200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">310324000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">339</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">747244000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">873</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">157124849000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21411-1051-7e80-bdc6-c9d562435c6b-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'ad5218c9-6786-4f2c-b28a-699f5da290a8'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">339</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">873</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1212</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: name='小明' age='27'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'42d3e55f-70db-4bad-aeab-0443372585a9'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'ad5218c9-6786-4f2c-b28a-699f5da290a8'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>




<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：AI应用工程师是将大模型与 AI </span>
<span style="color: #008000; text-decoration-color: #008000">算法能力落地到实际产品、业务流程与系统架构中的工程角色，侧重应用开发与场景实现，而非从零训练底层大模型。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'c8b2e3a4-651e-439e-807d-ad01946f1ce7'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:59:50.8829288Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">40302519000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">316294700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">252</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">561157000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">224</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">39355995000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21413-7a70-7303-b39b-f9450472abd5-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span>
                        <span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>,
                        <span style="color: #008000; text-decoration-color: #008000">'job_detail'</span>: <span style="color: #008000; text-decoration-color: #008000">'将大模型与 AI </span>
<span style="color: #008000; text-decoration-color: #008000">算法能力落地到实际产品、业务流程与系统架构中的工程角色，侧重应用开发与场景实现，而非从零训练底层大模型'</span>
                    <span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'257841be-4bac-4a3c-a680-45f3ddc95030'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">252</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">224</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">476</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: job_name='AI应用工程师' job_detail='将大模型与 AI </span>
<span style="color: #008000; text-decoration-color: #008000">算法能力落地到实际产品、业务流程与系统架构中的工程角色，侧重应用开发与场景实现，而非从零训练底层大模型'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'dee69028-c0bd-4378-ba69-241ba45b15a4'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'257841be-4bac-4a3c-a680-45f3ddc95030'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">JobInfoModel</span><span style="font-weight: bold">(</span>
        <span style="color: #808000; text-decoration-color: #808000">job_name</span>=<span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>,
        <span style="color: #808000; text-decoration-color: #808000">job_detail</span>=<span style="color: #008000; text-decoration-color: #008000">'将大模型与 AI </span>
<span style="color: #008000; text-decoration-color: #008000">算法能力落地到实际产品、业务流程与系统架构中的工程角色，侧重应用开发与场景实现，而非从零训练底层大模型'</span>
    <span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



*注意*：
- ToolStrategy允许指定多个类型`Union[UserInfoModel, JobInfoModel]`，但是最终只会转换成一种结构化类型输出。
- 当ToolStrategy通过`Union[UserInfoModel, JobInfoModel]`指定多个类型时，在内部调用生成结构化类型工具会报错：
  - handle_errors=True时，会生成一个`ToolMessage`，明确告诉LLM`Error: Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) when only one is expected.\n Please fix your mistakes.`，LLM收到这个精准的反馈后，会重新进行推理，最终选择并输出一个最符合要求的`Schema`。
  - handle_errors=False时，执行代码直接报错

#### 自定义工具消息：tool_message_content
用于定制`ToolMessage`中的`content`内容，将执行内容写入对话历史的提示信息。

在不使用的情况下，返回：`"Returning structured response: {'name': '小明', 'age': '27', 'job': 'AI应用工程师'}"`这样的具体消息，但设置后则会显示预设置好的确认信息，如`"已成功抽取信息。"`

优点：
- 用`自然语言`替换原始数据
- 用简短的确认信息替代可能很长的数据块，减少`token消耗`

*注意*：由于ToolStrategy在消息列表中追加的ToolMessage只是一条伪消息，所以不会影响最后提取的结构化数据，`structured_response`中的数据不变。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")
    job: str = Field(description="工作")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(UserInfoModel, tool_message_content="已成功抽取信息。")
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6cf3a563-a1a7-4161-9e3e-e050030565c4'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T18:49:35.5556587Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">46045399600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">282872300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">171</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">181969000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">245</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">45441307000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2140a-0064-78e0-a358-81369b0f4b85-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'675b6cdb-173e-4d5f-86a6-b1ef3571a545'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">171</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">245</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">416</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'已成功抽取信息。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'6cb3fd70-6cba-40e1-a93e-ba856f8405b4'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'675b6cdb-173e-4d5f-86a6-b1ef3571a545'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #808000; text-decoration-color: #808000">job</span>=<span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



#### 错误处理：handle_errors

##### True/False/String

###### handle_errors=True
模型接收到错误反馈后，再次生成新的调用请求，直至成功或达到内部的最大重试次数


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from typing import Union
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

class JobInfoModel(BaseModel):
    """工作详情"""
    job_name: str = Field(description="工作名称")
    job_detail: str = Field(description="工作描述")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(
        Union[UserInfoModel, JobInfoModel],
        handle_errors=True
    )
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'048bac90-d570-4a12-b4a5-3f8d7823b270'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:11:34.1533258Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">87263189900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">297294500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1500455000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">463</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">85408345000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2141d-7e28-7cf0-9c86-29224f7c516c-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'79c97397-294d-4b1a-987b-02b2812283d6'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'334fc068-df59-4e76-ab25-44f7c1cbd638'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">463</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">681</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'Error: Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) </span>
<span style="color: #008000; text-decoration-color: #008000">when only one is expected.\n Please fix your mistakes.'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'51962e18-6d98-427b-9164-65330780ec20'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'79c97397-294d-4b1a-987b-02b2812283d6'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'Error: Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) </span>
<span style="color: #008000; text-decoration-color: #008000">when only one is expected.\n Please fix your mistakes.'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'d0f85a6d-178f-4ce3-ba54-9596e89be337'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'334fc068-df59-4e76-ab25-44f7c1cbd638'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:14:06.4377912Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">152280133500</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">313932400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">337</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">725442000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">818</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">151193070000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2141e-d30b-7d13-aa09-141090f622ab-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'7ff6100e-6b92-487c-9d8c-1024e66a073e'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">337</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">818</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1155</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: name='小明' age='27岁'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'a0cf7651-2815-4c92-89b1-dd41537680df'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'7ff6100e-6b92-487c-9d8c-1024e66a073e'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



###### handle_errors=False
不会进行重试，直接报错


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from typing import Union
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

class JobInfoModel(BaseModel):
    """工作详情"""
    job_name: str = Field(description="工作名称")
    job_detail: str = Field(description="工作描述")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(
        Union[UserInfoModel, JobInfoModel],
        handle_errors=False
    )
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


    ---------------------------------------------------------------------------

    MultipleStructuredOutputsError            Traceback (most recent call last)

    Cell In[15], line 33
         29         handle_errors=False
         30     )
         31 )
         32 
    ---> 33 res = agent.invoke({
         34     "messages": [
         35         { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
         36     ]
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:3913, in Pregel.invoke(self, input, config, context, stream_mode, print_mode, output_keys, interrupt_before, interrupt_after, durability, control, version, **kwargs)
       3910             chunks.append(chunk)
       3911 else:
       3912     # v1: collect interrupts from updates stream
    -> 3913     for chunk in self.stream(
       3914         input,
       3915         config,
       3916         context=context,
       3917         stream_mode=(
       3918             ["updates", "values"] if stream_mode == "values" else stream_mode
       3919         ),
       3920         print_mode=print_mode,
       3921         output_keys=output_keys,
       3922         interrupt_before=interrupt_before,
       3923         interrupt_after=interrupt_after,
       3924         durability=durability,
       3925         control=control,
       3926         **kwargs,
       3927     ):
       3928         if stream_mode == "values":
       3929             if len(chunk) == 2:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:2967, in Pregel.stream(self, input, config, context, stream_mode, print_mode, output_keys, interrupt_before, interrupt_after, durability, control, subgraphs, debug, version, **kwargs)
       2965 for task in loop.match_cached_writes():
       2966     loop.output_writes(task.id, task.writes, cached=True)
    -> 2967 for _ in runner.tick(
       2968     [t for t in loop.tasks.values() if not t.writes],
       2969     timeout=self.step_timeout,
       2970     get_waiter=get_waiter,
       2971     schedule_task=loop.accept_push,
       2972 ):
       2973     # emit output
       2974     yield from _output(
       2975         stream_mode,
       2976         print_mode,
       (...)   2982         _state_mapper,
       2983     )
       2984 loop.after_tick()
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_runner.py:207, in PregelRunner.tick(self, tasks, reraise, timeout, retry_policy, get_waiter, schedule_task)
        205 scheduled_error_handler = False
        206 try:
    --> 207     run_with_retry(
        208         t,
        209         retry_policy,
        210         configurable={
        211             CONFIG_KEY_CALL: partial(
        212                 _call,
        213                 weakref.ref(t),
        214                 retry_policy=retry_policy,
        215                 futures=weakref.ref(futures),
        216                 schedule_task=schedule_task,
        217                 submit=self.submit,
        218             ),
        219         },
        220     )
        221     self.commit(t, None)
        222 except Exception as exc:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_retry.py:617, in run_with_retry(task, retry_policy, configurable)
        615     task.writes.clear()
        616     # run the task
    --> 617     return task.proc.invoke(task.input, config)
        618 except ParentCommand as exc:
        619     ns: str = config[CONF][CONFIG_KEY_CHECKPOINT_NS]
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\_internal\_runnable.py:707, in RunnableSeq.invoke(self, input, config, **kwargs)
        705     # run in context
        706     with set_config_context(config, run) as context:
    --> 707         input = context.run(step.invoke, input, config, **kwargs)
        708 else:
        709     input = step.invoke(input, config)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\_internal\_runnable.py:447, in RunnableCallable.invoke(self, input, config, **kwargs)
        445         run_manager.on_chain_end(ret)
        446 else:
    --> 447     ret = self.func(*args, **kwargs)
        448 if self.recurse and isinstance(ret, Runnable):
        449     return ret.invoke(input, config)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:1483, in create_agent.<locals>.model_node(state, runtime)
       1481 has_structured_output = initial_response_format is not None
       1482 if wrap_model_call_handler is None:
    -> 1483     model_response = _execute_model_sync(request)
       1484     return _build_commands(model_response, has_structured_output=has_structured_output)
       1486 result = wrap_model_call_handler(request, _execute_model_sync)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:1459, in create_agent.<locals>._execute_model_sync(request)
       1456     output.name = name
       1458 # Handle model output to get messages and structured_response
    -> 1459 handled_output = _handle_model_output(output, effective_response_format)
       1460 messages_list = handled_output["messages"]
       1461 structured_response = handled_output.get("structured_response")
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:1242, in create_agent.<locals>._handle_model_output(output, effective_response_format)
       1238 should_retry, error_message = _handle_structured_output_error(
       1239     exception, effective_response_format
       1240 )
       1241 if not should_retry:
    -> 1242     raise exception
       1244 # Add error messages and retry
       1245 tool_messages = [
       1246     ToolMessage(
       1247         content=error_message,
       (...)   1251     for tc in structured_tool_calls
       1252 ]
    

    MultipleStructuredOutputsError: Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) when only one is expected.

    During task with name 'model' and id '9f9a4c13-098b-2be3-2ee9-6ff1becfd2be'


###### handle_errors=""


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from pydantic import BaseModel, Field
from typing import Union
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

class JobInfoModel(BaseModel):
    """工作详情"""
    job_name: str = Field(description="工作名称")
    job_detail: str = Field(description="工作描述")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(
        Union[UserInfoModel, JobInfoModel],
        handle_errors="数据错误。"
    )
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'36c815ff-4542-4c35-9a8f-04c37dc6192f'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:18:39.1457355Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">155980135400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">292154900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">360271000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">781</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">155278321000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21422-eddb-7a33-bc49-5a381c8f577c-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'412d56e5-c912-4688-b7ff-dc193f998bbe'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'af2a40ad-95d0-4dd0-aeba-c4e89c7f2c2d'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">781</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">999</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'数据错误。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'ddab558b-b25a-4f9d-95a0-ed271b1ca7af'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'412d56e5-c912-4688-b7ff-dc193f998bbe'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'数据错误。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8b2b251f-cf2e-44f3-88f7-3969ddd7a459'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'af2a40ad-95d0-4dd0-aeba-c4e89c7f2c2d'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:21:17.9199501Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">158767163600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">374873000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">288</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">644663000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">821</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">157668415000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21425-4f2e-7261-8a54-244fee380920-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'161ea953-ade9-43fb-a9d1-8110cd83265b'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">288</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">821</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1109</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: name='小明' age='27'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'1d7a8449-6f30-4333-91cc-7bf70451b693'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'161ea953-ade9-43fb-a9d1-8110cd83265b'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



##### 指定异常类型
默认情况下，主要抛出两类异常：`MultipleStructuredOutputsError`与`StructuredOutputValidationError`

- MultipleStructuredOutputsError
  多结构化输出错误，当返回的工具调用请求数量大于1时，抛出该异常，默认情况下LangChain会拦截异常并提醒模型重试。
- StructuredOutputValidationError
  输出结构化验证错误，当输出格式不符合结构化要求时，抛出上述异常。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy, MultipleStructuredOutputsError, StructuredOutputValidationError
from pydantic import BaseModel, Field
from typing import Union
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

class JobInfoModel(BaseModel):
    """工作详情"""
    job_name: str = Field(description="工作名称")
    job_detail: str = Field(description="工作描述")

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(
        Union[UserInfoModel, JobInfoModel],
        handle_errors=[MultipleStructuredOutputsError, StructuredOutputValidationError]
    )
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


    ---------------------------------------------------------------------------

    TypeError                                 Traceback (most recent call last)

    Cell In[17], line 33
         29         handle_errors=[MultipleStructuredOutputsError, StructuredOutputValidationError]
         30     )
         31 )
         32 
    ---> 33 res = agent.invoke({
         34     "messages": [
         35         { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
         36     ]
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:3913, in Pregel.invoke(self, input, config, context, stream_mode, print_mode, output_keys, interrupt_before, interrupt_after, durability, control, version, **kwargs)
       3910             chunks.append(chunk)
       3911 else:
       3912     # v1: collect interrupts from updates stream
    -> 3913     for chunk in self.stream(
       3914         input,
       3915         config,
       3916         context=context,
       3917         stream_mode=(
       3918             ["updates", "values"] if stream_mode == "values" else stream_mode
       3919         ),
       3920         print_mode=print_mode,
       3921         output_keys=output_keys,
       3922         interrupt_before=interrupt_before,
       3923         interrupt_after=interrupt_after,
       3924         durability=durability,
       3925         control=control,
       3926         **kwargs,
       3927     ):
       3928         if stream_mode == "values":
       3929             if len(chunk) == 2:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\main.py:2967, in Pregel.stream(self, input, config, context, stream_mode, print_mode, output_keys, interrupt_before, interrupt_after, durability, control, subgraphs, debug, version, **kwargs)
       2965 for task in loop.match_cached_writes():
       2966     loop.output_writes(task.id, task.writes, cached=True)
    -> 2967 for _ in runner.tick(
       2968     [t for t in loop.tasks.values() if not t.writes],
       2969     timeout=self.step_timeout,
       2970     get_waiter=get_waiter,
       2971     schedule_task=loop.accept_push,
       2972 ):
       2973     # emit output
       2974     yield from _output(
       2975         stream_mode,
       2976         print_mode,
       (...)   2982         _state_mapper,
       2983     )
       2984 loop.after_tick()
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_runner.py:207, in PregelRunner.tick(self, tasks, reraise, timeout, retry_policy, get_waiter, schedule_task)
        205 scheduled_error_handler = False
        206 try:
    --> 207     run_with_retry(
        208         t,
        209         retry_policy,
        210         configurable={
        211             CONFIG_KEY_CALL: partial(
        212                 _call,
        213                 weakref.ref(t),
        214                 retry_policy=retry_policy,
        215                 futures=weakref.ref(futures),
        216                 schedule_task=schedule_task,
        217                 submit=self.submit,
        218             ),
        219         },
        220     )
        221     self.commit(t, None)
        222 except Exception as exc:
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\pregel\_retry.py:617, in run_with_retry(task, retry_policy, configurable)
        615     task.writes.clear()
        616     # run the task
    --> 617     return task.proc.invoke(task.input, config)
        618 except ParentCommand as exc:
        619     ns: str = config[CONF][CONFIG_KEY_CHECKPOINT_NS]
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\_internal\_runnable.py:707, in RunnableSeq.invoke(self, input, config, **kwargs)
        705     # run in context
        706     with set_config_context(config, run) as context:
    --> 707         input = context.run(step.invoke, input, config, **kwargs)
        708 else:
        709     input = step.invoke(input, config)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langgraph\_internal\_runnable.py:447, in RunnableCallable.invoke(self, input, config, **kwargs)
        445         run_manager.on_chain_end(ret)
        446 else:
    --> 447     ret = self.func(*args, **kwargs)
        448 if self.recurse and isinstance(ret, Runnable):
        449     return ret.invoke(input, config)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:1483, in create_agent.<locals>.model_node(state, runtime)
       1481 has_structured_output = initial_response_format is not None
       1482 if wrap_model_call_handler is None:
    -> 1483     model_response = _execute_model_sync(request)
       1484     return _build_commands(model_response, has_structured_output=has_structured_output)
       1486 result = wrap_model_call_handler(request, _execute_model_sync)
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:1459, in create_agent.<locals>._execute_model_sync(request)
       1456     output.name = name
       1458 # Handle model output to get messages and structured_response
    -> 1459 handled_output = _handle_model_output(output, effective_response_format)
       1460 messages_list = handled_output["messages"]
       1461 structured_response = handled_output.get("structured_response")
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:1238, in create_agent.<locals>._handle_model_output(output, effective_response_format)
       1236 tool_names = [tc["name"] for tc in structured_tool_calls]
       1237 exception = MultipleStructuredOutputsError(tool_names, output)
    -> 1238 should_retry, error_message = _handle_structured_output_error(
       1239     exception, effective_response_format
       1240 )
       1241 if not should_retry:
       1242     raise exception
    

    File ~\AppData\Local\Python\pythoncore-3.12-64\Lib\site-packages\langchain\agents\factory.py:655, in _handle_structured_output_error(exception, response_format)
        653         return True, STRUCTURED_OUTPUT_ERROR_TEMPLATE.format(error=str(exception))
        654     return False, ""
    --> 655 return True, handle_errors(exception)
    

    TypeError: 'list' object is not callable

    During task with name 'model' and id '8757087b-f754-f3b2-9d36-4cf32a1d1426'


##### 自定义错误处理类型
指定异常处理函数并返回字符串时，LangChain会在遇到异常时自动重试并将异常处理函数的返回值作为`ToolMessage`的内容。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy, MultipleStructuredOutputsError, StructuredOutputValidationError
from pydantic import BaseModel, Field
from typing import Union
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """人员信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")

class JobInfoModel(BaseModel):
    """工作详情"""
    job_name: str = Field(description="工作名称")
    job_detail: str = Field(description="工作描述")

def custom_handle_error(error: Exception) -> str:
    """自定义错误处理器"""
    
    print(f"捕获到错误类型：{type(error).__name__}")
    print(f"错误详情：{str(error)}")
    if isinstance(error, StructuredOutputValidationError):
        return "数据格式有误，请检查字段是否符合要求。"
    elif isinstance(error, MultipleStructuredOutputsError):
        return "检测到多个响应，请选择最相关的一个进行返回。"
    else:
        return f"Error: {str(error)}"

agent = create_agent(
    model=llm,
    response_format=ToolStrategy(
        Union[UserInfoModel, JobInfoModel],
        handle_errors=custom_handle_error
    )
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```

    捕获到错误类型：MultipleStructuredOutputsError
    错误详情：Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) when only one is expected.
    捕获到错误类型：MultipleStructuredOutputsError
    错误详情：Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) when only one is expected.
    捕获到错误类型：MultipleStructuredOutputsError
    错误详情：Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) when only one is expected.
    捕获到错误类型：MultipleStructuredOutputsError
    错误详情：Model incorrectly returned multiple structured responses (UserInfoModel, JobInfoModel) when only one is expected.
    


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'从这段话中抽取结构化信息：小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'541222ce-1720-4768-98ba-edec5a789ec3'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:31:58.768934Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">142279846100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">288179900</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">326801000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">790</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">141632675000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2142f-5629-7023-a128-2de4e67de322-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0699a471-1c40-44f7-8911-c2963265999d'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'job_detail'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b84ac8fb-bc74-4bbb-9e04-79c50a8ff82a'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">218</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">790</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1008</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'28ebf871-e059-4bf6-8946-277bb18c70bc'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'0699a471-1c40-44f7-8911-c2963265999d'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'9cefa16f-5cd4-460a-a7dd-0127200db98d'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'b84ac8fb-bc74-4bbb-9e04-79c50a8ff82a'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:33:26.4899609Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">87716032000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">376163200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">310</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">710699000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">469</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">86475313000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21431-82b4-73c0-9263-3120a247d157-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'af32b9d9-2532-4e59-b4d5-ff9341918a90'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'job_detail'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b11f27ad-79a9-479c-bf76-287c63b10da9'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">310</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">469</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">779</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'05ba4e4e-e192-445e-81bd-d2ddd893993e'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'af32b9d9-2532-4e59-b4d5-ff9341918a90'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'78c51079-99a5-472f-8f72-a23e5e9da094'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'b11f27ad-79a9-479c-bf76-287c63b10da9'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:34:46.8613587Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">80365584400</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">330013600</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">402</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">679668000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">433</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">79315486000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21432-d95d-74c2-a773-248ddac32a95-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'9ee19ddd-1f21-4617-a021-2db9d17bc449'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'job_detail'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'89d78ee9-4eeb-4678-9cf8-b8c06b8598ab'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">402</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">433</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">835</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8b38b12d-51b9-4ed0-a965-9f844497a540'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'9ee19ddd-1f21-4617-a021-2db9d17bc449'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'910af989-77b3-43a3-9e02-f8bf6799ab43'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'89d78ee9-4eeb-4678-9cf8-b8c06b8598ab'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:36:17.8278703Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">90961717700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">322314700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">494</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">685650000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">489</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">89910668000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21434-1350-74e0-bfbb-d21c52de1e1a-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span>, <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'08944372-62c2-4f83-8485-dc52db3ce760'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>,
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'job_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span>, <span style="color: #008000; text-decoration-color: #008000">'job_detail'</span>: <span style="color: #008000; text-decoration-color: #008000">''</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'466ca659-6ec0-43ee-b829-e33af492b07f'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">494</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">489</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">983</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'f197cd34-9074-4720-a9ce-4b003723dc18'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'08944372-62c2-4f83-8485-dc52db3ce760'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'检测到多个响应，请选择最相关的一个进行返回。'</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'JobInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'121f8664-b6d7-4cd0-9d27-fabf15fb6408'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'466ca659-6ec0-43ee-b829-e33af492b07f'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T19:38:07.4511994Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">109617336300</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">349270200</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">586</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">689995000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">564</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">108570235000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a21435-76a7-77b2-960a-059ca7907ae6-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'0b232e0f-715c-4673-bed4-dec0130e1cff'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">586</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">564</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">1150</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: name='小明' age='27岁'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'1c44ed00-38f6-4ba3-b942-439a361f58ef'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'0b232e0f-715c-4673-bed4-dec0130e1cff'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27岁'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



### 3.3 type/AutoStrategy


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.agents.structured_output import AutoStrategy
from pydantic import BaseModel, Field
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

class UserInfoModel(BaseModel):
    """输出信息"""
    name: str = Field(description="姓名")
    age: str = Field(description="年龄")
    job: str = Field(description="工作")

agent = create_agent(
    model=llm,
    response_format=AutoStrategy(UserInfoModel)
)

res = agent.invoke({
    "messages": [
        { "role": "user", "content": "小明是一位27岁的AI应用工程师" }
    ]
})

rprint(res)
```


<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'messages'</span>: <span style="font-weight: bold">[</span>
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">HumanMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">'小明是一位27岁的AI应用工程师'</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'db7d6e1d-cb01-43e4-8194-9db5949f0f7f'</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">AIMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">''</span>,
            <span style="color: #808000; text-decoration-color: #808000">additional_kwargs</span>=<span style="font-weight: bold">{}</span>,
            <span style="color: #808000; text-decoration-color: #808000">response_metadata</span>=<span style="font-weight: bold">{</span>
                <span style="color: #008000; text-decoration-color: #008000">'model'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'created_at'</span>: <span style="color: #008000; text-decoration-color: #008000">'2026-11-25T16:14:26.6599229Z'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done'</span>: <span style="color: #00ff00; text-decoration-color: #00ff00; font-style: italic">True</span>,
                <span style="color: #008000; text-decoration-color: #008000">'done_reason'</span>: <span style="color: #008000; text-decoration-color: #008000">'stop'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'total_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">32393519700</span>,
                <span style="color: #008000; text-decoration-color: #008000">'load_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">286444100</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">161</span>,
                <span style="color: #008000; text-decoration-color: #008000">'prompt_eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">841544000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_count'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">185</span>,
                <span style="color: #008000; text-decoration-color: #008000">'eval_duration'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">31238953000</span>,
                <span style="color: #008000; text-decoration-color: #008000">'logprobs'</span>: <span style="color: #800080; text-decoration-color: #800080; font-style: italic">None</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_name'</span>: <span style="color: #008000; text-decoration-color: #008000">'qwen3:8b'</span>,
                <span style="color: #008000; text-decoration-color: #008000">'model_provider'</span>: <span style="color: #008000; text-decoration-color: #008000">'ollama'</span>
            <span style="font-weight: bold">}</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'lc_run--01a2137c-2ad8-7b32-aa77-cdc5dd649ee6-0'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_calls</span>=<span style="font-weight: bold">[</span>
                <span style="font-weight: bold">{</span>
                    <span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'args'</span>: <span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'name'</span>: <span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #008000; text-decoration-color: #008000">'age'</span>: <span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #008000; text-decoration-color: #008000">'job'</span>: <span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">}</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'id'</span>: <span style="color: #008000; text-decoration-color: #008000">'b5f8b99f-168a-40e4-b83a-6b6e93d50b33'</span>,
                    <span style="color: #008000; text-decoration-color: #008000">'type'</span>: <span style="color: #008000; text-decoration-color: #008000">'tool_call'</span>
                <span style="font-weight: bold">}</span>
            <span style="font-weight: bold">]</span>,
            <span style="color: #808000; text-decoration-color: #808000">invalid_tool_calls</span>=<span style="font-weight: bold">[]</span>,
            <span style="color: #808000; text-decoration-color: #808000">usage_metadata</span>=<span style="font-weight: bold">{</span><span style="color: #008000; text-decoration-color: #008000">'input_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">161</span>, <span style="color: #008000; text-decoration-color: #008000">'output_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">185</span>, <span style="color: #008000; text-decoration-color: #008000">'total_tokens'</span>: <span style="color: #008080; text-decoration-color: #008080; font-weight: bold">346</span><span style="font-weight: bold">}</span>
        <span style="font-weight: bold">)</span>,
        <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">ToolMessage</span><span style="font-weight: bold">(</span>
            <span style="color: #808000; text-decoration-color: #808000">content</span>=<span style="color: #008000; text-decoration-color: #008000">"Returning structured response: name='小明' age='27' job='AI应用工程师'"</span>,
            <span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'UserInfoModel'</span>,
            <span style="color: #808000; text-decoration-color: #808000">id</span>=<span style="color: #008000; text-decoration-color: #008000">'8a182f5a-fea1-4a72-aaf5-97074142f219'</span>,
            <span style="color: #808000; text-decoration-color: #808000">tool_call_id</span>=<span style="color: #008000; text-decoration-color: #008000">'b5f8b99f-168a-40e4-b83a-6b6e93d50b33'</span>
        <span style="font-weight: bold">)</span>
    <span style="font-weight: bold">]</span>,
    <span style="color: #008000; text-decoration-color: #008000">'structured_response'</span>: <span style="color: #800080; text-decoration-color: #800080; font-weight: bold">UserInfoModel</span><span style="font-weight: bold">(</span><span style="color: #808000; text-decoration-color: #808000">name</span>=<span style="color: #008000; text-decoration-color: #008000">'小明'</span>, <span style="color: #808000; text-decoration-color: #808000">age</span>=<span style="color: #008000; text-decoration-color: #008000">'27'</span>, <span style="color: #808000; text-decoration-color: #808000">job</span>=<span style="color: #008000; text-decoration-color: #008000">'AI应用工程师'</span><span style="font-weight: bold">)</span>
<span style="font-weight: bold">}</span>
</pre>



### 3.4 None

默认配置，不以结构化输出，以自然语言响应用户问题。

## 四、流式输出
`invoke`的用户体验并不好，内部可能经过多次调用，但长时间看不到调用结果。为了解决这种问题，可以采用`流式调用`来解决。

主要通过`agent.stream(stream="")`来指定，有`updates`(默认)、`values`、`messages`、`custom`、`checkpoints`、`tasks`、`debug`。

模式 | 输出内容 | 使用场景
--- | --- | ---
updates | 每个步骤执行后，只增量更新状态中发生变化的内容 | 适用于监控agent执行进度，例如观察Agent决定调用工具、工具执行结果等步骤
valuses | 每个步骤执行后，都会输出完整的状态信息 | 适用于每一步都要获取完整状态、状态持久化场景
messages | 流式返回token以及相关元数据（如来自哪个节点） | 可以用在需要实现打字机效果的场景，如聊天机器人
custom | 通过get_stream_writer在工具或节点内部自定义发送的数据 | 用于输出业务逻辑相关的进度信息（如“已处理10/100条记录”）、自定义日志或指标
checkpoints | 当检查点（checkpoint）被创建时会触发输出，输出包含检查点中的状态 | 适用于需要状态持久化、工作流恢复或分布式执行跟踪的高级场景
tasks | 输出当前task任务开始和结束的时间，包含任务的结果和错误信息 | 适用于监控任务的生命周期
debug | 与tasks模式类似，比task模式多输出任务步骤、时间戳、task类型（task/task_result） | 适用于调试、监控task任务的生命周期

### 4.1 updates
默认输出模式。

每个步骤执行后，只增量更新状态中发生变化的内容，用于监控Agent执行进度，例如观察Agent决定调用哪个工具、工具执行结果等步骤。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_areas() -> dict[str, float]:
    """获取国内所有省的面积

    Returns:
        dict[str, float]: 国内各省面积
    """
    return { "新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003 }

@tool
def get_calc(data: dict[str, float]) -> dict[str, str]:
    """计算百分比

    Args:
        data (dict[str, float]): 需要计算的对象

    Returns:
        dict[str, str]: 计算结果
    """
    total = sum(data.values())
    res = []
    for k, v in data.items():
        res.append({k: f"{(v / total):.2%}"})
    return res

agent = create_agent(
    model=llm,
    tools=[get_areas, get_calc]
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "user", "content": "国内各省面积的占比" }
        ]
    },
    stream_mode="updates"
)
for chunk in chunks:
    print(chunk)
```

    {'model': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T13:46:47.8424419Z', 'done': True, 'done_reason': 'stop', 'total_duration': 30448356400, 'load_duration': 253671100, 'prompt_eval_count': 211, 'prompt_eval_duration': 645431000, 'eval_count': 189, 'eval_duration': 29273535000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2181b-61ae-7620-864f-4d2acf4c295f-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': '6a2cb630-eaae-4709-9cb7-83d63948941e', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400})]}}
    {'tools': {'messages': [ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='f9b0f509-5682-4968-9a64-830e309bbf7b', tool_call_id='6a2cb630-eaae-4709-9cb7-83d63948941e')]}}
    {'model': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T13:48:22.9876962Z', 'done': True, 'done_reason': 'stop', 'total_duration': 95137876200, 'load_duration': 265738200, 'prompt_eval_count': 570, 'prompt_eval_duration': 1474666000, 'eval_count': 577, 'eval_duration': 93388385000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2181b-d8a9-7ee3-b143-34ef6815ce61-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': 'fbff1e3d-df08-47c0-81b7-0f3b9bf34716', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 577, 'total_tokens': 1147})]}}
    {'tools': {'messages': [ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='4fa506a9-8e19-4fd6-9c67-67af2d10f86f', tool_call_id='fbff1e3d-df08-47c0-81b7-0f3b9bf34716')]}}
    {'model': {'messages': [AIMessage(content='以下是中华人民共和国各省面积占比的统计结果（按面积从大到小排序）：\n\n1. **新疆** - 17.25%  \n2. **西藏** - 12.46%  \n3. **内蒙古** - 12.26%  \n4. **青海** - 7.48%  \n5. **四川** - 5.04%  \n6. **甘肃** - 4.41%  \n7. **云南** - 4.08%  \n8. **黑龙江** - 4.88%  \n9. **广西** - 2.46%  \n10. **贵州** - 1.83%  \n11. **陕西** - 2.13%  \n12. **湖南** - 2.19%  \n13. **江西** - 1.73%  \n14. **河南** - 1.73%  \n15. **山东** - 1.64%  \n16. **山西** - 1.62%  \n17. **广东** - 1.86%  \n18. **河北** - 1.96%  \n19. **辽宁** - 1.54%  \n20. **江苏** - 1.11%  \n21. **浙江** - 1.09%  \n22. **湖北** - 1.93%  \n23. **海南** - 0.36%  \n24. **北京** - 0.17%  \n25. **天津** - 0.12%  \n26. **上海** - 0.07%  \n27. **香港** - 0.01%  \n28. **澳门** - 0.00%  \n29. **台湾** - 0.38%  \n\n**注**：  \n- 面积占比基于各省陆地面积计算（不含港澳台特殊行政区）。  \n- 部分省份占比为0%（如澳门）是由于面积极小导致。  \n- 新疆、西藏、内蒙古三地合计占全国面积近32%，是国土面积的核心部分。', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T13:50:19.9585083Z', 'done': True, 'done_reason': 'stop', 'total_duration': 116965018900, 'load_duration': 265170000, 'prompt_eval_count': 1208, 'prompt_eval_duration': 176248000, 'eval_count': 651, 'eval_duration': 116193339000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2181d-4c50-7d42-8199-986f15b53080-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 1208, 'output_tokens': 651, 'total_tokens': 1859})]}}
    

### 4.2 values
每个步骤执行后，都会输出完整的状态信息，即信息是不断增加的，适用于每一步都要获取完整状态、状态持久化场景。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_areas() -> dict[str, float]:
    """获取国内所有省的面积

    Returns:
        dict[str, float]: 国内各省面积
    """
    return { "新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003 }

@tool
def get_calc(data: dict[str, float]) -> dict[str, str]:
    """计算百分比

    Args:
        data (dict[str, float]): 需要计算的对象

    Returns:
        dict[str, str]: 计算结果
    """
    total = sum(data.values())
    res = []
    for k, v in data.items():
        res.append({k: f"{(v / total):.2%}"})
    return res

agent = create_agent(
    model=llm,
    tools=[get_areas, get_calc]
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "user", "content": "国内各省面积的占比" }
        ]
    },
    stream_mode="values"
)
for chunk in chunks:
    print(chunk, end="\n")
```

    {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='9132d5bc-2d53-4aae-ab82-5a72bc5c0c44')]}
    {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='9132d5bc-2d53-4aae-ab82-5a72bc5c0c44'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:50:56.3688192Z', 'done': True, 'done_reason': 'stop', 'total_duration': 29711796200, 'load_duration': 259367000, 'prompt_eval_count': 211, 'prompt_eval_duration': 151348000, 'eval_count': 189, 'eval_duration': 29213934000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-86e0-7d41-bd41-88648d8c6ee2-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'e854fe95-9c99-4f8e-9946-3b8e1430bfcd', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400})]}
    {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='9132d5bc-2d53-4aae-ab82-5a72bc5c0c44'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:50:56.3688192Z', 'done': True, 'done_reason': 'stop', 'total_duration': 29711796200, 'load_duration': 259367000, 'prompt_eval_count': 211, 'prompt_eval_duration': 151348000, 'eval_count': 189, 'eval_duration': 29213934000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-86e0-7d41-bd41-88648d8c6ee2-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'e854fe95-9c99-4f8e-9946-3b8e1430bfcd', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='5f412a88-463e-47b8-b29e-73b06624fc09', tool_call_id='e854fe95-9c99-4f8e-9946-3b8e1430bfcd')]}
    {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='9132d5bc-2d53-4aae-ab82-5a72bc5c0c44'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:50:56.3688192Z', 'done': True, 'done_reason': 'stop', 'total_duration': 29711796200, 'load_duration': 259367000, 'prompt_eval_count': 211, 'prompt_eval_duration': 151348000, 'eval_count': 189, 'eval_duration': 29213934000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-86e0-7d41-bd41-88648d8c6ee2-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'e854fe95-9c99-4f8e-9946-3b8e1430bfcd', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='5f412a88-463e-47b8-b29e-73b06624fc09', tool_call_id='e854fe95-9c99-4f8e-9946-3b8e1430bfcd'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:52:28.3347549Z', 'done': True, 'done_reason': 'stop', 'total_duration': 91959402200, 'load_duration': 274780700, 'prompt_eval_count': 570, 'prompt_eval_duration': 1512473000, 'eval_count': 560, 'eval_duration': 90165973000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-faf6-7f50-86ab-8f28df38f0b4-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '7f9bae9b-090a-44a6-86b4-898bcdfcfbaa', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 560, 'total_tokens': 1130})]}
    {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='9132d5bc-2d53-4aae-ab82-5a72bc5c0c44'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:50:56.3688192Z', 'done': True, 'done_reason': 'stop', 'total_duration': 29711796200, 'load_duration': 259367000, 'prompt_eval_count': 211, 'prompt_eval_duration': 151348000, 'eval_count': 189, 'eval_duration': 29213934000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-86e0-7d41-bd41-88648d8c6ee2-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'e854fe95-9c99-4f8e-9946-3b8e1430bfcd', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='5f412a88-463e-47b8-b29e-73b06624fc09', tool_call_id='e854fe95-9c99-4f8e-9946-3b8e1430bfcd'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:52:28.3347549Z', 'done': True, 'done_reason': 'stop', 'total_duration': 91959402200, 'load_duration': 274780700, 'prompt_eval_count': 570, 'prompt_eval_duration': 1512473000, 'eval_count': 560, 'eval_duration': 90165973000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-faf6-7f50-86ab-8f28df38f0b4-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '7f9bae9b-090a-44a6-86b4-898bcdfcfbaa', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 560, 'total_tokens': 1130}), ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='3de3359f-f65d-40ee-9199-99796b047461', tool_call_id='7f9bae9b-090a-44a6-86b4-898bcdfcfbaa')]}
    {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='9132d5bc-2d53-4aae-ab82-5a72bc5c0c44'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:50:56.3688192Z', 'done': True, 'done_reason': 'stop', 'total_duration': 29711796200, 'load_duration': 259367000, 'prompt_eval_count': 211, 'prompt_eval_duration': 151348000, 'eval_count': 189, 'eval_duration': 29213934000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-86e0-7d41-bd41-88648d8c6ee2-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'e854fe95-9c99-4f8e-9946-3b8e1430bfcd', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='5f412a88-463e-47b8-b29e-73b06624fc09', tool_call_id='e854fe95-9c99-4f8e-9946-3b8e1430bfcd'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:52:28.3347549Z', 'done': True, 'done_reason': 'stop', 'total_duration': 91959402200, 'load_duration': 274780700, 'prompt_eval_count': 570, 'prompt_eval_duration': 1512473000, 'eval_count': 560, 'eval_duration': 90165973000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170c-faf6-7f50-86ab-8f28df38f0b4-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '7f9bae9b-090a-44a6-86b4-898bcdfcfbaa', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 560, 'total_tokens': 1130}), ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='3de3359f-f65d-40ee-9199-99796b047461', tool_call_id='7f9bae9b-090a-44a6-86b4-898bcdfcfbaa'), AIMessage(content='以下是根据国内各省面积计算的占比结果（保留两位小数）：\n\n**各省面积占比排名：**\n1. 新疆 - 17.25%\n2. 西藏 - 12.46%\n3. 内蒙古 - 12.26%\n4. 甘肃 - 4.41%\n5. 四川 - 5.04%\n6. 青海 - 7.48%\n7. 广西 - 2.46%\n8. 云南 - 4.08%\n9. 黑龙江 - 4.88%\n10. 贵州 - 1.83%\n11. 河南 - 1.73%\n12. 江西 - 1.73%\n13. 山东 - 1.64%\n14. 湖北 - 1.93%\n15. 湖南 - 2.19%\n16. 江苏 - 1.11%\n17. 安徽 - 1.45%\n18. 福建 - 1.28%\n19. 辽宁 - 1.54%\n20. 陕西 - 2.13%\n21. 浙江 - 1.09%\n22. 广东 - 1.86%\n23. 北京 - 0.17%\n24. 天津 - 0.12%\n25. 上海 - 0.07%\n26. 台湾 - 0.38%\n27. 海南 - 0.36%\n28. 香港 - 0.01%\n29. 澳门 - 0.00%\n30. 其他 - 0.00%\n\n**说明：**\n- 数据基于各省陆地面积计算（不含港澳台）\n- 澳门、香港面积极小，占比接近0%\n- 新疆、西藏、内蒙古三省区合计占总面积的约31.77%\n- 若需按东中西区域划分或其它分析，可进一步补充说明', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:54:38.5422064Z', 'done': True, 'done_reason': 'stop', 'total_duration': 130202187300, 'load_duration': 279411100, 'prompt_eval_count': 1208, 'prompt_eval_duration': 2604703000, 'eval_count': 687, 'eval_duration': 127312099000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2170e-6233-7630-b8d0-84772a0b3f9e-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 1208, 'output_tokens': 687, 'total_tokens': 1895})]}
    

### 4.3 messages
流式返回token以及相关元数据（如来自哪个节点），可以用在需要实现打字机效果的场景，如聊天机器人。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

agent = create_agent(
    model=llm
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "system", "content": "你是一个问答助手。" },
            { "role": "user", "content": "你能做什么？" }
        ]
    },
    stream_mode="messages"
)
for chunk in chunks:
    print(chunk[0].content, end="", flush=True)
```

    我可以帮助您完成多种任务，包括但不限于：
    
    1. **回答问题**  
       - 解答科学、文化、生活等领域的疑问  
       - 提供逻辑推理和数学计算支持  
    
    2. **创作与生成**  
       - 撰写文章、故事、剧本等文本内容  
       - 生成代码（如Python、JavaScript等）  
       - 设计对话、邮件、社交媒体文案  
    
    3. **学习与分析**  
       - 解释复杂概念，提供学习建议  
       - 分析数据、图表或文本内容  
    
    4. **多语言支持**  
       - 熟悉多种语言（中、英、日、韩等），可进行翻译和跨语言沟通  
    
    5. **实用工具**  
       - 提供时间管理、效率提升技巧  
       - 协助规划行程、制定计划  
    
    6. **创意与娱乐**  
       - 设计谜题、脑筋急转弯  
       - 生成幽默内容或角色扮演对话  
    
    **特点**：  
    - **准确性**：基于大量数据训练，力求提供可靠信息。  
    - **实时性**：部分功能（如新闻、实时数据）可能受限，建议结合最新信息。  
    - **隐私保护**：不存储用户对话内容，确保交流安全。  
    
    如果您有具体需求，可以随时告诉我，我会尽力协助！ 😊

### 4.4 custom



```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langgraph.config import get_stream_writer
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_areas() -> dict[str, float]:
    """获取国内所有省的面积

    Returns:
        dict[str, float]: 国内各省面积
    """
    return { "新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003 }

@tool
def get_calc(data: dict[str, float]) -> dict[str, str]:
    """计算百分比

    Args:
        data (dict[str, float]): 需要计算的对象

    Returns:
        dict[str, str]: 计算结果
    """
    writer = get_stream_writer()
    
    writer({ "type": "start", "message": "开始计算" })
    total = sum(data.values())
    res = []
    idx = 0
    for k, v in data.items():
        idx+=1
        writer({ "type": "running", "message": f"计算进度：{ (idx / len(data.items())):.2%}" })
        res.append({k: f"{(v / total):.2%}"})
    
    writer({ "type": "end", "message": "结束计算" })
    return res

agent = create_agent(
    model=llm,
    tools=[get_areas, get_calc]
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "user", "content": "国内各省面积的占比" }
        ]
    },
    stream_mode="custom"
)
for chunk in chunks:
    print(chunk, end="\n")
```

    {'type': 'start', 'message': '开始计算'}
    {'type': 'running', 'message': '计算进度：2.94%'}
    {'type': 'running', 'message': '计算进度：5.88%'}
    {'type': 'running', 'message': '计算进度：8.82%'}
    {'type': 'running', 'message': '计算进度：11.76%'}
    {'type': 'running', 'message': '计算进度：14.71%'}
    {'type': 'running', 'message': '计算进度：17.65%'}
    {'type': 'running', 'message': '计算进度：20.59%'}
    {'type': 'running', 'message': '计算进度：23.53%'}
    {'type': 'running', 'message': '计算进度：26.47%'}
    {'type': 'running', 'message': '计算进度：29.41%'}
    {'type': 'running', 'message': '计算进度：32.35%'}
    {'type': 'running', 'message': '计算进度：35.29%'}
    {'type': 'running', 'message': '计算进度：38.24%'}
    {'type': 'running', 'message': '计算进度：41.18%'}
    {'type': 'running', 'message': '计算进度：44.12%'}
    {'type': 'running', 'message': '计算进度：47.06%'}
    {'type': 'running', 'message': '计算进度：50.00%'}
    {'type': 'running', 'message': '计算进度：52.94%'}
    {'type': 'running', 'message': '计算进度：55.88%'}
    {'type': 'running', 'message': '计算进度：58.82%'}
    {'type': 'running', 'message': '计算进度：61.76%'}
    {'type': 'running', 'message': '计算进度：64.71%'}
    {'type': 'running', 'message': '计算进度：67.65%'}
    {'type': 'running', 'message': '计算进度：70.59%'}
    {'type': 'running', 'message': '计算进度：73.53%'}
    {'type': 'running', 'message': '计算进度：76.47%'}
    {'type': 'running', 'message': '计算进度：79.41%'}
    {'type': 'running', 'message': '计算进度：82.35%'}
    {'type': 'running', 'message': '计算进度：85.29%'}
    {'type': 'running', 'message': '计算进度：88.24%'}
    {'type': 'running', 'message': '计算进度：91.18%'}
    {'type': 'running', 'message': '计算进度：94.12%'}
    {'type': 'running', 'message': '计算进度：97.06%'}
    {'type': 'running', 'message': '计算进度：100.00%'}
    {'type': 'end', 'message': '结束计算'}
    

### 4.5 checkpoints
每当检查点（checkpoint）被创建时触发输出，输出包括检查点中的状态，信息也是不断增加的，适用于需要状态持久化、工作流恢复或分布式执行跟踪的高级场景。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_areas() -> dict[str, float]:
    """获取国内所有省的面积

    Returns:
        dict[str, float]: 国内各省面积
    """
    return { "新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003 }

@tool
def get_calc(data: dict[str, float]) -> dict[str, str]:
    """计算百分比

    Args:
        data (dict[str, float]): 需要计算的对象

    Returns:
        dict[str, str]: 计算结果
    """
    total = sum(data.values())
    res = []
    for k, v in data.items():
        res.append({k: f"{(v / total):.2%}"})
    return res

# 内存点检查
checkpointer = InMemorySaver()

agent = create_agent(
    model=llm,
    tools=[get_areas, get_calc],
    checkpointer=checkpointer
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "user", "content": "国内各省面积的占比" }
        ]
    },
    config={ "configurable": { "thread_id": "session01" } },
    stream_mode="checkpoints"
)
for chunk in chunks:
    print(chunk, end="\n")
```

    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9753-e22f-6ff3-bfff-fb4fd7ee1ab5'}}, 'parent_config': None, 'values': {'messages': []}, 'metadata': {'source': 'input', 'step': -1, 'parents': {}}, 'next': ['__start__'], 'tasks': [{'id': 'bcdb6e2a-447a-3dfd-9148-f30ffaa2a8d7', 'name': '__start__', 'interrupts': (), 'state': None}]}
    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9753-e232-6748-8000-caa309e0ca2c'}}, 'parent_config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9753-e22f-6ff3-bfff-fb4fd7ee1ab5'}}, 'values': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='fa77991d-fc57-40c2-afa4-74798a603e2b')]}, 'metadata': {'source': 'loop', 'step': 0, 'parents': {}}, 'next': ['model'], 'tasks': [{'id': '5817d436-e7b7-7700-6f99-8f01cebd4e1d', 'name': 'model', 'interrupts': (), 'state': None}]}
    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9755-07ab-67ce-8001-69cbe6a22d64'}}, 'parent_config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9753-e232-6748-8000-caa309e0ca2c'}}, 'values': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='fa77991d-fc57-40c2-afa4-74798a603e2b'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:42:29.5849875Z', 'done': True, 'done_reason': 'stop', 'total_duration': 30766807400, 'load_duration': 255741100, 'prompt_eval_count': 211, 'prompt_eval_duration': 378756000, 'eval_count': 185, 'eval_duration': 30010547000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21704-c721-7830-a635-f43f5b618d01-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'dc788d8b-8c95-40c5-ac92-68d5577c74c4', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 185, 'total_tokens': 396})]}, 'metadata': {'source': 'loop', 'step': 1, 'parents': {}}, 'next': ['tools'], 'tasks': [{'id': '78e996d9-818f-cea5-b674-3be67fd1d2ea', 'name': 'tools', 'interrupts': (), 'state': None}]}
    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9755-07b3-63a8-8002-b1ec3f1a3b0e'}}, 'parent_config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9755-07ab-67ce-8001-69cbe6a22d64'}}, 'values': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='fa77991d-fc57-40c2-afa4-74798a603e2b'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:42:29.5849875Z', 'done': True, 'done_reason': 'stop', 'total_duration': 30766807400, 'load_duration': 255741100, 'prompt_eval_count': 211, 'prompt_eval_duration': 378756000, 'eval_count': 185, 'eval_duration': 30010547000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21704-c721-7830-a635-f43f5b618d01-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'dc788d8b-8c95-40c5-ac92-68d5577c74c4', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 185, 'total_tokens': 396}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e650eeba-60ca-4c0a-a963-e270fa56bee1', tool_call_id='dc788d8b-8c95-40c5-ac92-68d5577c74c4')]}, 'metadata': {'source': 'loop', 'step': 2, 'parents': {}}, 'next': ['model'], 'tasks': [{'id': '2ec87580-ec3f-56cd-5b5e-bc5b90b1c533', 'name': 'model', 'interrupts': (), 'state': None}]}
    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9758-ba58-6a97-8003-7abf56b62193'}}, 'parent_config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9755-07b3-63a8-8002-b1ec3f1a3b0e'}}, 'values': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='fa77991d-fc57-40c2-afa4-74798a603e2b'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:42:29.5849875Z', 'done': True, 'done_reason': 'stop', 'total_duration': 30766807400, 'load_duration': 255741100, 'prompt_eval_count': 211, 'prompt_eval_duration': 378756000, 'eval_count': 185, 'eval_duration': 30010547000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21704-c721-7830-a635-f43f5b618d01-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'dc788d8b-8c95-40c5-ac92-68d5577c74c4', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 185, 'total_tokens': 396}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e650eeba-60ca-4c0a-a963-e270fa56bee1', tool_call_id='dc788d8b-8c95-40c5-ac92-68d5577c74c4'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:44:08.8507335Z', 'done': True, 'done_reason': 'stop', 'total_duration': 99258711800, 'load_duration': 279164900, 'prompt_eval_count': 570, 'prompt_eval_duration': 1530133000, 'eval_count': 580, 'eval_duration': 97444112000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21705-3f57-7452-8ecb-a23d7bc65c57-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '70218468-58ce-4d43-b00d-5de9a895b255', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 580, 'total_tokens': 1150})]}, 'metadata': {'source': 'loop', 'step': 3, 'parents': {}}, 'next': ['tools'], 'tasks': [{'id': '65a08e2c-9108-5863-770e-e37ca0b6b473', 'name': 'tools', 'interrupts': (), 'state': None}]}
    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9758-ba65-61b2-8004-acb76a9de0cc'}}, 'parent_config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9758-ba58-6a97-8003-7abf56b62193'}}, 'values': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='fa77991d-fc57-40c2-afa4-74798a603e2b'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:42:29.5849875Z', 'done': True, 'done_reason': 'stop', 'total_duration': 30766807400, 'load_duration': 255741100, 'prompt_eval_count': 211, 'prompt_eval_duration': 378756000, 'eval_count': 185, 'eval_duration': 30010547000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21704-c721-7830-a635-f43f5b618d01-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'dc788d8b-8c95-40c5-ac92-68d5577c74c4', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 185, 'total_tokens': 396}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e650eeba-60ca-4c0a-a963-e270fa56bee1', tool_call_id='dc788d8b-8c95-40c5-ac92-68d5577c74c4'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:44:08.8507335Z', 'done': True, 'done_reason': 'stop', 'total_duration': 99258711800, 'load_duration': 279164900, 'prompt_eval_count': 570, 'prompt_eval_duration': 1530133000, 'eval_count': 580, 'eval_duration': 97444112000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21705-3f57-7452-8ecb-a23d7bc65c57-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '70218468-58ce-4d43-b00d-5de9a895b255', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 580, 'total_tokens': 1150}), ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='b474723d-a433-4bcd-97f3-b2614f6778e2', tool_call_id='70218468-58ce-4d43-b00d-5de9a895b255')]}, 'metadata': {'source': 'loop', 'step': 4, 'parents': {}}, 'next': ['model'], 'tasks': [{'id': '6b18c414-4504-f3d8-f9ec-69e659326a33', 'name': 'model', 'interrupts': (), 'state': None}]}
    {'config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e975d-4f69-6795-8005-aad6b7008b0d'}}, 'parent_config': {'configurable': {'checkpoint_ns': '', 'thread_id': 'session01', 'checkpoint_id': '1f1e9758-ba65-61b2-8004-acb76a9de0cc'}}, 'values': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='fa77991d-fc57-40c2-afa4-74798a603e2b'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:42:29.5849875Z', 'done': True, 'done_reason': 'stop', 'total_duration': 30766807400, 'load_duration': 255741100, 'prompt_eval_count': 211, 'prompt_eval_duration': 378756000, 'eval_count': 185, 'eval_duration': 30010547000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21704-c721-7830-a635-f43f5b618d01-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'dc788d8b-8c95-40c5-ac92-68d5577c74c4', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 185, 'total_tokens': 396}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e650eeba-60ca-4c0a-a963-e270fa56bee1', tool_call_id='dc788d8b-8c95-40c5-ac92-68d5577c74c4'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:44:08.8507335Z', 'done': True, 'done_reason': 'stop', 'total_duration': 99258711800, 'load_duration': 279164900, 'prompt_eval_count': 570, 'prompt_eval_duration': 1530133000, 'eval_count': 580, 'eval_duration': 97444112000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21705-3f57-7452-8ecb-a23d7bc65c57-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '70218468-58ce-4d43-b00d-5de9a895b255', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 580, 'total_tokens': 1150}), ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='b474723d-a433-4bcd-97f3-b2614f6778e2', tool_call_id='70218468-58ce-4d43-b00d-5de9a895b255'), AIMessage(content='以下是根据国内各省面积计算的占比结果（保留两位小数）：\n\n**各省面积占比**（按从高到低排序）：\n1. 新疆 - 17.25%\n2. 西藏 - 12.46%\n3. 内蒙古 - 12.26%\n4. 甘肃 - 4.41%\n5. 四川 - 5.04%\n6. 青海 - 7.48%\n7. 广西 - 2.46%\n8. 云南 - 4.08%\n9. 黑龙江 - 4.88%\n10. 湖北 - 1.93%\n11. 河南 - 1.73%\n12. 河北 - 1.96%\n13. 山西 - 1.62%\n14. 山东 - 1.64%\n15. 广东 - 1.86%\n16. 江西 - 1.73%\n17. 江苏 - 1.11%\n18. 浙江 - 1.09%\n19. 陕西 - 2.13%\n20. 贵州 - 1.83%\n21. 吉林 - 1.94%\n22. 辽宁 - 1.54%\n23. 湖南 - 2.19%\n24. 重庆 - 0.85%\n25. 台湾 - 0.38%\n26. 海南 - 0.36%\n27. 香港 - 0.01%\n28. 澳门 - 0.00%\n29. 北京 - 0.17%\n30. 天津 - 0.12%\n\n注：澳门、香港面积极小，占比不足0.01%；台湾省面积占比0.38%。数据基于各省陆地面积计算，未包含水域面积。', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:46:11.8556067Z', 'done': True, 'done_reason': 'stop', 'total_duration': 122996065800, 'load_duration': 287406800, 'prompt_eval_count': 1208, 'prompt_eval_duration': 173804000, 'eval_count': 623, 'eval_duration': 122420416000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21706-c31b-7d03-aced-4b9aaf8c2f2e-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 1208, 'output_tokens': 623, 'total_tokens': 1831})]}, 'metadata': {'source': 'loop', 'step': 5, 'parents': {}}, 'next': [], 'tasks': []}
    

### 4.6 tasks
输出当前task任务开始和结束的事件，包含任务的结果和错误信息，适用于监控任务的生命周期。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_areas() -> dict[str, float]:
    """获取国内所有省的面积

    Returns:
        dict[str, float]: 国内各省面积
    """
    return { "新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003 }

@tool
def get_calc(data: dict[str, float]) -> dict[str, str]:
    """计算百分比

    Args:
        data (dict[str, float]): 需要计算的对象

    Returns:
        dict[str, str]: 计算结果
    """
    total = sum(data.values())
    res = []
    for k, v in data.items():
        res.append({k: f"{(v / total):.2%}"})
    return res

agent = create_agent(
    model=llm,
    tools=[get_areas, get_calc]
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "user", "content": "国内各省面积的占比" }
        ]
    },
    stream_mode="tasks"
)
for chunk in chunks:
    print(chunk, end="\n")
```

    {'id': '5f8bfe46-b0fa-64c0-359f-4ab8979ac4df', 'name': 'model', 'input': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='884f53d8-9ea4-46f0-8224-abc2d495096f')]}, 'triggers': ('branch:to:model',), 'metadata': {'ls_integration': 'langchain_create_agent'}}
    {'id': '5f8bfe46-b0fa-64c0-359f-4ab8979ac4df', 'name': 'model', 'error': None, 'result': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:55:07.1166229Z', 'done': True, 'done_reason': 'stop', 'total_duration': 27916873400, 'load_duration': 257436900, 'prompt_eval_count': 211, 'prompt_eval_duration': 144004000, 'eval_count': 189, 'eval_duration': 27430162000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21710-615e-70b3-820e-3d4d3c0aa699-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'bbfcfad6-9938-490f-82cb-912f4079724d', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400})]}, 'interrupts': []}
    {'id': '6576d2f5-955e-624f-c5ef-cfab254fe8f5', 'name': 'tools', 'input': [{'name': 'get_areas', 'args': {}, 'id': 'bbfcfad6-9938-490f-82cb-912f4079724d', 'type': 'tool_call'}], 'triggers': ('__pregel_push',), 'metadata': {'ls_integration': 'langchain_create_agent'}}
    {'id': '6576d2f5-955e-624f-c5ef-cfab254fe8f5', 'name': 'tools', 'error': None, 'result': {'messages': [ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='ddbb0b75-d1ac-4e65-be78-3eb63488bde8', tool_call_id='bbfcfad6-9938-490f-82cb-912f4079724d')]}, 'interrupts': []}
    {'id': '23594731-de19-6c0c-aaa3-388893ad1df0', 'name': 'model', 'input': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='884f53d8-9ea4-46f0-8224-abc2d495096f'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:55:07.1166229Z', 'done': True, 'done_reason': 'stop', 'total_duration': 27916873400, 'load_duration': 257436900, 'prompt_eval_count': 211, 'prompt_eval_duration': 144004000, 'eval_count': 189, 'eval_duration': 27430162000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21710-615e-70b3-820e-3d4d3c0aa699-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'bbfcfad6-9938-490f-82cb-912f4079724d', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='ddbb0b75-d1ac-4e65-be78-3eb63488bde8', tool_call_id='bbfcfad6-9938-490f-82cb-912f4079724d')]}, 'triggers': ('branch:to:model',), 'metadata': {'ls_integration': 'langchain_create_agent'}}
    {'id': '23594731-de19-6c0c-aaa3-388893ad1df0', 'name': 'model', 'error': None, 'result': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:56:53.4376729Z', 'done': True, 'done_reason': 'stop', 'total_duration': 106316181600, 'load_duration': 281569200, 'prompt_eval_count': 570, 'prompt_eval_duration': 1402316000, 'eval_count': 651, 'eval_duration': 104626970000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21710-ce70-7251-ab0a-0625f71aba31-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '798c8e48-47c5-4699-86fa-6c57e80b4fbe', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 651, 'total_tokens': 1221})]}, 'interrupts': []}
    {'id': '9b53ffe5-4231-f272-7a54-ac2031790b36', 'name': 'tools', 'input': [{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '798c8e48-47c5-4699-86fa-6c57e80b4fbe', 'type': 'tool_call'}], 'triggers': ('__pregel_push',), 'metadata': {'ls_integration': 'langchain_create_agent'}}
    {'id': '9b53ffe5-4231-f272-7a54-ac2031790b36', 'name': 'tools', 'error': None, 'result': {'messages': [ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='24fa2dec-cb0f-4508-998f-2c917fdcbce3', tool_call_id='798c8e48-47c5-4699-86fa-6c57e80b4fbe')]}, 'interrupts': []}
    {'id': 'a2019e54-5188-7ff8-9eb3-9352471ad02c', 'name': 'model', 'input': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='884f53d8-9ea4-46f0-8224-abc2d495096f'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:55:07.1166229Z', 'done': True, 'done_reason': 'stop', 'total_duration': 27916873400, 'load_duration': 257436900, 'prompt_eval_count': 211, 'prompt_eval_duration': 144004000, 'eval_count': 189, 'eval_duration': 27430162000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21710-615e-70b3-820e-3d4d3c0aa699-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': 'bbfcfad6-9938-490f-82cb-912f4079724d', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 189, 'total_tokens': 400}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='ddbb0b75-d1ac-4e65-be78-3eb63488bde8', tool_call_id='bbfcfad6-9938-490f-82cb-912f4079724d'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:56:53.4376729Z', 'done': True, 'done_reason': 'stop', 'total_duration': 106316181600, 'load_duration': 281569200, 'prompt_eval_count': 570, 'prompt_eval_duration': 1402316000, 'eval_count': 651, 'eval_duration': 104626970000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21710-ce70-7251-ab0a-0625f71aba31-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '798c8e48-47c5-4699-86fa-6c57e80b4fbe', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 651, 'total_tokens': 1221}), ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='24fa2dec-cb0f-4508-998f-2c917fdcbce3', tool_call_id='798c8e48-47c5-4699-86fa-6c57e80b4fbe')]}, 'triggers': ('branch:to:model',), 'metadata': {'ls_integration': 'langchain_create_agent'}}
    {'id': 'a2019e54-5188-7ff8-9eb3-9352471ad02c', 'name': 'model', 'error': None, 'result': {'messages': [AIMessage(content='以下是根据国内各省面积计算的占比结果（保留两位小数）：\n\n| 省份   | 面积占比 |\n|--------|----------|\n| 新疆   | 17.25%   |\n| 西藏   | 12.46%   |\n| 内蒙古 | 12.26%   |\n| 青海   | 7.48%    |\n| 四川   | 5.04%    |\n| 甘肃   | 4.41%    |\n| 云南   | 4.08%    |\n| 广西   | 2.46%    |\n| 贵州   | 1.83%    |\n| 河南   | 1.73%    |\n| 江西   | 1.73%    |\n| 山东   | 1.64%    |\n| 河北   | 1.96%    |\n| 安徽   | 1.45%    |\n| 江苏   | 1.11%    |\n| 浙江   | 1.09%    |\n| 湖北   | 1.93%    |\n| 湖南   | 2.19%    |\n| 辽宁   | 1.54%    |\n| 陕西   | 2.13%    |\n| 重庆   | 0.85%    |\n| 福建   | 1.28%    |\n| 北京   | 0.17%    |\n| 天津   | 0.12%    |\n| 上海   | 0.07%    |\n| 台湾   | 0.38%    |\n| 香港   | 0.01%    |\n| 澳门   | 0.00%    |\n| 海南   | 0.36%    |\n| 黑龙江 | 4.88%    |\n\n**说明：**\n1. 新疆以166.49万平方公里的面积占据首位（占比17.25%）\n2. 西藏和内蒙古并列第三（12.46%和12.26%）\n3. 面积最小的澳门仅0.003万平方公里（占比0.00%）\n4. 数据已按占比从高到低排序，方便直观对比', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T08:59:09.2312425Z', 'done': True, 'done_reason': 'stop', 'total_duration': 135787719100, 'load_duration': 288247700, 'prompt_eval_count': 1208, 'prompt_eval_duration': 174505000, 'eval_count': 721, 'eval_duration': 135199222000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a21712-6dc2-7f81-bf8a-a26ae7834297-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 1208, 'output_tokens': 721, 'total_tokens': 1929})]}, 'interrupts': []}
    

### 4.7 debug
与tasks模式类似，比task模式多输出任务步骤、时间戳、task类型（task/task_result），适用于调试、监控task任务的生命周期。


```python
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langchain.tools import tool
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool
def get_areas() -> dict[str, float]:
    """获取国内所有省的面积

    Returns:
        dict[str, float]: 国内各省面积
    """
    return { "新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003 }

@tool
def get_calc(data: dict[str, float]) -> dict[str, str]:
    """计算百分比

    Args:
        data (dict[str, float]): 需要计算的对象

    Returns:
        dict[str, str]: 计算结果
    """
    total = sum(data.values())
    res = []
    for k, v in data.items():
        res.append({k: f"{(v / total):.2%}"})
    return res

agent = create_agent(
    model=llm,
    tools=[get_areas, get_calc]
)
chunks = agent.stream(
    {
        "messages": [
            { "role": "user", "content": "国内各省面积的占比" }
        ]
    },
    stream_mode="debug"
)
for chunk in chunks:
    print(chunk, end="\n")
```

    {'step': 1, 'timestamp': '2026-11-26T09:07:23.472674+00:00', 'type': 'task', 'payload': {'id': '7e25fdcb-4b10-ee68-bbe1-cca3bfc7851a', 'name': 'model', 'input': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='5ef842b1-a7c0-42cf-a71b-7968d0a813c7')]}, 'triggers': ('branch:to:model',), 'metadata': {'ls_integration': 'langchain_create_agent'}}}
    {'step': 1, 'timestamp': '2026-11-26T09:07:56.848096+00:00', 'type': 'task_result', 'payload': {'id': '7e25fdcb-4b10-ee68-bbe1-cca3bfc7851a', 'name': 'model', 'error': None, 'result': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T09:07:56.8470466Z', 'done': True, 'done_reason': 'stop', 'total_duration': 33371134000, 'load_duration': 260785700, 'prompt_eval_count': 211, 'prompt_eval_duration': 351275000, 'eval_count': 209, 'eval_duration': 32637384000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2171c-0ad2-7671-888f-aa294cd09686-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': '9f374b89-7ecf-4c6a-9c08-e853a719f574', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 209, 'total_tokens': 420})]}, 'interrupts': []}}
    {'step': 2, 'timestamp': '2026-11-26T09:07:56.848617+00:00', 'type': 'task', 'payload': {'id': '9ea07575-a7a3-6b4e-13d2-a1cd2686a7cd', 'name': 'tools', 'input': [{'name': 'get_areas', 'args': {}, 'id': '9f374b89-7ecf-4c6a-9c08-e853a719f574', 'type': 'tool_call'}], 'triggers': ('__pregel_push',), 'metadata': {'ls_integration': 'langchain_create_agent'}}}
    {'step': 2, 'timestamp': '2026-11-26T09:07:56.850713+00:00', 'type': 'task_result', 'payload': {'id': '9ea07575-a7a3-6b4e-13d2-a1cd2686a7cd', 'name': 'tools', 'error': None, 'result': {'messages': [ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e7fa79db-a65f-4ed9-a539-3a9847a148c2', tool_call_id='9f374b89-7ecf-4c6a-9c08-e853a719f574')]}, 'interrupts': []}}
    {'step': 3, 'timestamp': '2026-11-26T09:07:56.850713+00:00', 'type': 'task', 'payload': {'id': 'a5f048ba-5d9f-dae4-ca5f-9d6b3b84338f', 'name': 'model', 'input': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='5ef842b1-a7c0-42cf-a71b-7968d0a813c7'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T09:07:56.8470466Z', 'done': True, 'done_reason': 'stop', 'total_duration': 33371134000, 'load_duration': 260785700, 'prompt_eval_count': 211, 'prompt_eval_duration': 351275000, 'eval_count': 209, 'eval_duration': 32637384000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2171c-0ad2-7671-888f-aa294cd09686-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': '9f374b89-7ecf-4c6a-9c08-e853a719f574', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 209, 'total_tokens': 420}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e7fa79db-a65f-4ed9-a539-3a9847a148c2', tool_call_id='9f374b89-7ecf-4c6a-9c08-e853a719f574')]}, 'triggers': ('branch:to:model',), 'metadata': {'ls_integration': 'langchain_create_agent'}}}
    {'step': 3, 'timestamp': '2026-11-26T09:09:30.591516+00:00', 'type': 'task_result', 'payload': {'id': 'a5f048ba-5d9f-dae4-ca5f-9d6b3b84338f', 'name': 'model', 'error': None, 'result': {'messages': [AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T09:09:30.5904659Z', 'done': True, 'done_reason': 'stop', 'total_duration': 93737668800, 'load_duration': 280263600, 'prompt_eval_count': 570, 'prompt_eval_duration': 1529494000, 'eval_count': 572, 'eval_duration': 91923028000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2171c-8d33-7511-9d8a-5f8b24595f4e-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '1d003ed4-4323-49b2-ade6-6c8a30c24324', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 572, 'total_tokens': 1142})]}, 'interrupts': []}}
    {'step': 4, 'timestamp': '2026-11-26T09:09:30.592041+00:00', 'type': 'task', 'payload': {'id': '2417d20e-7ada-c92f-6d83-7a1ab6853256', 'name': 'tools', 'input': [{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '1d003ed4-4323-49b2-ade6-6c8a30c24324', 'type': 'tool_call'}], 'triggers': ('__pregel_push',), 'metadata': {'ls_integration': 'langchain_create_agent'}}}
    {'step': 4, 'timestamp': '2026-11-26T09:09:30.593782+00:00', 'type': 'task_result', 'payload': {'id': '2417d20e-7ada-c92f-6d83-7a1ab6853256', 'name': 'tools', 'error': None, 'result': {'messages': [ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='1f8d32fe-f8ba-4ba1-88f1-05e8d5655e9a', tool_call_id='1d003ed4-4323-49b2-ade6-6c8a30c24324')]}, 'interrupts': []}}
    {'step': 5, 'timestamp': '2026-11-26T09:09:30.594308+00:00', 'type': 'task', 'payload': {'id': '1d8571c2-fe2e-79a7-10bd-ecc581b93927', 'name': 'model', 'input': {'messages': [HumanMessage(content='国内各省面积的占比', additional_kwargs={}, response_metadata={}, id='5ef842b1-a7c0-42cf-a71b-7968d0a813c7'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T09:07:56.8470466Z', 'done': True, 'done_reason': 'stop', 'total_duration': 33371134000, 'load_duration': 260785700, 'prompt_eval_count': 211, 'prompt_eval_duration': 351275000, 'eval_count': 209, 'eval_duration': 32637384000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2171c-0ad2-7671-888f-aa294cd09686-0', tool_calls=[{'name': 'get_areas', 'args': {}, 'id': '9f374b89-7ecf-4c6a-9c08-e853a719f574', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 211, 'output_tokens': 209, 'total_tokens': 420}), ToolMessage(content='{"新疆": 166.49, "西藏": 120.28, "内蒙古": 118.3, "青海": 72.23, "四川": 48.61, "黑龙江": 47.07, "甘肃": 42.59, "云南": 39.41, "广西": 23.76, "湖南": 21.18, "陕西": 20.56, "河北": 18.88, "吉林": 18.74, "湖北": 18.59, "广东": 17.98, "贵州": 17.62, "河南": 16.7, "江西": 16.69, "山东": 15.81, "山西": 15.67, "辽宁": 14.87, "安徽": 14.01, "福建": 12.4, "江苏": 10.72, "浙江": 10.56, "重庆": 8.24, "宁夏": 6.64, "台湾": 3.62, "海南": 3.51, "北京": 1.64, "天津": 1.2, "上海": 0.63, "香港": 0.11, "澳门": 0.003}', name='get_areas', id='e7fa79db-a65f-4ed9-a539-3a9847a148c2', tool_call_id='9f374b89-7ecf-4c6a-9c08-e853a719f574'), AIMessage(content='', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T09:09:30.5904659Z', 'done': True, 'done_reason': 'stop', 'total_duration': 93737668800, 'load_duration': 280263600, 'prompt_eval_count': 570, 'prompt_eval_duration': 1529494000, 'eval_count': 572, 'eval_duration': 91923028000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2171c-8d33-7511-9d8a-5f8b24595f4e-0', tool_calls=[{'name': 'get_calc', 'args': {'data': {'上海': 0.63, '云南': 39.41, '内蒙古': 118.3, '北京': 1.64, '台湾': 3.62, '吉林': 18.74, '四川': 48.61, '天津': 1.2, '宁夏': 6.64, '安徽': 14.01, '山东': 15.81, '山西': 15.67, '广东': 17.98, '广西': 23.76, '新疆': 166.49, '江苏': 10.72, '江西': 16.69, '河北': 18.88, '河南': 16.7, '浙江': 10.56, '海南': 3.51, '湖北': 18.59, '湖南': 21.18, '澳门': 0.003, '甘肃': 42.59, '福建': 12.4, '西藏': 120.28, '贵州': 17.62, '辽宁': 14.87, '重庆': 8.24, '陕西': 20.56, '青海': 72.23, '香港': 0.11, '黑龙江': 47.07}}, 'id': '1d003ed4-4323-49b2-ade6-6c8a30c24324', 'type': 'tool_call'}], invalid_tool_calls=[], usage_metadata={'input_tokens': 570, 'output_tokens': 572, 'total_tokens': 1142}), ToolMessage(content='[{"上海": "0.07%"}, {"云南": "4.08%"}, {"内蒙古": "12.26%"}, {"北京": "0.17%"}, {"台湾": "0.38%"}, {"吉林": "1.94%"}, {"四川": "5.04%"}, {"天津": "0.12%"}, {"宁夏": "0.69%"}, {"安徽": "1.45%"}, {"山东": "1.64%"}, {"山西": "1.62%"}, {"广东": "1.86%"}, {"广西": "2.46%"}, {"新疆": "17.25%"}, {"江苏": "1.11%"}, {"江西": "1.73%"}, {"河北": "1.96%"}, {"河南": "1.73%"}, {"浙江": "1.09%"}, {"海南": "0.36%"}, {"湖北": "1.93%"}, {"湖南": "2.19%"}, {"澳门": "0.00%"}, {"甘肃": "4.41%"}, {"福建": "1.28%"}, {"西藏": "12.46%"}, {"贵州": "1.83%"}, {"辽宁": "1.54%"}, {"重庆": "0.85%"}, {"陕西": "2.13%"}, {"青海": "7.48%"}, {"香港": "0.01%"}, {"黑龙江": "4.88%"}]', name='get_calc', id='1f8d32fe-f8ba-4ba1-88f1-05e8d5655e9a', tool_call_id='1d003ed4-4323-49b2-ade6-6c8a30c24324')]}, 'triggers': ('branch:to:model',), 'metadata': {'ls_integration': 'langchain_create_agent'}}}
    {'step': 5, 'timestamp': '2026-11-26T09:11:30.684714+00:00', 'type': 'task_result', 'payload': {'id': '1d8571c2-fe2e-79a7-10bd-ecc581b93927', 'name': 'model', 'error': None, 'result': {'messages': [AIMessage(content='以下是中华人民共和国各省面积占比的统计结果（按面积从大到小排序）：\n\n1. **新疆** - 17.25%  \n2. **西藏** - 12.46%  \n3. **内蒙古** - 12.26%  \n4. **青海** - 7.48%  \n5. **四川** - 5.04%  \n6. **云南** - 4.08%  \n7. **甘肃** - 4.41%  \n8. **广西** - 2.46%  \n9. **黑龙江** - 4.88%  \n10. **陕西** - 2.13%  \n11. **贵州** - 1.83%  \n12. **湖南** - 2.19%  \n13. **江西** - 1.73%  \n14. **河南** - 1.73%  \n15. **山东** - 1.64%  \n16. **山西** - 1.62%  \n17. **安徽** - 1.45%  \n18. **广东** - 1.86%  \n19. **福建** - 1.28%  \n20. **辽宁** - 1.54%  \n21. **江苏** - 1.11%  \n22. **浙江** - 1.09%  \n23. **湖北** - 1.93%  \n24. **海南** - 0.36%  \n25. **北京** - 0.17%  \n26. **天津** - 0.12%  \n27. **上海** - 0.07%  \n28. **香港** - 0.01%  \n29. **澳门** - 0.00%  \n30. **台湾** - 0.38%  \n\n**注**：  \n- 总面积约960万平方公里  \n- 香港、澳门面积极小，占比不足0.1%  \n- 新疆、西藏、内蒙古三地合计占全国面积近32%', additional_kwargs={}, response_metadata={'model': 'qwen3:8b', 'created_at': '2026-11-26T09:11:30.6836625Z', 'done': True, 'done_reason': 'stop', 'total_duration': 120087759600, 'load_duration': 279830000, 'prompt_eval_count': 1208, 'prompt_eval_duration': 175239000, 'eval_count': 646, 'eval_duration': 119507587000, 'logprobs': None, 'model_name': 'qwen3:8b', 'model_provider': 'ollama'}, id='lc_run--01a2171d-fb63-73d0-a36b-5e5dbeb919b3-0', tool_calls=[], invalid_tool_calls=[], usage_metadata={'input_tokens': 1208, 'output_tokens': 646, 'total_tokens': 1854})]}, 'interrupts': []}}
    
