import os
from django.shortcuts import render, redirect
from .forms import PlanejadorForm
from agno.agent import Agent
from agno.models.groq import Groq
from datetime import datetime
import markdown
from dotenv import load_dotenv


# Carrega o arquivo .env
load_dotenv()

print(f"DEBUG: A chave carregada é: {os.getenv('GROQ_API_KEY')}")
def criar_agente_estudos():
    return Agent(
        model=Groq(id="llama-3.3-70b-versatile"),
        description="Você é um Mentor Acadêmico Especialista em Otimização de Aprendizado.",
        instructions=[
            "Analise a lista de disciplinas, turnos e horas informadas.",
            "Priorize: 1. Provas próximas, 2. Baixo desempenho + Alta dificuldade.",
            "Crie um plano diário detalhado e motivador, considerando as horas de estudo informadas pelo usuário.",
            "Retorne a resposta em Markdown bem formatado."
        ],
        markdown=True
    )

def index(request):
    # Inicializa a lista se não existir
    if 'disciplinas' not in request.session:
        request.session['disciplinas'] = []

    form = PlanejadorForm(request.POST or None)
    plano_gerado = None

    if request.method == 'POST':
        # AÇÃO: LIMPAR TUDO (Corrigido)
        if 'limpar' in request.POST:
            request.session['disciplinas'] = []
            request.session.modified = True  # Força o Django a salvar a sessão vazia
            return redirect('index')

        # AÇÃO: ADICIONAR DISCIPLINA
        elif 'add_disciplina' in request.POST:
            nome = request.POST.get('nome')
            if nome:
                nova_disc = {
                    "Disciplina": nome,
                    "Dificuldade": request.POST.get('dif'),
                    "Data": datetime.strptime(request.POST.get('data_p'), '%Y-%m-%d').strftime('%d/%m/%Y') if request.POST.get('data_p') else "N/A",
                    "Desempenho": f"{request.POST.get('nota')}%" if request.POST.get('teve_prova') == 'Sim' else "N/A"
                }
                request.session['disciplinas'].append(nova_disc)
                request.session.modified = True
                return redirect('index')

        # AÇÃO: GERAR PLANO
        elif 'gerar_plano' in request.POST:
            if request.session['disciplinas']:
                try:
                    agente = criar_agente_estudos()
                    contexto = f"Turnos: {request.POST.getlist('turnos')}, Disciplinas: {request.session['disciplinas']}"
                    resp = agente.run(contexto)
                    plano_gerado = markdown.markdown(resp.content, extensions=['tables'])
                except Exception as e:
                    plano_gerado = f"<div class='alert alert-danger'>Erro na API: {e}</div>"

    return render(request, 'index.html', {
        'form': form,
        'disciplinas': request.session['disciplinas'],
        'plano_gerado': plano_gerado
    })