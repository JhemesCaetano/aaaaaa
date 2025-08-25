"""
FinChurnAgent - responsável pela retenção financeira.
"""
from langchain.agents import AgentExecutor, Tool
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents.format_scratchpad.openai_tools import format_to_openai_tool_messages
from langchain.agents.output_parsers.openai_tools import OpenAIToolsAgentOutputParser
from common.memory import build_memory
from common.prompt_loader import load_prompt
from common.session_data_tool import set_session_data
from churn_flow.config import OPENAI_API_KEY

def build_fin_churn_agent(session_id: str, verbose: bool = True):

    # --- FUNÇÃO AUXILIAR CORRIGIDA ---
    def reset_context_and_confirm(*args, **kwargs) -> str:
        """Invoca a ferramenta para resetar e retorna uma confirmação para o agente."""
        set_session_data(session_id=session_id, data={"context": None, "reason": None})
        return "Contexto e motivo foram resetados para None. Agora, formule sua resposta final para o cliente."

    tools = [
        Tool(
            name="set_session_data",
            func=reset_context_and_confirm,
            description="Use esta ferramenta para resetar o contexto e o motivo para NONE se o cliente sair do tópico de negociação."
        )
    ]

    prompt_str = load_prompt("churn_flow/prompts/fin_churn_agent.md")
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", prompt_str),
        ("user", "{input}"),
        ("ai", "{agent_scratchpad}"),
    ])

    llm = ChatOpenAI(model="gpt-4o", temperature=0, openai_api_key=OPENAI_API_KEY)
    llm_with_tools = llm.bind_tools(tools)

    agent_chain = ({
        "input": lambda x: x["input"],
        "agent_scratchpad": lambda x: format_to_openai_tool_messages(x["intermediate_steps"]),
    } | prompt | llm_with_tools | OpenAIToolsAgentOutputParser())

    memory = build_memory(f"{session_id}:fin_churn")
    
    agent_executor = AgentExecutor(
        agent=agent_chain, 
        tools=tools, 
        verbose=verbose, 
        memory=memory,
        handle_parsing_errors=True,
        max_iterations=5 # Adicionado como segurança extra
    )

    return agent_executor