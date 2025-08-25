from fastapi import FastAPI
from common.session_data_tool import get_session_data
from churn_flow.agents.churn_agent import build_churn_agent
from churn_flow.agents.fin_churn_agent import build_fin_churn_agent
import json
import re

app = FastAPI()

def clean_json_string(s: str) -> str:
    """Remove a formatação de markdown de uma string JSON."""
    match = re.search(r'```(json)?\s*([\s\S]*?)\s*```', s)
    if match:
        return match.group(2).strip()
    return s.strip()

async def process_churn_message(session_id: str):
    """
    Processa a mensagem com os agentes de churn com base no contexto e motivo.
    """
    session_data = get_session_data(session_id)
    context = session_data.get("context")
    reason = session_data.get("reason")
    
    agent_to_run = None
    agent_name = None

    if context == "cancelamento":
        if reason is None:
            agent_to_run = build_churn_agent(session_id)
            agent_name = "ChurnAgent"
        elif reason == "financeiro":
            agent_to_run = build_fin_churn_agent(session_id)
            agent_name = "FinChurnAgent"

    if agent_to_run:
        print(f"--- Churn Flow: Ativando {agent_name} para session_id: {session_id} ---")
        msg = session_data.get("last_message", "")
        full_context_input = f"Dados da sessão atual: {session_data}. Última mensagem do cliente: {msg}"

        agent_input = {"input": full_context_input}
        resposta_agente = agent_to_run.invoke(agent_input)
        
        output_str = resposta_agente.get("output", "{}")
        
        # --- CORREÇÃO APLICADA AQUI ---
        cleaned_str = clean_json_string(output_str)
        try:
            # Tenta decodificar o JSON limpo
            parsed_json = json.loads(cleaned_str)
            # Se o LLM retornar uma lista (como no prompt), pegamos o primeiro elemento
            if isinstance(parsed_json, list) and parsed_json:
                return parsed_json[0]
            return parsed_json
        except json.JSONDecodeError:
            return {"error": f"Resposta inválida do {agent_name} (após limpeza)", "details": cleaned_str}

    return None