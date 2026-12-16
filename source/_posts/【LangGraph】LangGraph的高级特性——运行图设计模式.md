---
title: 【LangGraph】LangGraph的高级特性——运行图设计模式
date: 2026-12-01 11:44:05
tags:
  - LangGraph
  - 高级特性
  - 运行图设计模式
---

# 【LangGraph】LangGraph的高级特性——运行图设计模式

## 1.1 类型

模式                  | 图结构                 | 运行时动态性 | 核心 `LangGraph` 能力                        
--------------------- | --------------------- | ----------- | --------------------
`Prompt Chaining`     | 顺序链                | 低           | 静态边、条件边
`Parallelization`     | 固定 `Fan-out/Fan-in` | 低           | 并行超步、汇聚
`Routing`             | 条件分支              | 中           | 结构化输出、条件边
`Orchestrator-worker` | 动态 `Fan-out/Fan-in` | 高           | `Send`、`WorkerState`、`Reducer`
`Evaluator-optimizer` | 反馈循环               | 中           | 条件边、循环、反馈状态
`Agent`               | 自主决策循环           | 最高         | `MessagesState`、工具调用、`ToolNode`

## 1.2 实现

### 1.2.1 `Prompt chaining`：提示词链

核心思想：将复杂任务拆解为可独立验证的阶段，并把每一阶段的结果记录下来向后传递。

基本拓扑：
```
输入 → 任务 A → 任务 B → 任务 C → 输出
```
其中，后一个节点依赖前一个节点的结果。


**优点**是执行过程稳定且易于调试；

**缺点**是流程固定，无法处理未知数量或高度动态的任务。

适合场景：
- 翻译 → 校对 → 润色
- 生成内容 → 检查一致性 → 修订
- 提取信息 → 分类 → 格式化
- 需求分析 → 生成代码 → 代码解释
  
**注意**：`Prompt Chaining` 不一定只是简单的直线，也可以在中间加入一个 `Gate`，质量门控节点。


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END

from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 图状态
class OverAllState(TypedDict):
    topic: str
    joke: str
    improved_joke: str
    final_joke: str

# 节点
def generate_joke(state: OverAllState) -> OverAllState:
    """第一次调用大模型，生成初始笑话"""

    msg = llm.invoke(
        [HumanMessage(content=f"写一个关于“{state['topic']}”的简短笑话")]
    )
    return {"joke": msg.content}

def check_punchline(state: OverAllState) -> Literal["pass", "no_pass"]:
    """判断笑话中是否包含包袱"""

    # 简单判断：笑话中是否包含问号或感叹号
    if "?" in state["joke"] or "!" in state["joke"]:
        return "pass"
    return "no_pass"

def improve_joke(state: OverAllState) -> OverAllState:
    """第二次调用大模型，通过添加双关语改进笑话"""

    msg = llm.invoke(
        [HumanMessage(content=f"通过添加双关语，让下面这个笑话变得更有趣：\n{state['joke']}")]
    )
    return {"improved_joke": msg.content}

def polish_joke(state: OverAllState) -> OverAllState:
    """第三次调用大模型，对笑话进行最终润色"""

    msg = llm.invoke(
        [HumanMessage(content=f"为下面这个笑话添加一个出人意料的反转：\n{state['improved_joke']}")]
    )
    return {"final_joke": msg.content}

# 构建工作流
builder = StateGraph(state_schema=OverAllState)

# 添加节点
builder.add_node("generate_joke", generate_joke)
builder.add_node("improve_joke", improve_joke)
builder.add_node("polish_joke", polish_joke)

# 添加边，连接各个节点
builder.add_edge(START, "generate_joke")
builder.add_conditional_edges(
    "generate_joke",
    check_punchline,
    {
        "no_pass": "improve_joke",
        "pass": END,
    },
)
builder.add_edge("improve_joke", "polish_joke")
builder.add_edge("polish_joke", END)

# 编译工作流
graph = builder.compile()

# 绘制拓扑结构
from IPython.display import display
display(graph)

