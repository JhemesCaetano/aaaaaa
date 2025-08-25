from fastapi import FastAPI
from common.session_data_tool import get_session_data
from service_flow.agents.service_agent import build_service_agent
import json
import re

app = FastAPI()

def clean_json_string(s: str) -> str:
    """Remove a formatação de markdown de uma string JSON."""
    match = re.search(r'```(json)?\s*([\s\S]*?)\s*```', s)
    if match:
        return match.group(2).strip()
    return s.strip()

async def process_service_message(session_id: str):
    """
    Processa a mensagem com o ServiceAgent se o contexto for NONE.
    """
    session_data = get_session_data(session_id)
    context = session_data.get("context")

    if context is None:
        print(f"--- Service Flow: Contexto é NONE. Ativando ServiceAgent para session_id: {session_id} ---")
        msg = session_data.get("last_message", "")
        customer_details = session_data.get("customer_details", {})
        
        context_msg = f"Dados do cliente: {customer_details}. Mensagem do cliente: {msg}"
        
        service_agent = build_service_agent(session_id=session_id)
        agent_input = {"input": context_msg}
        
        resposta_agente = service_agent.invoke(agent_input)
        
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
            return {"error": "Resposta inválida do ServiceAgent (após limpeza)", "details": cleaned_str}
    
    return None