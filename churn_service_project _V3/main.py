# Arquivo: main.py

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
from common.session_data_tool import get_session_data, set_session_data
from service_flow.server_service import process_service_message
from churn_flow.server_churn import process_churn_message

app = FastAPI(
    title="Customer Service AI",
    description="Processa mensagens de clientes e as roteia para o agente apropriado com base no contexto do Redis.",
    version="2.0.0"
)

class UserRequest(BaseModel):
    session_id: str
    mensagem: str

@app.post("/chat")
async def chat_with_agent(request: UserRequest):
    """
    Endpoint principal que recebe a mensagem do cliente e orquestra a chamada aos agentes.
    """
    session_id = request.session_id
    mensagem = request.mensagem

    print(f"--- /chat endpoint: Recebida mensagem para session_id: {session_id} ---")
    
    # --- CORREÇÃO APLICADA AQUI ---
    # Busca os dados da sessão.
    current_session_data = get_session_data(session_id)
    # Se a sessão não existir (primeira mensagem), inicializa como um dicionário vazio.
    if current_session_data is None:
        current_session_data = {}
    
    # Agora é seguro adicionar a nova mensagem.
    current_session_data['last_message'] = mensagem
    set_session_data(session_id, current_session_data)

    final_response = None
    
    initial_context = current_session_data.get("context")

    if initial_context is None:
        service_response = await process_service_message(session_id)
        final_response = service_response

    # Re-verifica o estado da sessão, pois o ServiceAgent pode tê-lo alterado
    # Esta chamada agora é segura pois a sessão já foi criada.
    updated_session_data = get_session_data(session_id)
    
    churn_response = await process_churn_message(session_id)
    if churn_response:
        final_response = churn_response

    if not final_response:
        final_response = {"info": "Nenhum agente ativo para o contexto atual."}

    return {"session_id": session_id, "resposta": final_response}


if __name__ == "__main__":
    session_id = "conversa-terminal-001"
    set_session_data(session_id, {
        "context": None,
        "reason": None,
        "customer_details": {
            "name": "João Silva",
            "plan": "Fibra Home 1G",
            "plan_value": 139.99
        },
        "offers": [
            {"id": "Oferta1", "descricao": "20% de desconto", "valor": 111.99},
            {"id": "Oferta2", "descricao": "Upgrade de velocidade", "valor": 139.99}
        ]
    })
    print(f"Dados de teste para a sessão '{session_id}' foram configurados no Redis.")
    uvicorn.run(app, host="0.0.0.0", port=8080)