# 调用工作流
response = graph.invoke({"topic": "猫"})
rprint(response)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_1_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'为什么猫总是掉毛？  \n因为它们想给主人提供免费的毛线球！  \n（主人：？？？ 猫：我这是在投资未来！）'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'improved_joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'为什么猫总是掉毛？  \n因为它们想给主人提供免费的毛线球！  \n（主人：？？？ </span>
<span style="color: #008000; text-decoration-color: #008000">猫：我这是在投资未来！）  \n（猫：别担心，我掉的毛都是顶级羊毛，能织出最柔软的毛线球！）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n（主人：那我是不是该给你发工资？ 猫：当然，我可是毛线界的股神！）  \n（主人：那你得先给我织个毛线球当首付！ </span>
<span style="color: #008000; text-decoration-color: #008000">猫：正在申请毛线球贷款...）  \n\n**双关解析**：  \n1. **"顶级羊毛"**：将猫毛与贵重材料结合，暗示猫毛的"价值"。  </span>
<span style="color: #008000; text-decoration-color: #008000">\n2. **"股神"**：用投资术语调侃猫的"理财"行为，暗指猫毛是"资产"。  \n3. </span>
<span style="color: #008000; text-decoration-color: #008000">**"毛线球贷款"**：将金融概念与毛线球结合，制造荒诞感。  \n4. </span>
<span style="color: #008000; text-decoration-color: #008000">**"首付"**：用房地产术语强化双关，让猫的"投资"显得更离谱。  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n**效果**：通过层层叠加的双关，将猫掉毛的日常行为转化为一场荒诞的"毛线金融"闹剧，既保留原梗的趣味，又用新双关放</span>
<span style="color: #008000; text-decoration-color: #008000">大笑点。'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'final_joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'（主人：那你得先给我织个毛线球当首付！ 猫：正在申请毛线球贷款...）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n（突然传来敲门声，快递员：您好，您订购的「猫毛期货」已到货！）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n（猫：快拆开！这是用我三年毛线球抵押的「毛线球ETF」！）  \n（主人：这...这是什么？ </span>
<span style="color: #008000; text-decoration-color: #008000">猫：这是能让你一夜暴富的「毛线牛市」！）  \n（主人：那我是不是该给你发工资？ 猫：当然，我可是毛线界的股神！）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n（主人：那你得先给我织个毛线球当首付！ 猫：正在申请毛线球贷款...）  \n\n**终极反转**：  </span>
<span style="color: #008000; text-decoration-color: #008000">\n（突然猫跳上书架，叼走主人的股票账户密码本）  \n（猫：别担心，我这是在为毛线球市场做「套期保值」！）  </span>
<span style="color: #008000; text-decoration-color: #008000">\n（主人：你...你这是在操纵股市？ 猫：不，我在为人类编织「毛线金融宇宙」！）  \n\n**双关升级**：  \n1. </span>
<span style="color: #008000; text-decoration-color: #008000">**"猫毛期货"**：将猫毛与金融衍生品结合，暗示猫毛的"可交易性"。  \n2. </span>
<span style="color: #008000; text-decoration-color: #008000">**"毛线球ETF"**：用金融术语包装毛线球，制造荒诞的"投资产品"。  \n3. </span>
<span style="color: #008000; text-decoration-color: #008000">**"毛线牛市"**：用股市术语调侃猫毛的"升值潜力"。  \n4. </span>
<span style="color: #008000; text-decoration-color: #008000">**"套期保值"**：将猫的掉毛行为与金融风险对冲结合，强化荒诞感。  \n5. </span>
<span style="color: #008000; text-decoration-color: #008000">**"毛线金融宇宙"**：用宏大叙事将猫毛投资升维，制造终极反差。  </span>
<span style="color: #008000; text-decoration-color: #008000">\n\n**效果**：通过引入金融衍生品、ETF、套期保值等专业术语，将猫掉毛的日常行为推向"毛线金融宇宙"的荒诞顶峰，最终以猫</span>
<span style="color: #008000; text-decoration-color: #008000">劫持主人股票账户的戏剧性场景收尾，实现层层递进的意外反转。'</span>
<span style="font-weight: bold">}</span>
</pre>



### 1.2.2 `Parallelization`：并行化

核心思想：把相互独立的任务同时执行，最后汇总结果。

基本拓扑：
```
                 ┌→ 任务 A ─┐
输入 → Fan-out ──┼→ 任务 B ─┼→ 聚合 → 输出
                 └→ 任务 C ─┘
```

官方将并行化分成两种用途：

1. **任务拆分**
   - 一个节点检查关键词
   - 一个节点检查格式
   - 一个节点检查事实准确性
   
2. **多次独立判断**
   - 多个模型或多个提示词分别评分
   - 最后投票、平均或综合判断

前者主要提升速度，后者主要提升置信度。


```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from rich import print as rprint

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 图状态
class OverAllState(TypedDict):
    topic: str
    joke: str
    story: str
    poem: str
    combined_output: str

# 节点
def call_model_1(state: OverAllState) -> OverAllState:
    """第一次调用大模型，生成笑话"""

    msg = llm.invoke(
        [HumanMessage(content=f"写一个关于“{state['topic']}”的简短的笑话")]
    )
    return {"joke": msg.content}

def call_model_2(state: OverAllState) -> OverAllState:
    """第二次调用大模型，生成故事"""

    msg = llm.invoke(
        [HumanMessage(content=f"写一个关于“{state['topic']}”的简短的故事")]
    )
    return {"story": msg.content}

def call_model_3(state: OverAllState) -> OverAllState:
    """第三次调用大模型，生成诗歌"""

    msg = llm.invoke(
        [HumanMessage(content=f"写一首关于“{state['topic']}”的简短的诗")]
    )
    return {"poem": msg.content}

def aggregator(state: OverAllState) -> OverAllState:
    """将笑话、故事和诗歌合并为单一输出"""

    combined = f"下面是一个关于“{state['topic']}”的故事、笑话和诗歌！\n\n"
    combined += f"故事：\n{state['story']}\n\n"
    combined += f"笑话：\n{state['joke']}\n\n"
    combined += f"诗歌：\n{state['poem']}"
    return {"combined_output": combined}

# 构建工作流
builder = StateGraph(state_schema=OverAllState)

# 添加节点
builder.add_node("call_model_1", call_model_1)
builder.add_node("call_model_2", call_model_2)
builder.add_node("call_model_3", call_model_3)
builder.add_node("aggregator", aggregator)

# 添加边，连接各个节点
builder.add_edge(START, "call_model_1")
builder.add_edge(START, "call_model_2")
builder.add_edge(START, "call_model_3")
builder.add_edge(["call_model_1", "call_model_2", "call_model_3"], "aggregator")
builder.add_edge("aggregator", END)

graph = builder.compile()
from IPython.display import display
display(graph)


# 调用工作流
response = graph.invoke({"topic": "猫"})
rprint(response)

```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_3_0.png)
    



