"""
Masterclass Runner - Executa todo o pipeline RAG automaticamente
David's RAG System - Pipeline Completo

Este script orquestra todo o processo:
1. Processa documentos
2. Aplica estratégias de chunking  
3. Gera embeddings
4. Testa o agente RAG
5. Executa avaliação completa
"""

import subprocess
import sys
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
import time

console = Console()

def run_step(step_name: str, script_name: str, description: str) -> bool:
    """
    Executa um passo do pipeline com feedback visual.
    """
    console.print(f"\n[bold blue]🔄 {step_name}[/bold blue]")
    console.print(f"[dim]{description}[/dim]")
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task(f"Executando {script_name}...", total=None)
            
            result = subprocess.run(
                [sys.executable, script_name],
                capture_output=True,
                text=True,
                cwd=Path.cwd()
            )
            
            progress.update(task, completed=True)
        
        if result.returncode == 0:
            console.print(f"[green]✅ {step_name} - Concluído com sucesso![/green]")
            return True
        else:
            console.print(f"[red]❌ {step_name} - Falhou![/red]")
            console.print(f"[red]Erro:[/red] {result.stderr}")
            return False
            
    except Exception as e:
        console.print(f"[red]❌ Erro executando {step_name}: {e}[/red]")
        return False

def check_prerequisites():
    """
    Verifica se os pré-requisitos estão atendidos.
    """
    console.print("[blue]🔍 Verificando pré-requisitos...[/blue]")
    
    # Verifica se o arquivo .env existe
    env_file = Path(".env")
    if not env_file.exists():
        console.print("[red]❌ Arquivo .env não encontrado![/red]")
        console.print("[yellow]Copie .env.example para .env e adicione suas API keys[/yellow]")
        return False
    
    # Verifica se há documentos na pasta raw
    raw_path = Path("data/raw/")
    if not raw_path.exists():
        console.print("[red]❌ Pasta data/raw/ não encontrada![/red]")
        return False
    
    # Lista arquivos suportados
    supported_files = []
    for ext in ['.pdf', '.docx', '.txt']:
        supported_files.extend(raw_path.glob(f"*{ext}"))
    
    if not supported_files:
        console.print("[yellow]⚠️  Nenhum documento encontrado em data/raw/[/yellow]")
        console.print("[yellow]Adicione alguns arquivos PDF, DOCX ou TXT para continuar[/yellow]")
        return False
    
    console.print(f"[green]✅ {len(supported_files)} documento(s) encontrado(s)[/green]")
    return True

def show_final_summary():
    """
    Mostra resumo final do pipeline.
    """
    console.print(Panel.fit(
        "[bold green]🎉 PIPELINE RAG COMPLETO - FINALIZADO![/bold green]\n\n"
        "Seu sistema RAG está pronto e funcionando!\n\n"
        "[bold blue]📋 O QUE FOI CRIADO:[/bold blue]\n"
        "• Documentos processados e limpos\n"
        "• Múltiplas estratégias de chunking testadas\n"
        "• Embeddings gerados e armazenados\n"
        "• Agente RAG funcionando\n"
        "• Avaliação completa executada\n\n"
        "[bold yellow]🚀 PRÓXIMOS PASSOS:[/bold yellow]\n"
        "1. Execute: python rag_agent.py (para chat interativo)\n"
        "2. Analise os resultados em: ./results/\n"
        "3. Ajuste configurações em: config.yaml\n"
        "4. Adicione mais documentos em: data/raw/",
        title="🏆 SUCESSO TOTAL"
    ))

def main():
    """
    Executa todo o pipeline RAG automaticamente.
    """
    console.print(Panel.fit(
        "[bold blue]🚀 RAG MASTERCLASS - PIPELINE COMPLETO[/bold blue]\n"
        "Executando todos os passos automaticamente:\n"
        "1. Processamento de documentos\n"
        "2. Estratégias de chunking\n"
        "3. Geração de embeddings\n"
        "4. Teste do agente RAG\n"
        "5. Avaliação completa",
        title="🎯 INÍCIO DA MASTERIZAÇÃO"
    ))
    
    # Verifica pré-requisitos
    if not check_prerequisites():
        console.print("[red]❌ Pré-requisitos não atendidos. Pipeline cancelado.[/red]")
        return
    
    # Pipeline steps
    steps = [
        {
            "name": "PASSO 1: Processamento de Documentos",
            "script": "document_processor.py",
            "description": "Extrai texto limpo de PDFs, DOCX e TXT"
        },
        {
            "name": "PASSO 2: Estratégias de Chunking",
            "script": "chunking_engine.py", 
            "description": "Aplica múltiplas estratégias de divisão de texto"
        },
        {
            "name": "PASSO 3: Geração de Embeddings",
            "script": "embedding_generator.py",
            "description": "Converte chunks em vetores matemáticos"
        },
        {
            "name": "PASSO 4: Teste do Agente RAG",
            "script": "rag_agent.py",
            "description": "Testa o sistema completo com perguntas exemplo"
        },
        {
            "name": "PASSO 5: Avaliação Completa",
            "script": "evaluation_system.py",
            "description": "Mede performance e identifica melhor configuração"
        }
    ]
    
    # Executa cada passo
    start_time = time.time()
    successful_steps = 0
    
    for i, step in enumerate(steps, 1):
        console.print(f"\n[bold yellow]⏳ {i}/{len(steps)}: {step['name']}[/bold yellow]")
        
        success = run_step(
            step['name'],
            step['script'], 
            step['description']
        )
        
        if success:
            successful_steps += 1
        else:
            console.print(f"[red]💥 Pipeline interrompido no {step['name']}[/red]")
            console.print("[yellow]⚠️  Verifique os erros acima e tente novamente[/yellow]")
            return
        
        # Pequena pausa entre passos
        time.sleep(1)
    
    # Resumo final
    total_time = time.time() - start_time
    
    if successful_steps == len(steps):
        console.print(f"\n[bold green]🏁 PIPELINE CONCLUÍDO EM {total_time:.1f}s![/bold green]")
        show_final_summary()
    else:
        console.print(f"\n[red]❌ Pipeline incompleto: {successful_steps}/{len(steps)} passos executados[/red]")

if __name__ == "__main__":
    main()