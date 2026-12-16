from typing import TypedDict

from langgraph.graph import StateGraph,START,END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import InMemorySaver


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
resume_res = graph.invoke(Command(resume="wsw"),config=config)
# interrupt_res = graph.invoke({},config=config)
# print(interrupt_res)

# prompt = interrupt_res['__interrupt__'][0].value
# # print(prompt)
# username = input(prompt)
# # 5. 恢复图的中断执行
# resume_res = graph.invoke(Command(resume=username),config=config)
print(resume_res)