<pre style="white-space:pre;overflow-x:auto;line-height:normal;font-family:Menlo,'DejaVu Sans Mono',consolas,'Courier New',monospace"><span style="font-weight: bold">{</span>
    <span style="color: #008000; text-decoration-color: #008000">'topic'</span>: <span style="color: #008000; text-decoration-color: #008000">'猫'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'joke'</span>: <span style="color: #008000; text-decoration-color: #008000">'为什么猫总是赢？  \n因为它们懂得“猫”（毛）里藏针！'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'story'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《阁楼上的光》\n\n老周总在黄昏时分打开阁楼的天窗。他总说那是为了晾晒陈年旧书，可我知道，他是在等那只三花猫。\n\n猫</span>
<span style="color: #008000; text-decoration-color: #008000">是去年冬天来的。那天大雪封山，它蜷缩在阁楼通风口，毛色被冻得发亮。老周用棉被裹住它时，猫爪子还抓着半块发霉的面包。</span>
<span style="color: #008000; text-decoration-color: #008000">从那以后，每到傍晚，猫就会准时出现在天窗边缘，尾巴有节奏地敲打木框，像在敲门。\n\n"你这猫倒是比人守时。"老周边说边</span>
<span style="color: #008000; text-decoration-color: #008000">往窗台放猫粮，"不过得提醒你，这阁楼要收租的。"\n\n猫总在月光最好的时候跳上书架。它喜欢用爪子翻开泛黄的书页，把散落</span>
<span style="color: #008000; text-decoration-color: #008000">的银杏叶按进老周的诗集。有时它会叼走书页，留下几粒猫薄荷在空白处，有时又把褪色的邮票贴在古旧的书脊上。\n\n直到那个</span>
<span style="color: #008000; text-decoration-color: #008000">暴雨夜，老周在阁楼发现猫蜷在钢琴上，前爪按着琴键，尾巴扫过琴谱。雨滴顺着天窗渗进来，在猫的绒毛上凝成水晶。老周突然</span>
<span style="color: #008000; text-decoration-color: #008000">明白，这猫不是在偷看他的诗，而是在用爪印续写未完的韵脚。\n\n如今阁楼天窗永远敞开，猫粮罐永远满着。当老周在诗集里发</span>
<span style="color: #008000; text-decoration-color: #008000">现新的爪印诗时，总会想起那个雪夜——原来有些温暖，是猫爪子踩着月光留下的。'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'poem'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'《夜行者》\n月光在瓦片上打翻一壶银箔\n尾巴扫过墙根的苔痕\n爪印是散落的星子，踩碎\n寂静的薄冰。它凝视黑暗\n瞳孔里浮</span>
<span style="color: #008000; text-decoration-color: #008000">出琥珀色的漩涡\n而风正搬运着所有未说出的\n秘密，将影子\n折叠成另一只猫的形状'</span>,
    <span style="color: #008000; text-decoration-color: #008000">'combined_output'</span>: 
<span style="color: #008000; text-decoration-color: #008000">'下面是一个关于“猫”的故事、笑话和诗歌！\n\n故事：\n《阁楼上的光》\n\n老周总在黄昏时分打开阁楼的天窗。他总说那是为了</span>
<span style="color: #008000; text-decoration-color: #008000">晾晒陈年旧书，可我知道，他是在等那只三花猫。\n\n猫是去年冬天来的。那天大雪封山，它蜷缩在阁楼通风口，毛色被冻得发亮</span>
<span style="color: #008000; text-decoration-color: #008000">。老周用棉被裹住它时，猫爪子还抓着半块发霉的面包。从那以后，每到傍晚，猫就会准时出现在天窗边缘，尾巴有节奏地敲打木</span>
<span style="color: #008000; text-decoration-color: #008000">框，像在敲门。\n\n"你这猫倒是比人守时。"老周边说边往窗台放猫粮，"不过得提醒你，这阁楼要收租的。"\n\n猫总在月光最好</span>
<span style="color: #008000; text-decoration-color: #008000">的时候跳上书架。它喜欢用爪子翻开泛黄的书页，把散落的银杏叶按进老周的诗集。有时它会叼走书页，留下几粒猫薄荷在空白处</span>
<span style="color: #008000; text-decoration-color: #008000">，有时又把褪色的邮票贴在古旧的书脊上。\n\n直到那个暴雨夜，老周在阁楼发现猫蜷在钢琴上，前爪按着琴键，尾巴扫过琴谱。</span>
<span style="color: #008000; text-decoration-color: #008000">雨滴顺着天窗渗进来，在猫的绒毛上凝成水晶。老周突然明白，这猫不是在偷看他的诗，而是在用爪印续写未完的韵脚。\n\n如今</span>
<span style="color: #008000; text-decoration-color: #008000">阁楼天窗永远敞开，猫粮罐永远满着。当老周在诗集里发现新的爪印诗时，总会想起那个雪夜——原来有些温暖，是猫爪子踩着月光</span>
<span style="color: #008000; text-decoration-color: #008000">留下的。\n\n笑话：\n为什么猫总是赢？  </span>
<span style="color: #008000; text-decoration-color: #008000">\n因为它们懂得“猫”（毛）里藏针！\n\n诗歌：\n《夜行者》\n月光在瓦片上打翻一壶银箔\n尾巴扫过墙根的苔痕\n爪印是散落的</span>
<span style="color: #008000; text-decoration-color: #008000">星子，踩碎\n寂静的薄冰。它凝视黑暗\n瞳孔里浮出琥珀色的漩涡\n而风正搬运着所有未说出的\n秘密，将影子\n折叠成另一只猫</span>
<span style="color: #008000; text-decoration-color: #008000">的形状'</span>
<span style="font-weight: bold">}</span>
</pre>



