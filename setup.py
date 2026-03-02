"""
Setup e Instalação do RAG System
Executa todas as instalações necessárias
"""

import subprocess
import sys
import os
from pathlib import Path
from rich.console import Console
from rich.progress import Progress

console = Console()

def run_command(command: str, description: str) -> bool:
    """
    Executa um comando do sistema com feedback visual.
    """
    try:
        console.print(f"[blue]📦 {description}...[/blue]")
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            console.print(f"[green]✅ {description} - Concluído![/green]")
            return True
        else:
            console.print(f"[red]❌ {description} - Erro:[/red]")
            console.print(f"[red]{result.stderr}[/red]")
            return False
            
    except Exception as e:
        console.print(f"[red]❌ Erro executando {description}: {e}[/red]")
        return False

def check_python_version():
    """
    Verifica se a versão do Python é compatível.
    """
    version = sys.version_info
    console.print(f"[blue]🐍 Python {version.major}.{version.minor}.{version.micro}[/blue]")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        console.print("[red]❌ Python 3.8+ é necessário![/red]")
        return False
    
    console.print("[green]✅ Versão do Python OK![/green]")
    return True

def create_virtual_environment():
    """
    Cria ambiente virtual se não existir.
    """
    venv_path = Path("venv")
    if venv_path.exists():
        console.print("[yellow]⚠️  Ambiente virtual já existe[/yellow]")
        return True
    
    return run_command("python -m venv venv", "Criando ambiente virtual")

def install_dependencies():
    """
    Instala dependências usando pip.
    """
    return run_command("pip install -r requirements.txt", "Instalando dependências")

def setup_environment_file():
    """
    Cria arquivo .env se não existir.
    """
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        console.print("[yellow]⚠️  Arquivo .env já existe[/yellow]")
        return True
    
    if env_example.exists():
        # Copia o exemplo
        with open(env_example, 'r') as src, open(env_file, 'w') as dst:
            dst.write(src.read())
        
        console.print("[green]✅ Arquivo .env criado a partir do exemplo[/green]")
        console.print("[yellow]⚠️  LEMBRE-SE: Adicione suas chaves de API no arquivo .env[/yellow]")
        return True
    
    return False

def test_installation():
    """
    Testa se as principais bibliotecas foram instaladas.
    """
    test_imports = [
        "langchain",
        "chromadb", 
        "openai",
        "yaml",
        "rich",
        "tiktoken"
    ]
    
    console.print("[blue]🧪 Testando instalação...[/blue]")
    
    for module in test_imports:
        try:
            __import__(module)
            console.print(f"[green]✅ {module} - OK[/green]")
        except ImportError:
            console.print(f"[red]❌ {module} - FALHOU[/red]")
            return False
    
    return True

def main():
    """
    Função principal de setup.
    """
    console.print("[bold blue]🚀 RAG System Setup - Iniciando...[/bold blue]")
    
    # Verificações iniciais
    if not check_python_version():
        return
    
    # Setup passo a passo
    steps = [
        ("Verificando estrutura de pastas", lambda: True),  # Já criamos
        ("Criando ambiente virtual", create_virtual_environment),
        ("Instalando dependências", install_dependencies),
        ("Configurando arquivo de ambiente", setup_environment_file),
        ("Testando instalação", test_installation)
    ]
    
    for description, func in steps:
        console.print(f"\n[bold yellow]📋 {description}[/bold yellow]")
        if not func():
            console.print(f"[red]❌ Falha em: {description}[/red]")
            console.print("[red]Setup interrompido![/red]")
            return
    
    # Sucesso!
    console.print("\n[bold green]🎉 SETUP CONCLUÍDO COM SUCESSO![/bold green]")
    console.print("\n[bold blue]📋 PRÓXIMOS PASSOS:[/bold blue]")
    console.print("[yellow]1. Adicione suas chaves de API no arquivo '.env'[/yellow]")
    console.print("[yellow]2. Coloque alguns documentos na pasta 'data/raw/'[/yellow]")
    console.print("[yellow]3. Execute: python document_processor.py[/yellow]")
    console.print("[yellow]4. Execute: python chunking_engine.py[/yellow]")
    
    console.print("\n[bold green]🚀 Seu RAG System está pronto![/bold green]")

if __name__ == "__main__":
    main()