### 1.2.3 `Routing`：路由

核心思想：先识别输入类型，再把请求送到专门的处理流程。

基本拓扑：
```
                    ┌→ 退款流程
输入 → 路由判断节点 ─┼→ 售价咨询流程
                    └→ 商品推荐流程
```

适合不同类型请求需要不同处理逻辑的场景：

- 售前、售后、退款分类
- 普通问答、代码生成、数据分析
- 文本、图片、音频请求分类
- 不同领域知识库的选择

设计原则：

- `LLM` 节点：负责语义判断；
- 路由函数：负责把结构化结果映射到节点；
- 业务节点：负责真正处理任务。


```python
from pydantic import BaseModel, Field
from typing import Literal,TypedDict
from langgraph.graph import StateGraph, START, END
from langchain.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama


# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 定义用于结构化输出的 Schema，作为路由判断依据
class Route(BaseModel):
    step: Literal["poem", "story", "joke"] = Field(
        None,
        description="路由流程中的下一执行步骤",
    )

# 为大模型添加结构化输出能力
router = llm.with_structured_output(Route)

# 图状态
class OverAllState(TypedDict):
    input: str
    decision: str
    output: str

# 节点
def model_call_1(state: OverAllState) -> OverAllState:
    """生成故事"""

    result = llm.invoke(
        [HumanMessage(content=state["input"])]
    )
    return {"output": result.content}


def model_call_2(state: OverAllState) -> OverAllState:
    """生成笑话"""

    result = llm.invoke(
        [HumanMessage(content=state["input"])]
    )
    return {"output": result.content}


def model_call_3(state: OverAllState) -> OverAllState:
    """生成诗歌"""

    result = llm.invoke(
        [HumanMessage(content=state["input"])]
    )
    return {"output": result.content}


def model_call_router(state: OverAllState) -> OverAllState:
    """将用户输入路由到合适的节点"""

    # 调用具有结构化输出能力的大模型，完成路由判断
    decision = router.invoke(
        [
            SystemMessage(
                content=(
                    "根据用户的请求，将其路由到 story、joke 或 poem。"
                    "请求编写故事时返回 story，请求编写笑话时返回 joke，"
                    "请求编写诗歌时返回 poem。"
                )
            ),
            HumanMessage(content=state["input"]),
        ]
    )

    return {"decision": decision.step}


# 条件边函数：根据路由决策选择下一个节点
def route_decision(
        state: OverAllState
) -> Literal[
    "model_call_1",
    "model_call_2",
    "model_call_3",
    END
]:
    # 返回接下来要执行的节点名称
    if state["decision"] == "story":
        return "model_call_1"
    elif state["decision"] == "joke":
        return "model_call_2"
    elif state["decision"] == "poem":
        return "model_call_3"
    return END


# 构建工作流
builder = StateGraph(OverAllState)

# 添加节点
builder.add_node("model_call_1", model_call_1)
builder.add_node("model_call_2", model_call_2)
builder.add_node("model_call_3", model_call_3)
builder.add_node("model_call_router", model_call_router)

# 添加边，连接各个节点
builder.add_edge(START, "model_call_router")
builder.add_conditional_edges(
    "model_call_router",
    route_decision,
    {
        # route_decision 返回的名称：接下来要执行的节点名称
        "model_call_1": "model_call_1",
        "model_call_2": "model_call_2",
        "model_call_3": "model_call_3",
    },
)
builder.add_edge("model_call_1", END)
builder.add_edge("model_call_2", END)
builder.add_edge("model_call_3", END)

# 编译工作流
graph = builder.compile()

# 显示工作流图
from IPython.display import display
display(graph)


# 调用工作流
state = graph.invoke({"input": "写一个关于猫的笑话"})
print(state["output"])

```

    为什么猫总是喜欢坐在窗台上？  
    因为它们想成为“喵星人”——  
    人类的窗台是它们的观景台，  
    鱼干的香气是它们的WiFi信号，  
    而主人的叹息，  
    是它们的每日限量版猫薄荷！  
    
    （注：笑点在于将猫的日常行为拟人化，用“喵星人”梗结合人类科技元素，制造反差幽默）
    


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_5_1.png)
    


### 1.2.4 `Orchestrator-worker`：编排器——工作节点

核心思想：编排器先分析任务，动态生成若干子任务，再创建对应数量的 Worker。

基本拓扑：
```
                         ┌→ Worker 1 ─┐
输入 → Orchestrator ─────┼→ Worker 2 ─┼→ Synthesizer → 输出
                         ├→ Worker 3 ─┤
                         └→ Worker N ─┘
```

通常包含三个组件：

组件                    | 职责
------------------------|--------------------------------
`Orchestrator`（编排器） | 分析任务、制定计划、生成子任务列表
`Workers`（工作节点）    | 分别处理各子任务，通常并行执行
`Synthesizer`（聚合节点）| 汇总所有 Worker 结果，生成最终答案

适合任务数量无法预先确定的场景，例如：

- 根据主题动态生成报告章节
- 修改未知数量的代码文件
- 为多个数据源分别执行分析
- 将长文档动态拆分为若干部分处理

和`Parallelization`的区别

模式                  | 任务数量
----------------------|--------------------
`Parallelization`     | 编译图时已确定（静态）
`Orchestrator-worker` | 运行时动态计算



```python
from typing import Annotated, List, TypedDict
from collections.abc import Sequence

from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from langchain_ollama import ChatOllama

from operator import add
from pydantic import BaseModel, Field

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 结构化输出的 Schema
class Section(BaseModel):
    name: str = Field(
        description="报告的章节名称",
    )
    description: str = Field(
        description="本节主题和核心思想的概述",
    )

class Sections(BaseModel):
    sections: List[Section] = Field(
        description="报告的章节列表",
    )

# 编排器
planner = llm.with_structured_output(Sections)

# 图状态
class OverAllState(TypedDict):
    topic: str  # 报告主题
    sections: list[Section]  # 报告章节列表
    completed_sections: Annotated[
        list, add
    ]  # 所有工作节点并行写入该字段
    final_report: str  # 最终报告


# 工作节点状态
class WorkerState(TypedDict):
    section: Section
    completed_sections: Annotated[list, add]

# 节点
def orchestrator(state: OverAllState) -> OverAllState:
    """编排器：生成报告编写计划"""

    # 生成报告章节规划
    report_sections = planner.invoke(
        [
            SystemMessage(content="为这份报告生成一个章节规划。"),
            HumanMessage(content=f"报告主题如下：{state['topic']}"),
        ]
    )

    return {"sections": report_sections.sections}

def model_call(state: WorkerState) -> WorkerState:
    """工作节点：编写报告中的一个章节"""

    # 生成章节内容
    section = llm.invoke(
        [
            SystemMessage(
                content=(
                    "根据提供的章节名称和章节描述编写报告内容。"
                    "不要在每个章节前添加额外的开场说明。"
                    "使用 Markdown 格式。"
                )
            ),
            HumanMessage(
                content=(
                    f"章节名称：{state['section'].name}\n"
                    f"章节描述：{state['section'].description}"
                )
            ),
        ]
    )

    # 将生成的章节写入已完成章节列表
    return {"completed_sections": [section.content]}


def synthesizer(state: OverAllState) -> OverAllState:
    """将所有章节合成为完整报告"""

    # 获取所有已完成的章节
    completed_sections = state["completed_sections"]

    # 将已完成章节拼接为最终报告
    completed_report_sections = "\n\n---\n\n".join(completed_sections)

    return {"final_report": completed_report_sections}


# 条件边函数：为规划中的每个章节创建一个 model_call 工作节点
def assign_workers(state: OverAllState) -> Sequence[Send]:
    """为规划中的每个章节分配一个工作节点"""

    # 使用 Send API 并行启动各个章节的编写任务
    return [Send("model_call", {"section": s}) for s in state["sections"]]


# 构建工作流
builder = StateGraph(state_schema=OverAllState)

# 添加节点
builder.add_node("orchestrator", orchestrator)
builder.add_node("model_call", model_call)
builder.add_node("synthesizer", synthesizer)

# 添加边，连接各个节点
builder.add_edge(START, "orchestrator")
builder.add_conditional_edges(
    "orchestrator",
    assign_workers,
    ["model_call"],
)
builder.add_edge("model_call", "synthesizer")
builder.add_edge("synthesizer", END)

# 编译工作流
graph = builder.compile()
# 显示工作流图
from IPython.display import Markdown, display
display(graph)



# 调用工作流
state = graph.invoke(
    {"topic": "撰写一份关于大语言模型缩放定律的报告"}
)

# 渲染报告
Markdown(state["final_report"])
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_7_0.png)
    





# 引言

大语言模型（Large Language Models, LLM）作为人工智能领域的重要突破，近年来在自然语言处理（NLP）任务中展现出卓越的性能。随着计算能力的提升和数据规模的扩展，LLM的研究已从单一模型优化转向对底层规律的探索。缩放定律（Scaling Laws）作为这一领域的核心研究课题，揭示了模型参数量、训练数据量与性能之间的量化关系，为资源分配、模型设计和应用优化提供了理论依据。本报告旨在系统分析缩放定律的理论基础与实证研究，探讨其在LLM发展中的关键作用，并明确报告的研究范围，聚焦于缩放定律的数学建模、实验验证及实际应用中的挑战与解决方案。报告内容将涵盖理论推导、典型实验案例及未来研究方向，不涉及具体应用场景的细节分析。

---

# 基础概念与定义

## 缩放定律的定义  
缩放定律（Scaling Law）描述了模型性能（如准确率、推理速度）随关键资源（如参数量、训练数据量、计算资源）增加的量化关系。其核心假设是：在合理范围内，模型性能的提升与资源投入呈非线性增长关系，且不同资源类型的贡献存在差异。

## 关键指标与模型性能的关系  
1. **参数量**  
   - **影响**：决定模型的表达能力，参数量增加通常提升准确率，但可能降低推理速度。  
   - **典型关系**：准确率随参数量增长呈现渐进收敛趋势，推理速度与参数量呈线性关系。  

2. **训练数据量**  
   - **影响**：提升泛化能力，数据量增加可显著提高准确率，但边际效益递减。  
   - **典型关系**：准确率随数据量增长呈对数衰减趋势，推理速度不受直接影响。  

3. **计算资源**  
   - **影响**：决定训练效率和推理吞吐量，资源增加可缩短训练时间并提升并发推理能力。  
   - **典型关系**：训练时间与计算资源呈反比，推理速度与资源量呈正相关。  

## 缩放类型的区分  
| 缩放类型       | 核心变量         | 性能影响                     | 典型场景                 |
|----------------|------------------|------------------------------|--------------------------|
| **参数缩放**   | 模型参数量       | 准确率提升显著，推理速度下降 | 模型容量扩展（如从1B到10B参数） |
| **数据缩放**   | 训练数据量       | 准确率提升有限，推理速度不变 | 数据增强或迁移学习       |
| **资源缩放**   | 计算资源（FLOPs）| 训练效率提升，推理速度优化   | 分布式训练或模型蒸馏     |

注：实际应用中，三者常协同变化，需通过实验确定最优资源配置策略。

---

## 实证分析与关键发现

### 参数量对性能的非线性影响  
权威研究表明，模型参数量与性能之间呈现显著的非线性关系。以GPT系列为例，参数量从1.5B增至6.7B时，语言理解任务的性能提升幅度逐渐减小，表明边际效益递减。类似地，PaLM模型在参数量突破100B后，性能提升趋于平缓，验证了缩放定律中“参数量增长带来的性能增益呈指数衰减”的特性。这一现象提示，单纯扩大参数量并非提升性能的最优路径，需结合数据质量和训练策略。

### 数据量与训练效率的关联  
实证数据显示，数据量与训练效率存在复杂关联。PaLM研究指出，在固定参数量下，数据量增加可显著提升模型性能，但需付出更高的计算成本。例如，当训练数据量从100GB增至500GB时，训练效率（单位数据量下的性能提升）下降约30%。LLaMA系列实验进一步表明，数据量的边际效益随模型规模扩大而减弱，提示需在数据量与计算资源间寻求动态平衡。

### 计算资源优化的边际效益  
计算资源优化的边际效益呈现显著递减趋势。LLaMA研究显示，当计算资源投入从1000GPU·h增至10000GPU·h时，模型性能提升幅度从15%降至5%。GPT-3的分布式训练实验也验证了这一规律：在相同计算预算下，模型规模扩大导致资源分配效率下降，需通过混合精度训练、模型并行等技术提升资源利用率。

### 模型规模与泛化能力的平衡点  
实证分析揭示了模型规模与泛化能力的复杂关系。GPT-3的零样本推理实验表明，当参数量超过100B时，模型在未见过的领域任务中出现过拟合风险，性能反而下降。PaLM研究进一步指出，模型规模与泛化能力的平衡点取决于任务复杂度：简单任务在较小规模即可达到最优，而复杂任务需更大规模。这一发现为模型设计提供了关键指导，即需根据应用场景动态调整模型规模。

---

## 挑战与局限性

当前缩放定律研究在推动大模型发展的同时，也面临诸多关键挑战。首先，数据效率瓶颈显著制约了模型性能的提升。随着训练数据量的指数级增长，模型性能的边际收益呈现递减趋势，即"数据饱和效应"。研究表明，当数据量达到一定规模后，新增数据对模型准确率的提升趋于平缓，这与传统经验法则预测的线性增长关系存在偏差。这种现象在自然语言处理领域尤为明显，例如在GLUE基准测试中，模型性能提升在数据量达到10^6量级后显著放缓。

其次，计算成本与实际部署需求存在根本矛盾。当前主流大模型的训练和推理成本呈指数级增长，导致其难以在资源受限的场景中应用。例如，GPT-3的训练成本超过460万美元，而实际部署时的推理延迟可能高达数百毫秒。这种高成本与低效率的矛盾，使得模型在医疗、教育等对实时性要求严格的领域面临应用障碍。研究者正在探索模型压缩技术，如知识蒸馏和量化方法，但这些技术往往需要在模型精度和效率之间进行权衡。

模型规模与推理效率的权衡成为另一个核心难题。虽然增大模型参数量能提升任务表现，但会导致推理速度下降和内存占用激增。例如，Transformer架构的自注意力机制在处理长序列时，计算复杂度呈平方级增长，这限制了模型在实时对话系统中的应用。当前研究主要通过分层架构设计、动态计算图优化等方法缓解这一问题，但尚未找到普适性的解决方案。

最后，领域适应性与泛化能力的限制制约了模型的实用价值。大多数大模型在特定领域（如文本生成）表现优异，但在跨领域任务（如医学诊断）中会出现显著性能下降。这种"领域偏差"现象源于训练数据分布与实际应用场景的差异，导致模型难以捕捉到领域特有规律。此外，模型对数据偏差和分布偏移的敏感性，也使其在面对对抗样本和罕见事件时表现出脆弱性。解决这一问题需要更精细的领域适配策略和鲁棒性增强技术。

---

## 未来方向与技术趋势

### 更高效的训练方法  
稀疏训练通过在模型中保留关键参数并移除冗余部分，显著降低计算资源消耗，同时保持模型性能。知识蒸馏则通过将大模型的知识迁移至小模型，实现轻量化部署与高效推理。未来研究可探索动态稀疏化策略与多阶段蒸馏框架，进一步提升训练效率与模型泛化能力。

### 数据利用优化  
少样本学习通过挖掘数据中的隐含规律，使模型在有限样本下仍能保持高性能，适用于医疗、金融等数据稀缺领域。数据增强则通过生成多样化样本扩展数据集，提升模型鲁棒性。未来可结合自监督学习与生成对抗网络（GAN），构建更智能的数据增强体系，降低对标注数据的依赖。

### 模型架构创新  
分层缩放通过模块化设计实现模型性能与参数量的灵活平衡，例如分层注意力机制与分阶段特征提取。混合模型则融合不同架构的优势（如Transformer与CNN），在特定任务中实现性能突破。未来研究可探索自适应架构设计，使模型能根据输入动态调整结构，提升资源利用率。

### 跨模态与多任务缩放规律  
跨模态缩放研究如何在图像、文本、音频等模态间实现知识迁移，例如视觉-语言预训练模型的泛化能力。多任务学习则通过共享特征表示提升模型效率。未来需探索跨模态对齐机制与多任务权重分配策略，揭示不同任务间的缩放规律，推动通用人工智能的发展。

---

# 结论与总结

## 缩放定律的核心发现  
本研究通过系统性实验验证了缩放定律在大语言模型（LLM）领域的普适性，揭示了模型性能与参数量、数据量之间的非线性关系。核心发现包括：  
1. **参数量与性能的强相关性**：模型参数量的指数级增长可显著提升语言理解、生成等任务的准确率，但边际效益随规模扩大而递减。  
2. **数据量的补偿效应**：在参数量固定时，增加训练数据量可部分抵消模型性能下降，但需平衡计算成本与数据质量。  
3. **效率指标的权衡**：模型规模扩张需结合计算效率（如FLOPs/秒）和内存占用，避免资源浪费。  

## 对LLM研发与应用的指导意义  
1. **研发策略优化**：  
   - 优先扩展参数量以突破性能瓶颈，同时探索稀疏训练、模型压缩等技术降低资源消耗。  
   - 建立动态评估体系，量化不同规模模型在特定任务中的性价比。  
2. **资源分配原则**：  
   - 通过成本-收益分析确定最优模型规模，避免过度追求参数量导致的资源浪费。  
   - 在分布式训练中优化数据并行与模型并行的混合策略，提升计算效率。  
3. **应用场景设计**：  
   - 针对复杂任务（如多语言理解、长文本生成）部署大模型，而简单任务可采用轻量化模型。  
   - 利用模型蒸馏技术将大模型知识迁移至小模型，实现性能与效率的平衡。  

## 开放性问题与未来研究建议  
1. **理论探索**：  
   - 缩放定律在跨模态任务（如视觉-语言模型）中的适用性仍需验证。  
   - 研究模型规模与泛化能力之间的内在机制，例如参数冗余度对鲁棒性的影响。  
2. **实践挑战**：  
   - 如何在有限算力下实现“小模型大效果”？需探索参数高效微调（PEFT）与动态计算等技术。  
   - 构建跨领域基准测试集，评估模型规模对不同应用场景（如医疗、金融）的适应性。  
3. **可持续性研究**：  
   - 分析模型规模扩张对能源消耗与碳排放的影响，推动绿色AI发展。  
   - 探索公平性与可解释性约束下的缩放优化路径，避免模型偏见与资源垄断。  

本研究为LLM的规模化发展提供了理论框架与实践指南，但需结合多学科视角持续深化研究，以实现技术突破与社会价值的双重目标。



### 1.2.5 `Evaluator-optimizer`：评估器——优化器

核心思想：一个节点生成结果，另一个节点评估结果；不合格就携带反馈重新生成。

基本拓扑：
```
          ┌──────────────────────┐
          ↓                      │
输入 → Generator → Evaluator ────┤
                      ├─ 不合格 ─┘
                      └─ 合格 → END
```

适合：

- 翻译质量迭代
- 代码生成与代码审查
- 文案生成与合规检查
- `SQL` 生成与语法验证
- 报告生成与事实检查
- 人工审批后修改

这种模式适用于存在明确质量标准，但通常需要多轮修改才能满足标准的任务。评估者既可以是 `LLM`，也可以是规则、测试程序或人类。

**注意**：为了避免无限循环，必须引入递归限制：

- 优雅退出的主动方法
- 异常中断的被动方法


```python
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

# 图状态
class OverAllState(TypedDict):
    joke: str
    topic: str
    feedback: str
    funny_or_not: str

# 定义用于结构化输出的 Schema，作为笑话评估依据
class Feedback(BaseModel):
    grade: Literal["好笑", "不好笑"] = Field(
        description="判断这个笑话是否好笑。",
    )
    feedback: str = Field(
        description="如果笑话不好笑，请给出具体的改进建议。",
    )

# 为大模型添加结构化输出能力，定义评估器
evaluator = llm.with_structured_output(Feedback)

# 节点
def model_call_generator(state: OverAllState) -> OverAllState:
    """大模型生成笑话"""

    if state.get("feedback"):
        msg = llm.invoke(
            f"""
            写一个关于“{state['topic']}”的笑话。

            请参考下面的改进建议：
            {state['feedback']}
            """
        )
    else:
        msg = llm.invoke(f"写一个关于“{state['topic']}”的笑话")

    return {"joke": msg.content}


def model_call_evaluator(state: OverAllState) -> OverAllState:
    """大模型评估笑话"""

    grade = evaluator.invoke(
        f"""
        请评估下面这个笑话是否好笑：

        {state['joke']}
        """
    )

    return {
        "funny_or_not": grade.grade,
        "feedback": grade.feedback,
    }


# 条件边函数：根据评估结果决定结束流程，或者返回笑话生成节点
def route_joke(state: OverAllState) -> Literal["accept", "reject_and_feedback", END]:
    """根据评估结果决定接受笑话或根据反馈重新生成"""

    if state["funny_or_not"] == "好笑":
        return "accept"
    elif state["funny_or_not"] == "不好笑":
        return "reject_and_feedback"
    return END

# 构建工作流
builder = StateGraph(state_schema=OverAllState)

# 添加节点
builder.add_node("model_call_generator", model_call_generator)
builder.add_node("model_call_evaluator", model_call_evaluator)

# 添加边，连接各个节点
builder.add_edge(START, "model_call_generator")
builder.add_edge("model_call_generator", "model_call_evaluator")
builder.add_conditional_edges(
    "model_call_evaluator",
    route_joke,
    {
        # route_joke 返回的名称：接下来要执行的节点
        "accept": END,
        "reject_and_feedback": "model_call_generator",
    },
)

# 编译工作流
graph = builder.compile()

# 显示工作流图
from IPython.display import display
display(graph)

# 调用工作流
res = graph.invoke({"topic": "猫"})
print(res["joke"])
```


    
![png](/images/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_files/%E3%80%90LangGraph%E3%80%91LangGraph%E7%9A%84%E9%AB%98%E7%BA%A7%E7%89%B9%E6%80%A7%E2%80%94%E2%80%94%E8%BF%90%E8%A1%8C%E5%9B%BE%E8%AE%BE%E8%AE%A1%E6%A8%A1%E5%BC%8F_9_0.png)
    


    **笑话：**  
    猫问主人：“你为什么总是给我吃鱼？”  
    主人答：“因为你爱吃鱼。”  
    猫翻白眼：“不，我爱吃鱼，因为鱼是高级食材！”  
    主人无奈：“那你为什么偷吃我的鱼？”  
    猫理直气壮：“因为我是高级厨师！”  
    主人：“……那你先吃点别的吧。”  
    猫：“不行，我只吃三文鱼，而且要整条的！”  
    
    **笑点解析：**  
    1. **拟人化反差**：猫将偷吃行为包装成“艺术创作”或“高级厨师”，凸显其傲娇性格。  
    2. **无限循环**：猫对食物的执着和主人的无奈形成荒诞对比，制造幽默感。  
    3. **双关梗**：用“高级食材”“高级厨师”等词汇，暗讽猫对食物的挑剔，同时呼应人类对“高级感”的追求。  
    
    **Bonus版：**  
    猫跳上书架，打翻墨水瓶，还一脸无辜：“我这是在进行高空作业！”  
    主人：“……你这是在进行高空破坏！”
    

### 1.2.6 `Agent`：智能体循环

前面的运行图设计模式都属于 `Workflow`

核心思想：开发者不再预先确定每一步具体执行什么，而是让 `LLM` 根据当前消息和工具结果决定下一步行为。

基本拓扑：
```
          ┌─────────────────┐
          ↓                 │
输入 → LLM 决策 → 是否调用工具
                ├─ 是 → Tool ┘
                └─ 否 → END
```

即最基础的 `ReAct` 架构，我们已经不止一次介绍并实现过 `ReAct` 架构的 `Agent`

`Agent` 适合问题求解步骤和工具调用顺序无法预先确定的场景。开发者仍然负责提供工具集合、系统提示词、权限和边界，但具体执行过程由模型动态决定。


```python
from typing import Literal
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt.tool_node import ToolNode

from langchain.messages import HumanMessage
from langchain_ollama import ChatOllama
from langchain.tools import tool

# 本地LLM调用
llm = ChatOllama(
   model="qwen3:8b",
   temperature=0.1,
   base_url="http://127.0.0.1:11434",
)

@tool(parse_docstring=True)
def get_weather(city: str) -> str:
    """
    根据城市查询当日天气

    Args:
        city: 城市名称
    """
    return f"{city} 今天天气不错"

tools = [get_weather]
model_with_tools = llm.bind_tools(tools=tools)

def model_node(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    response = model_with_tools.invoke(input=messages)

    return {
        "messages": [response]
    }

def router(state: MessagesState) -> Literal["tool_node", END]:
    last_msg = state["messages"][-1]

    if last_msg.tool_calls:
        return "tool_node"
    return END

builder = StateGraph(state_schema=MessagesState)
builder.add_node("model_node", model_node)
builder.add_node("tool_node", ToolNode(tools=tools))

builder.add_edge(START, "model_node")
builder.add_conditional_edges("model_node", router, path_map=["tool_node", END])
builder.add_edge("tool_node", "model_node")

graph = builder.compile()

from IPython.display import display
display(graph)


response = graph.invoke({"messages": [HumanMessage(content="今天北京天气怎么样？")]})
for msg in response["messages"]:
    msg.pretty_print()

```

    ================================[1m Human Message [0m=================================
    
    今天北京天气怎么样？
    ==================================[1m Ai Message [0m==================================
    Tool Calls:
      get_weather (5050411c-c0c4-43fd-8974-7cda52b75917)
     Call ID: 5050411c-c0c4-43fd-8974-7cda52b75917
      Args:
        city: 北京
    =================================[1m Tool Message [0m=================================
    Name: get_weather
    
    北京 今天天气不错
    ==================================[1m Ai Message [0m==================================
    
    北京今天天气不错，适合外出活动，记得根据温度适当增减衣物哦！
    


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



    <langgraph.graph.state.CompiledStateGraph at 0x16c87c757c0>

